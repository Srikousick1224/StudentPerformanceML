import streamlit as st

from src import config as C
from src.ui import get_data, get_models

reg, cls, info, ref = get_models()
df = get_data()

st.title("Know who needs help — before the exam", icon=":material/school:")
st.markdown(
    "EduPredict uses machine learning on attendance, internal marks, study habits and background "
    "to **predict each student's final score and performance category**, explain *why*, and suggest "
    "the changes that would help most."
)

k = st.columns(4)
k[0].metric("Students analysed", f"{len(df):,}", border=True, icon=":material/groups:")
k[1].metric("Score prediction R²", f"{info['best_regressor_r2']:.2f}", border=True, icon=":material/functions:",
            help="Share of the variation in final scores explained by the model (1.0 = perfect).")
k[2].metric("Average error (marks)", f"±{info['best_regressor_mae']:.1f}", border=True, icon=":material/straighten:",
            help="Mean absolute error of the predicted final score on unseen test students.")
k[3].metric("At-Risk students caught", f"{info['best_classifier_at_risk_recall'] * 100:.0f}%", border=True,
            icon=":material/crisis_alert:", help="Recall for the At Risk class on unseen test students.")

st.space("small")
st.subheader("Start here", icon=":material/rocket_launch:")
cols = st.columns(3, border=True)
cards = [
    ("app_pages/dashboard.py", ":material/dashboard:", "Class dashboard",
     "See the whole class at a glance, filter groups and find At-Risk students."),
    ("app_pages/predict_student.py", ":material/psychology:", "Predict a student",
     "Enter one student's details to get a score, category, reasons and an improvement plan."),
    ("app_pages/batch.py", ":material/upload_file:", "Batch prediction",
     "Upload a CSV for a whole class and download predictions for everyone."),
]
for col, (path, icon, title, text) in zip(cols, cards):
    with col:
        st.markdown(f"#### {icon} {title}")
        st.caption(text)
        st.page_link(path, label=f"Open {title.lower()}", icon=":material/arrow_forward:")

st.space("small")
st.subheader("How it works", icon=":material/account_tree:")
steps = st.columns(5, border=True)
flow = [
    (":material/database:", "1 · Data", "17 attributes per student: academic, habits, background."),
    (":material/cleaning_services:", "2 · Clean", "Fix ranges, fill missing values, encode and scale."),
    (":material/model_training:", "3 · Train", "12 models tuned with grid search and 5-fold cross-validation."),
    (":material/insights:", "4 · Predict", "Score (regression) + category (classification)."),
    (":material/tips_and_updates:", "5 · Act", "Explain each prediction and plan improvements."),
]
for col, (icon, title, text) in zip(steps, flow):
    with col:
        st.markdown(f"**{icon} {title}**")
        st.caption(text)

st.space("small")
left, right = st.columns([3, 2])
with left:
    with st.container(border=True):
        st.markdown("**:material/lightbulb: Key findings from the data**")
        risk = (df[C.TARGET_CLS] == "At Risk")
        low_att = df["attendance_pct"] < 60
        st.markdown(
            f"- **Internal marks** and **previous GPA** are the strongest predictors of the final score.\n"
            f"- Students with attendance below 60% are **{risk[low_att].mean() / max(risk[~low_att].mean(), 1e-9):.0f}×** "
            f"more likely to be At Risk than the rest.\n"
            f"- Each additional past failure is linked to a noticeably lower final score.\n"
            f"- Tutoring and home internet access are linked to higher scores; part-time jobs to lower scores."
        )
with right:
    with st.container(border=True):
        st.markdown("**:material/category: Performance categories**")
        st.markdown(
            ":green-badge[Excellent] 85 and above  \n"
            ":blue-badge[Good] 70 – 84  \n"
            ":orange-badge[Average] 50 – 69  \n"
            ":red-badge[At Risk] below 50"
        )
