# FULL PROJECT PLAN
# Machine Learning Based Student Academic Achievement Prediction and Performance Analysis System

---

## PHASE 0 — Understand the project (Day 1–3)

### 0.1 One-line idea
Use machine learning on student data (attendance, internal marks, study habits, previous GPA, family background)
to **predict the final exam result before the exam** and **show which factors affect performance**, so teachers
can help weak students early.

### 0.2 Abstract (use in report)
Academic institutions usually identify struggling students only after final results are published. This project
proposes a machine-learning-based system that predicts a student's final score and performance category
(Excellent, Good, Average, At Risk) using academic, behavioural and socio-economic attributes. The data is
pre-processed (missing-value imputation, encoding, scaling) and explored through statistical analysis.
Multiple supervised algorithms — Linear/Logistic Regression, Decision Tree, Random Forest, Gradient Boosting,
Support Vector Machine and K-Nearest Neighbours — are trained and compared using cross-validation. The best
model achieved R² = 0.86 for score prediction and 78% accuracy for category prediction. A Streamlit web
application provides a class dashboard, single and batch prediction, model comparison and personalised
improvement suggestions, enabling early intervention for at-risk students.

### 0.3 Problem statement
- Results are known only at the end of the semester → no time to help.
- Teachers cannot manually analyse hundreds of students and many factors.
- No system shows *why* a student is weak (attendance? marks? habits?).

### 0.4 Objectives
1. Build a dataset of student academic, behavioural and background attributes.
2. Clean and prepare the data for machine learning.
3. Analyse the data to find factors affecting performance.
4. Predict **final score** (regression) and **performance category** (classification).
5. Compare several ML algorithms and choose the best.
6. Identify At-Risk students early and give improvement suggestions.
7. Provide an easy web interface for teachers.

### 0.5 Scope
- **In scope:** prediction for one semester, college/school students, teacher-facing web app, CSV input.
- **Out of scope (future work):** live ERP integration, mobile app, login system, multi-semester tracking.

---

## PHASE 1 — Literature survey & system analysis (Week 1)

### 1.1 Literature survey (collect 8–10 papers)
Search Google Scholar / IEEE Xplore for:
- "student performance prediction machine learning"
- "educational data mining"
- "early warning system at-risk students"
- Cortez & Silva (2008), *Using Data Mining to Predict Secondary School Student Performance* (UCI dataset paper)

For each paper write: title, authors, year, method used, accuracy, limitation. Put them in a table in Chapter 2.

### 1.2 Existing system
- Manual analysis of marks after exams; spreadsheets.
- **Drawbacks:** late, time-consuming, only looks at marks, no prediction, no reasons.

### 1.3 Proposed system
- Automatic ML prediction **before** exams using many factors.
- **Advantages:** early warning, multi-factor analysis, explains key factors, batch prediction, visual dashboard.

### 1.4 Feasibility study
| Type | Result |
|------|--------|
| Technical | Python + free libraries, runs on a normal laptop |
| Economic | Zero cost — all open-source tools |
| Operational | Simple web UI, no ML knowledge needed by teachers |

---

## PHASE 2 — Requirements (Week 1)

### 2.1 Hardware
- Processor: Intel i3 / Ryzen 3 or above
- RAM: 4 GB minimum (8 GB recommended)
- Storage: 1 GB free

### 2.2 Software
| Item | Used |
|------|------|
| OS | Windows 10/11 |
| Language | Python 3.10+ (project uses 3.13) |
| Libraries | pandas, NumPy, scikit-learn, matplotlib, joblib |
| Web framework | Streamlit |
| Editor | VS Code / Jupyter |

### 2.3 Functional requirements
1. Load student data from CSV.
2. Clean and pre-process data automatically.
3. Generate analysis charts.
4. Train and compare multiple ML models.
5. Predict score + category for one student (form).
6. Predict for many students (CSV upload) and download results.
7. Show At-Risk students list.
8. Give improvement suggestions.

### 2.4 Non-functional requirements
- Prediction in under 1 second.
- Simple, readable UI.
- Model retrainable with new data by running one command.
- Works offline.

---

## PHASE 3 — Dataset (Week 1–2)

### 3.1 Data source options
1. **Synthetic dataset (already done)** — `data/generate_data.py`, 2000 students with realistic relationships.
2. **UCI Student Performance dataset** (real, public, 649 students, Portugal) — good for report credibility.
3. **Your own college data** — collect via Google Form survey + marks from department (best for originality).

### 3.2 Attributes (17 input features + 2 targets)

