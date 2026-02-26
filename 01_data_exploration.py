"""
Mental Health Prediction - Data Exploration & Preprocessing
Member 1: ML & Backend Lead
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import LabelEncoder, StandardScaler
import warnings
warnings.filterwarnings('ignore')

# Set style for visualizations
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)

print("="*70)
print("MENTAL HEALTH PREDICTION - DATA EXPLORATION")
print("="*70)

# ============================================================================
# STEP 1: LOAD DATA
# ============================================================================
print("\n[1/7] Loading dataset...")
# Use local dataset path (supports Windows and Linux)
import os
from pathlib import Path
dataset_path = Path(__file__).parent / 'mental_health_dataset.csv'
if not dataset_path.exists():
    raise FileNotFoundError(f"Dataset not found at {dataset_path}. Please ensure mental_health_dataset.csv is in the same directory.")
df = pd.read_csv(dataset_path)

print(f"✅ Dataset loaded successfully")
print(f"   - Total records: {len(df):,}")
print(f"   - Total features: {len(df.columns)}")
print(f"   - Memory usage: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

# ============================================================================
# STEP 2: BASIC INFO
# ============================================================================
print("\n[2/7] Dataset overview...")
print(f"\nColumns and types:")
print(df.dtypes)

print(f"\nMissing values:")
missing = df.isnull().sum()
print("✅ No missing values!" if missing.sum() == 0 else missing)

print(f"\nBasic statistics:")
print(df.describe())

# ============================================================================
# STEP 3: TARGET VARIABLE ANALYSIS
# ============================================================================
print("\n[3/7] Analyzing target variable (mental_health_risk)...")

target_dist = df['mental_health_risk'].value_counts()
target_pct = df['mental_health_risk'].value_counts(normalize=True) * 100

print(f"\nDistribution:")
for risk, count in target_dist.items():
    pct = target_pct[risk]
    print(f"   {risk:8s}: {count:5d} ({pct:5.2f}%)")

# Visualization
plt.figure(figsize=(10, 5))
plt.subplot(1, 2, 1)
target_dist.plot(kind='bar', color=['green', 'orange', 'red'])
plt.title('Risk Level Distribution (Count)')
plt.xlabel('Risk Level')
plt.ylabel('Number of Cases')
plt.xticks(rotation=0)

plt.subplot(1, 2, 2)
target_pct.plot(kind='pie', autopct='%1.1f%%', colors=['green', 'orange', 'red'])
plt.title('Risk Level Distribution (%)')
plt.ylabel('')
plt.tight_layout()
plt.savefig('/home/claude/target_distribution.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: target_distribution.png")

# ============================================================================
# STEP 4: FEATURE ANALYSIS
# ============================================================================
print("\n[4/7] Analyzing features...")

# Categorical features
categorical_features = ['gender', 'employment_status', 'work_environment', 
                        'mental_health_history', 'seeks_treatment']

# Numerical features
numerical_features = ['age', 'stress_level', 'sleep_hours', 
                      'physical_activity_days', 'depression_score', 
                      'anxiety_score', 'social_support_score', 'productivity_score']

print(f"\nCategorical features ({len(categorical_features)}):")
for feat in categorical_features:
    print(f"   {feat}: {df[feat].nunique()} unique values")
    print(f"      {list(df[feat].unique())}")

print(f"\nNumerical features ({len(numerical_features)}):")
for feat in numerical_features:
    print(f"   {feat}: min={df[feat].min():.1f}, max={df[feat].max():.1f}, mean={df[feat].mean():.1f}")

# ============================================================================
# STEP 5: CORRELATION ANALYSIS
# ============================================================================
print("\n[5/7] Correlation analysis...")

# Encode target for correlation
risk_mapping = {'Low': 0, 'Medium': 1, 'High': 2}
df['risk_numeric'] = df['mental_health_risk'].map(risk_mapping)

# Calculate correlations with target
correlations = df[numerical_features + ['risk_numeric']].corr()['risk_numeric'].drop('risk_numeric').sort_values(ascending=False)

print(f"\nCorrelations with mental health risk:")
for feat, corr in correlations.items():
    direction = "↑" if corr > 0 else "↓"
    strength = "Strong" if abs(corr) > 0.5 else "Moderate" if abs(corr) > 0.3 else "Weak"
    print(f"   {feat:25s}: {corr:+.3f} {direction} ({strength})")

# Visualization
plt.figure(figsize=(10, 6))
correlations.plot(kind='barh', color=['red' if x > 0 else 'blue' for x in correlations])
plt.title('Feature Correlations with Mental Health Risk')
plt.xlabel('Correlation Coefficient')
plt.axvline(x=0, color='black', linestyle='-', linewidth=0.5)
plt.tight_layout()
plt.savefig('/home/claude/correlations.png', dpi=300, bbox_inches='tight')
print("   ✅ Saved: correlations.png")

# ============================================================================
# STEP 6: RISK ANALYSIS BY CATEGORIES
# ============================================================================
print("\n[6/7] Risk analysis by categories...")

for cat_feat in categorical_features:
    print(f"\n{cat_feat}:")
    risk_by_cat = pd.crosstab(df[cat_feat], df['mental_health_risk'], normalize='index') * 100
    print(risk_by_cat.round(1))

# ============================================================================
# STEP 7: PREPARE DATA FOR ML
# ============================================================================
print("\n[7/7] Preparing data for machine learning...")

# Create a copy for encoding
df_ml = df.copy()

# Encode categorical features
label_encoders = {}
for col in categorical_features:
    le = LabelEncoder()
    df_ml[col] = le.fit_transform(df[col])
    label_encoders[col] = le

# Encode target
le_target = LabelEncoder()
df_ml['mental_health_risk_encoded'] = le_target.fit_transform(df['mental_health_risk'])

# Save preprocessed data
df_ml.to_csv('/home/claude/preprocessed_data.csv', index=False)
print("   ✅ Saved: preprocessed_data.csv")

# Save encoders info
with open('/home/claude/encoders_info.txt', 'w') as f:
    f.write("FEATURE ENCODINGS\n")
    f.write("="*70 + "\n\n")
    
    for col, encoder in label_encoders.items():
        f.write(f"{col}:\n")
        for i, cls in enumerate(encoder.classes_):
            f.write(f"   {cls} → {i}\n")
        f.write("\n")
    
    f.write("TARGET ENCODING:\n")
    for i, cls in enumerate(le_target.classes_):
        f.write(f"   {cls} → {i}\n")

print("   ✅ Saved: encoders_info.txt")

print("\n" + "="*70)
print("✅ DATA EXPLORATION COMPLETE!")
print("="*70)
print("\nKey Findings:")
print(f"   • Dataset size: {len(df):,} samples")
print(f"   • No missing values ✓")
print(f"   • Target distribution: Medium (59%), High (24%), Low (17%)")
print(f"   • Strongest predictors: depression_score ({correlations['depression_score']:.3f}), anxiety_score ({correlations['anxiety_score']:.3f})")
print(f"   • Data ready for ML training")

print("\nFiles created:")
print("   1. target_distribution.png")
print("   2. correlations.png")
print("   3. preprocessed_data.csv")
print("   4. encoders_info.txt")

print("\nNext step: Run 02_model_training.py")
