from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from django.conf import settings

from .models import ModelMetadata, Prediction, User
from .recommendation_engine import build_recommendations
from ml_pipeline.model_utils import load_artifacts, predict_batch, predict_single

logger = logging.getLogger(__name__)

_BURNOUT_MODEL = None
_RECOVERY_MODEL = None


def _load_burnout_model():
    global _BURNOUT_MODEL
    if _BURNOUT_MODEL is not None:
        return _BURNOUT_MODEL
    model_path = Path(settings.BASE_DIR) / "burnout" / "artifacts" / "best_burnout_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Burnout model not found: {model_path}")
    _BURNOUT_MODEL = joblib.load(model_path)
    return _BURNOUT_MODEL


def _load_recovery_model():
    global _RECOVERY_MODEL
    if _RECOVERY_MODEL is not None:
        return _RECOVERY_MODEL
    model_path = Path(settings.BASE_DIR) / "recovery" / "artifacts" / "best_recovery_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Recovery model not found: {model_path}")
    _RECOVERY_MODEL = joblib.load(model_path)
    return _RECOVERY_MODEL


def anonymize_subject_id(external_id: str | None) -> str:
    if external_id:
        key = external_id
    else:
        key = f"anon-{datetime.utcnow().isoformat(timespec='seconds')}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def upsert_user(payload: Dict[str, Any]) -> User:
    subject_id = anonymize_subject_id(payload.get("external_id"))
    user, created = User.objects.update_or_create(
        subject_id=subject_id,
        defaults={
            "age": payload["age"],
            "gender": payload["gender"],
            "employment_status": payload["employment_status"],
            "work_environment": payload["work_environment"],
            "mental_health_history": payload["mental_health_history"] == "Yes",
            "seeks_treatment": payload["seeks_treatment"] == "Yes",
            "department": payload.get("department", ""),
        },
    )
    logger.debug(f"User {subject_id[:8]}... {'created' if created else 'updated'}")
    return user


def save_prediction(user: User | None, payload: Dict[str, Any], pred: Dict[str, Any], recommendations):
    try:
        Prediction.objects.create(
            user=user,
            risk_level=pred["risk_level"],
            risk_score=pred["risk_score"],
            probabilities=pred["probabilities"],
            model_version=get_model_info().get("version", settings.MODEL_VERSION),
            input_snapshot=payload,
            recommendations=recommendations,
        )
        logger.debug(f"Prediction saved: {pred['risk_level']} (score: {pred['risk_score']:.4f})")
    except Exception as e:
        logger.error(f"Failed to save prediction: {e}", exc_info=True)
        raise


def get_model_info() -> Dict[str, Any]:
    artifacts = load_artifacts()
    meta = artifacts.metadata or {}
    best_model = meta.get("best_model", "unknown")
    version = settings.MODEL_VERSION
    trained_at = meta.get("trained_at_utc", "unknown")
    metrics = meta.get("metrics", {})

    if meta:
        ModelMetadata.objects.update_or_create(
            version=version,
            defaults={
                "model_name": best_model,
                "trained_at": datetime.fromisoformat(trained_at.replace("Z", "+00:00")) if trained_at != "unknown" else datetime.utcnow(),
                "metrics": metrics,
                "is_active": True,
            },
        )
    return {"model_name": best_model, "version": version, "trained_at_utc": trained_at, "metrics": metrics}


def predict_with_recommendations(payload: Dict[str, Any]) -> Dict[str, Any]:
    pred = predict_single(payload)
    recs = build_recommendations(payload, pred["risk_level"])
    return {**pred, "recommendations": recs}


def batch_predict_with_summary(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    preds = predict_batch(rows)
    high = sum(1 for p in preds if p["risk_level"] == "High")
    medium = sum(1 for p in preds if p["risk_level"] == "Medium")
    low = sum(1 for p in preds if p["risk_level"] == "Low")
    total = len(preds)
    return {
        "predictions": preds,
        "summary": {
            "total": total,
            "high_risk_count": high,
            "medium_risk_count": medium,
            "low_risk_count": low,
            "high_risk_percentage": round((high / total) * 100, 2) if total else 0,
        },
    }


def predict_burnout(payload: Dict[str, Any]) -> Dict[str, Any]:
    model = _load_burnout_model()
    frame = pd.DataFrame(
        [
            {
                "Gender": payload["gender"],
                "Company Type": payload["company_type"],
                "WFH Setup Available": payload["wfh_setup_available"],
                "Designation": float(payload["designation"]),
                "Resource Allocation": float(payload["resource_allocation"]),
                "Mental Fatigue Score": float(payload["mental_fatigue_score"]),
                "tenure_days": int(payload["tenure_days"]),
            }
        ]
    )
    predicted = float(np.clip(model.predict(frame)[0], 0.0, 1.0))
    if predicted < 0.33:
        label = "Low"
    elif predicted < 0.66:
        label = "Medium"
    else:
        label = "High"
    return {
        "burnout_score": predicted,
        "burnout_level": label,
    }


def predict_recovery(payload: Dict[str, Any]) -> Dict[str, Any]:
    model = _load_recovery_model()
    productivity_baseline = payload.get("productivity_baseline")
    if productivity_baseline is None:
        productivity_baseline = (
            85
            - float(payload["mental_fatigue_score"]) * 3.2
            - float(payload["resource_allocation"]) * 1.8
            - float(payload["burn_rate"]) * 18
            + (2 if payload["wfh_setup_available"] == "Yes" else 0)
        )
        productivity_baseline = float(np.clip(productivity_baseline, 20, 95))

    frame = pd.DataFrame(
        [
            {
                "Gender": payload["gender"],
                "Company Type": payload["company_type"],
                "WFH Setup Available": payload["wfh_setup_available"],
                "Designation": float(payload["designation"]),
                "Resource Allocation": float(payload["resource_allocation"]),
                "Mental Fatigue Score": float(payload["mental_fatigue_score"]),
                "Burn Rate": float(payload["burn_rate"]),
                "tenure_days": int(payload["tenure_days"]),
                "productivity_baseline": float(productivity_baseline),
            }
        ]
    )
    predicted_days = float(np.clip(model.predict(frame)[0], 2, 45))
    if predicted_days <= 14:
        bucket = "fast"
    elif predicted_days <= 30:
        bucket = "medium"
    else:
        bucket = "slow"
    return {
        "recovery_days": round(predicted_days, 2),
        "recovery_bucket": bucket,
        "productivity_baseline_used": round(float(productivity_baseline), 2),
    }