| # | Feature | Type | Range / Values | Group |
|---|---------|------|----------------|-------|
| 1 | gender | Categorical | Male / Female | Demographic |
| 2 | age | Numeric | 17–23 | Demographic |
| 3 | residence | Categorical | Urban / Rural | Demographic |
| 4 | parental_education | Categorical | None / School / Graduate / Postgraduate | Family |
| 5 | family_income | Categorical | Low / Medium / High | Family |
| 6 | internet_access | Categorical | Yes / No | Family |
| 7 | previous_gpa | Numeric | 0–10 | Academic history |
| 8 | past_failures | Numeric | 0–3 | Academic history |
| 9 | attendance_pct | Numeric | 0–100 | Current semester |
| 10 | internal_marks | Numeric | 0–40 | Current semester |
| 11 | assignments_completed_pct | Numeric | 0–100 | Current semester |
| 12 | study_hours_per_week | Numeric | 0–45 | Behaviour |
| 13 | sleep_hours | Numeric | 3.5–10 | Behaviour |
| 14 | extracurricular | Categorical | Yes / No | Behaviour |
| 15 | part_time_job | Categorical | Yes / No | Behaviour |
| 16 | tutoring | Categorical | Yes / No | Behaviour |
| 17 | travel_time_min | Numeric | 5–120 | Behaviour |
| T1 | **final_score** | Numeric target | 0–100 | Regression target |
| T2 | **performance_category** | Class target | 4 classes | Classification target |

### 3.3 Category rule
| Score | Category |
|-------|----------|
| ≥ 85 | Excellent |
| 70 – 84 | Good |
| 50 – 69 | Average |
| < 50 | At Risk |

---

## PHASE 4 — Data pre-processing (Week 2)  → `src/preprocess.py`

| Step | What | How |
|------|------|-----|
| 1 | Load data | `pandas.read_csv` (keeps "None" as a real value) |
| 2 | Remove duplicates | `drop_duplicates()` |
| 3 | Fix invalid values | Clip to valid ranges (attendance 0–100, marks 0–40 …) |
| 4 | Missing numeric values | Median imputation |
| 5 | Missing categorical values | Most-frequent imputation |
| 6 | Encode categories | One-Hot Encoding |
| 7 | Scale numbers | StandardScaler (mean 0, std 1) |
| 8 | Create class label | score → category rule |
| 9 | Train/test split | 80% train (1600) / 20% test (400), stratified by category |

All steps are inside a scikit-learn **Pipeline** so the exact same processing is applied during prediction
(prevents data leakage).

---

## PHASE 5 — Exploratory Data Analysis (Week 3)  → `src/eda.py`

| Chart | File | Insight to write in report |
|-------|------|----------------------------|
| Score histogram | 01_score_distribution.png | Scores roughly normal, mean ≈ 67 |
| Category counts | 02_category_counts.png | Most students Average/Good; ~7% At Risk (class imbalance) |
| Correlation heatmap | 03_correlation_heatmap.png | Internal marks (0.77) & previous GPA (0.76) strongest |
| Scatter plots | 04_key_factors_scatter.png | Attendance, internals, study hours rise with score |
| Mean score by group | 05_score_by_category_feature.png | Tutoring, internet, parental education help; part-time job hurts |
| Risk by attendance | 06_risk_by_attendance.png | <60% attendance → 22.9% At Risk vs 1.4% for 90%+ |

Text summary saved to `reports/eda_summary.txt`.

---

## PHASE 6 — Model building (Week 4–5)  → `src/train.py`

### 6.1 Two ML tasks
| Task | Type | Target | Why |
|------|------|--------|-----|
| A | Regression | final_score | Exact expected marks |
| B | Classification | performance_category | Easy decision: who needs help |

### 6.2 Algorithms

| Algorithm | Regression | Classification | Short explanation (for report/viva) |
|-----------|:---------:|:--------------:|--------------------------------------|
| Linear / Logistic Regression | ✔ | ✔ | Weighted sum of features; simple & interpretable |
| Decision Tree | ✔ | ✔ | If-else rules splitting data; easy to visualise, can overfit |
| Random Forest | ✔ | ✔ | Many trees on random samples, majority vote; robust |
| Gradient Boosting | ✔ | ✔ | Trees built one after another, each fixing previous errors |
| SVM / SVR | ✔ | ✔ | Finds best separating boundary with maximum margin |
| KNN | — | ✔ | Looks at the 15 most similar students |

### 6.3 Training procedure
1. Build Pipeline = preprocessor + model.
2. 5-fold cross-validation on training set (checks stability).
3. Fit on full training set.
4. Evaluate on unseen 400-student test set.
5. Select best model automatically (highest R² / highest weighted F1).
6. Save with joblib → `models/best_regressor.joblib`, `models/best_classifier.joblib`.

---

## PHASE 7 — Evaluation (Week 6)

### 7.1 Metrics
| Regression | Meaning |
|------------|---------|
| MAE | Average error in marks |
| RMSE | Penalises big errors more |
| R² | % of score variation explained (1 = perfect) |

