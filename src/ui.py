"""Shared Streamlit helpers: cached loaders, chart builders and the student input form."""
import json

import altair as alt
import pandas as pd
import streamlit as st

from src import config as C
from src.predict import ModelNotTrainedError, load_models, predict
from src.preprocess import load_data

BADGE_COLOR = {"At Risk": "red", "Average": "orange", "Good": "blue", "Excellent": "green"}
CAT_SCALE = alt.Scale(domain=C.CATEGORY_ORDER, range=[C.CATEGORY_COLORS[c] for c in C.CATEGORY_ORDER])


# ------------------------------------------------------------------ data & models
@st.cache_data(show_spinner="Loading student data…")
def get_data() -> pd.DataFrame:
    return load_data()


@st.cache_data(show_spinner="Scoring all students…")
def get_scored_data() -> pd.DataFrame:
    """Dataset + model predictions for every student (used by dashboard / profiles)."""
    return predict(get_data())


def get_models():
    """Return (reg, cls, info, ref) or stop the page with a helpful message."""
    try:
        return load_models()
    except ModelNotTrainedError:
        st.error("Models are not trained yet. Open **Data & retraining** or run `python run_all.py`.",
                 icon=":material/error:")
        st.stop()


def clear_caches():
    get_data.clear()
    get_scored_data.clear()
    load_models.cache_clear()


def results_table(name: str) -> pd.DataFrame:
    path = C.REPORT_DIR / name
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def category_badge(cat: str):
    icons = {"At Risk": ":material/warning:", "Average": ":material/trending_flat:",
             "Good": ":material/thumb_up:", "Excellent": ":material/workspace_premium:"}
    st.badge(cat, icon=icons[cat], color=BADGE_COLOR[cat])


# ------------------------------------------------------------------ charts
def category_bar(series: pd.Series, title: str | None = None, height: int = 260):
    counts = series.value_counts().reindex(C.CATEGORY_ORDER).fillna(0).astype(int)
    df = counts.rename_axis("Category").reset_index(name="Students")
    df["Share"] = df["Students"] / max(df["Students"].sum(), 1)
    base = (alt.Chart(df, title=title) if title else alt.Chart(df)).encode(
        x=alt.X("Category:N", sort=C.CATEGORY_ORDER, axis=alt.Axis(labelAngle=0, title=None)),
        y=alt.Y("Students:Q", title="Students"),
    )
    bars = base.mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
        color=alt.Color("Category:N", scale=CAT_SCALE, legend=None),
        tooltip=["Category", "Students", alt.Tooltip("Share:Q", format=".1%")],
    )
    text = base.mark_text(dy=-8, fontSize=12, fontWeight=600).encode(text=alt.Text("Students:Q"))
    return (bars + text).properties(height=height)


def score_histogram(df: pd.DataFrame, col: str = C.TARGET_REG, height: int = 260):
    rules = pd.DataFrame({"x": list(C.CATEGORY_THRESHOLDS.values()), "Category": list(C.CATEGORY_THRESHOLDS)})
    hist = alt.Chart(df).mark_bar(opacity=0.9, cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X(f"{col}:Q", bin=alt.Bin(step=4), title="Final score"),
        y=alt.Y("count():Q", title="Students"),
        color=alt.value("#4F46E5"),
        tooltip=[alt.Tooltip("count():Q", title="Students")],
    )
    lines = alt.Chart(rules).mark_rule(strokeDash=[5, 4], strokeWidth=2).encode(
        x="x:Q", color=alt.Color("Category:N", scale=CAT_SCALE, legend=None), tooltip=["Category", "x"])
    return (hist + lines).properties(height=height)


