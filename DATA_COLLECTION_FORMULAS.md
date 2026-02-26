# 📋 Data Collection Questionnaires & Score Formulas

This document provides the exact questionnaires and calculation formulas to collect the 13 input features needed for mental health risk prediction.

---

## 🎯 **Feature Summary**

| Feature | Range | Type | Collection Method |
|---------|-------|------|-------------------|
| **depression_score** | 0-30 | Calculated | PHQ-9 Questionnaire (9 questions) |
| **anxiety_score** | 0-21 | Calculated | GAD-7 Questionnaire (7 questions) |
| **social_support_score** | 0-100 | Calculated | Social Support Scale (10 questions) |
| **productivity_score** | 0-100 | Calculated | Productivity Assessment (5 questions) |
| **stress_level** | 1-10 | Direct Input | Single question scale |
| **sleep_hours** | 0-24 | Direct Input | Single question |
| **physical_activity_days** | 0-7 | Direct Input | Single question |
| age | 16-100 | Direct Input | Single question |
| gender | Categorical | Direct Input | Single question |
| employment_status | Categorical | Direct Input | Single question |
| work_environment | Categorical | Direct Input | Single question |
| mental_health_history | Yes/No | Direct Input | Single question |
| seeks_treatment | Yes/No | Direct Input | Single question |

**Total Questions**: 9 + 7 + 10 + 5 + 6 direct = **37 questions**

---

## 📊 **1. Depression Score (0-30) - PHQ-9**

**Based on**: Patient Health Questionnaire-9 (PHQ-9) - Standard clinical tool

### **Questions**
Ask: *"Over the last 2 weeks, how often have you been bothered by the following problems?"*

**Answer Options for each question**:
- Not at all = 0 points
- Several days = 1 point
- More than half the days = 2 points
- Nearly every day = 3 points

### **The 9 Questions**:
1. Little interest or pleasure in doing things
2. Feeling down, depressed, or hopeless
3. Trouble falling or staying asleep, or sleeping too much
4. Feeling tired or having little energy
5. Poor appetite or overeating
6. Feeling bad about yourself — or that you are a failure or have let yourself or your family down
7. Trouble concentrating on things, such as reading the newspaper or watching television
8. Moving or speaking so slowly that other people could have noticed. Or the opposite — being so fidgety or restless that you have been moving around a lot more than usual
9. Thoughts that you would be better off dead, or of hurting yourself in some way

### **Formula**:
```python
depression_score = sum(Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7 + Q8 + Q9)
# Range: 0-30
# 0-4: Minimal depression
# 5-9: Mild depression
# 10-14: Moderate depression
# 15-19: Moderately severe depression
# 20-30: Severe depression
```

### **Implementation (JSON)**:
```json
{
  "depression_questions": [
    {
      "id": "phq9_q1",
      "text": "Little interest or pleasure in doing things",
      "options": [
        {"label": "Not at all", "value": 0},
        {"label": "Several days", "value": 1},
        {"label": "More than half the days", "value": 2},
        {"label": "Nearly every day", "value": 3}
      ]
    },
    // ... repeat for all 9 questions
  ]
}
```

---

## 😰 **2. Anxiety Score (0-21) - GAD-7**

**Based on**: Generalized Anxiety Disorder-7 (GAD-7) - Standard clinical tool

### **Questions**
Ask: *"Over the last 2 weeks, how often have you been bothered by the following problems?"*

**Answer Options for each question**:
- Not at all = 0 points
- Several days = 1 point
- More than half the days = 2 points
- Nearly every day = 3 points

### **The 7 Questions**:
1. Feeling nervous, anxious, or on edge
2. Not being able to stop or control worrying
3. Worrying too much about different things
4. Trouble relaxing
5. Being so restless that it's hard to sit still
6. Becoming easily annoyed or irritable
7. Feeling afraid as if something awful might happen

