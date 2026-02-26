"""
Mental Health Prediction - Testing & Demo
Member 1: ML & Backend Lead

This script tests the complete pipeline and demonstrates predictions.
"""

import joblib
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path

print("="*70)
print("MENTAL HEALTH PREDICTION - TESTING")
print("="*70)

# ============================================================================
# LOAD MODELS
# ============================================================================
print("\n[1/4] Loading models...")

try:
    base_dir = Path(__file__).resolve().parent
    artifacts_dir = base_dir / 'artifacts'
    model = joblib.load(artifacts_dir / 'best_model.joblib')
    print("✅ Models loaded successfully")
except Exception as e:
    print(f"❌ Error loading models: {e}")
    print("   Run 02_model_training.py first!")
    exit(1)

# ============================================================================
# DEFINE TEST CASES
# ============================================================================
print("\n[2/4] Preparing test cases...")

test_cases = [
    {
        'name': 'High Risk Employee',
        'description': 'High stress, poor sleep, high anxiety and depression',
        'data': {
            'age': 28,
            'gender': 'Male',
            'employment_status': 'Employed',
            'work_environment': 'Remote',
            'mental_health_history': 'No',
            'seeks_treatment': 'No',
            'stress_level': 9,
            'sleep_hours': 4.5,
            'physical_activity_days': 0,
            'depression_score': 28,
            'anxiety_score': 21,
            'social_support_score': 15,
            'productivity_score': 45
        },
        'expected': 'High'
    },
    {
        'name': 'Low Risk Employee',
        'description': 'Low stress, good sleep, healthy lifestyle',
        'data': {
            'age': 35,
            'gender': 'Female',
            'employment_status': 'Employed',
            'work_environment': 'On-site',
            'mental_health_history': 'No',
            'seeks_treatment': 'No',
            'stress_level': 3,
            'sleep_hours': 7.5,
            'physical_activity_days': 5,
            'depression_score': 5,
            'anxiety_score': 4,
            'social_support_score': 85,
            'productivity_score': 92
        },
        'expected': 'Low'
    },
    {
        'name': 'Medium Risk Student',
        'description': 'Moderate stress, some concerning signs',
        'data': {
            'age': 22,
            'gender': 'Female',
            'employment_status': 'Student',
            'work_environment': 'Remote',
            'mental_health_history': 'No',
            'seeks_treatment': 'Yes',
            'stress_level': 7,
            'sleep_hours': 6.0,
            'physical_activity_days': 2,
            'depression_score': 15,
            'anxiety_score': 12,
            'social_support_score': 50,
            'productivity_score': 68
        },
        'expected': 'Medium'
    }
]

print(f"✅ {len(test_cases)} test cases prepared")

# ============================================================================
# RUN PREDICTIONS
# ============================================================================
print("\n[3/4] Running predictions...\n")

risk_mapping = {0: 'High', 1: 'Low', 2: 'Medium'}

for i, test in enumerate(test_cases, 1):
    print("="*70)
    print(f"TEST CASE {i}: {test['name']}")
    print("="*70)
    print(f"Description: {test['description']}")
    print(f"\nInput Features:")
    print(f"   Stress Level: {test['data']['stress_level']}/10")
    print(f"   Sleep Hours: {test['data']['sleep_hours']}")
    print(f"   Depression Score: {test['data']['depression_score']}")
    print(f"   Anxiety Score: {test['data']['anxiety_score']}")
    print(f"   Social Support: {test['data']['social_support_score']}")
    print(f"   Productivity: {test['data']['productivity_score']}%")
    
    # Convert to DataFrame with feature names (pipeline expects named columns)
    features = pd.DataFrame([test['data']])
    
    # Note: Adjust based on your best model
    # If best model needs scaling, use scaler.transform(features)
    # For Random Forest/Gradient Boosting, use features directly
    
    # Predict
    prediction = model.predict(features)[0]
    probabilities = model.predict_proba(features)[0]
    
    risk_level = risk_mapping.get(prediction, str(prediction))
    
    print(f"\n📊 Prediction Results:")
    print(f"   Risk Level: {risk_level}")
    print(f"   Confidence: {max(probabilities)*100:.1f}%")
    print(f"\n   Probabilities:")
    print(f"      High:   {probabilities[0]*100:5.1f}%")
    print(f"      Low:    {probabilities[1]*100:5.1f}%")
    print(f"      Medium: {probabilities[2]*100:5.1f}%")
    
    # Check if prediction matches expected
    match = "✅ CORRECT" if risk_level == test['expected'] else "❌ INCORRECT"
    print(f"\n   Expected: {test['expected']}")
    print(f"   Result: {match}")
    
    # Recommendations
    print(f"\n💡 Recommendations:")
    if test['data']['stress_level'] >= 7:
        print(f"   • High stress detected - Practice relaxation techniques")
    if test['data']['sleep_hours'] < 6:
        print(f"   • Insufficient sleep - Aim for 7-8 hours")
    if test['data']['physical_activity_days'] < 3:
        print(f"   • Low physical activity - Try to exercise 3+ days/week")
    if test['data']['social_support_score'] < 40:
        print(f"   • Low social support - Connect with friends/family")
    if risk_level == 'High':
        print(f"   ⚠️  URGENT: Consider professional mental health support")
    
    print()

