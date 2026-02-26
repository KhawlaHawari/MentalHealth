# ✅ DEPLOYMENT CHECKLIST

Use this checklist to verify everything is ready before deployment.

---

## 🔧 PRE-DEPLOYMENT (Dev Environment)

### Environment Setup
- [ ] Python 3.10+ installed: `python --version`
- [ ] Virtual environment created: `.venv/` exists
- [ ] Dependencies installed: `pip list | grep django`
- [ ] `.env` file created and configured
- [ ] `MONGODB_URI` in `.env` points to valid database

### Model & Artifacts
- [ ] `artifacts/best_model.joblib` exists
- [ ] `artifacts/model_metadata.json` valid
- [ ] `artifacts/feature_importance.json` valid
- [ ] Model performance meets requirements (100% recall, F1)
- [ ] All 13 features present in model

### Database
- [ ] MongoDB running: `mongosh` command works
- [ ] Django migrations complete: `python manage.py migrate`
- [ ] Database connection tested
- [ ] Collections created: `users`, `predictions`, `model_metadata`

### Code Quality
- [ ] All imports resolve: `python manage.py check`
- [ ] No syntax errors: `python -m py_compile api/*.py`
- [ ] Type hints present in critical functions
- [ ] Docstrings documented
- [ ] No hardcoded secrets in code

### Testing
- [ ] Health check passes: `curl localhost:8000/api/health`
- [ ] Single prediction works: `curl -X POST localhost:8000/api/predict`
- [ ] Batch prediction works: `curl -X POST localhost:8000/api/predict/batch`
- [ ] Feature importance returns data
- [ ] Model info endpoint responds
- [ ] Full test suite passes: `python test_api_locally.py` → "✅ All tests passed"
- [ ] No Python warnings/errors in logs

### Configuration
- [ ] `DJANGO_DEBUG=false` ready for production
- [ ] `DJANGO_SECRET_KEY` unique and strong
- [ ] `DJANGO_ALLOWED_HOSTS` set correctly
- [ ] `CORS_ALLOWED_ORIGINS` configured for frontend
- [ ] Rate limits appropriate for expected traffic:
  - [ ] `DRF_RATE_ANON` set (default: 60/min)
  - [ ] `DRF_RATE_USER` set (default: 300/min)
  - [ ] `DRF_RATE_BURST` set (default: 30/min)

### Documentation
- [ ] README.md updated with current info
- [ ] SETUP_GUIDE.md accessible
- [ ] API examples provided
- [ ] Troubleshooting section complete
- [ ] Team integration docs clear

---

## 🚀 STAGING ENVIRONMENT

### Infrastructure
- [ ] Staging server provisioned
- [ ] MongoDB Atlas or managed MongoDB running
- [ ] Sufficient disk space for logs (10GB minimum)
- [ ] Network connectivity verified
- [ ] SSL/TLS ready (if HTTPS required)

### Deployment
- [ ] Code deployed via git or artifact
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Migrations run: `python manage.py migrate --database=staging`
- [ ] Artifacts deployed to staging location
- [ ] `.env` configured for staging environment
- [ ] Logs directory created and writable

### Verification
- [ ] Health check passes on staging
- [ ] All endpoints respond (5-endpoint test)
- [ ] Database queries work correctly
- [ ] Model predictions accurate
- [ ] Logging writes to file
- [ ] Error handling works (test with invalid input)
- [ ] Rate limiting enforced
- [ ] Performance acceptable (<100ms latency)

### Integration Testing
- [ ] Member 2 can query batch predictions
- [ ] Member 3 can get single predictions
- [ ] Recommendations generated correctly
- [ ] Database persists data correctly
- [ ] Concurrent requests handled (thread pool test)
- [ ] Batch predictions with 100+ records work

### Monitoring Setup
- [ ] Error logs monitored
- [ ] Application logs rotated
- [ ] Health check endpoint monitored
- [ ] Database connectivity monitored
- [ ] Performance metrics tracked

---

## 🌍 PRODUCTION ENVIRONMENT

### Security Hardening
- [ ] `DJANGO_DEBUG=false`
- [ ] `DJANGO_SECRET_KEY` strong and rotated
- [ ] Database credentials in secrets manager (not in code)
- [ ] HTTPS/SSL configured and working
- [ ] CORS restricted to known domains only
- [ ] Rate limiting enabled
- [ ] Input validation enforced
- [ ] CSRF tokens configured
- [ ] Security headers configured