| Classification | Meaning |
|----------------|---------|
| Accuracy | % correct predictions |
| Precision | Of predicted "At Risk", how many really are |
| Recall | Of real "At Risk", how many we caught (most important for early warning) |
| F1 | Balance of precision & recall |
| Confusion matrix | Which categories get confused |

### 7.2 Results achieved (after tuning, 400 unseen test students)

**Regression — final score**
| Model | CV R² | Test MAE | Test RMSE | Test R² |
|-------|------:|---------:|----------:|--------:|
| **Ridge Regression** | 0.857 | 3.28 | 4.13 | **0.863** |
| Linear Regression | 0.857 | 3.28 | 4.13 | 0.863 |
| Gradient Boosting | 0.842 | 3.38 | 4.25 | 0.855 |
| SVR | 0.827 | 3.49 | 4.52 | 0.835 |
| Random Forest | 0.798 | 3.80 | 4.82 | 0.813 |
| Decision Tree | 0.676 | 4.89 | 6.22 | 0.689 |

**Classification — performance category** (ranked by cross-validated macro F1)
| Model | CV macro F1 | Accuracy | Weighted F1 | Macro F1 | At-Risk recall |
|-------|------:|------:|------:|------:|------:|
| **Logistic Regression** | 0.685 | 0.725 | 0.733 | 0.674 | **0.96** |
| SVM | 0.672 | 0.733 | 0.739 | 0.672 | 0.89 |
| Random Forest | 0.651 | 0.752 | 0.751 | 0.671 | 0.64 |
| Gradient Boosting | 0.648 | 0.750 | 0.747 | 0.670 | 0.61 |
| Decision Tree | 0.583 | 0.652 | 0.659 | 0.568 | 0.75 |
| KNN | 0.528 | 0.748 | 0.725 | 0.528 | 0.32 |

Best: **Ridge Regression** (alpha 10) and **Logistic Regression** with balanced class weights — it catches 96% of At-Risk students (vs 61–64% for the tree ensembles) at a small cost in overall accuracy; for early warning, recall of At Risk matters most.

Charts: 07 model comparison, 08 actual vs predicted, 09 confusion matrix, 10 feature importance, 11 ROC curves, 12 learning curve, 13 per-class metrics.

### 7.3 Feature importance (permutation importance)
Top factors: previous GPA → internal marks → study hours → past failures → attendance.

### 7.4 Improvements already implemented
- ✅ Hyper-parameter tuning with `GridSearchCV` for every model.
- ✅ Class imbalance handled with `class_weight="balanced"` (At-Risk recall 61% → 96%).
- ✅ Per-student explanation (model-agnostic contribution of each factor) + quantified improvement plan.
- Still optional: XGBoost / LightGBM, SHAP values, SMOTE.

---

## PHASE 8 — Prediction & suggestions (Week 6)  → `src/predict.py`
1. Load saved models.
2. Clean new input the same way.
3. Output: predicted score, category, confidence %.
4. Rule-based suggestions, e.g.:
   - Attendance < 75% → "Raise attendance above 75%"
   - Internal marks < 24/40 → "Focus on internal tests, get mentor support"
   - Study hours < 10 → "Aim for 12–15 hours/week"
   - Sleep < 6 or > 9 → "7–8 hours is ideal"
   - Past failures → "Remedial classes for backlogs"

---

## PHASE 9 — Web application (Week 7)  → `app.py` (Streamlit)

| Page | Features |
|------|----------|
| Dashboard | KPIs (students, avg score, pass %, At-Risk count), filters, category & score charts, factor-vs-score chart, At-Risk list |
| Predict a Student | Form with 17 inputs → score, category (colour-coded), confidence, probability chart, suggestions |
| Batch Prediction | Template download, CSV upload, predictions table, download results |
| Model Performance | Best models, comparison tables, all 10 charts |
| About | Project plan |

---

## PHASE 10 — System design diagrams (draw for report, Week 7)

### 10.1 Architecture
```
Dataset (CSV) → Pre-processing → EDA
                     ↓
              Model Training (11 models, 5-fold CV)
                     ↓
              Evaluation & Best-model selection
                     ↓
              Saved Models (.joblib)
                     ↓
        Streamlit Web App  ←→  Teacher / Admin
```

### 10.2 Data Flow Diagram
- **Level 0:** Teacher → [Student Performance Prediction System] → Prediction report
- **Level 1:** 1.0 Upload/enter data → 2.0 Pre-process → 3.0 Predict (uses Model store) → 4.0 Generate
  suggestions → 5.0 Display dashboard/report. Data stores: D1 Student dataset, D2 Trained models.

### 10.3 Use-case diagram
Actor **Teacher/Admin**: View dashboard, Predict single student, Upload CSV for batch prediction, Download
results, View model performance, Retrain model.

