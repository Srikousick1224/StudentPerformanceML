import altair as alt
import pandas as pd
import streamlit as st

from src import config as C
from src.ui import CAT_SCALE, get_data

df = get_data()

st.title("Data insights", icon=":material/query_stats:")
st.caption("Exploratory data analysis (EDA): what the data says about student performance.")

k = st.columns(5)
k[0].metric("Rows", f"{len(df):,}", border=True)
k[1].metric("Input features", len(C.ALL_FEATURES), border=True)
k[2].metric("Missing values", int(df[C.ALL_FEATURES].isna().sum().sum()), border=True,
            help="Filled automatically during preprocessing (median / most frequent).")
k[3].metric("Mean score", f"{df[C.TARGET_REG].mean():.1f}", border=True)
k[4].metric("Std. deviation", f"{df[C.TARGET_REG].std():.1f}", border=True)

tab_corr, tab_dist, tab_groups, tab_quality, tab_figs = st.tabs(
    ["Correlations", "Distributions", "Group comparison", "Data quality", "Report figures"])

with tab_corr:
    corr = df[C.NUMERIC_FEATURES + [C.TARGET_REG]].corr()
    labels = {c: C.FEATURE_LABELS.get(c, "Final score") for c in corr.columns}
    long = corr.rename(index=labels, columns=labels).reset_index(names="A").melt("A", var_name="B", value_name="r")
    order = [labels[c] for c in corr.columns]
    heat = alt.Chart(long).mark_rect().encode(
        x=alt.X("B:N", sort=order, title=None, axis=alt.Axis(labelAngle=-40, labelOverlap=False, labelLimit=200)),
        y=alt.Y("A:N", sort=order, title=None, axis=alt.Axis(labelLimit=220)),
        color=alt.Color("r:Q", scale=alt.Scale(scheme="redblue", domain=[-1, 1], reverse=True), title="r"),
        tooltip=["A", "B", alt.Tooltip("r:Q", format=".2f")],
    )
    txt = heat.mark_text(fontSize=10).encode(
        text=alt.Text("r:Q", format=".2f"),
        color=alt.condition("abs(datum.r) > 0.6", alt.value("white"), alt.value("#0F172A")))
    c1, c2 = st.columns([3, 2])
    with c1:
        with st.container(border=True):
            st.markdown("**Correlation matrix**")
            st.altair_chart((heat + txt).properties(height=430), width="stretch")
    with c2:
        with st.container(border=True):
            st.markdown("**Correlation with final score**")
            tc = corr[C.TARGET_REG].drop(C.TARGET_REG).sort_values().reset_index()
            tc.columns = ["feature", "r"]
            tc["Factor"] = tc.feature.map(C.FEATURE_LABELS)
            bar = alt.Chart(tc).mark_bar(cornerRadiusEnd=4).encode(
                y=alt.Y("Factor:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)), x=alt.X("r:Q", title="Correlation (r)"),
                color=alt.condition("datum.r > 0", alt.value("#4F46E5"), alt.value("#DC2626")),
                tooltip=["Factor", alt.Tooltip("r:Q", format=".3f")])
            st.altair_chart(bar.properties(height=300), width="stretch")
            st.caption("Internal marks and previous GPA have the strongest positive link; past failures the "
                       "strongest negative link.")

with tab_dist:
    feat = st.selectbox("Feature", C.NUMERIC_FEATURES, index=C.NUMERIC_FEATURES.index("study_hours_per_week"),
                        format_func=C.FEATURE_LABELS.get)
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(f"**Distribution of {C.FEATURE_LABELS[feat].lower()}**")
            st.altair_chart(alt.Chart(df).mark_bar(color="#0EA5E9", cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
                            .encode(x=alt.X(f"{feat}:Q", bin=alt.Bin(maxbins=30), title=C.FEATURE_LABELS[feat]),
                                    y=alt.Y("count():Q", title="Students")).properties(height=300),
                            width="stretch")
    with c2:
        with st.container(border=True):
            st.markdown(f"**{C.FEATURE_LABELS[feat]} by category**")
            st.altair_chart(alt.Chart(df).mark_boxplot(extent="min-max", size=40).encode(
                x=alt.X(f"{C.TARGET_CLS}:N", sort=C.CATEGORY_ORDER, title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y(f"{feat}:Q", title=C.FEATURE_LABELS[feat]),
                color=alt.Color(f"{C.TARGET_CLS}:N", scale=CAT_SCALE, legend=None)).properties(height=300),
                width="stretch")

with tab_groups:
    grp = st.selectbox("Compare by", C.CATEGORICAL_FEATURES, format_func=C.FEATURE_LABELS.get, key="ins_grp")
    share = (df.groupby([grp, C.TARGET_CLS]).size() / df.groupby(grp).size()).rename("share").reset_index()
    with st.container(border=True):
        st.markdown(f"**Category mix by {C.FEATURE_LABELS[grp].lower()}**")
        st.altair_chart(alt.Chart(share).mark_bar().encode(
            y=alt.Y(f"{grp}:N", title=None),
            x=alt.X("share:Q", stack="normalize", axis=alt.Axis(format="%", tickCount=5), title="Share of students"),
            color=alt.Color(f"{C.TARGET_CLS}:N", scale=CAT_SCALE, sort=C.CATEGORY_ORDER, title="Category",
                            legend=alt.Legend(orient="bottom")),
            order=alt.Order("cat_order:Q"),
            tooltip=[grp, C.TARGET_CLS, alt.Tooltip("share:Q", format=".1%")],
        ).transform_calculate(
            cat_order=f"indexof({C.CATEGORY_ORDER}, datum.{C.TARGET_CLS})"
        ).properties(height=220), width="stretch")
    st.dataframe(df.groupby(grp)[C.TARGET_REG].agg(["count", "mean", "median", "std"]).round(2)
                 .rename(columns={"count": "Students", "mean": "Mean score", "median": "Median", "std": "Std"}))

with tab_quality:
    q = pd.DataFrame({
        "Column": C.ALL_FEATURES,
        "Type": ["numeric" if c in C.NUMERIC_FEATURES else "categorical" for c in C.ALL_FEATURES],
        "Missing": [int(df[c].isna().sum()) for c in C.ALL_FEATURES],
        "Unique values": [int(df[c].nunique()) for c in C.ALL_FEATURES],
        "Min / mode": [f"{df[c].min():.1f}" if c in C.NUMERIC_FEATURES else str(df[c].mode().iloc[0])
                       for c in C.ALL_FEATURES],
        "Max": [f"{df[c].max():.1f}" if c in C.NUMERIC_FEATURES else "" for c in C.ALL_FEATURES],
    })
    st.dataframe(q, hide_index=True, column_config={
        "Missing": st.column_config.ProgressColumn("Missing", min_value=0, max_value=len(df), format="%d")})
    st.caption("Preprocessing: values are clipped to valid ranges, numeric gaps filled with the median, "
               "categorical gaps with the most frequent value, categories one-hot encoded and numbers standardised.")

with tab_figs:
    figs = sorted(C.FIG_DIR.glob("0[1-6]_*.png"))
    if not figs:
        st.info("Run the pipeline to generate report figures.")
    for i in range(0, len(figs), 2):
        cols = st.columns(2)
        for col, f in zip(cols, figs[i:i + 2]):
            col.image(str(f), caption=f.stem.split("_", 1)[1].replace("_", " ").capitalize())
    summary = C.REPORT_DIR / "eda_summary.txt"
    if summary.exists():
        with st.expander("EDA text summary", icon=":material/article:"):
            st.code(summary.read_text(encoding="utf-8"), language=None)
