"""Train and evaluate the CGPA class model, reproducibly.

Replaces the notebook-only workflow with one script that:
  * cleans the survey data the same way every time,
  * keeps SMOTE inside the cross-validation pipeline so synthetic rows never
    leak into validation folds,
  * compares the ensemble against simple baselines,
  * writes the fitted pipeline, metrics and a confusion matrix.

    python scr/train_cgpa_model.py
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate, train_test_split
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "Extended_RESPONSES.csv"
MODEL_DIR = ROOT / "model" / "Predictive"
REPORT_DIR = ROOT / "reports"
SEED = 42

NUMERIC = ["Openness Score", "Conscientiousness Score", "LEVEL"]
CATEGORICAL = ["COLLEGE", "GENDER"]
FEATURES = NUMERIC + CATEGORICAL
CLASS_ORDER = ["First Class", "Second Class Upper", "Second Class Lower", "Third Class"]


def cgpa_to_class(cgpa):
    if cgpa >= 4.5:
        return "First Class"
    if cgpa >= 3.5:
        return "Second Class Upper"
    if cgpa >= 2.5:
        return "Second Class Lower"
    return "Third Class"


def load_data(path=DATA):
    df = pd.read_csv(path)
    df["Academic Class"] = df["CGPA"].apply(cgpa_to_class)
    traits = df[["Openness Score", "Conscientiousness Score"]]
    q1, q3 = traits.quantile(0.25), traits.quantile(0.75)
    iqr = q3 - q1
    outlier = ((traits < q1 - 1.5 * iqr) | (traits > q3 + 1.5 * iqr)).any(axis=1)
    return df.loc[~outlier].reset_index(drop=True), int(outlier.sum())


def preprocessor(scale=False):
    numeric = StandardScaler() if scale else "passthrough"
    return ColumnTransformer([
        ("num", numeric, NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])


def candidates():
    ensemble = VotingClassifier(
        estimators=[
            ("rf", RandomForestClassifier(random_state=SEED)),
            ("xgb", XGBClassifier(random_state=SEED, eval_metric="mlogloss")),
        ],
        voting="soft",
    )
    return {
        "Majority class": Pipeline([("prep", preprocessor()), ("model", DummyClassifier(strategy="most_frequent"))]),
        "Logistic regression": Pipeline([
            ("prep", preprocessor(scale=True)),
            ("smote", SMOTE(random_state=SEED)),
            ("model", LogisticRegression(max_iter=2000)),
        ]),
        "RF + XGBoost ensemble": Pipeline([
            ("prep", preprocessor()),
            ("smote", SMOTE(random_state=SEED)),
            ("model", ensemble),
        ]),
    }


ENSEMBLE_GRID = {
    "model__rf__n_estimators": [100, 200],
    "model__rf__max_depth": [5, 10, None],
    "model__xgb__n_estimators": [100, 200],
    "model__xgb__learning_rate": [0.05, 0.1],
    "model__xgb__max_depth": [3, 6],
}


def main():
    df, n_outliers = load_data()
    encoder = LabelEncoder().fit(df["Academic Class"])
    X, y = df[FEATURES], encoder.transform(df["Academic Class"])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, stratify=y, random_state=SEED)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    results = {}
    fitted = {}
    for name, pipe in candidates().items():
        if name == "RF + XGBoost ensemble":
            search = GridSearchCV(pipe, ENSEMBLE_GRID, cv=cv, scoring="f1_macro", n_jobs=-1)
            search.fit(X_train, y_train)
            pipe = search.best_estimator_
            best_params = search.best_params_
        else:
            pipe.fit(X_train, y_train)
        cv_scores = cross_validate(pipe, X, y, cv=cv, scoring=["accuracy", "f1_macro"])
        pred = pipe.predict(X_test)
        results[name] = {
            "test_accuracy": round(accuracy_score(y_test, pred), 3),
            "test_macro_f1": round(f1_score(y_test, pred, average="macro"), 3),
            "test_weighted_f1": round(f1_score(y_test, pred, average="weighted"), 3),
            "cv_accuracy_mean": round(float(np.mean(cv_scores["test_accuracy"])), 3),
            "cv_accuracy_std": round(float(np.std(cv_scores["test_accuracy"])), 3),
            "cv_macro_f1_mean": round(float(np.mean(cv_scores["test_f1_macro"])), 3),
        }
        fitted[name] = pipe

    best = fitted["RF + XGBoost ensemble"]
    pred = best.predict(X_test)
    labels = [list(encoder.classes_).index(c) for c in CLASS_ORDER]
    report = classification_report(y_test, pred, labels=labels, target_names=CLASS_ORDER,
                                   output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, pred, labels=labels)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best, MODEL_DIR / "trained_model_combined.pkl")
    joblib.dump(encoder, MODEL_DIR / "label_encoder.pkl")
    joblib.dump(FEATURES, MODEL_DIR / "feature_names.pkl")

    REPORT_DIR.mkdir(exist_ok=True)
    metrics = {
        "rows_used": len(df),
        "outliers_removed": n_outliers,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "class_counts": df["Academic Class"].value_counts().reindex(CLASS_ORDER).to_dict(),
        "models": results,
        "selected_params": {k: (v if v is not None else "None") for k, v in best_params.items()},
        "per_class": {c: {k: round(v, 3) for k, v in report[c].items()} for c in CLASS_ORDER},
        "confusion_matrix": {"labels": CLASS_ORDER, "matrix": cm.tolist()},
    }
    (REPORT_DIR / "cgpa_model_metrics.json").write_text(json.dumps(metrics, indent=2))
    plot_confusion(cm, REPORT_DIR / "cgpa_confusion_matrix.png")

    print(f"Rows: {len(df)} (removed {n_outliers} outliers); train {len(X_train)}, test {len(X_test)}")
    print(f"{'Model':<24}{'Test acc':>9}{'Macro F1':>10}{'CV acc':>14}")
    for name, r in results.items():
        print(f"{name:<24}{r['test_accuracy']:>9}{r['test_macro_f1']:>10}"
              f"{r['cv_accuracy_mean']:>8} +/- {r['cv_accuracy_std']}")


def plot_confusion(cm, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    short = ["First", "2:1", "2:2", "Third"]
    fig, ax = plt.subplots(figsize=(5.5, 4.5), dpi=150)
    ax.imshow(cm, cmap="Blues")
    for i in range(len(cm)):
        for j in range(len(cm)):
            ax.text(j, i, cm[i][j], ha="center", va="center",
                    color="white" if cm[i][j] > cm.max() / 2 else "#1f3a5f")
    ax.set_xticks(range(4), short)
    ax.set_yticks(range(4), short)
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("Actual class")
    ax.set_title("CGPA class model, held-out students", loc="left", fontsize=11)
    plt.tight_layout()
    plt.savefig(path)


if __name__ == "__main__":
    main()
