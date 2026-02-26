"""
Employee Burnout Prediction - Training Script

Ready-to-run script for burnout/train.csv dataset.

What it does:
1) Loads burnout training data
2) Cleans and preprocesses features
3) Trains multiple regression models to predict Burn Rate (0-1)
4) Compares model performance (MAE, RMSE, R2)
5) Saves best model pipeline + metadata + reports

Run:
    python 05_burnout_training.py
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


print("=" * 70)
print("EMPLOYEE BURNOUT - MODEL TRAINING")
print("=" * 70)

# ============================================================================
# 1) LOAD DATA
# ============================================================================
print("\n[1/6] Loading burnout dataset...")
base_dir = Path(__file__).resolve().parent
dataset_path = base_dir / "burnout" / "train.csv"

if not dataset_path.exists():
    raise FileNotFoundError(f"Dataset not found: {dataset_path}")

df = pd.read_csv(dataset_path)
print(f"✅ Loaded: {dataset_path.name}")
print(f"   Shape: {df.shape}")

required_cols = {
    "Date of Joining",
    "Gender",
    "Company Type",
    "WFH Setup Available",
    "Designation",
    "Resource Allocation",
    "Mental Fatigue Score",
    "Burn Rate",
}
missing_required = required_cols - set(df.columns)
if missing_required:
    raise ValueError(f"Missing required columns: {sorted(missing_required)}")

# Drop rows with missing target
before_rows = len(df)
df = df.dropna(subset=["Burn Rate"]).copy()
after_rows = len(df)
print(f"   Dropped rows with missing Burn Rate: {before_rows - after_rows:,}")

# ============================================================================
# 2) FEATURE ENGINEERING
# ============================================================================
print("\n[2/6] Feature engineering...")

# Parse date and create tenure_days feature
join_date = pd.to_datetime(df["Date of Joining"], errors="coerce")
reference_date = join_date.max() + pd.Timedelta(days=1)
df["tenure_days"] = (reference_date - join_date).dt.days

# Build feature matrix
feature_cols = [
    "Gender",
    "Company Type",
    "WFH Setup Available",
    "Designation",
    "Resource Allocation",
    "Mental Fatigue Score",
    "tenure_days",
]
target_col = "Burn Rate"

X = df[feature_cols].copy()
y = df[target_col].astype(float)

# Keep target in [0, 1]
y = y.clip(0.0, 1.0)

categorical_cols = ["Gender", "Company Type", "WFH Setup Available"]
numeric_cols = ["Designation", "Resource Allocation", "Mental Fatigue Score", "tenure_days"]

print(f"✅ Features prepared")
print(f"   X shape: {X.shape}")
print(f"   y shape: {y.shape}")
print(f"   Categorical: {categorical_cols}")
print(f"   Numeric: {numeric_cols}")

# ============================================================================
# 3) SPLIT + PREPROCESSOR
# ============================================================================
print("\n[3/6] Splitting data and creating preprocessing pipeline...")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

numeric_pipeline = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]
)

categorical_pipeline = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ]
)

preprocessor = ColumnTransformer(
    transformers=[
        ("num", numeric_pipeline, numeric_cols),
        ("cat", categorical_pipeline, categorical_cols),
    ]
)

print("✅ Train/test split complete")
print(f"   Train: {len(X_train):,}")
print(f"   Test : {len(X_test):,}")

# ============================================================================
# 4) TRAIN + EVALUATE MODELS
# ============================================================================
print("\n[4/6] Training and evaluating models...\n")

models: dict[str, object] = {
    "Linear Regression": LinearRegression(),
    "Random Forest": RandomForestRegressor(
        n_estimators=300,
        random_state=42,
        n_jobs=-1,
        min_samples_leaf=2,
    ),
    "Gradient Boosting": GradientBoostingRegressor(
        random_state=42,
        n_estimators=300,
        learning_rate=0.05,
        max_depth=3,
    ),
}

if HAS_XGBOOST:
    models["XGBoost"] = XGBRegressor(
        n_estimators=500,
        learning_rate=0.05,
        max_depth=4,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=42,
        n_jobs=-1,
        objective="reg:squarederror",
    )
else:
    print("ℹ️ XGBoost not available, continuing without it.")

results = []
trained_pipelines: dict[str, Pipeline] = {}

cv = KFold(n_splits=5, shuffle=True, random_state=42)

for model_name, model in models.items():
    print("=" * 70)
    print(f"MODEL: {model_name}")
    print("=" * 70)

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model),
        ]
    )

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    y_pred = np.clip(y_pred, 0.0, 1.0)

    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    # CV on negative MAE (convert to positive)
    cv_neg_mae = cross_val_score(
        pipeline,
        X_train,
        y_train,
        scoring="neg_mean_absolute_error",
        cv=cv,
        n_jobs=None,
    )
    cv_mae_mean = float((-cv_neg_mae).mean())
    cv_mae_std = float((-cv_neg_mae).std())

    print(f"MAE : {mae:.5f}")
    print(f"RMSE: {rmse:.5f}")
    print(f"R2  : {r2:.5f}")
    print(f"CV MAE: {cv_mae_mean:.5f} ± {cv_mae_std:.5f}")

    results.append(
        {
            "Model": model_name,
            "MAE": float(mae),
            "RMSE": float(rmse),
            "R2": float(r2),
            "CV_MAE_Mean": cv_mae_mean,
            "CV_MAE_Std": cv_mae_std,
        }
    )
    trained_pipelines[model_name] = pipeline

# ============================================================================
# 5) SELECT BEST MODEL
# ============================================================================
print("\n[5/6] Selecting best model...")
results_df = pd.DataFrame(results).sort_values(by="MAE", ascending=True).reset_index(drop=True)

print("\nModel comparison (lower MAE is better):")
print(results_df.to_string(index=False))

best_model_name = results_df.iloc[0]["Model"]
best_pipeline = trained_pipelines[best_model_name]

print("\n🏆 BEST MODEL")
print(f"   {best_model_name}")
print(f"   MAE : {results_df.iloc[0]['MAE']:.5f}")
print(f"   RMSE: {results_df.iloc[0]['RMSE']:.5f}")
print(f"   R2  : {results_df.iloc[0]['R2']:.5f}")

# ============================================================================
# 6) SAVE ARTIFACTS
# ============================================================================
print("\n[6/6] Saving artifacts...")
artifacts_dir = base_dir / "burnout" / "artifacts"
artifacts_dir.mkdir(parents=True, exist_ok=True)

best_model_path = artifacts_dir / "best_burnout_model.joblib"
comparison_path = artifacts_dir / "burnout_model_comparison.csv"
metadata_path = artifacts_dir / "burnout_model_metadata.json"

joblib.dump(best_pipeline, best_model_path)
results_df.to_csv(comparison_path, index=False)

metadata = {
    "best_model": best_model_name,
    "trained_at_utc": datetime.now(timezone.utc).isoformat(),
    "dataset_path": str(dataset_path),
    "samples_total": int(before_rows),
    "samples_used": int(after_rows),
    "features": feature_cols,
    "target": target_col,
    "metrics": {
        "mae": float(results_df.iloc[0]["MAE"]),
        "rmse": float(results_df.iloc[0]["RMSE"]),
        "r2": float(results_df.iloc[0]["R2"]),
        "cv_mae_mean": float(results_df.iloc[0]["CV_MAE_Mean"]),
        "cv_mae_std": float(results_df.iloc[0]["CV_MAE_Std"]),
    },
}

metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

print(f"✅ Saved: {best_model_path}")
print(f"✅ Saved: {comparison_path}")
print(f"✅ Saved: {metadata_path}")

print("\n" + "=" * 70)
print("BURNOUT MODEL TRAINING COMPLETE")
print("=" * 70)
print("\nNext:")
print("1) Use burnout/test.csv for final predictions")
print("2) Add a /api/predict/burnout endpoint")
print("3) Integrate with chatbot and dashboard")
