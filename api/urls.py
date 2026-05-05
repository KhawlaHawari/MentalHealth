from django.urls import path

from .views import (
    auth_login_view,
    auth_logout_view,
    auth_me_view,
    auth_register_view,
    chatbot_view,
    export_predictions_csv,
    feature_importance_view,
    health_check,
    model_info_view,
    predict,
    predict_burnout_view,
    predict_batch_view,
    predict_recovery_view,
    upload_dataset_csv,
)

urlpatterns = [
    path("auth/register", auth_register_view, name="auth-register"),
    path("auth/login", auth_login_view, name="auth-login"),
    path("auth/me", auth_me_view, name="auth-me"),
    path("auth/logout", auth_logout_view, name="auth-logout"),
    path("health", health_check, name="health-check"),
    path("predict", predict, name="predict"),
    path("predict/burnout", predict_burnout_view, name="predict-burnout"),
    path("predict/recovery", predict_recovery_view, name="predict-recovery"),
    path("predict/batch", predict_batch_view, name="predict-batch"),
    path("chat", chatbot_view, name="chat"),
    path("upload/dataset", upload_dataset_csv, name="upload-dataset"),
    path("export/predictions", export_predictions_csv, name="export-predictions"),
    path("model/feature-importance", feature_importance_view, name="feature-importance"),
    path("model/info", model_info_view, name="model-info"),
]
