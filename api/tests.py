from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.models import AccountProfile


User = get_user_model()


class ApiSmokeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.payload = {
            "age": 28,
            "gender": "Male",
            "employment_status": "Employed",
            "work_environment": "Hybrid",
            "mental_health_history": "Yes",
            "seeks_treatment": "No",
            "stress_level": 8,
            "sleep_hours": 5.5,
            "physical_activity_days": 2,
            "depression_score": 20,
            "anxiety_score": 13,
            "social_support_score": 40,
            "productivity_score": 65,
        }

    def test_health_endpoint(self):
        res = self.client.get("/api/health")
        self.assertIn(res.status_code, [200])
        self.assertIn("status", res.json())

    @patch("api.views.predict_with_recommendations")
    @patch("api.views.save_prediction")
    @patch("api.views.upsert_user")
    def test_predict_endpoint(self, upsert_mock, save_mock, predict_mock):
        predict_mock.return_value = {
            "risk_level": "High",
            "risk_score": 0.9,
            "probabilities": {"high": 0.9, "medium": 0.07, "low": 0.03},
            "recommendations": [{"category": "crisis_support", "message": "Call 988", "priority": "critical"}],
        }
        upsert_mock.return_value = None
        save_mock.return_value = None

        res = self.client.post("/api/predict", self.payload, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["risk_level"], "High")


class AuthFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_login_and_me(self):
        register_payload = {
            "email": "student1@example.com",
            "password": "StrongPass123!",
            "role": "student",
        }
        register_res = self.client.post("/api/auth/register", register_payload, format="json")
        self.assertEqual(register_res.status_code, 201)
        self.assertIn("token", register_res.json())
        self.assertEqual(AccountProfile.objects.count(), 1)

        login_res = self.client.post(
            "/api/auth/login",
            {"email": "student1@example.com", "password": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 200)
        token = login_res.json()["token"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me_res = self.client.get("/api/auth/me")
        self.assertEqual(me_res.status_code, 200)
        self.assertEqual(me_res.json()["user"]["role"], "student")