### **Formula**:
```python
anxiety_score = sum(Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7)
# Range: 0-21
# 0-4: Minimal anxiety
# 5-9: Mild anxiety
# 10-14: Moderate anxiety
# 15-21: Severe anxiety
```

### **Implementation (JSON)**:
```json
{
  "anxiety_questions": [
    {
      "id": "gad7_q1",
      "text": "Feeling nervous, anxious, or on edge",
      "options": [
        {"label": "Not at all", "value": 0},
        {"label": "Several days", "value": 1},
        {"label": "More than half the days", "value": 2},
        {"label": "Nearly every day", "value": 3}
      ]
    },
    // ... repeat for all 7 questions
  ]
}
```

---

## 🤝 **3. Social Support Score (0-100)**

**Custom Scale**: Based on Multidimensional Scale of Perceived Social Support (MSPSS)

### **Questions**
Ask: *"Please rate how much you agree with the following statements:"*

**Answer Options for each question**:
- Strongly disagree = 0 points
- Disagree = 2.5 points
- Somewhat disagree = 5 points
- Neutral = 7.5 points
- Somewhat agree = 10 points
- Agree = 12.5 points
- Strongly agree = 15 points

### **The 10 Questions**:
1. There is a special person who is around when I am in need
2. There is a special person with whom I can share my joys and sorrows
3. My family really tries to help me
4. I get the emotional help and support I need from my family
5. I have a special person who is a real source of comfort to me
6. My friends really try to help me
7. I can count on my friends when things go wrong
8. I can talk about my problems with my family
9. I have friends with whom I can share my joys and sorrows
10. There is a special person in my life who cares about my feelings

### **Formula**:
```python
# Each question: 0, 2.5, 5, 7.5, 10, 12.5, or 15 points
# 10 questions × 10 points max = 100 total

social_support_score = (Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7 + Q8 + Q9 + Q10) * (100/150)

# OR simpler: Each question 0-10 scale
social_support_score = sum(all_answers) # if using 0-10 scale directly

# Range: 0-100
# 0-30: Low support
# 31-60: Moderate support  
# 61-100: High support
```

### **Simplified Implementation (0-10 each)**:
```python
# Ask each question with 0-10 slider
social_support_score = (Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7 + Q8 + Q9 + Q10)
# Range: 0-100
```

---

## 📈 **4. Productivity Score (0-100)**

**Custom Scale**: Work/Study Performance Assessment

### **Questions**
Ask: *"Over the past 2 weeks, how would you rate the following?"*

**Answer Options for each question** (0-10 slider):
- 0 = Not at all / Very poor
- 5 = Moderate
- 10 = Excellent / Always

### **The 5 Questions**:
1. How would you rate your overall work/study performance? (0-10)
2. How often did you complete tasks on time? (0-10)
3. How would you rate the quality of your work/output? (0-10)
4. How engaged and motivated were you with your work/studies? (0-10)
5. How satisfied are you with what you accomplished? (0-10)

### **Formula**:
```python
productivity_score = (Q1 + Q2 + Q3 + Q4 + Q5) * 2
# Range: 0-100
# 0-40: Low productivity
# 41-70: Moderate productivity
# 71-100: High productivity
```

### **Alternative Formula (Weighted)**:
```python
# Give more weight to performance and quality
productivity_score = (
    Q1 * 2.5 +  # Overall performance (25%)
    Q2 * 2.0 +  # Task completion (20%)
    Q3 * 2.5 +  # Quality (25%)
    Q4 * 1.5 +  # Engagement (15%)
    Q5 * 1.5    # Satisfaction (15%)
)
# Range: 0-100
```

---

## 😣 **5. Stress Level (1-10)**

**Direct Input**: Single question scale

### **Question**:
*"On a scale of 1 to 10, how stressed do you feel right now?"*

**Answer Options**:
- 1 = Not stressed at all
- 5 = Moderately stressed
- 10 = Extremely stressed

### **Formula**:
```python
stress_level = user_answer  # 1-10
```

---

## 😴 **6. Sleep Hours (0-24)**

