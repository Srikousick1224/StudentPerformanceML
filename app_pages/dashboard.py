import altair as alt
import pandas as pd
import streamlit as st

from src import config as C
from src.ui import CAT_SCALE, category_bar, get_models, get_scored_data, score_histogram

get_models()
data = get_scored_data()

st.title("Class dashboard", icon=":material/dashboard:")
st.caption("Actual results and model predictions for every student. Use the filters in the sidebar.")

# ---------------------------------------------------------------- filters
with st.sidebar:
    st.markdown("**:material/filter_list: Filters**")
    gender = st.pills("Gender", C.CATEGORY_CHOICES["gender"], selection_mode="multi",
                      default=C.CATEGORY_CHOICES["gender"], key="dash_gender")
    residence = st.pills("Residence", C.CATEGORY_CHOICES["residence"], selection_mode="multi",
                         default=C.CATEGORY_CHOICES["residence"], key="dash_res")
    income = st.pills("Family income", C.CATEGORY_CHOICES["family_income"], selection_mode="multi",
                      default=C.CATEGORY_CHOICES["family_income"], key="dash_inc")
    att = st.slider("Attendance %", 0, 100, (0, 100), key="dash_att")

d = data[
    data.gender.isin(gender)
    & data.residence.isin(residence)
    & data.family_income.isin(income)
    & data.attendance_pct.fillna(-1).between(att[0] if att[0] > 0 else -1, att[1])
]
if d.empty:
    st.warning("No students match these filters. Widen the filters in the sidebar.", icon=":material/filter_alt_off:")
    st.stop()

# ---------------------------------------------------------------- KPIs
avg_all = data.actual_score.mean()
k = st.columns(5)
k[0].metric("Students", f"{len(d):,}", border=True, icon=":material/groups:")
filtered = len(d) < len(data)
k[1].metric("Average score", f"{d.actual_score.mean():.1f}",
            f"{d.actual_score.mean() - avg_all:+.1f} vs all" if filtered else None,
            border=True, icon=":material/grade:")
k[2].metric("Pass rate", f"{(d.actual_score >= C.PASS_MARK).mean() * 100:.1f}%", border=True,
            icon=":material/task_alt:")
k[3].metric("At Risk (actual)", int((d.actual_category == "At Risk").sum()), border=True,
            icon=":material/crisis_alert:")
k[4].metric("Model flags", int((d.predicted_category == "At Risk").sum()), border=True,
            icon=":material/notifications_active:", help="Students the model predicts as At Risk.")

# ---------------------------------------------------------------- charts row 1
c1, c2 = st.columns(2)
with c1:
    with st.container(border=True):
        st.markdown("**Students per category**")
        st.altair_chart(category_bar(d["actual_category"]), width="stretch")
with c2:
    with st.container(border=True):
        st.markdown("**Score distribution**")
        st.altair_chart(score_histogram(d, "actual_score"), width="stretch")

# ---------------------------------------------------------------- charts row 2
c3, c4 = st.columns(2)
with c3:
    with st.container(border=True):
        st.markdown("**Factor vs final score**")
        factor = st.selectbox("Factor", C.NUMERIC_FEATURES, index=C.NUMERIC_FEATURES.index("attendance_pct"),
                              format_func=C.FEATURE_LABELS.get, label_visibility="collapsed")
        sample = d.sample(min(len(d), 1500), random_state=1)
        scatter = alt.Chart(sample).mark_circle(size=28, opacity=0.6).encode(
            x=alt.X(f"{factor}:Q", title=C.FEATURE_LABELS[factor], scale=alt.Scale(zero=False)),
            y=alt.Y("actual_score:Q", title="Final score", scale=alt.Scale(zero=False)),
            color=alt.Color("actual_category:N", scale=CAT_SCALE, title="Category",
                            legend=alt.Legend(orient="bottom")),
            tooltip=[C.ID_COL, alt.Tooltip(f"{factor}:Q", title=C.FEATURE_LABELS[factor]),
                     alt.Tooltip("actual_score:Q", title="Score"), alt.Tooltip("actual_category:N", title="Category")],
        )
        trend = scatter.transform_regression(factor, "actual_score").mark_line(color="#0F172A", strokeDash=[6, 4])
        st.altair_chart((scatter + trend).properties(height=320), width="stretch")