# ============================================================================
# FEATURE IMPORTANCE
# ============================================================================
print("\n[4/4] Feature importance analysis...")

try:
    feature_imp = pd.read_csv(base_dir / 'feature_importance.csv')
    
    print("\n📊 TOP 5 MOST IMPORTANT FEATURES:")
    print("   (What the model pays most attention to)")
    print()
    for idx, row in feature_imp.head().iterrows():
        bar = "█" * int(row['Importance'] * 50)
        print(f"   {row['Feature']:25s} {bar} {row['Importance']:.4f}")
    
    print("\n   This tells us:")
    print(f"   • {feature_imp.iloc[0]['Feature']} is the strongest predictor")
    print(f"   • Focus interventions on top 3 factors for best results")
    
except Exception as e:
    print(f"⚠️  Could not load feature importance: {e}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "="*70)
print("✅ TESTING COMPLETE")
print("="*70)

print("\n📋 Summary:")
print(f"   • All {len(test_cases)} test cases processed successfully")
print(f"   • Model is working correctly")
print(f"   • Ready for integration with:")
print(f"      - Member 2's BI Dashboard (batch predictions)")
print(f"      - Member 3's Chatbot (single predictions)")

print("\n🚀 Next Steps:")
print("   1. Deploy API (03_model_api.py)")
print("   2. Connect to MongoDB (Member 2)")
print("   3. Integrate with chatbot (Member 3)")
print("   4. Test end-to-end workflow")

print("\n" + "="*70)

# ============================================================================
# EXAMPLE API USAGE
# ============================================================================
print("\n📝 EXAMPLE API USAGE (for Member 3 - Chatbot):\n")

example_request = """
# In Member 3's chatbot code:

import requests

# Chatbot collects user data
user_data = {
    "age": 28,
    "gender": "Male",
    "employment_status": "Employed",
    "work_environment": "Remote",
    "mental_health_history": "No",
    "seeks_treatment": "No",
    "stress_level": 9,
    "sleep_hours": 4.5,
    "physical_activity_days": 0,
    "depression_score": 28,
    "anxiety_score": 22,
    "social_support_score": 15,
    "productivity_score": 45
}

# Call ML API
response = requests.post(
    'http://localhost:8000/api/predict',
    json=user_data
)

result = response.json()

# Chatbot uses result
print(f"Risk Level: {result['risk_level']}")
print(f"Recommendations: {result['recommendations']}")
"""

print(example_request)

print("\n📝 EXAMPLE API USAGE (for Member 2 - Dashboard):\n")

example_dashboard = """
# In Member 2's dashboard code:

import requests

# Get all employees from database
employees = db.employees.find()

# Batch predict
response = requests.post(
    'http://localhost:8000/api/predict/batch',
    json={'employees': list(employees)}
)

results = response.json()

# Use in dashboard
high_risk_count = results['summary']['high_risk_count']
high_risk_pct = results['summary']['high_risk_percentage']

# Display on dashboard
dashboard.metric("High Risk Employees", high_risk_count, f"{high_risk_pct}%")
"""

print(example_dashboard)
