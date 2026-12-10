"""CGPA class prediction for enrolled students.

The saved model is a full scikit-learn pipeline (encoding, SMOTE and the
RF + XGBoost ensemble), trained by scr/train_cgpa_model.py, so this module
only has to pass the raw answers through.
"""
from pathlib import Path

import joblib
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parents[1] / "model" / "Predictive"

model = joblib.load(MODEL_DIR / "trained_model_combined.pkl")
label_encoder = joblib.load(MODEL_DIR / "label_encoder.pkl")
feature_names = joblib.load(MODEL_DIR / "feature_names.pkl")

GENDERS = {"male": "MALE", "female": "FEMALE"}
COLLEGES = {"cst": "CST", "coe": "COE"}
LEVELS = {100, 200, 300, 400, 500}


def preprocess_input(gender, college, level, openness, conscientiousness):
    gender_code = GENDERS.get(str(gender).strip().lower())
    college_code = COLLEGES.get(str(college).strip().lower())
    if gender_code is None or college_code is None:
        raise ValueError("Invalid input for gender or college")
    level = int(level)
    if level not in LEVELS:
        raise ValueError("Level must be one of 100, 200, 300, 400 or 500")
    row = {
        "Openness Score": float(openness),
        "Conscientiousness Score": float(conscientiousness),
        "LEVEL": level,
        "COLLEGE": college_code,
        "GENDER": gender_code,
    }
    return pd.DataFrame([row], columns=feature_names)


def predict_proba(gender, college, level, openness, conscientiousness):
    """Class probabilities, highest first."""
    probs = model.predict_proba(preprocess_input(gender, college, level, openness, conscientiousness))[0]
    classes = label_encoder.inverse_transform(range(len(probs)))
    return sorted(zip(classes, probs.round(3)), key=lambda x: x[1], reverse=True)


def predict_cgpa_class(gender, college, level, openness, conscientiousness):
    try:
        input_data = preprocess_input(gender, college, level, openness, conscientiousness)
        prediction = model.predict(input_data)
        return label_encoder.inverse_transform(prediction)[0]
    except ValueError as ve:
        return f"Error: {ve}"
    except Exception as e:
        return f"An error occurred: {e}"