with c4:
    with st.container(border=True):
        st.markdown("**Average score by group**")
        group = st.selectbox("Group", C.CATEGORICAL_FEATURES, index=C.CATEGORICAL_FEATURES.index("parental_education"),
                             format_func=C.FEATURE_LABELS.get, label_visibility="collapsed")
        g = d.groupby(group, as_index=False).agg(avg=("actual_score", "mean"), n=("actual_score", "size"))
        lo = float(int(g.avg.min() // 5 * 5) - 5)
        hi = float(g.avg.max() + 4)
        g["base"] = lo
        bar = alt.Chart(g).mark_bar(cornerRadiusEnd=5, color="#4F46E5", height=28).encode(
            y=alt.Y(f"{group}:N", sort=alt.EncodingSortField("avg", order="descending"), title=None),
            x=alt.X("base:Q", title="Average final score", scale=alt.Scale(domain=[lo, hi], zero=False)),
            x2=alt.X2("avg:Q"),
            tooltip=[alt.Tooltip(f"{group}:N", title=C.FEATURE_LABELS[group]),
                     alt.Tooltip("avg:Q", title="Average", format=".1f"), alt.Tooltip("n:Q", title="Students")],
        )
        labels = alt.Chart(g).mark_text(align="left", dx=4, fontWeight=600).encode(
            y=alt.Y(f"{group}:N", sort=alt.EncodingSortField("avg", order="descending")), x=alt.X("avg:Q"), text=alt.Text("avg:Q", format=".1f"))
        st.altair_chart((bar + labels).properties(height=320), width="stretch")

# ---------------------------------------------------------------- heatmap
with st.container(border=True):
    st.markdown("**Risk map: attendance × internal marks**")
    st.caption("Share of students who are At Risk in each attendance / internal-marks band "
               "(cells with fewer than 5 students are hidden).")
    hm = d.assign(
        att_band=pd.cut(d.attendance_pct, [0, 60, 70, 80, 90, 100], include_lowest=True,
                        labels=["<60", "60–70", "70–80", "80–90", "90+"]).astype(str),
        int_band=pd.cut(d.internal_marks, [0, 16, 22, 28, 34, 40], include_lowest=True,
                        labels=["<16", "16–22", "22–28", "28–34", "34+"]).astype(str),
        risk=(d.actual_category == "At Risk").astype(float),
    )
    hm = hm[(hm.att_band != "nan") & (hm.int_band != "nan")]
    agg = hm.groupby(["att_band", "int_band"], as_index=False).agg(risk=("risk", "mean"), n=("risk", "size"))
    agg = agg[agg.n >= 5]  # hide cells with too few students to be meaningful
    heat = alt.Chart(agg).mark_rect(cornerRadius=4).encode(
        x=alt.X("int_band:N", title="Internal marks (out of 40)", sort=["<16", "16–22", "22–28", "28–34", "34+"],
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("att_band:N", title="Attendance %", sort=["90+", "80–90", "70–80", "60–70", "<60"]),
        color=alt.Color("risk:Q", scale=alt.Scale(scheme="reds", domain=[0, 1]), title="At Risk",
                        legend=alt.Legend(format="%")),
        tooltip=[alt.Tooltip("att_band:N", title="Attendance"), alt.Tooltip("int_band:N", title="Internal marks"),
                 alt.Tooltip("risk:Q", title="At-Risk share", format=".0%"), alt.Tooltip("n:Q", title="Students")],
    )
    txt = heat.mark_text(fontWeight=600).encode(
        text=alt.Text("risk:Q", format=".0%"),
        color=alt.condition("datum.risk > 0.5", alt.value("white"), alt.value("#0F172A")))
    st.altair_chart((heat + txt).properties(height=260), width="stretch")

# ---------------------------------------------------------------- watch list
with st.container(border=True):
    st.markdown("**:material/notifications_active: Watch list — students needing attention**")
    view = st.segmented_control(
        "Show", ["Flagged by model", "Actually At Risk", "All students"], default="Flagged by model",
        required=True, label_visibility="collapsed")
    if view == "Flagged by model":
        w = d[d.predicted_category == "At Risk"]
    elif view == "Actually At Risk":
        w = d[d.actual_category == "At Risk"]
    else:
        w = d
    w = w.sort_values("risk_probability_pct", ascending=False)
    cols = [C.ID_COL, "risk_probability_pct", "predicted_score", "actual_score", "predicted_category",
            "attendance_pct", "internal_marks", "study_hours_per_week", "past_failures", "previous_gpa"]
    st.dataframe(
        w[cols], hide_index=True, height=360,
        column_config={
            C.ID_COL: st.column_config.TextColumn("Student"),
            "risk_probability_pct": st.column_config.ProgressColumn("Risk probability", format="%.0f%%",
                                                                    min_value=0, max_value=100, color="red"),
            "predicted_score": st.column_config.NumberColumn("Predicted", format="%.1f"),
            "actual_score": st.column_config.NumberColumn("Actual", format="%.1f"),
            "predicted_category": st.column_config.TextColumn("Predicted category"),
            "attendance_pct": st.column_config.ProgressColumn("Attendance", format="%.0f%%", min_value=0,
                                                              max_value=100),
            "internal_marks": st.column_config.NumberColumn("Internals /40", format="%.1f"),
            "study_hours_per_week": st.column_config.NumberColumn("Study h/wk", format="%.0f"),
            "past_failures": st.column_config.NumberColumn("Failures"),
            "previous_gpa": st.column_config.NumberColumn("Prev. GPA", format="%.2f"),
        },
    )
    with st.container(horizontal=True):
        st.caption(f"{len(w)} students · open **Student profile** to see the reasons and an improvement plan.")
        st.download_button("Download list", w[cols].to_csv(index=False), "watch_list.csv", "text/csv",
                           icon=":material/download:")