**Direct Input**: Single question

### **Question**:
*"On average, how many hours of sleep do you get per night?"*

**Answer Options**:
- Numeric input or dropdown (0-24 hours)
- Can use 0.5 hour increments (3.5, 6.5, 8.0, etc.)

### **Formula**:
```python
sleep_hours = user_answer  # 0-24 (float)
```

### **Validation**:
```python
if sleep_hours < 3 or sleep_hours > 12:
    show_warning("Unusual sleep duration - please verify")
```

---

## 🏃 **7. Physical Activity Days (0-7)**

**Direct Input**: Single question

### **Question**:
*"In the past week, how many days did you engage in physical activity for at least 20-30 minutes?"*

**Answer Options**:
- Dropdown: 0, 1, 2, 3, 4, 5, 6, 7 days

### **Formula**:
```python
physical_activity_days = user_answer  # 0-7
```

---

## 👤 **8. Demographic & History Questions (Direct Input)**

### **Age**
*"What is your age?"*
```python
age = user_input  # 16-100
```

### **Gender**
*"What is your gender?"*
- Male
- Female
- Non-binary
- Prefer not to say

```python
gender = user_selection  # Categorical
```

### **Employment Status**
*"What is your current employment status?"*
- Employed
- Student
- Self-employed
- Unemployed

```python
employment_status = user_selection  # Categorical
```

### **Work Environment**
*"What is your typical work/study environment?"*
- On-site (office/campus)
- Remote (from home)
- Hybrid (mix of both)

```python
work_environment = user_selection  # Categorical
```

### **Mental Health History**
*"Have you ever been diagnosed with a mental health condition?"*
- Yes
- No

```python
mental_health_history = user_selection  # "Yes" or "No"
```

### **Seeks Treatment**
*"Are you currently seeking or receiving mental health treatment?"*
- Yes
- No

```python
seeks_treatment = user_selection  # "Yes" or "No"
```

---

## 🔢 **Complete Calculation Summary**

```python
# Collected via questionnaires
depression_score = sum_of_9_phq9_questions  # 0-30
anxiety_score = sum_of_7_gad7_questions     # 0-21
social_support_score = sum_of_10_support_questions  # 0-100
productivity_score = (sum_of_5_productivity_questions) * 2  # 0-100

# Direct input
stress_level = user_input  # 1-10
sleep_hours = user_input   # 0-24
physical_activity_days = user_input  # 0-7
age = user_input  # 16-100
gender = user_selection  # "Male", "Female", "Non-binary", "Prefer not to say"
employment_status = user_selection  # "Employed", "Student", "Self-employed", "Unemployed"
work_environment = user_selection  # "On-site", "Remote", "Hybrid"
mental_health_history = user_selection  # "Yes", "No"
seeks_treatment = user_selection  # "Yes", "No"

# Send to API
payload = {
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
```

---

## 🎨 **Implementation Tips for Member 3 (Chatbot)**

### **User Experience Flow**:
```
1. Welcome & Consent (30 sec)
2. Demographics (6 questions, 1 min)
3. Depression Assessment (9 questions, 2-3 min)
4. Anxiety Assessment (7 questions, 1-2 min)
5. Social Support (10 questions, 2 min)
6. Productivity (5 questions, 1 min)
7. Lifestyle (3 questions, 30 sec)
8. Results & Recommendations (1-2 min)

Total Time: ~10-12 minutes
```

### **UI Recommendations**:
- Use **sliders** for 0-10 scales (intuitive)
- Use **radio buttons** for 0-3 scales (PHQ-9, GAD-7)
- Show **progress bar** (user sees 37 questions ahead)
- **Save progress** (allow resume later)
- Group questions by category
- Show **one question at a time** for focus