def gauge(score: float, category: str, size: int = 210):
    df = pd.DataFrame({"part": ["score", "rest"], "value": [score, 100 - score]})
    arc = alt.Chart(df).mark_arc(innerRadius=size * 0.32, outerRadius=size * 0.45, cornerRadius=6).encode(
        theta=alt.Theta("value:Q", stack=True),
        color=alt.Color("part:N", scale=alt.Scale(domain=["score", "rest"],
                                                  range=[C.CATEGORY_COLORS[category], "#E2E8F0"]), legend=None),
        order=alt.Order("part:N", sort="descending"),
        tooltip=alt.value(None),
    )
    txt = alt.Chart(pd.DataFrame({"t": [f"{score:.1f}"]})).mark_text(
        fontSize=size * 0.16, fontWeight=700, color="#0F172A", dy=-6).encode(text="t:N")
    sub = alt.Chart(pd.DataFrame({"t": ["out of 100"]})).mark_text(
        fontSize=12, color="#64748B", dy=size * 0.09).encode(text="t:N")
    return (arc + txt + sub).properties(width=size, height=size)


def probability_bars(probs: dict, height: int = 170):
    df = pd.DataFrame({"Category": list(probs), "Probability": [v / 100 for v in probs.values()]})
    base = alt.Chart(df).encode(
        y=alt.Y("Category:N", sort=C.CATEGORY_ORDER, title=None),
        x=alt.X("Probability:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1.12]), title=None),
    )
    bars = base.mark_bar(cornerRadiusEnd=5, height=22).encode(
        color=alt.Color("Category:N", scale=CAT_SCALE, legend=None),
        tooltip=["Category", alt.Tooltip("Probability:Q", format=".1%")])
    text = base.mark_text(align="left", dx=5, fontWeight=600).encode(text=alt.Text("Probability:Q", format=".0%"))
    return (bars + text).properties(height=height)


def explanation_chart(expl: pd.DataFrame, top: int = 10, height: int | None = None):
    height = height or 34 * top
    d = expl.head(top).copy()
    d["Effect"] = d["impact"].map(lambda v: "Raises score" if v >= 0 else "Lowers score")
    d["Detail"] = d.apply(lambda r: f"{r['value']} (typical {r['typical']})", axis=1)
    d["size"] = d["impact"].abs()
    return alt.Chart(d).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("impact:Q", title="Effect on predicted score (marks)"),
        y=alt.Y("label:N", sort=alt.EncodingSortField("size", op="sum", order="descending"), title=None,
                axis=alt.Axis(labelLimit=220, labelOverlap=False)),
        color=alt.Color("Effect:N", scale=alt.Scale(domain=["Raises score", "Lowers score"],
                                                    range=["#16A34A", "#DC2626"]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("label:N", title="Factor"), alt.Tooltip("Detail:N", title="Value"),
                 alt.Tooltip("impact:Q", title="Marks", format="+.2f")],
    ).properties(height=height)


def importance_chart(imp: pd.DataFrame, top: int = 12, height: int = 340):
    d = imp.head(top).copy()
    d["Factor"] = d["feature"].map(C.FEATURE_LABELS)
    return alt.Chart(d).mark_bar(cornerRadiusEnd=4, color="#4F46E5").encode(
        x=alt.X("importance:Q", title="Drop in R² when shuffled"),
        y=alt.Y("Factor:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)),
        tooltip=["Factor", alt.Tooltip("importance:Q", format=".3f")],
    ).properties(height=height)


# ------------------------------------------------------------------ student form
def student_form(defaults: dict, key: str = "student_form") -> dict | None:
    """Render the 17-field student form. Returns the student dict on submit, else None."""
    ref = load_models()[3]
    with st.form(key, border=False):
        c1, c2, c3 = st.columns(3, border=True)
        with c1:
            st.markdown("**:material/school: Academic record**")
            previous_gpa = st.slider("Previous GPA", 0.0, 10.0, float(defaults["previous_gpa"]), 0.1,
                                     help="Cumulative GPA of earlier semesters (0–10)")
            internal_marks = st.slider("Internal marks (out of 40)", 0.0, 40.0, float(defaults["internal_marks"]), 0.5)
            attendance = st.slider("Attendance %", 0, 100, int(defaults["attendance_pct"]))
            assignments = st.slider("Assignments completed %", 0, 100, int(defaults["assignments_completed_pct"]))
            past_failures = st.segmented_control("Past failures / backlogs", [0, 1, 2, 3],
                                                 default=int(defaults["past_failures"]), required=True)
        with c2:
            st.markdown("**:material/schedule: Habits & lifestyle**")
            study_hours = st.slider("Study hours per week", 0, 50, int(defaults["study_hours_per_week"]))
            sleep_hours = st.slider("Sleep hours per night", 3.0, 11.0, float(defaults["sleep_hours"]), 0.5)
            travel = st.slider("Travel time to college (min)", 0, 120, int(defaults["travel_time_min"]))
            extracurricular = st.segmented_control("Extracurricular activities", ["Yes", "No"],
                                                   default=defaults["extracurricular"], required=True)
            part_time = st.segmented_control("Part-time job", ["No", "Yes"],
                                             default=defaults["part_time_job"], required=True)
            tutoring = st.segmented_control("Extra tutoring", ["No", "Yes"],
                                            default=defaults["tutoring"], required=True)
        with c3:
            st.markdown("**:material/person: Background**")
            gender = st.segmented_control("Gender", C.CATEGORY_CHOICES["gender"],
                                          default=defaults["gender"], required=True)
            age = st.number_input("Age", 15, 30, int(defaults["age"]))
            residence = st.segmented_control("Residence", C.CATEGORY_CHOICES["residence"],
                                             default=defaults["residence"], required=True)
            parental_education = st.selectbox(
                "Parental education", C.CATEGORY_CHOICES["parental_education"],
                index=C.CATEGORY_CHOICES["parental_education"].index(defaults["parental_education"]))
            family_income = st.segmented_control("Family income", C.CATEGORY_CHOICES["family_income"],
                                                 default=defaults["family_income"], required=True)
            internet = st.segmented_control("Internet access at home", ["Yes", "No"],
                                            default=defaults["internet_access"], required=True)
        submitted = st.form_submit_button("Predict performance", type="primary", icon=":material/insights:",
                                          width="stretch")
    if not submitted:
        return None
    return {
        "gender": gender, "age": age, "residence": residence,
        "parental_education": parental_education, "family_income": family_income,
        "internet_access": internet, "previous_gpa": previous_gpa, "past_failures": past_failures,
        "attendance_pct": float(attendance), "internal_marks": internal_marks,
        "assignments_completed_pct": float(assignments), "study_hours_per_week": float(study_hours),
        "sleep_hours": sleep_hours, "extracurricular": extracurricular,
        "part_time_job": part_time, "tutoring": tutoring, "travel_time_min": float(travel),
    }


def default_student() -> dict:
    ref = load_models()[3]["typical"]
    d = dict(ref)
    d["past_failures"] = int(round(d["past_failures"]))
    return d


def student_report_md(student_id: str, student: dict, result: dict, plan: dict, tips: list[str]) -> str:
    """Downloadable Markdown report for one student."""
    lines = [f"# Student performance report — {student_id}", "",
             f"**Predicted final score:** {result['score']} / 100  ",
             f"**Predicted category:** {result['category']} (confidence {result['confidence']}%)", "",
             "## Student details", "", "| Factor | Value |", "|---|---|"]
    lines += [f"| {C.FEATURE_LABELS[f]} | {student[f]} |" for f in C.ALL_FEATURES]
    lines += ["", "## Improvement plan", "",
              f"Potential score if all steps are followed: **{plan['potential_score']}** "
              f"({plan['potential_category']})", ""]
    lines += [f"- {s['action']} → about **+{s['gain']} marks**" for s in plan["steps"]] or ["- No major changes needed"]
    lines += ["", "## Advice", ""] + [f"- {t}" for t in tips]
    return "\n".join(lines)
