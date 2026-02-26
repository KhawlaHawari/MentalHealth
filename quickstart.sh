#!/bin/bash
# Mental Health Prediction System - Quick Start Script (Linux/Mac)
# Run this script to initialize the system

set -e

echo ""
echo "======================================================================"
echo "MENTAL HEALTH PREDICTION - QUICK START (Linux/Mac)"
echo "======================================================================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found. Please install Python 3.10+"
    exit 1
fi

echo "[1/6] Checking virtual environment..."
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi
source .venv/bin/activate
echo "Virtual environment activated"

echo ""
echo "[2/6] Installing dependencies..."
pip install -q -r requirements.txt

echo ""
echo "[3/6] Checking environment configuration..."
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << 'EOF'
DJANGO_SECRET_KEY=dev-secret-key-change-in-production
DJANGO_DEBUG=true
MONGODB_URI=mongodb://localhost:27017/mental_health_db
MONGODB_NAME=mental_health_db
EOF
    echo "Created .env - Update MONGODB_URI if needed"
else
    echo ".env already exists"
fi

echo ""
echo "[4/6] Running Django migrations..."
python manage.py migrate --noinput || echo "WARNING: Migration failed - MongoDB might not be running"

echo ""
echo "[5/6] Verifying model artifacts..."
if [ ! -f "artifacts/best_model.joblib" ]; then
    echo "WARNING: Model artifacts missing"
    echo "Run: python 02_model_training.py"
else
    echo "Model artifacts found"
fi

echo ""
echo "[6/6] Running tests..."
python test_api_locally.py || echo "Some tests failed - check logs above"

echo ""
echo "======================================================================"
echo "QUICK START COMPLETE"
echo "======================================================================"
echo ""
echo "To start the development server:"
echo "  python manage.py runserver"
echo ""
echo "To run tests:"
echo "  python test_api_locally.py"
echo ""
echo "To retrain models:"
echo "  python manage.py retrain_models --dataset mental_health_dataset.csv"
echo ""
echo "For more help, see SETUP_GUIDE.md"
echo ""
