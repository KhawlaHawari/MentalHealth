"""
Productivity Recovery Timeline - Weak Label Generation + Model Training

This script:
1) Creates weak-labeled recovery dataset from burnout data
2) Trains first Recovery Timeline model (predicts recovery_days)

Adjusted per user request:
- recovery_days are cut in half vs prior generation.

Run:
    python 06_recovery_timeline_training.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from xgboost import XGBRegressor
    HAS_XGBOOST = True
except Exception:
    HAS_XGBOOST = False

SEED = 42
rng = np.random.default_rng(SEED)

print("=" * 78)
print("PRODUCTIVITY RECOVERY TIMELINE - WEAK LABEL DATASET + TRAINING")
print("=" * 78)

base_dir = Path(__file__).resolve().parent
source_path = base_dir / "burnout" / "train.csv"
recovery_dir = base_dir / "recovery"
artifacts_dir = recovery_dir / "artifacts"
recovery_dataset_path = recovery_dir / "recovery_dataset.csv"

recovery_dir.mkdir(parents=True, exist_ok=True)
artifacts_dir.mkdir(parents=True, exist_ok=True)

# ============================================================================
# 1) LOAD SOURCE DATA
# ============================================================================
print("\n[1/7] Loading source data...")
if not source_path.exists():
    raise FileNotFoundError(f"Missing source dataset: {source_path}")

df = pd.read_csv(source_path)
print(f"✅ Loaded burnout source: {df.shape}")

required_cols = [
    "Date of Joining",
    "Gender",
    "Company Type",
    "WFH Setup Available",
    "Designation",
    "Resource Allocation",
    "Mental Fatigue Score",
    "Burn Rate",
]
missing_cols = [c for c in required_cols if c not in df.columns]
if missing_cols:
    raise ValueError(f"Missing columns in burnout dataset: {missing_cols}")

before = len(df)
df = df.dropna(subset=["Burn Rate"]).copy()
print(f"✅ Dropped rows with missing Burn Rate: {before - len(df):,}")

# ============================================================================
# 2) FEATURE ENGINEERING
# ============================================================================
print("\n[2/7] Building engineered features...")

join_date = pd.to_datetime(df["Date of Joining"], errors="coerce")
reference_date = join_date.max() + pd.Timedelta(days=1)
df["tenure_days"] = (reference_date - join_date).dt.days

for col in ["Designation", "Resource Allocation", "Mental Fatigue Score", "tenure_days", "Burn Rate"]:
    df[col] = df[col].fillna(df[col].median())

productivity_baseline = (
    85
    - df["Mental Fatigue Score"] * 3.2
    - df["Resource Allocation"] * 1.8
    - df["Burn Rate"] * 18
    + (df["WFH Setup Available"].eq("Yes").astype(int) * 2)
)
df["productivity_baseline"] = productivity_baseline.clip(20, 95)

print("✅ Engineered features ready")

# ============================================================================
# 3) CREATE WEAK LABELS (HALVED)
# ============================================================================
print("\n[3/7] Generating weak labels...")

wfh_no = df["WFH Setup Available"].eq("No").astype(int)
service_company = df["Company Type"].eq("Service").astype(int)
noise = rng.normal(loc=0.0, scale=2.5, size=len(df))

recovery_days = (
    7.0
    + df["Burn Rate"] * 38.0
    + df["Mental Fatigue Score"] * 2.0
    + df["Resource Allocation"] * 1.25
    + df["Designation"] * 0.8
    + wfh_no * 1.5
    + service_company * 0.8
    - (df["tenure_days"] / 365.0) * 0.7
    - (df["productivity_baseline"] - 50.0) * 0.15
    + noise
)

# User-requested change: cut previous timeline in half
recovery_days = recovery_days * 0.5
recovery_days = np.clip(recovery_days, 2, 45)

df["recovery_days"] = np.round(recovery_days).astype(int)

df["recovery_bucket"] = pd.cut(
    df["recovery_days"],
    bins=[0, 14, 30, 200],
    labels=["fast", "medium", "slow"],
    include_lowest=True,
)

print("✅ Weak labels created")
print("   recovery_days summary:")
print(df["recovery_days"].describe().to_string())
print("\n   recovery_bucket distribution:")
print(df["recovery_bucket"].value_counts(normalize=True).mul(100).round(2).astype(str) + "%")

output_cols = [
    "Employee ID",
    "Date of Joining",
    "Gender",
    "Company Type",
    "WFH Setup Available",
    "Designation",
    "Resource Allocation",
    "Mental Fatigue Score",
    "Burn Rate",
    "tenure_days",
    "productivity_baseline",
    "recovery_days",
    "recovery_bucket",
]

for col in output_cols:
    if col not in df.columns:
        df[col] = np.nan

df[output_cols].to_csv(recovery_dataset_path, index=False)
print(f"✅ Saved dataset: {recovery_dataset_path}")

# ============================================================================
# 4) PREP TRAINING DATA
# ============================================================================
print("\n[4/7] Preparing training matrix...")

feature_cols = [
    "Gender",
    "Company Type",
    "WFH Setup Available",
    "Designation",
    "Resource Allocation",
    "Mental Fatigue Score",
    "Burn Rate",
    "tenure_days",
    "productivity_baseline",
]

X = df[feature_cols].copy()
y = df["recovery_days"].astype(float)

categorical_cols = ["Gender", "Company Type", "WFH Setup Available"]
numeric_cols = [
    "Designation",
    "Resource Allocation",
    "Mental Fatigue Score",
    "Burn Rate",
    "tenure_days",
    "productivity_baseline",
]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=SEED)

preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]),
            numeric_cols,
        ),
        (
            "cat",
            Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore")),
            ]),
            categorical_cols,
        ),
    ]
)

print(f"✅ Train: {len(X_train):,} | Test: {len(X_test):,}")

# ============================================================================
# 5) TRAIN MODELS
# ============================================================================
print("\n[5/7] Training Recovery Timeline models...\n")

models = {
    "Linear Regression": LinearRegression(),
    "Random Forest": RandomForestRegressor(n_estimators=100, random_state=SEED, n_jobs=-1, min_samples_leaf=2),
    "Gradient Boosting": GradientBoostingRegressor(random_state=SEED, n_estimators=120, learning_rate=0.05, max_depth=3),
}
if HAS_XGBOOST:
    models["XGBoost"] = XGBRegressor(
        n_estimators=120,
        learning_rate=0.05,
        max_depth=4,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=SEED,
        n_jobs=-1,
        objective="reg:squarederror",
    )

cv = KFold(n_splits=5, shuffle=True, random_state=SEED)
results = []
trained = {}

for name, model in models.items():
    print("=" * 70)
    print(f"MODEL: {name}")
    print("=" * 70)

    pipe = Pipeline([
        ("preprocessor", preprocessor),
        ("model", model),
    ])

    pipe.fit(X_train, y_train)
    y_pred = np.clip(pipe.predict(X_test), 2, 45)

    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    cv_neg_mae = cross_val_score(pipe, X_train, y_train, scoring="neg_mean_absolute_error", cv=cv)
    cv_mae_mean = float((-cv_neg_mae).mean())
    cv_mae_std = float((-cv_neg_mae).std())

    print(f"MAE : {mae:.4f} days")
    print(f"RMSE: {rmse:.4f} days")
    print(f"R2  : {r2:.4f}")
    print(f"CV MAE: {cv_mae_mean:.4f} ± {cv_mae_std:.4f}")

    results.append({
        "Model": name,
        "MAE": float(mae),
        "RMSE": float(rmse),
        "R2": float(r2),
        "CV_MAE_Mean": cv_mae_mean,
        "CV_MAE_Std": cv_mae_std,
    })
    trained[name] = pipe

# ============================================================================
# 6) SAVE BEST MODEL
# ============================================================================
print("\n[6/7] Selecting and saving best model...")

results_df = pd.DataFrame(results).sort_values(by="MAE", ascending=True).reset_index(drop=True)
print("\nModel comparison (lower MAE is better):")
print(results_df.to_string(index=False))

best_name = results_df.iloc[0]["Model"]
best_model = trained[best_name]

model_path = artifacts_dir / "best_recovery_model.joblib"
comparison_path = artifacts_dir / "recovery_model_comparison.csv"
metadata_path = artifacts_dir / "recovery_model_metadata.json"

joblib.dump(best_model, model_path)
results_df.to_csv(comparison_path, index=False)

metadata = {
    "best_model": best_name,
    "trained_at_utc": datetime.now(timezone.utc).isoformat(),
    "source_dataset": str(source_path),
    "generated_dataset": str(recovery_dataset_path),
    "samples_used": int(len(df)),
    "target": "recovery_days",
    "feature_columns": feature_cols,
    "weak_labeling": {
        "type": "rule_based_with_gaussian_noise",
        "seed": SEED,
        "halved_timeline": True,
        "formula_summary": "recovery_days increases with Burn Rate, Mental Fatigue, Resource Allocation; decreases with tenure and productivity_baseline; then multiplied by 0.5",
        "range_clamp": [2, 45],
        "bucket_rules": {"fast": "<=14", "medium": "15-30", "slow": ">30"},
    },
    "metrics": {
        "mae": float(results_df.iloc[0]["MAE"]),
        "rmse": float(results_df.iloc[0]["RMSE"]),
        "r2": float(results_df.iloc[0]["R2"]),
        "cv_mae_mean": float(results_df.iloc[0]["CV_MAE_Mean"]),
        "cv_mae_std": float(results_df.iloc[0]["CV_MAE_Std"]),
    },
}
metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

print(f"✅ Saved: {model_path}")
print(f"✅ Saved: {comparison_path}")
print(f"✅ Saved: {metadata_path}")

# ============================================================================
# 7) QUICK EXAMPLE
# ============================================================================
print("\n[7/7] Quick prediction example...")
example = pd.DataFrame([
    {
        "Gender": "Female",
        "Company Type": "Service",
        "WFH Setup Available": "No",
        "Designation": 3,
        "Resource Allocation": 8,
        "Mental Fatigue Score": 8.5,
        "Burn Rate": 0.78,
        "tenure_days": 120,
        "productivity_baseline": 42.0,
    }
])

pred_days = float(np.clip(best_model.predict(example)[0], 2, 45))
if pred_days <= 14:
    bucket = "fast"
elif pred_days <= 30:
    bucket = "medium"
else:
    bucket = "slow"

print(f"✅ Example predicted recovery: {pred_days:.1f} days ({bucket})")
print("\n" + "=" * 78)
print("RECOVERY TIMELINE MODEL V1 COMPLETE")
print("=" * 78)
