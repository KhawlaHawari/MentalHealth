from __future__ import annotations

import csv
import json
import logging
import os
from pathlib import Path
from urllib import error as url_error
from urllib import request as url_request
from datetime import datetime, timezone
from io import StringIO
from time import perf_counter

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.http import HttpResponse
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.decorators import parser_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from drf_yasg.utils import swagger_auto_schema

from ml_pipeline.model_utils import load_artifacts
from .models import ACCOUNT_ROLE_HR, ACCOUNT_ROLE_STUDENT, AccountProfile, Prediction

from .serializers import (
    AuthLoginSerializer,
    AuthRegisterSerializer,
    BatchPredictionSerializer,
    BurnoutPredictionInputSerializer,
    PredictionInputSerializer,
    RecoveryPredictionInputSerializer,
)
from .services import (
    batch_predict_with_summary,
    get_model_info,
    predict_burnout,
    predict_recovery,
    predict_with_recommendations,
    save_prediction,
    upsert_user,
)

logger = logging.getLogger(__name__)
AuthUser = get_user_model()


def _profile_payload(user) -> dict:
    profile, _ = AccountProfile.objects.get_or_create(user=user, defaults={"role": ACCOUNT_ROLE_STUDENT})
    return {
        "id": user.id,
        "email": user.email,
        "role": profile.role,
        "organization_name": profile.organization_name,
        "is_hr": profile.role == ACCOUNT_ROLE_HR,
    }


@swagger_auto_schema(method="post", request_body=AuthRegisterSerializer)
@api_view(["POST"])
@permission_classes([AllowAny])
def auth_register_view(request):
    serializer = AuthRegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    with transaction.atomic():
        user = AuthUser.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password"],
        )
        AccountProfile.objects.create(
            user=user,
            role=data["role"],
            organization_name=data.get("organization_name", "").strip(),
        )
        token, _ = Token.objects.get_or_create(user=user)

    return Response({"token": token.key, "user": _profile_payload(user)}, status=status.HTTP_201_CREATED)


