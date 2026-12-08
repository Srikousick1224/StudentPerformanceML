import json

import altair as alt
import pandas as pd
import streamlit as st

from src import config as C
from src.ui import get_models, importance_chart, results_table

_, _, info, _ = get_models()

st.title("Model performance", icon=":material/model_training:")
st.caption(f"Trained {info['trained_at']} on {info['train_size']:,} students, tested on "
           f"{info['test_size']:,} unseen students, {info['cv_folds']}-fold cross-validation with grid search.")

k = st.columns([1.7, 1, 1])
k[0].metric("Best score model", info["best_regressor"], border=True, icon=":material/functions:")
k[1].metric("Test R²", f"{info['best_regressor_r2']:.3f}", border=True, icon=":material/show_chart:")
k[2].metric("Mean absolute error", f"{info['best_regressor_mae']:.2f} marks", border=True,
            icon=":material/straighten:")
k = st.columns([1.7, 1, 1])
k[0].metric("Best category model", info["best_classifier"], border=True, icon=":material/category:")
k[1].metric("Accuracy", f"{info['best_classifier_accuracy'] * 100:.1f}%", border=True, icon=":material/verified:")
k[2].metric("At-Risk recall", f"{info['best_classifier_at_risk_recall'] * 100:.0f}%", border=True,
            icon=":material/crisis_alert:")

reg = results_table("regression_results.csv")
cls = results_table("classification_results.csv")
imp = results_table("feature_importance.csv")

t1, t2, t3, t4 = st.tabs(["Score models (regression)", "Category models (classification)",
                          "Important factors", "Evaluation charts"])

with t1:
    c1, c2 = st.columns([3, 2])
    with c1:
        st.dataframe(reg, hide_index=True, column_config={
            "CV R2": st.column_config.ProgressColumn("CV R²", min_value=0, max_value=1, format="%.3f"),
            "Test R2": st.column_config.NumberColumn("Test R²", format="%.3f"),
            "Test MAE": st.column_config.NumberColumn(format="%.2f"),
            "Test RMSE": st.column_config.NumberColumn(format="%.2f"),
            "Best params": st.column_config.TextColumn(width="medium"),
        })
        st.caption("Models are ranked by cross-validated R² (more reliable than a single test split). "
                   "The top model is saved and used by the app.")
    with c2:
        with st.container(border=True):
            st.markdown("**Test R² by model**")
            st.altair_chart(alt.Chart(reg).mark_bar(cornerRadiusEnd=4).encode(
                y=alt.Y("Model:N", sort="-x", title=None),
                x=alt.X("Test R2:Q", scale=alt.Scale(domain=[0, 1]), title="R²"),
                color=alt.condition(alt.datum.Model == info["best_regressor"], alt.value("#4F46E5"),
                                    alt.value("#CBD5E1")),
                tooltip=["Model", alt.Tooltip("Test R2:Q", format=".3f"), alt.Tooltip("Test MAE:Q", format=".2f")],
            ).properties(height=260), width="stretch")

with t2:
    c1, c2 = st.columns([3, 2])
    with c1:
        st.dataframe(cls, hide_index=True, column_config={
            "CV F1 (macro)": st.column_config.ProgressColumn("CV F1 (macro)", min_value=0, max_value=1, format="%.3f"),
            "Test Accuracy": st.column_config.NumberColumn("Accuracy", format="%.3f"),
            "Precision (w)": st.column_config.NumberColumn(format="%.3f"),
            "Recall (w)": st.column_config.NumberColumn(format="%.3f"),
            "F1 (weighted)": st.column_config.NumberColumn(format="%.3f"),
            "F1 (macro)": st.column_config.NumberColumn(format="%.3f"),
            "At-Risk recall": st.column_config.ProgressColumn("At-Risk recall", min_value=0, max_value=1,
                                                              format="%.2f", color="red"),
        })
        st.caption("Ranked by macro F1, which treats all four categories equally — important because only "
                   "about 7% of students are At Risk. Balanced class weights let the model catch far more "
                   "At-Risk students.")
    with c2:
        with st.container(border=True):
            st.markdown("**Accuracy vs At-Risk recall**")
            long = cls.melt("Model", ["Test Accuracy", "At-Risk recall"], var_name="Metric", value_name="Value")
            st.altair_chart(alt.Chart(long).mark_bar(cornerRadiusEnd=3, height=10).encode(
                y=alt.Y("Model:N", title=None), yOffset="Metric:N",
                x=alt.X("Value:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%"), title=None),
                color=alt.Color("Metric:N", scale=alt.Scale(range=["#4F46E5", "#DC2626"]),
                                legend=alt.Legend(orient="bottom", title=None)),
                tooltip=["Model", "Metric", alt.Tooltip("Value:Q", format=".1%")],
            ).properties(height=280), width="stretch")
    rep = C.REPORT_DIR / "classification_report.txt"
    if rep.exists():
        with st.expander("Detailed classification report (best model)", icon=":material/article:"):
            st.code(rep.read_text(encoding="utf-8"), language=None)

with t3:
    c1, c2 = st.columns([3, 2])
    with c1:
        with st.container(border=True):
            st.markdown("**Permutation importance (best score model)**")
            st.altair_chart(importance_chart(imp), width="stretch")
    with c2:
        with st.container(border=True):
            st.markdown("**How to read this**")
            st.markdown(
                "Each factor is randomly shuffled on the test set and the drop in R² is measured. "
                "A big drop means the model relies heavily on that factor.\n\n"
                f"Top 5 factors: " + ", ".join(f"**{C.FEATURE_LABELS[f]}**" for f in info["top_features"]) + "."
            )

with t4:
    figs = sorted(C.FIG_DIR.glob("0[7-9]_*.png")) + sorted(C.FIG_DIR.glob("1[0-9]_*.png"))
    for i in range(0, len(figs), 2):
        cols = st.columns(2)
        for col, f in zip(cols, figs[i:i + 2]):
            col.image(str(f), caption=f.stem.split("_", 1)[1].replace("_", " ").capitalize())

with st.expander("Selected hyper-parameters", icon=":material/tune:"):
    st.json({"score model": {"name": info["best_regressor"], "params": json.loads(info["best_regressor_params"])
                             if info["best_regressor_params"] != "default" else "default"},
             "category model": {"name": info["best_classifier"], "params": json.loads(info["best_classifier_params"])
                                if info["best_classifier_params"] != "default" else "default"}})
