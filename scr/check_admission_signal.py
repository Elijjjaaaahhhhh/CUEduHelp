"""Check whether admission success can be predicted from grades and personality.

The 2024 recommender trained a classifier on `success_label` (did the
student succeed in the programme they were admitted to) and then read its
0/1 output as a course index, which turned every prediction into "Chemical
Engineering" or "Civil Engineering". Before replacing it, this script asks
whether the label carries usable signal at all.

    python scr/check_admission_signal.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "STEM_Admission CAT.csv"
WAEC = ["Waec_English ", "Waec_Mathematics", "Waec_Civic Education", "Waec_Trade", "Waec_Chemistry ",
        " Waec_Physics", "Waec_Biology", "Waec_Technical_Drawing", "Waec_Further_Mathematics",
        "Waec_Computer_Studies", "Waec_Economics"]
FEATURES = WAEC + ["JAMB SCORE", "Openness Score", "Conscientiousness Score"]


def main():
    df = pd.read_csv(DATA)
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    X = df[FEATURES].apply(pd.to_numeric, errors="coerce").fillna(0)
    y = df["success_label"]
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=42)
    models = {
        "Majority class": DummyClassifier(strategy="prior"),
        "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "Random forest": RandomForestClassifier(n_estimators=300, random_state=42),
    }
    out = {"rows": len(df), "success_rate": round(float(y.mean()), 3), "roc_auc": {}}
    for name, model in models.items():
        auc = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
        out["roc_auc"][name] = {"mean": round(float(np.mean(auc)), 3), "std": round(float(np.std(auc)), 3)}
        print(f"{name:<22} ROC-AUC {np.mean(auc):.3f} +/- {np.std(auc):.3f}")
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "admission_signal_check.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