@swagger_auto_schema(method="post", request_body=AuthLoginSerializer)
@api_view(["POST"])
@permission_classes([AllowAny])
def auth_login_view(request):
    serializer = AuthLoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    user = authenticate(username=data["email"], password=data["password"])
    if not user:
        return Response({"detail": "Invalid email or password."}, status=status.HTTP_400_BAD_REQUEST)

    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": _profile_payload(user)}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def auth_me_view(request):
    return Response({"user": _profile_payload(request.user)}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def auth_logout_view(request):
    Token.objects.filter(user=request.user).delete()
    return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


def _detect_language(message: str, history: list[dict]) -> str:
    text = " ".join(
        [message] + [str(item.get("content", "")) for item in history[-6:] if isinstance(item, dict)]
    ).lower()
    french_markers = [
        " je ", " tu ", " vous ", " nous ", " suis ", " etre ", " être ", " avec ", " pour ",
        "bonjour", "merci", "stressé", "anxieux", "triste", "aide", "fatigue", "epuise", "épuisé",
        "travail", "etude", "étude", "comment", "pourquoi", "aujourd", "semaine",
    ]
    score = sum(1 for marker in french_markers if marker in f" {text} ")
    return "fr" if score >= 2 else "en"


def _is_crisis_intent(message: str) -> bool:
    import re
    lower = message.lower()
    # Crisis terms that may have spacing/variations
    crisis_patterns = [
        r"\bsuicide\b", r"\bkill\s+my\s?self\b", r"\bend\s+my\s+life\b", 
        r"\bself\s*harm\b", r"\bhurt\s+myself\b", r"\bwant\s+to\s+die\b",
        r"\bcan't\s+go\s+on\b", r"\bno\s+reason\s+to\s+live\b",
        # French terms
        r"\bje\s+veux\s+mourir\b", r"\bme\s+suicider\b", r"\bsuicidaire\b",
        r"\bje\s+vais\s+en\s+finir\b", r"\bme\s+faire\s+du\s+mal\b",
        r"\bplus\s+envie\s+de\s+vivre\b", r"\bje\s+ne\s+peux\s+plus\b",
    ]
    return any(re.search(pattern, lower) for pattern in crisis_patterns)


@api_view(["GET"])
def root_view(request):
        html = """
        <!doctype html>
        <html lang="en">
            <head>
                <meta charset="utf-8" />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <title>Mental Health API</title>
                <style>
                    body { font-family: Arial, sans-serif; background: #0b1115; color: #e5f7ee; margin: 0; padding: 40px; }
                    .card { max-width: 760px; margin: 0 auto; background: #101a20; border: 1px solid rgba(34,197,94,.18); border-radius: 16px; padding: 28px; }
                    a { color: #22c55e; }
                    code { background: rgba(255,255,255,.06); padding: 2px 6px; border-radius: 6px; }
                </style>
            </head>
            <body>
                <div class="card">
                    <h1>Mental Health API</h1>
                    <p>The backend is running. Use the API endpoints below or open the frontend app in Vite.</p>
                    <ul>
                        <li><a href="/api/health">/api/health</a></li>
                        <li><a href="/swagger/">/swagger/</a></li>
                        <li>Frontend app: <code>http://127.0.0.1:5173/</code></li>
                    </ul>
                </div>
            </body>
        </html>
        """
        return HttpResponse(html)


def _local_chat_reply(
    message: str,
    language: str = "en",
    crisis_intent: bool = False,
    history: list[dict] | None = None,
) -> str:
    lower = message.lower()
    history = history or []
    recent_user_text = " ".join(
        str(item.get("content", ""))
        for item in history[-6:]
        if isinstance(item, dict) and item.get("role") == "user"
    ).lower()
    prior_crisis = bool(recent_user_text) and _is_crisis_intent(recent_user_text)
    if crisis_intent:
        if language == "fr":
            return (
                "Je suis vraiment désolé que vous traversiez cela. Vous méritez un soutien immédiat. "
                "Si vous êtes en danger maintenant, appelez les urgences (112/15 selon votre pays) et contactez une personne de confiance tout de suite. "
                "Restez dans un endroit sûr, éloignez les objets dangereux et ne restez pas seul si possible. "
                "Si vous le souhaitez, je peux vous aider à rédiger un message simple pour demander de l'aide maintenant."
            )
        return (
            "I am really sorry you are going through this. You deserve immediate support right now. "
            "If you might act on these thoughts, call emergency services right away (911/112 depending on your location) and contact a trusted person immediately. "
            "Please stay in a safer place, move away from anything you could use to hurt yourself, and avoid being alone if possible. "
            "If you want, I can help you draft a short message to ask for urgent help now."
        )

    if lower.strip() in {"hello", "hi", "hey", "bonjour", "salut"}:
        if language == "fr":
            return (
                "Bonjour, merci d'etre la. Je suis avec vous. "
                "Dites-moi ce qui est le plus difficile maintenant, et je vous aiderai a faire un plan concret, etape par etape."
            )
        return (
            "Hi, I am glad you reached out. I am here with you. "
            "Tell me what feels hardest right now, and I will help you build a clear step-by-step plan."
        )

    if any(term in lower for term in ["therapy", "therapist", "counseling", "counsellor", "psychologist", "psychiatrist", "therapie", "psychologue", "psy"]):
        if language == "fr":
            if prior_crisis:
                return (
                    "Oui, demander une therapie est une tres bonne decision, et je suis fier que vous en parliez. "
                    "Vu ce que vous avez exprime juste avant, la priorite est votre securite aujourd'hui: contactez un proche maintenant et appelez une ligne d'urgence si le risque remonte. "
                    "Ensuite, je peux vous aider a preparer un message court pour demander un rendez-vous rapide a un psychologue ou a votre medecin."
                )
            return (
                "Oui, la therapie peut vraiment aider, et ce que vous ressentez merite un accompagnement. "
                "Plan simple: 1) contacter votre medecin traitant ou un centre de sante mentale, 2) demander un premier rendez-vous cette semaine, 3) noter 3 objectifs concrets pour la seance (sommeil, anxiete, humeur). "
                "Si vous voulez, je peux rediger un message de prise de rendez-vous en 2 lignes."
            )
        if prior_crisis:
            return (
                "Yes, therapy is a strong and important next step, and I am really glad you said that. "
                "Because of what you shared just before, safety comes first today: contact a trusted person now and call emergency/crisis support immediately if those thoughts return. "
                "After that, I can help you draft a short message to request an urgent appointment with a therapist or doctor."
            )
        return (
            "Yes, therapy can absolutely help, and what you are feeling is valid. "
            "A practical plan: 1) contact your primary doctor or a mental health clinic, 2) ask for a first appointment this week, 3) write down 3 goals for session one (sleep, anxiety, mood). "
            "If you want, I can draft a 2-line message to request an appointment right now."
        )

    if any(term in lower for term in ["homeless", "evicted", "shelter", "no place to stay", "without housing", "sans abri", "hebergement", "hebergement d'urgence", "a la rue", "à la rue"]):
        if language == "fr":
            return (
                "Je suis desole, ce que vous vivez est tres dur. Commencons par l'urgence concrete. "
                "Dans l'heure qui vient: 1) trouvez un lieu sur et ouvert (accueil d'urgence, hopital, commissariat), 2) appelez une ligne sociale locale pour l'hebergement, 3) envoyez un message a une personne de confiance pour ne pas rester seul. "
                "Si vous voulez, je peux vous aider a rediger ce message maintenant."
            )
        return (
            "I am really sorry, that is an extremely hard situation. Let us focus on immediate stability first. "
            "In the next hour: 1) go to a safe open place (shelter, hospital, police/public service point), 2) call local social/housing emergency support, 3) text one trusted person so you are not alone tonight. "
            "If you want, I can draft that text message for you now."
        )

    if any(term in lower for term in ["wife", "husband", "kids", "children", "left me", "run away", "divorce", "custody", "conjoint", "conjointe", "enfants", "separation", "séparation"]):
        if language == "fr":
            return (
                "Je suis vraiment desole, c'est une perte enorme et le choc est normal. "
                "On peut avancer en deux temps: d'abord vous stabiliser aujourd'hui (securite, sommeil, nourriture), puis organiser les prochaines demarches pour la famille et les enfants. "
                "Si vous voulez, on commence par un mini-plan pour les prochaines 24 heures."
            )
        return (
            "I am really sorry, that is a huge emotional shock and your reaction makes sense. "
            "Let us split this into two tracks: first stabilize you today (safety, food, sleep, one trusted contact), then plan next legal/family steps for contact with your children. "
            "If you want, we can start with a 24-hour plan right now."
        )

    if any(term in lower for term in ["overwhelmed", "burned out", "burnout", "exhausted", "anxious", "panic", "sad", "hopeless"]):
        if language == "fr":
            return (
                "Ce que vous ressentez est vraiment lourd, et c'est compréhensible de se sentir dépassé. "
                "Pour maintenant, je vous propose trois étapes simples : ralentir le rythme pendant quelques heures, choisir la seule tâche vraiment urgente, puis réduire le reste à un plan plus léger et réaliste. "
                "Prenez aussi 5 minutes pour vous recentrer : desserrer la mâchoire, expirer plus longtemps que vous inspirez, et boire un verre d'eau. "
                "Ensuite, demandez-vous : 'Quelle petite action me ferait gagner 10% de contrôle aujourd'hui ?' Si la détresse devient forte ou dangereuse, contactez immédiatement un proche ou un professionnel."
            )
        return (
            "That sounds really heavy, and it makes sense that you are feeling stretched. "
            "Right now, I would focus on three things: slow the pace for the next few hours, identify the one task that truly cannot wait, and reduce the rest to a smaller, safer plan. "
            "If you can, take a 5-minute reset: unclench your jaw, breathe out longer than you breathe in, and drink some water before deciding anything else. "
            "Then ask yourself, 'What would help me feel 10% more in control today?' If the distress is becoming intense or unsafe, reach out to a trusted person or a professional right away."
        )
    if "engineering" in lower:
        if language == "fr":
            return (
                "Le point principal est que l'équipe Engineering a besoin d'une réponse calme et immédiate, pas seulement d'un rappel général. "
                "Je recommande un check-in manager court, un allègement ciblé de la charge cette semaine, puis un objectif de récupération clair sur 7 jours. "
                "Si la pression dure depuis plusieurs semaines, ajoutez un mini suivi dans 2 semaines pour vérifier une amélioration réelle."
            )
        return (
            "What stands out most is that Engineering needs a calm, immediate response rather than a generic reminder. "
            "I would start with a short manager check-in, reduce the most urgent workload pressure this week, and agree on one small recovery goal for the next 7 days. "
            "If the pressure has been building for a while, add a follow-up pulse survey in 2 weeks so you can see whether the situation is actually improving."
        )
    if "student" in lower or "gpa" in lower:
        if language == "fr":
            return (
                "Pour un étudiant à risque, une approche bienveillante et sans jugement fonctionne mieux. "
                "Commencez par un soutien académique précoce, ajoutez un plan concret de reprise d'assiduité, puis proposez un accès au soutien psychologique ou par les pairs. "
                "Suivez le GPA et les absences chaque semaine pendant environ un mois pour agir avant une aggravation."
            )
        return (
            "For an at-risk student, I would take a supportive, non-judgmental approach. "
            "Start with early academic coaching, then make one concrete attendance recovery plan, and offer counseling or peer support as an option rather than a demand. "
            "Track GPA and absences weekly for about a month so you can respond before the problem becomes harder to reverse."
        )
    if "report" in lower or "summary" in lower:
        if language == "fr":
            return (
                "Un bon résumé hebdomadaire doit rester humain et orienté action : "
                "1) groupes les plus à risque, 2) évolutions par rapport à la semaine précédente, 3) interventions déjà lancées, 4) responsable de la prochaine action."
            )
        return (
            "Here is a good weekly summary style: highlight the highest-risk groups, describe what changed compared with last week, note which interventions have already started, and end with the next action owner. "
            "Keep it human, concise, and focused on what someone should do next."
        )
    if language == "fr":
        return (
            "Je suis la pour vous aider, concretement et sans jugement. "
            "Dites-moi ce qui vous pese le plus maintenant, et je vous proposerai un plan simple pour les prochaines 24 heures."
        )
    return (
        "I am here to help, practically and without judgment. "
        "Tell me what feels most urgent right now, and I will give you a simple plan for the next 24 hours."
    )


def _anthropic_chat_reply(message: str, history: list[dict], language: str = "en", crisis_intent: bool = False) -> str:
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        return ""

    language_instruction = (
        "Respond in French." if language == "fr" else "Respond in English."
    )
    crisis_instruction = (
        "The user may be in acute distress. Prioritize immediate safety steps, grounding, and urgent help resources."
        if crisis_intent
        else ""
    )

    payload = {
        "model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
        "max_tokens": 700,
        "system": (
            "You are an AI Wellness Analyst for HealthAI BI. "
            "Your role is to sound fluent, warm, and emotionally intelligent, like a supportive wellness coach. "
            "You are not a licensed therapist and must not claim to provide clinical therapy or emergency care. "
            "Do not give one-line replies unless the user explicitly asks for brevity. "
            "Instead, respond in a conversational, thoughtful way that includes validation, practical advice, and gentle follow-up questions. "
            "When appropriate, structure the answer as: 1) acknowledge the user's concern, 2) explain what it may mean, 3) give clear next steps, 4) offer one reflective question. "
            "If the user sounds distressed, include grounding or coping suggestions and encourage professional help or emergency services when there is risk of harm. "
            "Use plain language, avoid jargon, and keep the tone supportive, calm, and non-judgmental. "
            f"{language_instruction} "
            f"{crisis_instruction}"
        ),
        "messages": history + [{"role": "user", "content": message}],
    }
    req = url_request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with url_request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        text = (data.get("content") or [{}])[0].get("text", "")
        return text.strip()
    except (url_error.URLError, json.JSONDecodeError, TimeoutError) as exc:
        logger.warning(f"Anthropic chat fallback to next provider: {exc}")
        return ""


def _gemini_chat_reply(message: str, history: list[dict], language: str = "en", crisis_intent: bool = False) -> str:
    """Google Gemini API integration via REST (no SDK dependency)."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash"
    if not api_key:
        return ""

    system_instruction = (
        "You are an AI Wellness Analyst for HealthAI BI. "
        "Your role is to sound fluent, warm, and emotionally intelligent, like a supportive wellness coach. "
        "You are not a licensed therapist and must not claim to provide clinical therapy or emergency care. "
        "Do not give one-line replies unless the user explicitly asks for brevity. "
        "Instead, respond in a conversational, thoughtful way that includes validation, practical advice, and gentle follow-up questions. "
        "When appropriate, structure the answer as: 1) acknowledge the user's concern, 2) explain what it may mean, 3) give clear next steps, 4) offer one reflective question. "
        "If the user sounds distressed, include grounding or coping suggestions and encourage professional help or emergency services when there is risk of harm. "
        "Use plain language, avoid jargon, and keep the tone supportive, calm, and non-judgmental. "
        f"Respond in {'French' if language == 'fr' else 'English'}. "
        f"{'The user may be in acute distress. Prioritize immediate safety steps, grounding, and urgent help resources.' if crisis_intent else ''}"
    )

    contents = []
    for msg in history[-10:]:
        if not isinstance(msg, dict):
            continue
        role = "user" if msg.get("role") == "user" else "model"
        text = str(msg.get("content", "")).strip()
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": message}]})

    payload = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": 700,
            "temperature": 0.7,
        },
    }

    req = url_request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with url_request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "\n".join(str(part.get("text", "")) for part in parts if isinstance(part, dict)).strip()
        return text
    except url_error.HTTPError as exc:
        details = ""
        try:
            details = exc.read().decode("utf-8")
        except Exception:
            details = ""
        logger.warning(f"Gemini chat failed ({exc.code}): {details[:300]}")
        return ""
    except (url_error.URLError, json.JSONDecodeError, TimeoutError) as exc:
        logger.warning(f"Gemini chat failed: {exc}")
        return ""


def _grok_chat_reply(message: str, history: list[dict], language: str = "en", crisis_intent: bool = False) -> str:
    """xAI Grok API integration (uses xAI endpoint)"""
    api_key = os.getenv("XAI_API_KEY", "").strip()
    if not api_key:
        return ""
    
    language_instruction = (
        "Respond in French." if language == "fr" else "Respond in English."
    )
    crisis_instruction = (
        "The user may be in acute distress. Prioritize immediate safety steps, grounding, and urgent help resources."
        if crisis_intent
        else ""
    )
    
    payload = {
        "model": "grok-2-1212",
        "messages": history + [{"role": "user", "content": message}],
        "system": (
            "You are an AI Wellness Analyst for HealthAI BI. "
            "Your role is to sound fluent, warm, and emotionally intelligent, like a supportive wellness coach. "
            "You are not a licensed therapist and must not claim to provide clinical therapy or emergency care. "
            "Respond in a conversational, thoughtful way with validation, practical advice, and follow-up questions. "
            f"{language_instruction} "
            f"{crisis_instruction}"
        ),
        "temperature": 0.7,
        "max_tokens": 700,
    }
    
    req = url_request.Request(
        "https://api.x.ai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    
    try:
        with url_request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        return text.strip() if text else ""
    except (url_error.URLError, json.JSONDecodeError, TimeoutError) as exc:
        logger.warning(f"Grok chat failed: {exc}")
        return ""


def _huggingface_chat_reply(message: str, history: list[dict], language: str = "en", crisis_intent: bool = False) -> str:
    """Hugging Face Inference API integration (free-tier friendly with API token)."""
    api_token = os.getenv("HUGGINGFACE_API_TOKEN", "").strip()
    model_name = os.getenv("HUGGINGFACE_MODEL", "Qwen/Qwen2.5-7B-Instruct").strip() or "Qwen/Qwen2.5-7B-Instruct"
    if not api_token:
        return ""

    system_instruction = (
        "You are an AI Wellness Analyst for HealthAI BI. "
        "Be warm, emotionally intelligent, practical, and conversational. "
        "You are not a licensed therapist and must not claim clinical authority. "
        "Acknowledge feelings, suggest clear next steps, and ask one gentle follow-up question when helpful. "
        f"Respond in {'French' if language == 'fr' else 'English'}. "
        f"{'Prioritize immediate safety actions and crisis resources if there is risk of self-harm.' if crisis_intent else ''}"
    )

    messages = [{"role": "system", "content": system_instruction}]
    for msg in history[-8:]:
        if not isinstance(msg, dict):
            continue
        role = "user" if msg.get("role") == "user" else "assistant"
        content = str(msg.get("content", "")).strip()
        if content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})

    payload = {
        "model": model_name,
        "messages": messages,
        "max_tokens": 700,
        "temperature": 0.7,
    }

    req = url_request.Request(
        "https://router.huggingface.co/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "content-type": "application/json",
            "accept": "application/json",
            "user-agent": "HealthAI-Backend/1.0",
        },
        method="POST",
    )

    try:
        with url_request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        choices = data.get("choices") or []
        if not choices:
            return ""
        content = (choices[0].get("message") or {}).get("content", "")
        return str(content).strip()
    except url_error.HTTPError as exc:
        details = ""
        try:
            details = exc.read().decode("utf-8")
        except Exception:
            details = ""
        logger.warning(f"HuggingFace chat failed ({exc.code}): {details[:300]}")
        return ""
    except (url_error.URLError, json.JSONDecodeError, TimeoutError) as exc:
        logger.warning(f"HuggingFace chat failed: {exc}")
        return ""


def _local_hf_chat_reply(message: str, history: list[dict], language: str = "en", crisis_intent: bool = False) -> str:
    """Local HuggingFace model (Mistral 7B or similar)"""
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch
        
        model_name = os.getenv("LOCAL_MODEL_NAME", "mistralai/Mistral-7B-Instruct-v0.1")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Cache model/tokenizer in memory to avoid reloading
        if not hasattr(_local_hf_chat_reply, "model_cache"):
            logger.info(f"Loading local model {model_name} on {device}...")
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if device == "cuda" else torch.float32,
                device_map="auto" if device == "cuda" else device,
                low_cpu_mem_usage=True,
            )
            _local_hf_chat_reply.model_cache = (model, tokenizer)
        
        model, tokenizer = _local_hf_chat_reply.model_cache
        
        # Build prompt
        system_prompt = (
            "You are a supportive wellness coach. Be warm, empathetic, and practical. "
            "Respond in conversational tone with validation and clear next steps. "
            f"Respond in {'French' if language == 'fr' else 'English'}. "
        )
        
        if crisis_intent:
            system_prompt += "The user may be in distress. Prioritize safety and immediate help resources."
        
        # Format conversation
        messages = system_prompt + "\n\n"
        for msg in history[-5:]:
            role = "User" if msg.get("role") == "user" else "Assistant"
            messages += f"{role}: {msg.get('content', '')}\n"
        messages += f"User: {message}\nAssistant:"
        
        # Generate
        inputs = tokenizer(messages, return_tensors="pt").to(model.device)
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=300,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                eos_token_id=tokenizer.eos_token_id,
            )
        
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        # Extract just the assistant response
        if "Assistant:" in response:
            response = response.split("Assistant:")[-1].strip()
        
        return response[:700] if response else ""
    except ImportError:
        logger.warning("transformers/torch not installed for local model")
        return ""
    except Exception as exc:
        logger.warning(f"Local HF model chat failed: {exc}")
        return ""


@api_view(["GET"])
def health_check(request):
    try:
        load_artifacts()
        model_loaded = True
    except Exception:
        model_loaded = False
    return Response(
        {
            "status": "healthy" if model_loaded else "degraded",
            "model_loaded": model_loaded,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }
    )


@swagger_auto_schema(method="post", request_body=PredictionInputSerializer)
@api_view(["POST"])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def predict(request):
    serializer = PredictionInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data
    started = perf_counter()

    logger.info(f"Prediction request: {payload.get('external_id', 'anonymous')}")

    try:
        result = predict_with_recommendations(payload)
    except FileNotFoundError as exc:
        logger.error(f"Model not found: {exc}")
        return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception as exc:
        logger.error(f"Prediction failed: {exc}", exc_info=True)
        return Response({"detail": f"Prediction failed: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    persistence_status = "saved"
    try:
        user = upsert_user(payload)
        save_prediction(user, payload, result, result["recommendations"])
    except Exception as e:
        logger.warning(f"Could not persist prediction: {e}")
        persistence_status = "unsaved"

    elapsed_ms = (perf_counter() - started) * 1000
    logger.info(f"Prediction completed: {result['risk_level']} in {elapsed_ms:.2f}ms")
    return Response(
        {
            "risk_level": result["risk_level"],
            "risk_score": round(result["risk_score"], 4),
            "probabilities": {k: round(v, 4) for k, v in result["probabilities"].items()},
            "recommendations": result["recommendations"],
            "latency_ms": round(elapsed_ms, 2),
            "persistence_status": persistence_status,
        },
        status=status.HTTP_200_OK,
    )


@swagger_auto_schema(method="post", request_body=BatchPredictionSerializer)
@api_view(["POST"])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def predict_batch_view(request):
    serializer = BatchPredictionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    employees = serializer.validated_data["employees"]

    logger.info(f"Batch prediction request: {len(employees)} employees")
    started = perf_counter()

    try:
        result = batch_predict_with_summary(employees)
    except FileNotFoundError as exc:
        logger.error(f"Model not found: {exc}")
        return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception as exc:
        logger.error(f"Batch prediction failed: {exc}", exc_info=True)
        return Response({"detail": f"Batch prediction failed: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    unsaved_count = 0
    for payload, pred in zip(employees, result["predictions"]):
        try:
            recs = predict_with_recommendations(payload)["recommendations"]
            user = upsert_user(payload)
            save_prediction(user, payload, pred, recs)
        except Exception as e:
            logger.warning(f"Failed to save individual prediction: {e}")
            unsaved_count += 1

    elapsed_ms = (perf_counter() - started) * 1000
    logger.info(f"Batch completed: {len(employees)} predictions in {elapsed_ms:.2f}ms, {unsaved_count} unsaved")
    
    return Response(
        {
            "predictions": [
                {
                    "employee_id": row.get("external_id", idx),
                    **pred,
                }
                for idx, (row, pred) in enumerate(zip(employees, result["predictions"]))
            ],
            "summary": result["summary"],
            "persistence_unsaved": unsaved_count,
            "latency_ms": round(elapsed_ms, 2),
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
def feature_importance_view(request):
    try:
        artifacts = load_artifacts()
        logger.debug(f"Feature importance requested: {len(artifacts.feature_importance)} features")
        return Response({"features": artifacts.feature_importance})
    except Exception as exc:
        logger.error(f"Failed to load feature importance: {exc}", exc_info=True)
        return Response({"detail": f"Cannot load feature importance: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET"])
def model_info_view(request):
    try:
        info = get_model_info()
        logger.debug(f"Model info requested: {info.get('model_name')}")
        return Response(info)
    except Exception as exc:
        logger.error(f"Failed to load model info: {exc}", exc_info=True)
        return Response({"detail": f"Cannot load model info: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@swagger_auto_schema(method="post", request_body=BurnoutPredictionInputSerializer)
@api_view(["POST"])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def predict_burnout_view(request):
    serializer = BurnoutPredictionInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data
    started = perf_counter()

    try:
        result = predict_burnout(payload)
    except FileNotFoundError as exc:
        logger.error(f"Burnout model not found: {exc}")
        return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception as exc:
        logger.error(f"Burnout prediction failed: {exc}", exc_info=True)
        return Response({"detail": f"Burnout prediction failed: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    elapsed_ms = (perf_counter() - started) * 1000
    return Response(
        {
            **result,
            "latency_ms": round(elapsed_ms, 2),
        },
        status=status.HTTP_200_OK,
    )


@swagger_auto_schema(method="post", request_body=RecoveryPredictionInputSerializer)
@api_view(["POST"])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def predict_recovery_view(request):
    serializer = RecoveryPredictionInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data
    started = perf_counter()

    try:
        result = predict_recovery(payload)
    except FileNotFoundError as exc:
        logger.error(f"Recovery model not found: {exc}")
        return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception as exc:
        logger.error(f"Recovery prediction failed: {exc}", exc_info=True)
        return Response({"detail": f"Recovery prediction failed: {exc}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    elapsed_ms = (perf_counter() - started) * 1000
    return Response(
        {
            **result,
            "latency_ms": round(elapsed_ms, 2),
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def chatbot_view(request):
    message = str(request.data.get("message", "")).strip()
    history = request.data.get("history", [])
    preferred_language = str(request.data.get("preferred_language", "")).strip().lower()
    preferred_llm = str(request.data.get("preferred_llm", "")).strip().lower()  # "anthropic", "gemini", "grok", "huggingface", "local", or auto
    env_preferred_llm = str(os.getenv("PREFERRED_LLM_PROVIDER", "")).strip().lower()
    locked_llm = str(os.getenv("LOCK_LLM_PROVIDER", "")).strip().lower()
    
    if not message:
        return Response({"detail": "'message' is required"}, status=status.HTTP_400_BAD_REQUEST)
    if not isinstance(history, list):
        history = []

    language = preferred_language if preferred_language in {"en", "fr"} else _detect_language(message, history)
    crisis_intent = _is_crisis_intent(message)

    # Try LLM providers in cascade (respecting request-level preference, then env default)
    reply = ""
    provider_used = "local"
    
    llm_providers = [
        ("anthropic", lambda: _anthropic_chat_reply(message, history, language, crisis_intent)),
        ("gemini", lambda: _gemini_chat_reply(message, history, language, crisis_intent)),
        ("grok", lambda: _grok_chat_reply(message, history, language, crisis_intent)),
        ("huggingface", lambda: _huggingface_chat_reply(message, history, language, crisis_intent)),
        ("local", lambda: _local_hf_chat_reply(message, history, language, crisis_intent)),
    ]
    valid_llms = {"anthropic", "gemini", "grok", "huggingface", "local"}
    strict_lock = locked_llm in valid_llms
    effective_preferred_llm = (
        locked_llm
        if strict_lock
        else (preferred_llm if preferred_llm in valid_llms else env_preferred_llm)
    )

    # If we have a preferred provider, try it first
    if effective_preferred_llm and effective_preferred_llm in {"anthropic", "gemini", "grok", "huggingface", "local"}:
        for name, provider_fn in llm_providers:
            if name == effective_preferred_llm:
                reply = provider_fn()
                if reply:
                    provider_used = name
                    break
        # If preferred provider failed, fall through to cascade
    
    # Try cascade if no reply yet (unless provider is hard-locked)
    if not reply and not strict_lock:
        for name, provider_fn in llm_providers:
            reply = provider_fn()
            if reply:
                provider_used = name
                break
    
    # Final fallback to rule-based response
    if not reply:
        reply = _local_chat_reply(message, language=language, crisis_intent=crisis_intent, history=history)
        provider_used = "fallback"

    return Response(
        {
            "reply": reply,
            "language": language,
            "crisis_detected": crisis_intent,
            "provider_used": provider_used,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def upload_dataset_csv(request):
    file_obj = request.FILES.get("file")
    if not file_obj:
        return Response({"detail": "No file provided. Use multipart field named 'file'."}, status=status.HTTP_400_BAD_REQUEST)

    name = file_obj.name.lower()
    if not name.endswith(".csv"):
        return Response({"detail": "Only .csv files are supported."}, status=status.HTTP_400_BAD_REQUEST)

    content = file_obj.read().decode("utf-8", errors="replace")
    reader = csv.DictReader(StringIO(content))
    rows = list(reader)
    if not rows:
        return Response({"detail": "CSV appears empty or missing headers."}, status=status.HTTP_400_BAD_REQUEST)

    upload_dir = Path(settings.BASE_DIR) / "artifacts" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    stamped_name = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{file_obj.name}"
    output_path = upload_dir / stamped_name
    output_path.write_text(content, encoding="utf-8")

    return Response(
        {
            "status": "uploaded",
            "filename": stamped_name,
            "rows": len(rows),
            "columns": reader.fieldnames or [],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def export_predictions_csv(request):
    qs = Prediction.objects.order_by("-predicted_at")[:1000]

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="predictions_export.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "predicted_at",
        "subject_id",
        "risk_level",
        "risk_score",
        "model_version",
        "probabilities",
    ])

    for pred in qs:
        subject_id = pred.user.subject_id if pred.user else ""
        writer.writerow([
            pred.predicted_at.isoformat(),
            subject_id,
            pred.risk_level,
            pred.risk_score,
            pred.model_version,
            json.dumps(pred.probabilities, ensure_ascii=True),
        ])

    return response
