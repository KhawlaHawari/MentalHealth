# Django Setup & Configuration Guide

## 🔧 Step-by-Step Setup (Windows)

### 1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

### 2. **Configure Environment**
```bash
# .env is already created, but update these for your environment:
DJANGO_SECRET_KEY=your-very-secret-key-change-this
DJANGO_DEBUG=false  # true for development
MONGODB_URI=mongodb://localhost:27017/mental_health_db
```

**MongoDB Setup Options:**
- **Local MongoDB**: Install MongoDB, run `mongod`
- **Docker MongoDB**: `docker run -d -p 27017:27017 --name mongodb mongo:latest`
- **Atlas Cloud**: Get connection string from MongoDB Atlas

### 3. **Create Django Migrations** *(First time only)*
```bash
python manage.py makemigrations api
python manage.py migrate
```

### 4. **Create Superuser** *(Optional, for admin panel)*
```bash
python manage.py createsuperuser
```

### 5. **Retrain Models** *(First time)*
Data is already trained! But if needed:
```bash
python manage.py retrain_models --dataset ./mental_health_dataset.csv
```

### 6. **Start Development Server**
```bash
python manage.py runserver
```
Server runs at: http://localhost:8000

---

## 🧪 Testing API Endpoints

### Health Check
```bash
curl http://localhost:8000/api/health
```

### Single Prediction
```bash
curl -X POST http://localhost:8000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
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
    "productivity_score": 45
  }'
```

### Batch Predictions
```bash
curl -X POST http://localhost:8000/api/predict/batch \
  -H "Content-Type: application/json" \
  -d '{
    "employees": [
      {
        "age": 28,
        "gender": "Male",
        ...
      },
      {
        "age": 32,
        "gender": "Female",
        ...
      }
    ]
  }'
```

### Feature Importance
```bash
curl http://localhost:8000/api/model/feature-importance
```

### Model Info
```bash
curl http://localhost:8000/api/model/info
```

---

## 🐛 Troubleshooting

### Issue: `FileNotFoundError: Trained model missing`
**Solution**: Ensure `/artifacts/best_model.joblib` exists. If not:
```bash
python 02_model_training.py
# Or via Django:
python manage.py retrain_models
```

### Issue: `ConnectionError: Could not connect to MongoDB`
**Solution**: 
1. Check MongoDB is running: `mongosh` or `mongo`
2. Verify `MONGODB_URI` in `.env`
3. Test connection: `python -c "from pymongo import MongoClient; MongoClient('mongodb://localhost:27017')"`

### Issue: `No module named 'djongo'`
**Solution**: 
```bash
pip install djongo==1.3.6
# If issues persist, use mongoengine instead:
pip install mongoengine
```

### Issue: Slow predictions (>100ms)
**Causes**: Model loading, network latency, MongoDB writes
**Solutions**:
- Enable caching: Model is cached after first load
- Use async workers: `gunicorn -w 4 --bind 0.0.0.0:8000 mental_health_backend.wsgi:application`
- Check logs: `DJANGO_DEBUG=true python manage.py runserver`

### Issue: API returns 503 "Service Unavailable"
**Causes**: Models not loaded, database connection issue
**Solution**: Check logs with:
```bash
python manage.py shell
from ml_pipeline.model_utils import load_artifacts
load_artifacts()  # Will show exact error
```

---

## 📊 Monitoring & Logging

### Enable Detailed Logging
Add to `.env`:
```
DJANGO_DEBUG=true
```

### Check Logs
```bash
# View recent predictions
python manage.py shell
from api.models import Prediction
Prediction.objects.all().order_by('-predicted_at')[:10]

# View by risk level
Prediction.objects.filter(risk_level='High').count()
```

### Performance Monitoring
API responses include `latency_ms`:
```bash
curl http://localhost:8000/api/predict ... | jq '.latency_ms'
# Should be <100ms after first request (model cached)
```

---

## 🚀 Production Deployment

### 1. **Set Secure Configuration**
```bash
DJANGO_SECRET_KEY=<generate-secure-key>
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
CORS_ALLOWED_ORIGINS=https://yourdomain.com
```

### 2. **Use Production Server**
```bash
pip install gunicorn
gunicorn -w 4 --bind 0.0.0.0:8000 \
  --timeout 30 --access-logfile - \
  mental_health_backend.wsgi:application
```

### 3. **Use Production Database**
- MongoDB Atlas (managed cloud)
- Self-hosted replicaset

### 4. **Add HTTPS**
- Use Nginx as reverse proxy
- Add SSL certificate (Let's Encrypt)

### 5. **Set Rate Limits** (in `.env`)
```
DRF_RATE_ANON=60/min
DRF_RATE_USER=300/min
DRF_RATE_BURST=30/min
```

---

## 📋 Checklist Before First Use

- [ ] Create `.env` with MongoDB URI
- [ ] Run `python manage.py migrate`
- [ ] Verify models exist in `/artifacts/`
- [ ] Test health endpoint: `curl localhost:8000/api/health`
- [ ] Test prediction: `curl -X POST localhost:8000/api/predict -d {...}`
- [ ] MongoDB connection working
- [ ] CORS configured for frontend URL

---

## 🔗 Integration Points for Team Members

### For Member 2 (Dashboard):
- **Batch Prediction Endpoint**: `POST /api/predict/batch`
- **Model Metrics Endpoint**: `GET /api/model/info`
- **Database**: Read from `predictions`, `users`, `model_metadata` tables

### For Member 3 (Chatbot):
- **Single Prediction Endpoint**: `POST /api/predict`
- **Feature Importance**: `GET /api/model/feature-importance`
- **Recommendations**: Included in prediction response
- **Response Time**: <100ms guaranteed after first request