### **Validation**:
```python
# Check all required fields
if any(field is None for field in payload.values()):
    return "Please answer all questions"

# Range validation
if not (0 <= depression_score <= 30):
    return "Invalid depression score"
if not (0 <= anxiety_score <= 21):
    return "Invalid anxiety score"
if not (0 <= social_support_score <= 100):
    return "Invalid social support score"
if not (0 <= productivity_score <= 100):
    return "Invalid productivity score"
if not (1 <= stress_level <= 10):
    return "Invalid stress level"
if not (0 <= sleep_hours <= 24):
    return "Invalid sleep hours"
if not (0 <= physical_activity_days <= 7):
    return "Invalid activity days"
```

---

## 📱 **Sample Chatbot Conversation**

```
🤖: Hi! I'm here to help assess your mental wellbeing. This will take about 10 minutes.
    Your responses are confidential and will help us provide personalized support.
    
    Ready to begin? (Yes/No)

👤: Yes

🤖: Great! Let's start with some basic information.
    
    What is your age?

👤: 28

🤖: What is your gender?
    1. Male
    2. Female
    3. Non-binary
    4. Prefer not to say

👤: 1

🤖: Now, let's talk about how you've been feeling lately.
    Over the last 2 weeks, how often have you had little interest or pleasure in doing things?
    
    0️⃣ Not at all
    1️⃣ Several days
    2️⃣ More than half the days
    3️⃣ Nearly every day

👤: 2

🤖: [Continue with remaining questions...]

🤖: Thank you for completing the assessment! 
    Analyzing your responses...
    
    📊 Your Results:
    Risk Level: Medium
    Confidence: 89%
    
    📝 Personalized Recommendations:
    1. Consider improving sleep schedule (you're getting 5.5 hours)
    2. Try stress management techniques
    3. Connect with support network more regularly
    
    Would you like to speak with a counselor? (Yes/No)
```

---

## 🔐 **Data Privacy & Ethics**

### **Important Considerations**:
1. ✅ **Informed Consent**: Explain data usage before starting
2. ✅ **Anonymization**: Use hashed IDs, not real names
3. ✅ **Confidentiality**: Encrypted storage and transmission
4. ✅ **Right to Withdraw**: Allow users to delete their data
5. ✅ **Professional Disclaimer**: AI is not a replacement for professional diagnosis
6. ✅ **Crisis Support**: Always provide crisis hotlines for High Risk

### **Disclaimer to Show**:
```
⚠️ IMPORTANT: This assessment is not a clinical diagnosis. 
It's a screening tool to help identify those who may benefit 
from professional mental health support. If you're in crisis, 
please contact emergency services or call the crisis hotline: 988
```

---

## 📚 **References**

1. **PHQ-9**: Kroenke K, Spitzer RL, Williams JB. The PHQ-9: validity of a brief depression severity measure. J Gen Intern Med. 2001;16(9):606-613.

2. **GAD-7**: Spitzer RL, Kroenke K, Williams JB, Löwe B. A brief measure for assessing generalized anxiety disorder: the GAD-7. Arch Intern Med. 2006;166(10):1092-1097.

3. **MSPSS**: Zimet GD, Dahlem NW, Zimet SG, Farley GK. The Multidimensional Scale of Perceived Social Support. Journal of Personality Assessment. 1988;52(1):30-41.

---

## ✅ **Quick Checklist for Implementation**

- [ ] Implement PHQ-9 depression questionnaire (9 questions)
- [ ] Implement GAD-7 anxiety questionnaire (7 questions)
- [ ] Implement social support scale (10 questions)
- [ ] Implement productivity assessment (5 questions)
- [ ] Add demographic questions (6 questions)
- [ ] Add validation for all inputs
- [ ] Add progress indicator
- [ ] Add save/resume functionality
- [ ] Display results with recommendations
- [ ] Include crisis support resources
- [ ] Add informed consent screen
- [ ] Test with sample data
- [ ] Ensure GDPR/HIPAA compliance (if applicable)

---

**Total Questions: 37**  
**Estimated Time: 10-12 minutes**  
**Output: 13 features ready for ML prediction** 🎯
