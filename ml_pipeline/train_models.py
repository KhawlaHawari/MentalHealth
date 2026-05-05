from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from xgboost import XGBClassifier

from .feature_engineering import (
    FEATURE_COLUMNS,
    RISK_TO_INT,
    build_preprocessor,
    get_feature_names_from_preprocessor,
    validate_and_split_features,
)


def build_smote_sampling_strategy(y_train: pd.Series) -> Dict[int, int]:
    counts = y_train.value_counts().to_dict()
    target_count = int(max(counts.values()))
    strategy: Dict[int, int] = {}
    for class_id, current_count in counts.items():
        current = int(current_count)
        if current < target_count:
            strategy[int(class_id)] = target_count
    return strategy


def build_models(random_state: int) -> Dict[str, Any]:
    return {
        "logistic_regression": LogisticRegression(max_iter=2000, random_state=random_state),
        "random_forest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=2, random_state=random_state, n_jobs=-1
        ),
        "xgboost": XGBClassifier(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=5,
            subsample=0.85,
            colsample_bytree=0.85,
            objective="multi:softprob",
            eval_metric="mlogloss",
            random_state=random_state,
            n_jobs=-1,
        ),
        "svm": SVC(kernel="rbf", probability=True, class_weight="balanced", random_state=random_state),
        "neural_network": MLPClassifier(
            hidden_layer_sizes=(128, 64),
            early_stopping=True,
            max_iter=700,
            learning_rate_init=0.001,
            random_state=random_state,
        ),
    }


def evaluate_model(name: str, pipe: Pipeline, X_train, X_test, y_train, y_test) -> Dict[str, Any]:
    pipe.fit(X_train, y_train)
    y_pred = pipe.predict(X_test)
    report = classification_report(
        y_test,
        y_pred,
        labels=[0, 1, 2],
        target_names=["Low", "Medium", "High"],
        output_dict=True,
        zero_division=0,
    )
    recall_high = report["High"]["recall"]
    f1_high = report["High"]["f1-score"]
    accuracy = accuracy_score(y_test, y_pred)
    precision_weighted = precision_score(y_test, y_pred, average="weighted", zero_division=0)
    f1_weighted = f1_score(y_test, y_pred, average="weighted")
    recall_weighted = recall_score(y_test, y_pred, average="weighted")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_validate(
        pipe,
        X_train,
        y_train,
        cv=cv,
        scoring={"f1_weighted": "f1_weighted", "recall_weighted": "recall_weighted"},
        n_jobs=1,
    )
    return {
        "model": name,
        "pipeline": pipe,
        "accuracy": accuracy,
        "precision_weighted": precision_weighted,
        "recall_high": recall_high,
        "f1_high": f1_high,
        "f1_weighted": f1_weighted,
        "recall_weighted": recall_weighted,
        "meets_recall_requirement": recall_high >= 0.85,
        "meets_f1_requirement": f1_high >= 0.80,
        "cv_f1_weighted_mean": float(np.mean(cv_scores["test_f1_weighted"])),
        "cv_f1_weighted_std": float(np.std(cv_scores["test_f1_weighted"])),
        "cv_recall_weighted_mean": float(np.mean(cv_scores["test_recall_weighted"])),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=[0, 1, 2]).tolist(),
    }


def train_experiment(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    random_state: int,
    use_smote: bool,
) -> Tuple[pd.DataFrame, Dict[str, Pipeline]]:
    results: List[Dict[str, Any]] = []
    trained: Dict[str, Pipeline] = {}

    for model_name, estimator in build_models(random_state).items():
        steps: List[Tuple[str, Any]] = [("preprocessor", build_preprocessor())]
        if use_smote:
            smote_strategy = build_smote_sampling_strategy(y_train)
            if smote_strategy:
                steps.append(
                    (
                        "sampler",
                        SMOTE(
                            random_state=random_state,
                            sampling_strategy=smote_strategy,
                        ),
                    )
                )
        steps.append(("classifier", estimator))
        pipe = ImbPipeline(steps=steps)

        res = evaluate_model(model_name, pipe, X_train, X_test, y_train, y_test)
        trained[model_name] = res.pop("pipeline")
        results.append(res)

    report_df = pd.DataFrame(results)
    report_df = report_df.sort_values(
        by=["meets_recall_requirement", "meets_f1_requirement", "f1_high", "recall_high", "f1_weighted"],
        ascending=False,
    ).reset_index(drop=True)
    return report_df, trained


