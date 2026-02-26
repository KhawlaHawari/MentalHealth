"""
Mental Health Prediction - REST API
Member 1: ML & Backend Lead

This API provides endpoints for mental health risk prediction.
Integrates with Member 2's database and Member 3's chatbot.
"""

from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import joblib
import numpy as np
import pandas as pd
from datetime import datetime

# Load models and scaler (do this once when server starts)
try:
    MODEL = joblib.load('best_model.pkl')
    SCALER = joblib.load('scaler.pkl')
    print("✅ Models loaded successfully")
except:
    print("⚠️  Models not found. Run 02_model_training.py first")
    MODEL = None
    SCALER = None

# Feature names (must match training data)
FEATURE_NAMES = [
    'age', 'gender', 'employment_status', 'work_environment',
    'mental_health_history', 'seeks_treatment', 'stress_level',
    'sleep_hours', 'physical_activity_days', 'depression_score',
    'anxiety_score', 'social_support_score', 'productivity_score'
]

# Encoding mappings (from training)
ENCODINGS = {
    'gender': {'Female': 0, 'Male': 1, 'Non-binary': 2, 'Prefer not to say': 3},
    'employment_status': {'Employed': 0, 'Self-employed': 1, 'Student': 2, 'Unemployed': 3},
    'work_environment': {'Hybrid': 0, 'On-site': 1, 'Remote': 2},
    'mental_health_history': {'No': 0, 'Yes': 1},
    'seeks_treatment': {'No': 0, 'Yes': 1}
}

# Risk level mappings
RISK_MAPPING = {0: 'High', 1: 'Low', 2: 'Medium'}


def preprocess_input(data):
    """
    Preprocess user input for model prediction
    
    Args:
        data (dict): User input data
        
    Returns:
        numpy.array: Preprocessed features ready for prediction
    """
    # Create feature vector
    features = []
    
    for feature in FEATURE_NAMES:
        value = data.get(feature)
        
        # Encode categorical features
        if feature in ENCODINGS:
            if value in ENCODINGS[feature]:
                features.append(ENCODINGS[feature][value])
            else:
                # Default to first category if unknown
                features.append(0)
        else:
            # Numerical feature
            try:
                features.append(float(value))
            except:
                # Default to 0 if invalid
                features.append(0)
    
    return np.array(features).reshape(1, -1)


def get_risk_interpretation(risk_level, risk_score):
    """
    Get human-readable interpretation of risk
    """
    if risk_level == 'High':
        return {
            'message': 'High risk of mental health issues detected.',
            'urgency': 'Immediate attention recommended',
            'color': '#dc3545'
        }
    elif risk_level == 'Medium':
        return {
            'message': 'Moderate mental health concerns identified.',
            'urgency': 'Monitoring and preventive measures recommended',
            'color': '#ffc107'
        }
    else:  # Low
        return {
            'message': 'Low mental health risk.',
            'urgency': 'Continue healthy practices',
            'color': '#28a745'
        }


def get_recommendations(risk_level, features_dict):
    """
    Generate personalized recommendations based on risk factors
    """
    recommendations = []
    
    # Stress-based recommendations
    if features_dict.get('stress_level', 0) >= 7:
        recommendations.append({
            'category': 'Stress Management',
            'suggestion': 'Practice daily relaxation techniques (meditation, deep breathing)',
            'impact': 'High'
        })
    
    # Sleep-based recommendations
    if features_dict.get('sleep_hours', 8) < 6:
        recommendations.append({
            'category': 'Sleep Quality',
            'suggestion': 'Aim for 7-8 hours of sleep per night. Establish a bedtime routine.',
            'impact': 'High'
        })
    
    # Activity-based recommendations
    if features_dict.get('physical_activity_days', 7) < 3:
        recommendations.append({
            'category': 'Physical Activity',
            'suggestion': 'Try to exercise at least 3 days per week (even a 20-min walk helps)',
            'impact': 'Medium'
        })
    
    # Social support recommendations
    if features_dict.get('social_support_score', 100) < 40:
        recommendations.append({
            'category': 'Social Support',
            'suggestion': 'Connect with friends, family, or join support groups',
            'impact': 'Medium'
        })
    
    # Depression/Anxiety recommendations
    if features_dict.get('depression_score', 0) >= 20 or features_dict.get('anxiety_score', 0) >= 15:
        recommendations.append({
            'category': 'Professional Help',
            'suggestion': 'Consider speaking with a mental health professional or counselor',
            'impact': 'High'
        })
    
    # High risk specific
    if risk_level == 'High':
        recommendations.insert(0, {
            'category': 'Urgent',
            'suggestion': 'Please reach out to mental health support services immediately',
            'impact': 'Critical',
            'resources': [
                {'name': 'National Crisis Hotline', 'contact': '988'},
                {'name': 'Crisis Text Line', 'contact': 'Text HOME to 741741'}
            ]
        })
    
    return recommendations


# ============================================================================
# API ENDPOINTS
# ============================================================================