### 10.4 Sequence diagram (single prediction)
Teacher → UI: enter details → UI → Predict module: predict(data) → Predict → Preprocessor: transform →
Predict → Model: predict / predict_proba → Predict → UI: score, category, suggestions → UI → Teacher: display.

### 10.5 Class / module diagram
`config` (constants) ← `preprocess` (load_data, clean, build_preprocessor, split) ← `train`
(train_regression, train_classification, feature_importance) and `predict` (load_models, predict,
suggestions) ← `app`.

Draw these with draw.io (free).

---

## PHASE 11 — Testing (Week 8)

| TC | Test case | Input | Expected | Status |
|----|-----------|-------|----------|--------|
| 1 | Pipeline runs | `python run_all.py` | Models + charts saved | Pass |
| 2 | Missing values | CSV with blanks | Imputed, no crash | Pass |
| 3 | Invalid value | attendance = 150 | Clipped to 100 | Pass |
| 4 | Good student | GPA 9, internals 36, attendance 95 | Good/Excellent | Pass |
| 5 | Weak student | GPA 4.5, internals 12, attendance 50, 2 failures | At Risk + suggestions | Pass |
| 6 | Default form | default values | 65.5, Average, 85% | Pass |
| 7 | Batch CSV | 300 students | 300 predictions, ~84% match | Pass |
| 8 | CSV without score column | features only | Predictions work | Pass |
| 9 | CSV missing a column | drop attendance column | Clear error message | Pass |
| 10 | Model not trained | delete models folder | App asks to run run_all.py | Pass |

Types to mention: unit testing (each module), integration testing (pipeline), system testing (web app),
user acceptance testing (show to 2–3 teachers, record feedback).

---

## PHASE 12 — Documentation & presentation (Week 8)

### 12.1 Report chapters
1. **Introduction** — background, problem, objectives, scope
2. **Literature Survey** — paper table
3. **System Analysis** — existing vs proposed, feasibility, requirements
4. **System Design** — architecture, DFD, UML, dataset description
5. **Implementation** — modules (Phases 4–9) with code snippets & screenshots
6. **Results & Discussion** — metric tables, charts, feature importance, insights
7. **Testing** — test-case table
8. **Conclusion & Future Work**
9. **References** (IEEE format)
10. **Appendix** — full code, sample outputs

### 12.2 PPT (12–15 slides)
Title → Problem → Objectives → Literature → Existing vs Proposed → Architecture → Dataset → Pre-processing
→ EDA insights → Algorithms → Results tables → Web app screenshots → Conclusion → Future work → Thank you.

### 12.3 Demo script (5 minutes)
1. `streamlit run app.py` → Dashboard (show At-Risk list)
2. Predict a weak student → show At Risk + suggestions
3. Change attendance/internals → show score improve
4. Batch upload CSV → download predictions
5. Model Performance page → explain why the best model won

---

## PHASE 13 — Timeline (8 weeks)

| Week | Tasks | Deliverable |
|------|-------|-------------|
| 1 | Literature survey, requirements, finalise features | Chapter 1–3 draft |
| 2 | Dataset + pre-processing | `students.csv`, `preprocess.py` |
| 3 | EDA | 6 charts + insights |
| 4 | Baseline models | first results |
| 5 | All models, cross-validation, (tuning) | comparison tables |
| 6 | Evaluation, feature importance, suggestions | charts 07–10, `predict.py` |
| 7 | Web app + design diagrams | `app.py`, DFD/UML |
| 8 | Testing, report, PPT, demo practice | final report + PPT |

---

## PHASE 14 — Possible viva questions
1. Why both regression and classification? → exact marks + simple risk label.
2. Why did Linear/Logistic Regression win? → data relationships are mostly linear; simpler models generalise well.
3. What is cross-validation? → split training data into 5 parts, train on 4 / test on 1, repeat, average.
4. What is overfitting? Example? → Decision Tree: high train accuracy, lower test (R² 0.68).
5. Why one-hot encoding? → ML needs numbers; avoids fake order between categories.
6. Why scaling? → SVM/KNN/Logistic depend on distances/magnitudes.
7. Why is recall important for At-Risk? → missing a weak student is worse than a false alarm.
8. How to handle imbalance? → class weights, SMOTE, stratified split.
9. What is R²? → share of variation in score explained by the model.
10. How is data leakage avoided? → preprocessing inside Pipeline, fit only on training data.

---

## PHASE 15 — Future enhancements
- Real college ERP / database connection
- Login roles (Admin / Teacher / Student)
- SHAP explanations per student
- Semester-wise trend tracking
- Email/SMS alerts to mentors for At-Risk students
- Deep learning / XGBoost models
- Cloud deployment (Streamlit Community Cloud)

---

## How to run
```
cd D:\Bro\StudentPerformanceML
pip install -r requirements.txt
python run_all.py
streamlit run app.py
```
