import altair as alt
import pandas as pd
import streamlit as st

from src import config as C
from src.predict import explain, improvement_plan, predict_one, suggestions
from src.ui import (category_badge, explanation_chart, gauge, get_models, get_scored_data, probability_bars,
                    student_report_md)

get_models()
data = get_scored_data()

st.title("Student profile", icon=":material/person_search:")
st.caption("Look up any student to see their prediction, the reasons behind it and a personal improvement plan.")

order = data.sort_values("risk_probability_pct", ascending=False)[C.ID_COL].tolist()
sid = st.selectbox(
    "Student", order, index=0, key="profile_id", bind="query-params",
    format_func=lambda s: f"{s} · {data.loc[data[C.ID_COL] == s, 'predicted_category'].iloc[0]}",
    help="Sorted by risk — the students most likely to be At Risk come first.",
)
row = data[data[C.ID_COL] == sid].iloc[0]
student = {f: (row[f] if pd.notna(row[f]) else None) for f in C.ALL_FEATURES}
# fill any missing value with the typical value so the explanation is defined
typical = get_models()[3]["typical"]
student = {f: (v if v is not None else typical[f]) for f, v in student.items()}

res = predict_one(student)
plan = improvement_plan(student)
expl = explain(student)
tips = suggestions(student)

with st.container(horizontal=True, vertical_alignment="center"):
    st.subheader(f"{sid}", icon=":material/badge:")
    category_badge(res["category"])

a, b, c = st.columns([1.1, 1.4, 1.5], border=True)
with a:
    st.markdown("**Predicted score**")
    st.altair_chart(gauge(res["score"], res["score_category"]), width="content")
with b:
    st.metric("Actual final score", f"{row['actual_score']:.1f}",
              f"{row['actual_score'] - res['score']:+.1f} vs predicted", delta_color="off")
    st.metric("Actual category", row["actual_category"])
    st.metric("Chance of being At Risk", f"{res['probabilities']['At Risk']:.0f}%")
with c:
    st.markdown("**Category probabilities**")
    st.altair_chart(probability_bars(res["probabilities"]), width="stretch")

# ------------------------------------------------------------------ comparison with class
with st.container(border=True):
    st.markdown("**:material/compare_arrows: Compared with the class average**")
    feats = ["attendance_pct", "internal_marks", "assignments_completed_pct", "study_hours_per_week",
             "previous_gpa", "sleep_hours"]
    maxes = {"attendance_pct": 100, "internal_marks": 40, "assignments_completed_pct": 100,
             "study_hours_per_week": 40, "previous_gpa": 10, "sleep_hours": 10}
    rows = []
    for f in feats:
        rows.append({"Factor": C.FEATURE_LABELS[f], "Who": "This student", "Value": student[f],
                     "Scaled": min(student[f] / maxes[f], 1)})
        avg = data[f].mean()
        rows.append({"Factor": C.FEATURE_LABELS[f], "Who": "Class average", "Value": round(avg, 1),
                     "Scaled": min(avg / maxes[f], 1)})
    comp = pd.DataFrame(rows)
    chart = alt.Chart(comp).mark_bar(cornerRadiusEnd=4, height=12).encode(
        y=alt.Y("Factor:N", title=None, sort=[C.FEATURE_LABELS[f] for f in feats], axis=alt.Axis(labelLimit=220)),
        yOffset=alt.YOffset("Who:N", sort=["This student", "Class average"]),
        x=alt.X("Scaled:Q", axis=alt.Axis(format="%", tickCount=5), title="Share of maximum",
                scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Who:N", scale=alt.Scale(domain=["This student", "Class average"],
                                                 range=["#4F46E5", "#CBD5E1"]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Factor", "Who", alt.Tooltip("Value:Q", format=".1f")],
    ).properties(height=320)
    st.altair_chart(chart, width="stretch")

c1, c2 = st.columns([3, 2])
with c1:
    with st.container(border=True):
        st.markdown("**:material/manage_search: Why this prediction?**")
        st.altair_chart(explanation_chart(expl), width="stretch")
    with st.container(border=True):
        st.markdown("**:material/tips_and_updates: Advice**")
        for t in tips:
            st.markdown(f"- {t}")
with c2:
    with st.container(border=True):
        st.markdown("**:material/trending_up: Improvement plan**")
        if plan["steps"]:
            st.metric("Potential score", f"{plan['potential_score']:.1f}",
                      f"{plan['potential_score'] - plan['current_score']:+.1f} marks")
            for s in plan["steps"]:
                st.markdown(f"- {s['action']} &nbsp; :green-badge[+{s['gain']}]")
        else:
            st.markdown("No major changes needed.")

with st.expander("All recorded details", icon=":material/list_alt:"):
    st.table(pd.DataFrame({"Factor": [C.FEATURE_LABELS[f] for f in C.ALL_FEATURES],
                           "Value": [str(row[f]) if pd.notna(row[f]) else "missing (imputed)"
                                     for f in C.ALL_FEATURES]}).set_index("Factor"))

st.download_button("Download student report", student_report_md(sid, student, res, plan, tips),
                   f"{sid}_report.md", "text/markdown", icon=":material/download:")
