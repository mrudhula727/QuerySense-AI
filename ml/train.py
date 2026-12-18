"""Offline training and model comparison script (SRS FR-3.2, FR-3.3, FR-3.6).

Compares TF-IDF + Logistic Regression (baseline) against TF-IDF + Linear SVM,
generates evaluation reports & confusion matrices, and persists the selected pipeline via Joblib.
"""

import argparse
import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from ml.preprocess import clean_complaint_text


def build_pipelines() -> dict[str, Pipeline]:
    """Create baseline Logistic Regression and comparison Linear SVM pipelines."""
    logreg_pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=20000)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    svm_pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=20000)),
        ("clf", CalibratedClassifierCV(LinearSVC(class_weight="balanced"))),
    ])
    return {"logistic_regression": logreg_pipeline, "linear_svm": svm_pipeline}


def train_and_evaluate(dataset_path: Path, text_col: str, label_col: str, output_dir: Path) -> None:
    """Train both candidate models offline, save metrics/confusion matrix, and export best Joblib pipeline."""
    df = pd.read_csv(dataset_path)
    df = df[[text_col, label_col]].dropna()
    texts = df[text_col].astype(str).map(clean_complaint_text)
    labels = df[label_col].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    comparison: dict[str, dict] = {}
    best_name = ""
    best_f1 = -1.0
    best_pipeline = None

    for name, pipeline in build_pipelines().items():
        pipeline.fit(X_train, y_train)
        preds = pipeline.predict(X_test)
        macro_f1 = float(f1_score(y_test, preds, average="macro"))
        acc = float(accuracy_score(y_test, preds))
        report = classification_report(y_test, preds, output_dict=True, zero_division=0)
        cm = confusion_matrix(y_test, preds).tolist()

        comparison[name] = {
            "accuracy": round(acc, 4),
            "macro_f1": round(macro_f1, 4),
            "classification_report": report,
            "confusion_matrix": cm,
        }
        if macro_f1 > best_f1:
            best_f1 = macro_f1
            best_name = name
            best_pipeline = pipeline

    if best_pipeline is not None:
        joblib.dump(best_pipeline, output_dir / "complaint_classifier.joblib")

    summary = {"selected_model": best_name, "models": comparison}
    (output_dir / "evaluation_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train QuerySense AI complaint classifier offline.")
    parser.add_argument("--dataset", required=True, type=Path, help="Path to reviewed CSV dataset.")
    parser.add_argument("--text-col", default="text", help="Complaint text column name.")
    parser.add_argument("--label-col", default="category", help="Category label column name.")
    parser.add_argument("--output-dir", default=Path("ml/artifacts"), type=Path, help="Artifacts directory.")
    args = parser.parse_args()
    train_and_evaluate(args.dataset, args.text_col, args.label_col, args.output_dir)
