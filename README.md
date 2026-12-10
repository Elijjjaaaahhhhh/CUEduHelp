# CUEduHelp: Predicting Academic Performance and Matching Applicants to Courses

CUEduHelp supports two decisions at Covenant University. For enrolled students it predicts the likely degree class from college, level, gender and two personality traits, with class probabilities. For applicants it checks WAEC and JAMB results against each course's entry rules and ranks the courses they qualify for. It started as a 2024 desktop project and was rebuilt in 2026 with a reproducible training pipeline, honest validation, fixes to the course logic, a web demo and automated tests.

**Role focus:** Data Science | **Stack:** Python, pandas, scikit-learn, XGBoost, imbalanced-learn, Streamlit, PyQt5, SQLite, pytest

![Confusion matrix on held-out students](reports/cgpa_confusion_matrix.png)

## Key results

| What | Result |
|---|---|
| Data | 325 student survey responses (CGPA, level, college, gender, Big Five Openness and Conscientiousness) and 130 admission records |
| CGPA class model | RF + XGBoost soft-voting ensemble: **75.5% accuracy** and 0.73 macro F1 on 98 held-out students; **70.5% (+/- 3.8)** in 5-fold cross-validation |
| Against baselines | Majority class 46.2% and logistic regression 66.2% in the same cross-validation |
| Hardest class | Second Class Lower (F1 0.46), usually confused with its neighbours; First and Third Class are separated well |
| Course matching | Rule-based eligibility across 18 courses, ranked by how comfortably the applicant clears each threshold |
| Quality | 13 automated tests and CI on every push; one script rebuilds the model and its metrics |

## The problem

Students choose courses and plan their studies with little evidence about fit. Applicants often apply without checking that their WAEC and JAMB results meet a course's entry rules, and enrolled students get little early warning about where their grades are heading. CUEduHelp puts both checks in one place and says how much the prediction can be trusted.

## CGPA class model

`scr/train_cgpa_model.py` rebuilds everything from the raw survey:

1. CGPA is mapped to degree class (First 4.5+, Second Upper 3.5+, Second Lower 2.5+, Third below 2.5) and personality outliers are screened with the IQR rule.
2. A stratified 70/30 split keeps class proportions equal in training and test sets.
3. One-hot encoding, **SMOTE inside the pipeline** and the model are fitted together, so synthetic rows never leak into validation folds.
4. The ensemble is tuned with a 48-combination grid search on macro F1, then compared with a majority-class baseline and logistic regression using the same 5-fold cross-validation.
5. The fitted pipeline, metrics (`reports/cgpa_model_metrics.json`) and confusion matrix are written out.

| Model | Test accuracy | Test macro F1 | 5-fold CV accuracy |
|---|---:|---:|---:|
| Majority class | 45.9% | 0.16 | 46.2% |
| Logistic regression | 62.2% | 0.62 | 66.2% (+/- 5.9) |
| **RF + XGBoost ensemble** | **75.5%** | **0.73** | **70.5% (+/- 3.8)** |

The app shows the probability of every class, not just the top one, because a student near a boundary needs to see that.

## Course matching

A course is suggested only when the applicant meets its JAMB cut-off, JAMB subject combination, WAEC credits and personality thresholds. Eligible courses are ranked by a fit score that adds how far the applicant clears the JAMB cut-off and the two personality thresholds, with the preferred course first and related courses next.

The 2026 review found and fixed three problems in the 2024 version:

- **A mislabelled model.** A classifier trained to predict programme success (a yes or no label) had its 0 or 1 output read as a course number, so it always added "Chemical Engineering" or "Civil Engineering". A check of the label (`scr/check_admission_signal.py`) found almost no signal in grades and personality (cross-validated ROC-AUC 0.60 for logistic regression, 0.48 for a random forest), so the step was removed rather than retrained.
- **Courses that could never qualify.** Courses that list a pool of JAMB subjects, such as Computer Science, required applicants to have taken every subject in the pool. Now English and Mathematics are compulsory and the other subjects must come from the pool.
- **Subject-name mismatches.** The form used "Maths" and "Further Mathematics" while the rules used "Math" and "Further Maths". Names are now normalised on both sides.

## How to run

```powershell
git clone https://github.com/Elijjjaaaahhhhh/CUEduHelp.git
cd CUEduHelp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run streamlit_app.py        # web demo
```

Other entry points:

```powershell
python scr/train_cgpa_model.py        # retrain the model and rewrite the metrics
python scr/check_admission_signal.py  # test the admission-success label for signal
python scr/initialize_db.py           # create the local database for the desktop app
python scr/main.py                    # original PyQt5 desktop app
pip install pytest; pytest -q         # tests
```

## Project structure

```text
CUEduHelp/
|-- streamlit_app.py              # web demo: predict, find courses, model performance
|-- scr/
|   |-- train_cgpa_model.py       # reproducible training and evaluation
|   |-- check_admission_signal.py # why the old course classifier was removed
|   |-- Predictor.py              # CGPA class prediction and probabilities
|   |-- re_run.py                 # course rules, eligibility and ranking
|   |-- main.py                   # PyQt5 desktop app
|   |-- db_operations.py, initialize_db.py
|   `-- *.ipynb                   # original 2024 exploration notebooks
|-- model/Predictive/             # fitted pipeline, label encoder, feature list
|-- reports/                      # metrics JSON and confusion matrix
|-- data/                         # survey and admission data
|-- tests/                        # pytest suite
`-- .github/workflows/tests.yml   # CI
```

## Limitations

- Small samples: 98 students in the test set, so a few predictions either way move accuracy by several points.
- Personality scores are self-reported, and the model does not use course, attendance or earlier grades, which would likely matter more.
- Second Class Lower is predicted poorly; more data on borderline students would help most.
- Course thresholds come from a 2024 reading of entry requirements and should be checked against the current prospectus.
- The local database is no longer tracked in git because it stores names entered into the app.

## About the author

Built by **Chidera Elijah Ibeh**, a Business Intelligence Analyst in Lagos working across SQL, Python, Power BI and Microsoft Fabric.

| Certification | Earned | Credential |
|---|---|---|
| Microsoft Certified: Fabric Data Engineer Associate (DP-700) | December 2026 | [Verify](https://learn.microsoft.com/en-us/users/elijahibeh-1354/credentials/certification/fabric-data-engineer-associate?tab=credentials-tab) |
| Microsoft Certified: Fabric Analytics Engineer Associate (DP-600) | November 2026 | [Verify](https://learn.microsoft.com/en-us/users/elijahibeh-1354/credentials/certification/fabric-analytics-engineer-associate?tab=credentials-tab) |
| Microsoft Certified: Machine Learning Operations Engineer Associate (AI-300) | October 2026 | [Verify](https://learn.microsoft.com/en-us/users/elijahibeh-1354/credentials/certification/operationalizing-machine-learning-and-generative-ai-solutions?tab=credentials-tab) |

[Portfolio](https://chidera-portfolio-rose.vercel.app/) | [LinkedIn](https://www.linkedin.com/in/elijah-ibeh) | [GitHub](https://github.com/Elijjjaaaahhhhh)
