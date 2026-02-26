# 📊 Quick Reference: Score Calculation Formulas

## 🎯 All 13 Features

### **Scored Features (Need Calculation)**

1. **depression_score** (0-30)
   ```
   = Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7 + Q8 + Q9
   Each Q: 0=Not at all, 1=Several days, 2=More than half, 3=Nearly every day
   ```

2. **anxiety_score** (0-21)
   ```
   = Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7
   Each Q: 0=Not at all, 1=Several days, 2=More than half, 3=Nearly every day
   ```

3. **social_support_score** (0-100)
   ```
   = Sum of 10 questions (each 0-10 scale)
   OR = (Sum of 10 questions × 0-15 scale) × (100/150)
   ```

4. **productivity_score** (0-100)
   ```
   = (Q1 + Q2 + Q3 + Q4 + Q5) × 2
   Each Q: 0-10 scale
   ```

### **Direct Input Features (No Calculation)**

5. **stress_level**: 1-10 (user selects)
6. **sleep_hours**: 0-24 (user inputs hours)
7. **physical_activity_days**: 0-7 (days per week)
8. **age**: 16-100 (user inputs)
9. **gender**: Male, Female, Non-binary, Prefer not to say
10. **employment_status**: Employed, Student, Self-employed, Unemployed
11. **work_environment**: On-site, Remote, Hybrid
12. **mental_health_history**: Yes, No
13. **seeks_treatment**: Yes, No

---

## 💻 Python Implementation

```python
def calculate_depression_score(phq9_answers):
    """
    PHQ-9: Patient Health Questionnaire-9
    9 questions, each 0-3 points
    """
    return sum(phq9_answers)  # Returns 0-30

def calculate_anxiety_score(gad7_answers):
    """
    GAD-7: Generalized Anxiety Disorder-7
    7 questions, each 0-3 points
    """
    return sum(gad7_answers)  # Returns 0-21

def calculate_social_support_score(support_answers):
    """
    Social Support Scale
    10 questions, each 0-10 points
    """
    return sum(support_answers)  # Returns 0-100

def calculate_productivity_score(productivity_answers):
    """
    Productivity Assessment
    5 questions, each 0-10 points, multiply by 2
    """
    return sum(productivity_answers) * 2  # Returns 0-100

# Complete data collection
def collect_mental_health_data():
    # 1. Demographics (direct input)
    age = int(input("Age: "))
    gender = input("Gender (Male/Female/Non-binary/Prefer not to say): ")
    employment_status = input("Employment (Employed/Student/Self-employed/Unemployed): ")
    work_environment = input("Work environment (On-site/Remote/Hybrid): ")
    mental_health_history = input("Mental health history? (Yes/No): ")
    seeks_treatment = input("Currently seeking treatment? (Yes/No): ")
    
    # 2. PHQ-9 Depression (9 questions, 0-3 each)
    print("\nPHQ-9: Over the last 2 weeks, how often bothered by:")
    print("0=Not at all, 1=Several days, 2=More than half, 3=Nearly every day")
    phq9 = []
    questions = [
        "Little interest or pleasure",
        "Feeling down, depressed, hopeless",
        "Sleep problems",
        "Feeling tired or low energy",
        "Appetite problems",
        "Feeling bad about yourself",
        "Trouble concentrating",
        "Moving/speaking slowly or restless",
        "Thoughts of self-harm"
    ]
    for q in questions:
        phq9.append(int(input(f"  {q}: ")))
    depression_score = calculate_depression_score(phq9)
    
    # 3. GAD-7 Anxiety (7 questions, 0-3 each)
    print("\nGAD-7: Over the last 2 weeks, how often bothered by:")
    gad7 = []
    questions = [
        "Feeling nervous or anxious",
        "Can't stop worrying",
        "Worrying too much",
        "Trouble relaxing",
        "Restless",
        "Easily annoyed",
        "Feeling afraid"
    ]
    for q in questions:
        gad7.append(int(input(f"  {q}: ")))
    anxiety_score = calculate_anxiety_score(gad7)
    
    # 4. Social Support (10 questions, 0-10 each)
    print("\nSocial Support: Rate 0-10 (0=Strongly disagree, 10=Strongly agree):")
    support = []
    questions = [
        "Someone is around when needed",
        "Can share joys and sorrows",
        "Family tries to help",
        "Get emotional help from family",
        "Have source of comfort",
        "Friends try to help",
        "Can count on friends",
        "Can talk with family",
        "Can share with friends",
        "Someone cares about feelings"
    ]
    for q in questions:
        support.append(int(input(f"  {q}: ")))
    social_support_score = calculate_social_support_score(support)
    
    # 5. Productivity (5 questions, 0-10 each)
    print("\nProductivity: Rate 0-10:")
    productivity = []
    questions = [
        "Overall work/study performance",
        "Complete tasks on time",
        "Quality of work",
        "Engagement and motivation",
        "Satisfaction with accomplishments"
    ]
    for q in questions:
        productivity.append(int(input(f"  {q}: ")))
    productivity_score = calculate_productivity_score(productivity)
    
    # 6. Lifestyle (direct input)
    stress_level = int(input("\nStress level (1-10): "))
    sleep_hours = float(input("Average sleep hours per night: "))
    physical_activity_days = int(input("Physical activity days per week (0-7): "))
    
    # Return complete payload
    return {
        "age": age,
        "gender": gender,
        "employment_status": employment_status,
        "work_environment": work_environment,
        "mental_health_history": mental_health_history,
        "seeks_treatment": seeks_treatment,
        "stress_level": stress_level,
        "sleep_hours": sleep_hours,
        "physical_activity_days": physical_activity_days,
        "depression_score": depression_score,
        "anxiety_score": anxiety_score,
        "social_support_score": social_support_score,
        "productivity_score": productivity_score
    }

# Usage
data = collect_mental_health_data()
print(f"\n✅ Data collected: {data}")

# Send to API
import requests
response = requests.post(
    "http://localhost:8000/api/predict",
    json=data
)
print(f"\n📊 Prediction: {response.json()}")
```