@api_view(['POST'])
def predict_risk(request):
    """
    Predict mental health risk for a single user
    
    POST /api/predict
    
    Request Body:
    {
        "age": 28,
        "gender": "Female",
        "employment_status": "Employed",
        "work_environment": "Remote",
        "mental_health_history": "No",
        "seeks_treatment": "No",
        "stress_level": 8,
        "sleep_hours": 5.5,
        "physical_activity_days": 2,
        "depression_score": 25,
        "anxiety_score": 18,
        "social_support_score": 45,
        "productivity_score": 62
    }
    
    Response:
    {
        "risk_level": "High",
        "risk_score": 0.82,
        "probabilities": {
            "high": 0.82,
            "medium": 0.15,
            "low": 0.03
        },
        "interpretation": {...},
        "recommendations": [...]
    }
    """
    if MODEL is None:
        return Response(
            {'error': 'Model not loaded. Please train the model first.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    
    try:
        # Get input data
        data = request.data
        
        # Validate required fields
        missing_fields = [f for f in FEATURE_NAMES if f not in data]
        if missing_fields:
            return Response(
                {'error': f'Missing required fields: {missing_fields}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Preprocess input
        features = preprocess_input(data)
        
        # Scale if needed (assuming best model needs scaling - adjust based on your best model)
        # features_scaled = SCALER.transform(features)
        
        # Make prediction
        prediction = MODEL.predict(features)[0]
        probabilities = MODEL.predict_proba(features)[0]
        
        # Map prediction to risk level
        risk_level = RISK_MAPPING[prediction]
        risk_score = float(max(probabilities))
        
        # Get interpretation and recommendations
        interpretation = get_risk_interpretation(risk_level, risk_score)
        recommendations = get_recommendations(risk_level, data)
        
        # Prepare response
        response_data = {
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'risk_level': risk_level,
            'risk_score': round(risk_score, 3),
            'probabilities': {
                'high': round(float(probabilities[0]), 3),
                'low': round(float(probabilities[1]), 3),
                'medium': round(float(probabilities[2]), 3)
            },
            'interpretation': interpretation,
            'recommendations': recommendations,
            'input_summary': {
                'stress_level': data.get('stress_level'),
                'sleep_hours': data.get('sleep_hours'),
                'anxiety_score': data.get('anxiety_score'),
                'depression_score': data.get('depression_score')
            }
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Prediction failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def batch_predict(request):
    """
    Predict mental health risk for multiple users (for dashboard analytics)
    
    POST /api/predict/batch
    
    Request Body:
    {
        "employees": [
            {employee_1_data},
            {employee_2_data},
            ...
        ]
    }
    
    Response:
    {
        "success": true,
        "total_processed": 250,
        "predictions": [...]
    }
    """
    if MODEL is None:
        return Response(
            {'error': 'Model not loaded'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    
    try:
        employees = request.data.get('employees', [])
        
        if not employees:
            return Response(
                {'error': 'No employee data provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        predictions = []
        
        for idx, employee in enumerate(employees):
            try:
                features = preprocess_input(employee)
                prediction = MODEL.predict(features)[0]
                probabilities = MODEL.predict_proba(features)[0]
                
                predictions.append({
                    'employee_id': employee.get('id', idx),
                    'risk_level': RISK_MAPPING[prediction],
                    'risk_score': round(float(max(probabilities)), 3),
                    'department': employee.get('department', 'Unknown')
                })
            except Exception as e:
                predictions.append({
                    'employee_id': employee.get('id', idx),
                    'error': str(e)
                })
        
        # Aggregate statistics
        risk_counts = {'High': 0, 'Medium': 0, 'Low': 0}
        for pred in predictions:
            if 'risk_level' in pred:
                risk_counts[pred['risk_level']] += 1
        
        response_data = {
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'total_processed': len(predictions),
            'predictions': predictions,
            'summary': {
                'high_risk_count': risk_counts['High'],
                'medium_risk_count': risk_counts['Medium'],
                'low_risk_count': risk_counts['Low'],
                'high_risk_percentage': round(risk_counts['High'] / len(predictions) * 100, 1)
            }
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Batch prediction failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_feature_importance(request):
    """
    Get feature importance from the model
    
    GET /api/model/feature-importance
    
    Response:
    {
        "features": [
            {"name": "depression_score", "importance": 0.35},
            {"name": "anxiety_score", "importance": 0.25},
            ...
        ]
    }
    """
    try:
        # Load feature importance from file
        feature_importance = pd.read_csv('feature_importance.csv')
        
        features = feature_importance.to_dict('records')
        
        return Response({
            'success': True,
            'features': features
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Failed to load feature importance: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def model_info(request):
    """
    Get information about the deployed model
    
    GET /api/model/info
    """
    try:
        model_comparison = pd.read_csv('model_comparison.csv')
        best_model_stats = model_comparison.iloc[0].to_dict()
        
        return Response({
            'success': True,
            'model_name': best_model_stats['Model'],
            'accuracy': round(best_model_stats['Accuracy'], 4),
            'f1_score': round(best_model_stats['F1-Score'], 4),
            'recall_high_risk': round(best_model_stats['Recall (High Risk)'], 4),
            'status': 'deployed',
            'version': '1.0'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': f'Failed to load model info: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def health_check(request):
    """
    API health check endpoint
    
    GET /api/health
    """
    return Response({
        'status': 'healthy',
        'model_loaded': MODEL is not None,
        'scaler_loaded': SCALER is not None,
        'timestamp': datetime.now().isoformat()
    }, status=status.HTTP_200_OK)


# ============================================================================
# URL CONFIGURATION (Add to urls.py)
# ============================================================================
"""
from django.urls import path
from . import views

urlpatterns = [
    path('api/predict', views.predict_risk, name='predict_risk'),
    path('api/predict/batch', views.batch_predict, name='batch_predict'),
    path('api/model/feature-importance', views.get_feature_importance, name='feature_importance'),
    path('api/model/info', views.model_info, name='model_info'),
    path('api/health', views.health_check, name='health_check'),
]
"""
