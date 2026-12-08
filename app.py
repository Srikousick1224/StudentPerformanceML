"""
EduPredict — ML Based Student Academic Achievement Prediction & Performance Analysis System
Run:  streamlit run app.py
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="EduPredict · Student performance",
    page_icon=":material/school:",
    layout="wide",
)
st.logo(str(ROOT / "assets" / "logo.svg"), size="large")

P = "app_pages/"
pages = {
    "": [
        st.Page(P + "home.py", title="Home", icon=":material/home:", default=True),
    ],
    "Analyse": [
        st.Page(P + "dashboard.py", title="Class dashboard", icon=":material/dashboard:"),
        st.Page(P + "student_profile.py", title="Student profile", icon=":material/person_search:"),
        st.Page(P + "insights.py", title="Data insights", icon=":material/query_stats:"),
    ],
    "Predict": [
        st.Page(P + "predict_student.py", title="Predict a student", icon=":material/psychology:"),
        st.Page(P + "batch.py", title="Batch prediction", icon=":material/upload_file:"),
    ],
    "Model": [
        st.Page(P + "model_performance.py", title="Model performance", icon=":material/model_training:"),
        st.Page(P + "retrain.py", title="Data & retraining", icon=":material/database:"),
    ],
    "Project": [
        st.Page(P + "about.py", title="About the project", icon=":material/info:"),
    ],
}

page = st.navigation(pages, position="sidebar")

with st.sidebar:
    from src.predict import ModelNotTrainedError, load_models

    try:
        info = load_models()[2]
        st.caption(
            f":material/check_circle: Models trained {info['trained_at']}  \n"
            f"Score model · **{info['best_regressor']}**  \n"
            f"Category model · **{info['best_classifier']}**"
        )
    except ModelNotTrainedError:
        st.caption(":material/error: Models not trained yet")

page.run()
