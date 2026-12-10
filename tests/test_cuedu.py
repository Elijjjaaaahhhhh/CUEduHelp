import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scr"))

import Predictor  # noqa: E402
import re_run  # noqa: E402
from train_cgpa_model import cgpa_to_class, load_data  # noqa: E402

STRONG_WAEC = {"Maths": "A1", "English": "B2", "Physics": "B3", "Chemistry": "C4", "Biology": "C5",
               "Further Mathematics": "B2", "Technical Drawing": "C6", "Civic Education": "A1",
               "Computer Studies": "A1"}
CLASSES = {"First Class", "Second Class Upper", "Second Class Lower", "Third Class"}


@pytest.mark.parametrize("cgpa,expected", [
    (4.5, "First Class"), (4.49, "Second Class Upper"), (3.5, "Second Class Upper"),
    (3.49, "Second Class Lower"), (2.5, "Second Class Lower"), (2.49, "Third Class"),
])
def test_cgpa_boundaries(cgpa, expected):
    assert cgpa_to_class(cgpa) == expected


def test_data_loads_cleanly():
    df, _ = load_data()
    assert len(df) > 300
    assert set(df["Academic Class"]) == CLASSES


def test_prediction_returns_a_class_and_probabilities():
    assert Predictor.predict_cgpa_class("Male", "CST", "400", 35, 40) in CLASSES
    probs = Predictor.predict_proba("Female", "COE", 300, 25, 25)
    assert abs(sum(p for _, p in probs) - 1) < 0.01
    assert probs == sorted(probs, key=lambda x: x[1], reverse=True)


def test_prediction_rejects_bad_input():
    assert Predictor.predict_cgpa_class("x", "CST", 400, 30, 30).startswith("Error")
    assert Predictor.predict_cgpa_class("Male", "CST", 700, 30, 30).startswith("Error")


def test_pool_subjects_course_can_qualify():
    # Computer Science lists a pool of JAMB subjects; it used to be impossible to qualify
    recs = re_run.get_recommendations("Computer Science", STRONG_WAEC, 280,
                                      ["English", "Maths", "Physics", "Chemistry"], 35, 40)[1]
    assert recs[0] == "Computer Science"
    assert len(recs) <= 3


def test_low_jamb_score_is_not_eligible():
    profile = re_run.create_student_profile(STRONG_WAEC, 150, ["English", "Math", "Physics", "Chemistry"], 35, 40)
    assert re_run.rank_courses(profile, "Computer Science") == []


def test_recommendations_only_include_eligible_courses():
    profile = re_run.create_student_profile(STRONG_WAEC, 260, ["English", "Math", "Physics", "Chemistry"], 30, 30)
    for course, score in re_run.rank_courses(profile, "Civil Engineering", limit=10):
        assert re_run.check_qualification(profile, course)
        assert score == re_run.fit_score(profile, course)


def test_metrics_report_beats_baseline():
    metrics = json.loads((ROOT / "reports" / "cgpa_model_metrics.json").read_text())
    models = metrics["models"]
    assert models["RF + XGBoost ensemble"]["cv_accuracy_mean"] > models["Majority class"]["cv_accuracy_mean"] + 0.15
