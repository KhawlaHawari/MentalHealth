from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd
from django.conf import settings

from .feature_engineering import FEATURE_COLUMNS, INT_TO_RISK, sanitize_input_payload

logger = logging.getLogger(__name__)


@dataclass
class ModelArtifacts:
    model: Any
    metadata: Dict[str, Any]
    feature_importance: List[Dict[str, Any]]


_CACHE: ModelArtifacts | None = None


def artifacts_dir() -> Path:
    return Path(settings.ML_ARTIFACT_DIR)


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_artifacts(force_reload: bool = False) -> ModelArtifacts:
    global _CACHE
    if _CACHE is not None and not force_reload:
        logger.debug("Returning cached artifacts")
        return _CACHE

    base = artifacts_dir()
    model_path = base / "best_model.joblib"
    if not model_path.exists():
        logger.error(f"Trained model missing: {model_path}")
        raise FileNotFoundError(f"Trained model missing: {model_path}")

    logger.info(f"Loading artifacts from {base}")
    model = joblib.load(model_path)
    metadata = _load_json(base / "model_metadata.json", {})
    feature_importance = _load_json(base / "feature_importance.json", [])
    _CACHE = ModelArtifacts(model=model, metadata=metadata, feature_importance=feature_importance)
    logger.info(f"Artifacts loaded successfully: {metadata.get('best_model', 'unknown')} v{metadata.get('version', '?')}")
    return _CACHE


def predict_single(payload: Dict[str, Any]) -> Dict[str, Any]:
    artifacts = load_artifacts()
    model = artifacts.model
    X = sanitize_input_payload(payload)
    prediction_idx = int(model.predict(X)[0])
    probabilities = model.predict_proba(X)[0]
    classes = model.named_steps["classifier"].classes_.tolist()
    class_prob = {INT_TO_RISK[int(c)]: float(probabilities[i]) for i, c in enumerate(classes)}
    risk_level = INT_TO_RISK[prediction_idx]
    # risk_score is the confidence in the predicted level
    risk_score = class_prob.get(risk_level, max(class_prob.values()))
    return {
        "risk_level": risk_level,
        "risk_score": risk_score,
        "probabilities": {
            "high": class_prob.get("High", 0.0),
            "medium": class_prob.get("Medium", 0.0),
            "low": class_prob.get("Low", 0.0),
        },
    }


def predict_batch(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    artifacts = load_artifacts()
    model = artifacts.model
    frame = pd.DataFrame(rows)
    X = frame.reindex(columns=FEATURE_COLUMNS)
    preds = model.predict(X)
    probs = model.predict_proba(X)
    classes = model.named_steps["classifier"].classes_.tolist()

    out = []
    for i in range(len(rows)):
        class_prob = {INT_TO_RISK[int(c)]: float(probs[i][j]) for j, c in enumerate(classes)}
        risk_level = INT_TO_RISK[int(preds[i])]
        out.append(
            {
                "risk_level": risk_level,
                # risk_score is the confidence in the predicted level
                "risk_score": class_prob.get(risk_level, max(class_prob.values())),
                "probabilities": {
                    "high": class_prob.get("High", 0.0),
                    "medium": class_prob.get("Medium", 0.0),
                    "low": class_prob.get("Low", 0.0),
                },
            }
        )
    return out