---

## 🌐 JavaScript/JSON Format (for Member 3's Chatbot)

```javascript
// PHQ-9 Depression Questions
const phq9Questions = [
  { id: 1, text: "Little interest or pleasure in doing things" },
  { id: 2, text: "Feeling down, depressed, or hopeless" },
  { id: 3, text: "Trouble sleeping or sleeping too much" },
  { id: 4, text: "Feeling tired or having little energy" },
  { id: 5, text: "Poor appetite or overeating" },
  { id: 6, text: "Feeling bad about yourself" },
  { id: 7, text: "Trouble concentrating" },
  { id: 8, text: "Moving or speaking slowly, or being restless" },
  { id: 9, text: "Thoughts of self-harm" }
];

const phq9Options = [
  { label: "Not at all", value: 0 },
  { label: "Several days", value: 1 },
  { label: "More than half the days", value: 2 },
  { label: "Nearly every day", value: 3 }
];

// Calculate depression score
function calculateDepressionScore(answers) {
  return answers.reduce((sum, val) => sum + val, 0); // 0-30
}

// GAD-7 Anxiety Questions
const gad7Questions = [
  { id: 1, text: "Feeling nervous, anxious, or on edge" },
  { id: 2, text: "Not being able to stop or control worrying" },
  { id: 3, text: "Worrying too much about different things" },
  { id: 4, text: "Trouble relaxing" },
  { id: 5, text: "Being so restless that it's hard to sit still" },
  { id: 6, text: "Becoming easily annoyed or irritable" },
  { id: 7, text: "Feeling afraid as if something awful might happen" }
];

// Calculate anxiety score
function calculateAnxietyScore(answers) {
  return answers.reduce((sum, val) => sum + val, 0); // 0-21
}

// Social Support Questions (0-10 scale)
const socialSupportQuestions = [
  { id: 1, text: "There is a special person who is around when I am in need" },
  { id: 2, text: "There is a special person with whom I can share joys and sorrows" },
  { id: 3, text: "My family really tries to help me" },
  { id: 4, text: "I get the emotional help and support I need from my family" },
  { id: 5, text: "I have a special person who is a real source of comfort" },
  { id: 6, text: "My friends really try to help me" },
  { id: 7, text: "I can count on my friends when things go wrong" },
  { id: 8, text: "I can talk about my problems with my family" },
  { id: 9, text: "I have friends with whom I can share my joys and sorrows" },
  { id: 10, text: "There is a special person who cares about my feelings" }
];

// Calculate social support score
function calculateSocialSupportScore(answers) {
  return answers.reduce((sum, val) => sum + val, 0); // 0-100
}

// Productivity Questions (0-10 scale)
const productivityQuestions = [
  { id: 1, text: "How would you rate your overall work/study performance?" },
  { id: 2, text: "How often did you complete tasks on time?" },
  { id: 3, text: "How would you rate the quality of your work?" },
  { id: 4, text: "How engaged and motivated were you?" },
  { id: 5, text: "How satisfied are you with your accomplishments?" }
];

// Calculate productivity score
function calculateProductivityScore(answers) {
  return answers.reduce((sum, val) => sum + val, 0) * 2; // 0-100
}

// Complete data collection and API call
async function submitAssessment(formData) {
  const payload = {
    age: formData.age,
    gender: formData.gender,
    employment_status: formData.employmentStatus,
    work_environment: formData.workEnvironment,
    mental_health_history: formData.mentalHealthHistory,
    seeks_treatment: formData.seeksTreatment,
    stress_level: formData.stressLevel,
    sleep_hours: formData.sleepHours,
    physical_activity_days: formData.activityDays,
    depression_score: calculateDepressionScore(formData.phq9Answers),
    anxiety_score: calculateAnxietyScore(formData.gad7Answers),
    social_support_score: calculateSocialSupportScore(formData.supportAnswers),
    productivity_score: calculateProductivityScore(formData.productivityAnswers)
  };

  const response = await fetch('http://localhost:8000/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });

  return await response.json();
}
```

