from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FEATURE_COLUMNS: List[str] = [
    "age",
    "gender",
    "employment_status",
    "work_environment",
    "mental_health_history",
    "seeks_treatment",
    "stress_level",
    "sleep_hours",
    "physical_activity_days",
    "depression_score",
    "anxiety_score",
    "social_support_score",
    "productivity_score",
]

CATEGORICAL_COLUMNS: List[str] = [
    "gender",
    "employment_status",
    "work_environment",
    "mental_health_history",
    "seeks_treatment",
]

NUMERIC_COLUMNS: List[str] = [c for c in FEATURE_COLUMNS if c not in CATEGORICAL_COLUMNS]

RISK_TO_INT: Dict[str, int] = {"Low": 0, "Medium": 1, "High": 2}
INT_TO_RISK: Dict[int, str] = {v: k for k, v in RISK_TO_INT.items()}


@dataclass(frozen=True)
class DatasetBundle:
    X: pd.DataFrame
    y: pd.Series


def build_preprocessor() -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, NUMERIC_COLUMNS),
            ("cat", categorical_pipeline, CATEGORICAL_COLUMNS),
        ],
        remainder="drop",
    )


def validate_and_split_features(df: pd.DataFrame) -> DatasetBundle:
    missing = [c for c in FEATURE_COLUMNS + ["mental_health_risk"] if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")
    X = df[FEATURE_COLUMNS].copy()
    y = df["mental_health_risk"].map(RISK_TO_INT)
    if y.isna().any():
        unknown = sorted(df.loc[y.isna(), "mental_health_risk"].unique().tolist())
        raise ValueError(f"Unknown target labels in dataset: {unknown}")
    return DatasetBundle(X=X, y=y.astype(int))


def get_feature_names_from_preprocessor(preprocessor: ColumnTransformer) -> List[str]:
    names: List[str] = []
    names.extend(NUMERIC_COLUMNS)
    cat_encoder: OneHotEncoder = preprocessor.named_transformers_["cat"].named_steps["onehot"]
    cat_names = cat_encoder.get_feature_names_out(CATEGORICAL_COLUMNS).tolist()
    names.extend(cat_names)
    return names


def sanitize_input_payload(payload: dict) -> pd.DataFrame:
    clean = {}
    for col in FEATURE_COLUMNS:
        clean[col] = payload.get(col)
    return pd.DataFrame([clean], columns=FEATURE_COLUMNS)
