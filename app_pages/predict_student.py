import streamlit as st

from src import config as C
from src.predict import explain, improvement_plan, predict_one, suggestions
from src.ui import (category_badge, default_student, explanation_chart, gauge, get_models,
                    probability_bars, student_form, student_report_md)

get_models()

st.title("Predict a student", icon=":material/psychology:")
st.caption("Fill in the student's details. The prediction, the reasons behind it and an improvement plan "
           "appear below.")

EXAMPLES = {
    "Typical": {},
    "Struggling": dict(previous_gpa=5.2, internal_marks=17.0, attendance_pct=62.0, assignments_completed_pct=55.0,
                       study_hours_per_week=6.0, sleep_hours=5.5, past_failures=1, part_time_job="Yes",
                       internet_access="No", family_income="Low"),
    "High achiever": dict(previous_gpa=9.1, internal_marks=36.0, attendance_pct=95.0, assignments_completed_pct=98.0,
                          study_hours_per_week=22.0, sleep_hours=7.5, tutoring="Yes", parental_education="Graduate"),
}


def example_student(name: str) -> dict:
    return dict(default_student(), **EXAMPLES[name])


if "predict_student" not in st.session_state:
    st.session_state.predict_student = None
    # shareable demo link: ?example=struggling | typical | high_achiever
    q = st.query_params.get("example", "").replace("_", " ").capitalize()
    q = "High achiever" if q.lower() == "high achiever" else q
    if q in EXAMPLES:
        st.session_state.form_defaults = example_student(q)
        st.session_state.predict_student = example_student(q)

with st.expander("Load an example", icon=":material/auto_awesome:"):
    ex = st.segmented_control("Example student", list(EXAMPLES), default=None, key="example_pick")
    if ex:
        st.session_state.form_defaults = example_student(ex)
        st.caption(f"Form filled with the **{ex.lower()}** example — click *Predict performance*.")

defaults = st.session_state.get("form_defaults") or default_student()
submitted = student_form(defaults, key=f"form_{hash(str(defaults))}")
if submitted:
    st.session_state.predict_student = submitted

student = st.session_state.predict_student
if student is None:
    st.info("Enter the details above and click **Predict performance**.", icon=":material/arrow_upward:")
    st.stop()

# ------------------------------------------------------------------ result
res = predict_one(student)
plan = improvement_plan(student)
expl = explain(student)
tips = suggestions(student)

st.space("small")
st.subheader("Prediction", icon=":material/insights:")
left, mid, right = st.columns([1.1, 1.3, 1.6], border=True)
with left:
    st.markdown("**Predicted final score**")
    st.altair_chart(gauge(res["score"], res["score_category"]), width="content")
with mid:
    st.markdown("**Predicted category**")
    category_badge(res["category"])
    st.metric("Model confidence", f"{res['confidence']:.0f}%")
    st.metric("Chance of being At Risk", f"{res['probabilities']['At Risk']:.0f}%")
    if res["category"] != res["score_category"]:
        st.caption(f":material/info: The score model places this student in **{res['score_category']}**; "
                   "the student is near a category boundary.")
with right:
    st.markdown("**Probability of each category**")
    st.altair_chart(probability_bars(res["probabilities"]), width="stretch")

if res["category"] == "At Risk":
    st.error("This student is likely to fail without support. Share the improvement plan with the mentor.",
             icon=":material/crisis_alert:")
elif res["category"] == "Excellent":
    st.success("Excellent outlook — consider advanced or elective material.", icon=":material/workspace_premium:")

# ------------------------------------------------------------------ why
c1, c2 = st.columns([3, 2])
with c1:
    with st.container(border=True):
        st.markdown("**:material/manage_search: Why this prediction?**")
        st.caption("How much each factor raises or lowers this student's score compared with a typical student.")
        st.altair_chart(explanation_chart(expl), width="stretch")
    with st.container(border=True):
        st.markdown("**:material/tips_and_updates: Advice**")
        for t in tips:
            st.markdown(f"- {t}")
with c2:
    with st.container(border=True):
        st.markdown("**:material/trending_up: Improvement plan**")
        if plan["steps"]:
            with st.container(horizontal=True):
                st.metric("Now", f"{plan['current_score']:.1f}")
                st.metric("Potential", f"{plan['potential_score']:.1f}",
                          f"{plan['potential_score'] - plan['current_score']:+.1f} marks")
            for s in plan["steps"]:
                st.markdown(f"- {s['action']} &nbsp; :green-badge[+{s['gain']} marks]")
            if plan["potential_category"] != plan["current_category"]:
                st.caption(f"Following the plan could move the student from **{plan['current_category']}** "
                           f"to **{plan['potential_category']}**.")
        else:
            st.markdown("No major changes needed — the student's habits are already strong.")


# ------------------------------------------------------------------ what-if
@st.fragment
def what_if(student: dict):
    with st.container(border=True):
        st.markdown("**:material/tune: What-if simulator**")
        st.caption("Move the sliders to see how changes would affect the predicted score.")
        a, b, c, d = st.columns(4)
        att = a.slider("Attendance %", 0, 100, int(student["attendance_pct"]), key="wi_att")
        inte = b.slider("Internal marks", 0.0, 40.0, float(student["internal_marks"]), 0.5, key="wi_int")
        study = c.slider("Study h/week", 0, 50, int(student["study_hours_per_week"]), key="wi_study")
        assign = d.slider("Assignments %", 0, 100, int(student["assignments_completed_pct"]), key="wi_asg")
        changed = dict(student, attendance_pct=float(att), internal_marks=inte,
                       study_hours_per_week=float(study), assignments_completed_pct=float(assign))
        new = predict_one(changed)
        base = predict_one(student)
        k = st.columns(3)
        d_score = new["score"] - base["score"]
        d_risk = new["probabilities"]["At Risk"] - base["probabilities"]["At Risk"]
        k[0].metric("Simulated score", f"{new['score']:.1f}",
                    f"{d_score:+.1f} marks" if abs(d_score) >= 0.05 else None, border=True)
        k[1].metric("Simulated category", new["category"], border=True)
        k[2].metric("Chance of At Risk", f"{new['probabilities']['At Risk']:.0f}%",
                    f"{d_risk:+.0f} pts" if abs(d_risk) >= 0.5 else None, delta_color="inverse", border=True)


what_if(student)

st.download_button(
    "Download student report", student_report_md("New student", student, res, plan, tips),
    "student_report.md", "text/markdown", icon=":material/download:")
