import streamlit as st

from src import config as C

st.title("About the project", icon=":material/info:")
st.markdown("### Machine Learning Based Student Academic Achievement Prediction and Performance Analysis System")

c1, c2 = st.columns([3, 2])
with c1:
    with st.container(border=True):
        st.markdown("**:material/flag: Problem**")
        st.markdown("Colleges usually find out that a student is struggling only after the final results — too late "
                    "to help. Teachers cannot manually analyse hundreds of students across many factors.")
        st.markdown("**:material/target: Solution**")
        st.markdown("A machine-learning system that predicts each student's final score and performance category "
                    "**before the exam**, explains the reasons, and recommends the changes that would help most.")
    with st.container(border=True):
        st.markdown("**:material/checklist: Objectives**")
        st.markdown(
            "1. Build a dataset of academic, behavioural and background attributes\n"
            "2. Clean and prepare the data for machine learning\n"
            "3. Find the factors that affect performance (EDA)\n"
            "4. Predict final score (regression) and category (classification)\n"
            "5. Compare algorithms and select the best with cross-validation\n"
            "6. Identify At-Risk students early and suggest improvements\n"
            "7. Provide an easy web application for teachers")
with c2:
    with st.container(border=True):
        st.markdown("**:material/build: Technology**")
        st.markdown(":blue-badge[Python 3] :blue-badge[pandas] :blue-badge[NumPy] :violet-badge[scikit-learn] "
                    ":green-badge[Streamlit] :orange-badge[Altair] :gray-badge[matplotlib] :gray-badge[joblib]")
        st.markdown("**:material/neurology: Algorithms**")
        st.markdown("Linear & Ridge Regression · Logistic Regression · Decision Tree · Random Forest · "
                    "Gradient Boosting · SVM / SVR · K-Nearest Neighbours")
    with st.container(border=True):
        st.markdown("**:material/folder: Project structure**")
        st.code("""app.py              web app entry
app_pages/          web app pages
src/                ML pipeline modules
data/               dataset + generator
models/             saved models
reports/            results + figures
docs/               report, slides, diagrams
tests/              automated tests""", language=None)

diag = sorted(C.DIAGRAM_DIR.glob("*.png"))
if diag:
    st.subheader("System design", icon=":material/account_tree:")
    tabs = st.tabs([d.stem.split("_", 1)[1].replace("_", " ").capitalize() for d in diag])
    for t, d in zip(tabs, diag):
        with t:
            st.image(str(d))

plan = C.ROOT / "PROJECT_PLAN.md"
if plan.exists():
    with st.expander("Full project plan", icon=":material/description:"):
        st.markdown(plan.read_text(encoding="utf-8"))
