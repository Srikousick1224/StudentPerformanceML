import pandas as pd
import streamlit as st

from src import config as C
from src.predict import predict
from src.preprocess import read_csv, validate_columns
from src.ui import category_bar, get_data, get_models

get_models()

st.title("Batch prediction", icon=":material/upload_file:")
st.caption("Upload a CSV with one row per student. The final-score column is optional — include it to compare "
           "predictions with actual results.")

with st.container(border=True):
    st.markdown("**:material/description: Step 1 · Get the template**")
    st.caption("Columns: " + ", ".join(f"`{c}`" for c in [C.ID_COL] + C.ALL_FEATURES))
    sample = get_data()[[C.ID_COL] + C.ALL_FEATURES].head(25)
    with st.container(horizontal=True):
        st.download_button("Empty template", pd.DataFrame(columns=[C.ID_COL] + C.ALL_FEATURES).to_csv(index=False),
                           "template.csv", "text/csv", icon=":material/download:")
        st.download_button("Sample with 25 students", sample.to_csv(index=False), "sample_students.csv", "text/csv",
                           icon=":material/download:")
    with st.expander("Allowed values", icon=":material/rule:"):
        st.table(pd.DataFrame(
            [{"Column": k, "Allowed values": ", ".join(v)} for k, v in C.CATEGORY_CHOICES.items()]
            + [{"Column": k, "Allowed values": f"{lo} – {hi}"} for k, (lo, hi) in C.NUMERIC_RANGES.items()]
        ).set_index("Column"))

with st.container(border=True):
    st.markdown("**:material/upload: Step 2 · Upload your CSV**")
    up = st.file_uploader("Student CSV", type="csv", label_visibility="collapsed")

if up is None:
    st.stop()

try:
    raw = read_csv(up)
except Exception as e:  # noqa: BLE001 – show any parsing error to the user
    st.error(f"Could not read the file: {e}", icon=":material/error:")
    st.stop()

problems = validate_columns(raw)
if problems:
    for p in problems:
        st.error(p, icon=":material/error:")
    st.stop()
if raw.empty:
    st.warning("The file has no rows.", icon=":material/warning:")
    st.stop()

with st.spinner("Predicting…"):
    out = predict(raw)

st.subheader("Results", icon=":material/fact_check:")
missing_cells = int(raw[C.ALL_FEATURES].isna().sum().sum())
k = st.columns(4)
k[0].metric("Students", len(out), border=True, icon=":material/groups:")
k[1].metric("Average predicted score", f"{out.predicted_score.mean():.1f}", border=True, icon=":material/grade:")
k[2].metric("Predicted At Risk", int((out.predicted_category == "At Risk").sum()), border=True,
            icon=":material/crisis_alert:")
if "actual_category" in out:
    acc = (out.actual_category == out.predicted_category).mean() * 100
    k[3].metric("Matches actual category", f"{acc:.1f}%", border=True, icon=":material/verified:")
else:
    k[3].metric("Avg. confidence", f"{out.confidence_pct.mean():.0f}%", border=True, icon=":material/verified:")
if missing_cells:
    st.caption(f":material/info: {missing_cells} missing value(s) were filled automatically with typical values.")

c1, c2 = st.columns([2, 3])
with c1:
    with st.container(border=True):
        st.markdown("**Predicted categories**")
        st.altair_chart(category_bar(out.predicted_category), width="stretch")
with c2:
    with st.container(border=True):
        st.markdown("**Predictions**")
        only_risk = st.toggle("Show only predicted At Risk", key="batch_only_risk")
        view = out[out.predicted_category == "At Risk"] if only_risk else out
        lead = [c for c in [C.ID_COL, "predicted_score", "predicted_category", "risk_probability_pct",
                            "confidence_pct", "actual_score", "actual_category"] if c in view]
        st.dataframe(
            view[lead + [c for c in view.columns if c not in lead]], hide_index=True, height=330,
            column_config={
                "predicted_score": st.column_config.NumberColumn("Predicted score", format="%.1f"),
                "predicted_category": st.column_config.TextColumn("Predicted category"),
                "risk_probability_pct": st.column_config.ProgressColumn("Risk", format="%.0f%%", min_value=0,
                                                                        max_value=100, color="red"),
                "confidence_pct": st.column_config.NumberColumn("Confidence", format="%.0f%%"),
                "actual_score": st.column_config.NumberColumn("Actual score", format="%.1f"),
            },
        )

st.download_button("Download predictions", out.to_csv(index=False), "predictions.csv", "text/csv",
                   type="primary", icon=":material/download:")
