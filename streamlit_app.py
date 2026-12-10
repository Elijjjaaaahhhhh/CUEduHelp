"""CUEduHelp web demo.

    streamlit run streamlit_app.py
"""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scr"))

import Predictor  # noqa: E402
import re_run  # noqa: E402

GRADES = ["A1", "B2", "B3", "C4", "C5", "C6", "D7", "E8", "F9"]
WAEC_SUBJECTS = ["English", "Maths", "Civic Education", "Trade", "Chemistry", "Physics", "Biology",
                 "Geography", "Agricultural Science", "Technical Drawing", "Further Maths",
                 "Computer Studies", "Economics"]
JAMB_SUBJECTS = ["English", "Math", "Physics", "Chemistry", "Biology", "Geography", "Economics",
                 "Further Math", "Agric Science"]
ALL_COURSES = sorted(re_run.course_requirements)

st.set_page_config(page_title="CUEduHelp", layout="wide")
st.title("CUEduHelp")
st.caption("CGPA class prediction for enrolled students and rule-based course matching for applicants.")

predict_tab, course_tab, model_tab = st.tabs(["Predict CGPA class", "Find eligible courses", "How the model performs"])

with predict_tab:
    st.write("Personality scores use the Big Five Openness (10 items) and Conscientiousness (9 items) scales.")
    c1, c2, c3 = st.columns(3)
    gender = c1.radio("Gender", ["Male", "Female"], horizontal=True)
    college = c2.radio("College", ["CST", "COE"], horizontal=True)
    level = c3.selectbox("Level", [200, 300, 400, 500], index=2)
    openness = st.slider("Openness score", 10, 50, 32)
    conscientiousness = st.slider("Conscientiousness score", 9, 45, 30)
    if st.button("Predict", type="primary"):
        probs = Predictor.predict_proba(gender, college, level, openness, conscientiousness)
        st.subheader(f"Most likely: {probs[0][0]}")
        st.bar_chart(pd.DataFrame(probs, columns=["Class", "Probability"]).set_index("Class"))
        st.caption("A planning signal, not a verdict: the model is right about three times in four on held-out students.")

with course_tab:
    preferred = st.selectbox("Preferred course", ALL_COURSES, index=ALL_COURSES.index("Computer Science"))
    st.markdown("**WAEC results** (choose the subjects you sat)")
    taken = st.multiselect("Subjects", WAEC_SUBJECTS,
                           default=["English", "Maths", "Physics", "Chemistry", "Biology", "Further Maths",
                                    "Civic Education", "Computer Studies", "Technical Drawing"])
    cols = st.columns(3)
    waec = {s: cols[i % 3].selectbox(s, GRADES, index=1, key=f"waec_{s}") for i, s in enumerate(taken)}
    st.markdown("**JAMB**")
    jamb_subjects = st.multiselect("Four JAMB subjects", JAMB_SUBJECTS,
                                   default=["English", "Math", "Physics", "Chemistry"], max_selections=4)
    jamb_score = st.number_input("JAMB score", 0, 400, 270)
    p1, p2 = st.columns(2)
    o = p1.slider("Openness score ", 10, 50, 32)
    c = p2.slider("Conscientiousness score ", 9, 45, 30)
    if st.button("Find courses", type="primary"):
        profile = re_run.create_student_profile(waec, jamb_score, jamb_subjects, o, c)
        ranked = re_run.rank_courses(profile, preferred, limit=5)
        if not ranked:
            st.warning("No course in this college or its related courses matches these results yet.")
        else:
            st.table(pd.DataFrame(ranked, columns=["Eligible course", "Fit score"]))
            st.caption("Fit score adds how far the applicant clears the JAMB cut-off and personality thresholds.")
        req = re_run.course_requirements[preferred]
        st.markdown(f"**{preferred} requirements:** JAMB {req['jamb_min_score']}+, "
                    f"openness {req['personality']['openness_min']}+, "
                    f"conscientiousness {req['personality']['conscientiousness_min']}+")

with model_tab:
    metrics_path = ROOT / "reports" / "cgpa_model_metrics.json"
    if metrics_path.exists():
        m = json.loads(metrics_path.read_text())
        st.dataframe(pd.DataFrame(m["models"]).T)
        st.image(str(ROOT / "reports" / "cgpa_confusion_matrix.png"), width=420)
    else:
        st.info("Run `python scr/train_cgpa_model.py` to generate model metrics.")
