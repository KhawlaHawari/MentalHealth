from django.urls import path

from .views import (
    feature_importance_view,
    health_check,
    model_info_view,
    predict,
    predict_burnout_view,
    predict_batch_view,
    predict_recovery_view,
)

urlpatterns = [
    path("health", health_check, name="health-check"),
    path("predict", predict, name="predict"),
    path("predict/burnout", predict_burnout_view, name="predict-burnout"),
    path("predict/recovery", predict_recovery_view, name="predict-recovery"),
    path("predict/batch", predict_batch_view, name="predict-batch"),
    path("model/feature-importance", feature_importance_view, name="feature-importance"),
    path("model/info", model_info_view, name="model-info"),
]