### Infrastructure
- [ ] Production server(s) provisioned
- [ ] MongoDB production cluster running (replicaset)
- [ ] Backup/restore tested
- [ ] Disaster recovery plan documented
- [ ] Sufficient capacity for expected load
- [ ] CDN/load balancer configured (if needed)
- [ ] Auto-scaling configured (if cloud)

### Deployment
- [ ] Code deployed from CI/CD pipeline
- [ ] Blue-green deployment configured
- [ ] Secrets properly injected via environment
- [ ] Zero-downtime deployment tested
- [ ] Rollback plan tested
- [ ] Artifacts deployed and verified
- [ ] Database migrations run and validated

### Verification
- [ ] All 5 endpoints tested and working
- [ ] Latency verified (<100ms)
- [ ] Throughput tested (1000+ req/hr)
- [ ] Error handling verified
- [ ] Database transactions working
- [ ] Logging to both console and file
- [ ] Performance acceptable under load
- [ ] No error spikes in logs

### Monitoring & Alerting
- [ ] Health check endpoint monitored every 5 minutes
- [ ] Error rate alerts configured (threshold: >1% errors)
- [ ] Latency alerts configured (threshold: >500ms)
- [ ] Database connectivity alerts
- [ ] Disk space alerts
- [ ] Memory/CPU alerts
- [ ] Application logs aggregated
- [ ] Errors routed to incident management

### Documentation & Handoff
- [ ] Runbook created for common issues
- [ ] On-call procedure documented
- [ ] Escalation path defined
- [ ] Team trained on deployment
- [ ] Rollback procedure tested and documented
- [ ] API documentation up-to-date
- [ ] Database schema documented
- [ ] Backup/restore procedure documented

---

## 📊 PERFORMANCE BENCHMARKS (Verify)

### API Latency
- [ ] Health check: <10ms
- [ ] Single prediction: <100ms (after warmup)
  - [ ] 1st request: <500ms (includes model load)
  - [ ] 2nd-nth requests: <50ms (cached)
- [ ] Batch (10 records): <50ms
- [ ] Batch (100 records): <150ms
- [ ] Batch (1000 records): <1.5s

### Throughput
- [ ] Single predictions: 10+ requests/second
- [ ] Batch predictions: 1000+ records/minute
- [ ] Concurrent connections: Support at least 100

### Resource Usage
- [ ] Python process: <500MB RAM at idle
- [ ] Model in memory: ~200MB
- [ ] Database connections: <20 active
- [ ] Disk I/O: <10% utilization

### Error Rates
- [ ] Successful predictions: >99.5%
- [ ] Database persistence: >99%
- [ ] Model inference: 100% success
- [ ] Validation errors: <0.5% (expected)

---

## 🔄 POST-DEPLOYMENT

### 24-Hour Monitoring
- [ ] No error spikes observed
- [ ] Latency stable and within SLA
- [ ] Database performing well
- [ ] Logs review completed
- [ ] Team notification sent to Member 2 & 3
- [ ] Integration tests with teammates successful

### Week-1 Monitoring
- [ ] Weekly metric review scheduled
- [ ] Performance dashboard set up
- [ ] Alerts tested and confirmed working
- [ ] Runbook updated based on observations
- [ ] Team feedback incorporated

### Ongoing
- [ ] Weekly health check reviews
- [ ] Monthly capacity planning review
- [ ] Quarterly disaster recovery drill
- [ ] Annual security audit
- [ ] Model retraining scheduled (as needed)

---

## ⚠️ ROLLBACK CRITERIA

Deploy rollback if:
- ❌ Error rate >5% for >5 minutes
- ❌ Average latency >500ms for >10 minutes
- ❌ Database connection failures
- ❌ Critical security vulnerability discovered
- ❌ Data corruption detected
- ❌ Service unavailable (500+ errors)

**Rollback Procedure**:
1. Immediate: Switch to previous version
2. Investigate: Review logs and errors
3. Fix: Address root cause
4. Test: Verify fix in staging
5. Redeploy: With confidence

---

## 📝 SIGN-OFF

Before moving to production, ensure all items checked and reviewed.

**Technical Lead Review**: _____________________ Date: _______

**DevOps/Systems Review**: _____________________ Date: _______

**Product Manager Approval**: _____________________ Date: _______

**Ready for Production**: ✅ / ❌

---

## 📞 EMERGENCY CONTACTS

Add contacts for:
- [ ] On-call engineer
- [ ] Database administrator
- [ ] Security team
- [ ] Platform team
- [ ] Incident commander

---

## 🎉 NOTES

Add any final notes or special considerations for deployment:

_____________________________________________________________________________

_____________________________________________________________________________

_____________________________________________________________________________
