from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import ACCOUNT_ROLE_HR, ACCOUNT_ROLES


User = get_user_model()


class AuthRegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=ACCOUNT_ROLES)
    organization_name = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate_email(self, value):
        return value.strip().lower()

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def validate(self, attrs):
        email = attrs["email"]
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise serializers.ValidationError({"email": "An account with this email already exists."})
        if attrs["role"] == ACCOUNT_ROLE_HR and not attrs.get("organization_name", "").strip():
            raise serializers.ValidationError({"organization_name": "Organization name is required for HR accounts."})
        return attrs


class AuthLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()


class PredictionInputSerializer(serializers.Serializer):
    age = serializers.IntegerField(min_value=16, max_value=100)
    gender = serializers.ChoiceField(choices=["Male", "Female", "Non-binary", "Prefer not to say"])
    employment_status = serializers.ChoiceField(choices=["Employed", "Student", "Self-employed", "Unemployed"])
    work_environment = serializers.ChoiceField(choices=["On-site", "Remote", "Hybrid"])
    mental_health_history = serializers.ChoiceField(choices=["Yes", "No"])
    seeks_treatment = serializers.ChoiceField(choices=["Yes", "No"])
    stress_level = serializers.IntegerField(min_value=1, max_value=10)
    sleep_hours = serializers.FloatField(min_value=0, max_value=24)
    physical_activity_days = serializers.IntegerField(min_value=0, max_value=7)
    depression_score = serializers.FloatField(min_value=0, max_value=30)
    anxiety_score = serializers.FloatField(min_value=0, max_value=21)
    social_support_score = serializers.FloatField(min_value=0, max_value=100)
    productivity_score = serializers.FloatField(min_value=0, max_value=100)
    external_id = serializers.CharField(required=False, allow_blank=True, max_length=256)
    department = serializers.CharField(required=False, allow_blank=True, max_length=128)


class BatchPredictionSerializer(serializers.Serializer):
    employees = PredictionInputSerializer(many=True, min_length=1, max_length=5000)


class ModelInfoSerializer(serializers.Serializer):
    model_name = serializers.CharField()
    version = serializers.CharField()
    trained_at_utc = serializers.CharField()
    metrics = serializers.DictField()


class BurnoutPredictionInputSerializer(serializers.Serializer):
    gender = serializers.ChoiceField(choices=["Male", "Female"])
    company_type = serializers.ChoiceField(choices=["Service", "Product"])
    wfh_setup_available = serializers.ChoiceField(choices=["Yes", "No"])
    designation = serializers.FloatField(min_value=0, max_value=5)
    resource_allocation = serializers.FloatField(min_value=0, max_value=10)
    mental_fatigue_score = serializers.FloatField(min_value=0, max_value=10)
    tenure_days = serializers.IntegerField(min_value=0, max_value=10000)


class RecoveryPredictionInputSerializer(serializers.Serializer):
    gender = serializers.ChoiceField(choices=["Male", "Female"])
    company_type = serializers.ChoiceField(choices=["Service", "Product"])
    wfh_setup_available = serializers.ChoiceField(choices=["Yes", "No"])
    designation = serializers.FloatField(min_value=0, max_value=5)
    resource_allocation = serializers.FloatField(min_value=0, max_value=10)
    mental_fatigue_score = serializers.FloatField(min_value=0, max_value=10)
    burn_rate = serializers.FloatField(min_value=0, max_value=1)
    tenure_days = serializers.IntegerField(min_value=0, max_value=10000)
    productivity_baseline = serializers.FloatField(min_value=0, max_value=100, required=False)
