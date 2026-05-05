from django.conf import settings
from django.db import models


ACCOUNT_ROLE_STUDENT = "student"
ACCOUNT_ROLE_HR = "hr"
ACCOUNT_ROLES = [
    (ACCOUNT_ROLE_STUDENT, "Student"),
    (ACCOUNT_ROLE_HR, "HR"),
]


class User(models.Model):
    subject_id = models.CharField(max_length=128, unique=True, db_index=True)
    age = models.PositiveSmallIntegerField()
    gender = models.CharField(max_length=32)
    employment_status = models.CharField(max_length=32)
    work_environment = models.CharField(max_length=32)
    mental_health_history = models.BooleanField()
    seeks_treatment = models.BooleanField()
    department = models.CharField(max_length=128, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["department", "created_at"]),
        ]

    def __str__(self):
        return f"User({self.subject_id[:8]}..., age={self.age}, {self.gender})"


class AccountProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="account_profile")
    role = models.CharField(max_length=16, choices=ACCOUNT_ROLES, default=ACCOUNT_ROLE_STUDENT, db_index=True)
    organization_name = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "account_profiles"

    def __str__(self):
        return f"AccountProfile(user={self.user_id}, role={self.role})"


class Prediction(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="predictions")
    risk_level = models.CharField(max_length=16, db_index=True)
    risk_score = models.FloatField()
    probabilities = models.JSONField(default=dict)
    model_version = models.CharField(max_length=32, db_index=True)
    input_snapshot = models.JSONField(default=dict)
    recommendations = models.JSONField(default=list)
    predicted_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "predictions"
        indexes = [
            models.Index(fields=["risk_level", "predicted_at"]),
            models.Index(fields=["model_version", "predicted_at"]),
        ]

    def __str__(self):
        return f"Prediction({self.risk_level}, score={self.risk_score:.4f}, {self.predicted_at.isoformat()})"


class ModelMetadata(models.Model):
    model_name = models.CharField(max_length=64)
    version = models.CharField(max_length=32, unique=True)
    trained_at = models.DateTimeField()
    metrics = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "model_metadata"

    def __str__(self):
        metrics = self.metrics
        recall = metrics.get("recall_high", 0)
        f1 = metrics.get("f1_high", 0)
        return f"ModelMetadata(v{self.version}, {self.model_name}, recall={recall:.2%}, f1={f1:.2%})"