def extract_feature_importance(best_pipeline: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> List[Dict[str, Any]]:
    preprocessor = best_pipeline.named_steps["preprocessor"]
    classifier = best_pipeline.named_steps["classifier"]
    feature_names = get_feature_names_from_preprocessor(preprocessor)
    X_tx = preprocessor.transform(X_test)

    importances = None
    if hasattr(classifier, "feature_importances_"):
        importances = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        coef = np.abs(classifier.coef_)
        importances = coef.mean(axis=0)
    else:
        perm = permutation_importance(
            best_pipeline, X_test, y_test, n_repeats=8, random_state=42, scoring="f1_weighted", n_jobs=1
        )
        importances = perm.importances_mean

    out = (
        pd.DataFrame({"feature": feature_names, "importance": importances})
        .sort_values("importance", ascending=False)
        .head(25)
    )
    return out.to_dict(orient="records")


def train_all(
    dataset_path: Path,
    artifact_dir: Path,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    df = pd.read_csv(dataset_path)
    bundle = validate_and_split_features(df)
    X_train, X_test, y_train, y_test = train_test_split(
        bundle.X, bundle.y, test_size=0.2, random_state=random_state, stratify=bundle.y
    )

    class_distribution = y_train.value_counts().sort_index().to_dict()
    smote_target_distribution = {
        str(RISK_TO_INT["Low"]): int(class_distribution[RISK_TO_INT["Medium"]]),
        str(RISK_TO_INT["Medium"]): int(class_distribution[RISK_TO_INT["Medium"]]),
        str(RISK_TO_INT["High"]): int(class_distribution[RISK_TO_INT["Medium"]]),
    }
    report_baseline_df, _trained_baseline = train_experiment(
        X_train, X_test, y_train, y_test, random_state=random_state, use_smote=False
    )
    report_smote_df, trained = train_experiment(
        X_train, X_test, y_train, y_test, random_state=random_state, use_smote=True
    )

    report_df = report_smote_df.copy()

    best_name = report_df.iloc[0]["model"]
    best_model = trained[best_name]
    feature_importance = extract_feature_importance(best_model, X_test, y_test)

    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, artifact_dir / "best_model.joblib")
    for name, pipe in trained.items():
        joblib.dump(pipe, artifact_dir / f"{name}.joblib")
    report_df.to_csv(artifact_dir / "model_comparison.csv", index=False)
    report_baseline_df.to_csv(artifact_dir / "model_comparison_baseline.csv", index=False)
    report_smote_df.to_csv(artifact_dir / "model_comparison_smote.csv", index=False)

    comparison = report_baseline_df[["model", "accuracy", "f1_weighted", "recall_high", "f1_high"]].merge(
        report_smote_df[["model", "accuracy", "f1_weighted", "recall_high", "f1_high"]],
        on="model",
        suffixes=("_baseline", "_smote"),
    )
    comparison = comparison.sort_values(by="model").reset_index(drop=True)
    comparison.to_csv(artifact_dir / "model_comparison_before_after.csv", index=False)

    class_balance_report = {
        "train_class_distribution_before_smote": {str(int(k)): int(v) for k, v in class_distribution.items()},
        "smote_target_distribution": smote_target_distribution,
        "label_mapping": {"Low": RISK_TO_INT["Low"], "Medium": RISK_TO_INT["Medium"], "High": RISK_TO_INT["High"]},
        "strategy_note": "SMOTE generates minority classes (Low/High) to match Medium count on training data.",
    }
    with (artifact_dir / "class_balance_report.json").open("w", encoding="utf-8") as f:
        json.dump(class_balance_report, f, indent=2)

    with (artifact_dir / "feature_importance.json").open("w", encoding="utf-8") as f:
        json.dump(feature_importance, f, indent=2)
    with (artifact_dir / "feature_importance.csv").open("w", encoding="utf-8") as f:
        pd.DataFrame(feature_importance).to_csv(f, index=False)

    metadata = {
        "best_model": best_name,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(dataset_path),
        "samples": int(len(df)),
        "features": FEATURE_COLUMNS,
        "metrics": {
            "recall_high": float(report_df.iloc[0]["recall_high"]),
            "f1_high": float(report_df.iloc[0]["f1_high"]),
            "accuracy": float(report_df.iloc[0]["accuracy"]),
            "precision_weighted": float(report_df.iloc[0]["precision_weighted"]),
            "f1_weighted": float(report_df.iloc[0]["f1_weighted"]),
            "recall_weighted": float(report_df.iloc[0]["recall_weighted"]),
            "false_negative_rate_high": float(1.0 - report_df.iloc[0]["recall_high"]),
        },
        "training_notes": {
            "split_strategy": "Stratified train/test split before resampling",
            "imbalance_strategy": "SMOTE on training folds only (Low/High oversampled to Medium count)",
            "train_class_distribution": {str(int(k)): int(v) for k, v in class_distribution.items()},
            "smote_target_distribution": smote_target_distribution,
        },
    }
    with (artifact_dir / "model_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return report_df, metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and compare 5 mental-health models.")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parents[1] / "mental_health_dataset.csv"),
        help="CSV dataset path",
    )
    parser.add_argument(
        "--artifact-dir",
        default=str(Path(__file__).resolve().parents[1] / "artifacts"),
        help="Directory to save trained artifacts",
    )
    parser.add_argument("--seed", default=42, type=int)
    args = parser.parse_args()

    report_df, metadata = train_all(Path(args.dataset), Path(args.artifact_dir), random_state=args.seed)
    print("=" * 72)
    print("MODEL COMPARISON")
    print("=" * 72)
    print(report_df.to_string(index=False))
    print("=" * 72)
    print("BEST MODEL:", metadata["best_model"])
    print("High-risk recall:", f"{metadata['metrics']['recall_high']:.4f}")
    print("High-risk F1:", f"{metadata['metrics']['f1_high']:.4f}")


if __name__ == "__main__":
    main()