---

## ✅ Validation Rules

```python
def validate_input(data):
    """Validate all input data before sending to API"""
    errors = []
    
    # Age
    if not (16 <= data['age'] <= 100):
        errors.append("Age must be between 16 and 100")
    
    # Gender
    if data['gender'] not in ['Male', 'Female', 'Non-binary', 'Prefer not to say']:
        errors.append("Invalid gender")
    
    # Employment Status
    if data['employment_status'] not in ['Employed', 'Student', 'Self-employed', 'Unemployed']:
        errors.append("Invalid employment status")
    
    # Work Environment
    if data['work_environment'] not in ['On-site', 'Remote', 'Hybrid']:
        errors.append("Invalid work environment")
    
    # Yes/No fields
    for field in ['mental_health_history', 'seeks_treatment']:
        if data[field] not in ['Yes', 'No']:
            errors.append(f"Invalid {field}: must be Yes or No")
    
    # Stress Level
    if not (1 <= data['stress_level'] <= 10):
        errors.append("Stress level must be between 1 and 10")
    
    # Sleep Hours
    if not (0 <= data['sleep_hours'] <= 24):
        errors.append("Sleep hours must be between 0 and 24")
    
    # Physical Activity Days
    if not (0 <= data['physical_activity_days'] <= 7):
        errors.append("Physical activity days must be between 0 and 7")
    
    # Depression Score
    if not (0 <= data['depression_score'] <= 30):
        errors.append("Depression score must be between 0 and 30")
    
    # Anxiety Score
    if not (0 <= data['anxiety_score'] <= 21):
        errors.append("Anxiety score must be between 0 and 21")
    
    # Social Support Score
    if not (0 <= data['social_support_score'] <= 100):
        errors.append("Social support score must be between 0 and 100")
    
    # Productivity Score
    if not (0 <= data['productivity_score'] <= 100):
        errors.append("Productivity score must be between 0 and 100")
    
    return errors

# Usage
errors = validate_input(data)
if errors:
    print("❌ Validation failed:")
    for error in errors:
        print(f"  - {error}")
else:
    print("✅ All validation passed!")
```

---

## 📋 Question Count Summary

| Section | Questions | Time |
|---------|-----------|------|
| Demographics | 6 | 1 min |
| PHQ-9 (Depression) | 9 | 2-3 min |
| GAD-7 (Anxiety) | 7 | 1-2 min |
| Social Support | 10 | 2 min |
| Productivity | 5 | 1 min |
| Lifestyle | 3 | 30 sec |
| **TOTAL** | **37** | **10-12 min** |

---

## 🎯 Ready to Use!

All formulas are based on validated psychological assessment tools:
- ✅ PHQ-9: Standard depression screening
- ✅ GAD-7: Standard anxiety screening
- ✅ MSPSS: Validated social support measure
- ✅ Custom productivity scale

**Implementation**: Copy code to Member 3's chatbot or your data collection form! 🚀
