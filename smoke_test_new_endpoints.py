import json
import os

import django
from django.test import Client

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mental_health_backend.settings")
django.setup()

client = Client()

burnout_payload = {
    "gender": "Female",
    "company_type": "Service",
    "wfh_setup_available": "No",
    "designation": 3,
    "resource_allocation": 8,
    "mental_fatigue_score": 8.6,
    "tenure_days": 190,
}

recovery_payload = {
    "gender": "Female",
    "company_type": "Service",
    "wfh_setup_available": "No",
    "designation": 3,
    "resource_allocation": 8,
    "mental_fatigue_score": 8.6,
    "burn_rate": 0.78,
    "tenure_days": 190,
}

r1 = client.post("/api/predict/burnout", data=json.dumps(burnout_payload), content_type="application/json")
r2 = client.post("/api/predict/recovery", data=json.dumps(recovery_payload), content_type="application/json")

print("burnout:", r1.status_code, r1.json())
print("recovery:", r2.status_code, r2.json())
