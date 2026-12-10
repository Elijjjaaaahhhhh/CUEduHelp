# CUEduHelp: Predicting Academic Performance and Recommending Courses

CUEduHelp is a desktop tool built for Covenant University students. For enrolled students it predicts the likely CGPA class from college, level, gender and two personality traits. For prospective students it checks WAEC and JAMB results against course entry requirements and ranks eligible courses using a trained classifier and personality fit. It was built from a student survey, two scikit-learn models and a PyQt5 interface backed by SQLite.

**Role focus:** Data Science | **Stack:** Python, pandas, scikit-learn, XGBoost, imbalanced-learn (SMOTE), PyQt5, SQLite

## Key results

| What | Result |
|---|---|
| Data | 325 survey responses from enrolled students and 130 admission records with WAEC grades, JAMB scores and course choice |
| CGPA class model | Soft-voting ensemble (random forest + XGBoost), tuned with 3-fold grid search: **73% accuracy**, 0.74 weighted F1 on 98 held-out students |
| Best-predicted classes | First Class (F1 0.86) and Third Class (F1 0.88); Second Class Lower is the hardest (F1 0.36) |
| Course recommender | Rule-based eligibility filter (JAMB cut-off, required WAEC credits, personality thresholds) followed by a classifier that ranks eligible courses |
| Delivery | Working desktop app that stores each prediction in a local SQLite database |

## The problem

Students choose courses and plan their studies with little evidence about fit. Prospective students often apply for a course without checking that their WAEC and JAMB results meet the entry rules, and enrolled students get little early warning about where their grades are heading. CUEduHelp puts both checks in one simple tool.

## Approach

**CGPA class prediction (enrolled students)**

1. Survey of 325 students: gender, college, course, level, CGPA and Big Five personality items for Openness and Conscientiousness.
2. CGPA converted to degree class; IQR outlier removal on the personality scores; categorical encoding.
3. SMOTE on the training set to balance the four classes.
4. Random forest and XGBoost combined in a soft-voting ensemble, tuned over 32 parameter combinations.

**Course recommendation (prospective students)**

1. For each course, entry rules are encoded: minimum JAMB score, required JAMB subjects, required WAEC credits and minimum personality scores.
2. Courses the applicant is not eligible for are removed.
3. A voting classifier trained on admission records scores the remaining courses, and the top matches are shown.

## Results

| Class | Precision | Recall | F1 | Students |
|---|---:|---:|---:|---:|
| First Class | 0.79 | 0.94 | 0.86 | 16 |
| Second Class Upper | 0.82 | 0.70 | 0.75 | 46 |
| Second Class Lower | 0.33 | 0.40 | 0.36 | 15 |
| Third Class | 0.86 | 0.90 | 0.88 | 21 |
| **Weighted average** | **0.75** | **0.73** | **0.74** | **98** |

The course-ranking classifier on its own was weak (42% accuracy on 26 test records), which is why eligibility rules do most of the work and the model only orders the courses that pass them.

## How to run

```powershell
git clone https://github.com/Elijjjaaaahhhhh/CUEduHelp.git
cd CUEduHelp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install pandas scikit-learn xgboost imbalanced-learn joblib PyQt5
python scr/initialize_db.py
python scr/main.py
```

Model and database paths resolve relative to the repository, so the app runs from any clone location.

## Project structure

```text
CUEduHelp/
|-- scr/
|   |-- main.py                  # PyQt5 interface
|   |-- Predictor.py             # CGPA class prediction
|   |-- re_run.py                # eligibility rules and course ranking
|   |-- db_operations.py         # saves predictions to SQLite
|   |-- initialize_db.py         # creates the database schema
|   |-- Predictive Model.ipynb   # CGPA model training and evaluation
|   `-- Content_Based.ipynb      # course model training and evaluation
|-- model/
|   |-- Predictive/              # CGPA ensemble, label encoder, feature names
|   `-- Recommender/             # course classifier, label encoder, feature names
|-- data/                        # survey and admission data
`-- database/students.db         # SQLite store
```

## Limitations

- Small samples: 98 students in the CGPA test set and 26 in the course test set, so results are indicative.
- Second Class Lower is often confused with Second Class Upper; more data on borderline students would help most.
- Personality scores come from self-reported survey answers.
- This was a 2024 university project and has no packaged installer.

## About the author

Built by **Chidera Elijah Ibeh**, a Business Intelligence Analyst in Lagos working across SQL, Python, Power BI and Microsoft Fabric.

| Certification | Earned | Credential |
|---|---|---|
| Microsoft Certified: Fabric Data Engineer Associate (DP-700) | December 2026 | [Verify](https://learn.microsoft.com/en-us/users/elijahibeh-1354/credentials/certification/fabric-data-engineer-associate?tab=credentials-tab) |
| Microsoft Certified: Fabric Analytics Engineer Associate (DP-600) | November 2026 | [Verify](https://learn.microsoft.com/en-us/users/elijahibeh-1354/credentials/certification/fabric-analytics-engineer-associate?tab=credentials-tab) |
| Microsoft Certified: Machine Learning Operations Engineer Associate (AI-300) | October 2026 | [Verify](https://learn.microsoft.com/en-us/users/elijahibeh-1354/credentials/certification/operationalizing-machine-learning-and-generative-ai-solutions?tab=credentials-tab) |

[Portfolio](https://chidera-portfolio-rose.vercel.app/) | [LinkedIn](https://www.linkedin.com/in/elijah-ibeh) | [GitHub](https://github.com/Elijjjaaaahhhhh)
