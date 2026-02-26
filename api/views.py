from __future__ import annotations

import logging
from datetime import datetime, timezone
from time import perf_counter

from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from drf_yasg.utils import swagger_auto_schema

from ml_pipeline.model_utils import load_artifacts

from .serializers import (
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
