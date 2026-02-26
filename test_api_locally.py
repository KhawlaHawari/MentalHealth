#!/usr/bin/env python
"""
Django API Tests - Verify all endpoints work correctly
Run: python manage.py shell < test_api_locally.py
Or: python test_api_locally.py (if executed directly)
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mental_health_backend.settings')
django.setup()

import json
from django.test import Client
from django.urls import reverse
from ml_pipeline.model_utils import load_artifacts
from api.models import User, Prediction, ModelMetadata
from api.recommendation_engine import build_recommendations

print("\n" + "="*70)
print("MENTAL HEALTH PREDICTION API - LOCAL TESTS")
print("="*70)

# Test Data
test_payload = {
    "age": 28,
    "gender": "Male",
    "employment_status": "Employed",
    "work_environment": "Remote",
    "mental_health_history": "Yes",
    "seeks_treatment": "No",
    "stress_level": 8,
    "sleep_hours": 5,
    "physical_activity_days": 2,
    "depression_score": 22,
    "anxiety_score": 18,
    "social_support_score": 35,
    "productivity_score": 45,
    "external_id": "test_user_001"
}

test_batch = {
    "employees": [test_payload, {**test_payload, "age": 35, "external_id": "test_user_002"}]
}

passed = 0
failed = 0

def test(name, condition, details=""):
    global passed, failed
    status = "✅ PASS" if condition else "❌ FAIL"
    print(f"\n{status}: {name}")
    if details:
        print(f"       {details}")
    if condition:
        passed += 1
    else:
        failed += 1
    return condition

# Test 1: Load Models
print("\n[1] MODEL LOADING")
try:
    artifacts = load_artifacts()
    test("Model artifacts loaded", artifacts is not None, 
         f"Model: {artifacts.metadata.get('best_model', '?')}")
except Exception as e:
    test("Model artifacts loaded", False, str(e))

# Test 2: API Endpoints
print("\n[2] API ENDPOINTS")
client = Client()

# Health Check
try:
    response = client.get('/api/health')
    test("Health check", response.status_code == 200,
         f"Status: {response.status_code}, Model loaded: {response.json().get('model_loaded')}")
except Exception as e:
    test("Health check", False, str(e))

# Single Prediction
try:
    response = client.post('/api/predict', 
                          data=json.dumps(test_payload),
                          content_type='application/json')
    result = response.json()
    test("Single prediction", response.status_code == 200,
         f"Status: {response.status_code}, Risk: {result.get('risk_level')}, "
         f"Score: {result.get('risk_score', 0):.4f}, Latency: {result.get('latency_ms', 0):.2f}ms")
except Exception as e:
    test("Single prediction", False, str(e))

# Batch Prediction
try:
    response = client.post('/api/predict/batch',
                          data=json.dumps(test_batch),
                          content_type='application/json')
    result = response.json()
    test("Batch prediction", response.status_code == 200,
         f"Status: {response.status_code}, Predictions: {result.get('summary', {}).get('total', 0)}, "
         f"High Risk %: {result.get('summary', {}).get('high_risk_percentage', 0):.1f}%")
except Exception as e:
    test("Batch prediction", False, str(e))

# Feature Importance
try:
    response = client.get('/api/model/feature-importance')
    result = response.json()
    features = result.get('features', [])
    test("Feature importance", response.status_code == 200 and len(features) > 0,
         f"Status: {response.status_code}, Features: {len(features)}, Top: {features[0].get('feature', '?')}")
except Exception as e:
    test("Feature importance", False, str(e))

# Model Info
try:
    response = client.get('/api/model/info')
    result = response.json()
    test("Model info", response.status_code == 200,
         f"Status: {response.status_code}, Model: {result.get('model_name', '?')}, "
         f"Recall(High): {result.get('metrics', {}).get('recall_high', 0):.2%}")
except Exception as e:
    test("Model info", False, str(e))

# Test 3: Database Models
print("\n[3] DATABASE MODELS")
try:
    # Check User model
    user_count = User.objects.count()
    test("User model accessible", True, f"Total users: {user_count}")
except Exception as e:
    test("User model accessible", False, str(e))

try:
    # Check Prediction model
    pred_count = Prediction.objects.count()
    test("Prediction model accessible", True, f"Total predictions: {pred_count}")
except Exception as e:
    test("Prediction model accessible", False, str(e))

try:
    # Check ModelMetadata model
    meta_count = ModelMetadata.objects.count()
    test("ModelMetadata model accessible", True, f"Total metadata: {meta_count}")
except Exception as e:
    test("ModelMetadata model accessible", False, str(e))

# Test 4: Recommendations Engine
print("\n[4] RECOMMENDATIONS ENGINE")
try:
    recs_high = build_recommendations(test_payload, "High")
    test("Recommendations generated", len(recs_high) > 0,
         f"High risk: {len(recs_high)} recommendations")
    
    has_crisis = any(r.get('category') == 'crisis_support' for r in recs_high)
    test("Crisis support included for High risk", has_crisis)
except Exception as e:
    test("Recommendations generated", False, str(e))

# Test 5: Performance
print("\n[5] PERFORMANCE BENCHMARKS")
import time
try:
    start = time.time()
    response = client.post('/api/predict', 
                          data=json.dumps(test_payload),
                          content_type='application/json')
    latency = (time.time() - start) * 1000
    result = response.json()
    api_latency = result.get('latency_ms', latency)
    test("Prediction latency <100ms (target)", api_latency < 100,
         f"Actual: {api_latency:.2f}ms")
except Exception as e:
    test("Prediction latency <100ms (target)", False, str(e))

# Summary
print("\n" + "="*70)
print(f"RESULTS: {passed} Passed ✅ | {failed} Failed ❌")
print("="*70)

if failed == 0:
    print("\n🎉 All tests passed! System is ready to use.")
    sys.exit(0)
else:
    print(f"\n⚠️  {failed} test(s) failed. Check configuration and logs.")
    sys.exit(1)
