"""Exploratory Data Analysis: saves charts and a text summary into reports/."""
import numpy as np
import pandas as pd

from src import config as C
from src.plotting import PRIMARY, ACCENT, plt, save, category_colors
from src.preprocess import load_data


def run_eda(df: pd.DataFrame | None = None) -> str:
    df = load_data() if df is None else df
    lines = [f"Rows: {len(df)}, Columns: {df.shape[1]}"]
    miss = df.isna().sum()[lambda s: s > 0]
    lines += ["\nMissing values per column:", miss.to_string() if len(miss) else "none"]
    lines += ["\nFinal score summary:", df[C.TARGET_REG].describe().round(2).to_string()]
    counts = df[C.TARGET_CLS].value_counts().reindex(C.CATEGORY_ORDER).fillna(0).astype(int)
    lines += ["\nPerformance category counts:", counts.to_string()]

    # 1. Score distribution with category bands
    plt.figure(figsize=(8, 4.2))
    plt.hist(df[C.TARGET_REG], bins=35, color=PRIMARY, edgecolor="white")
    for cat, thr in C.CATEGORY_THRESHOLDS.items():
        plt.axvline(thr, color=C.CATEGORY_COLORS[cat], ls="--", lw=1.2)
        plt.text(thr + 0.5, plt.ylim()[1] * 0.92, f"{cat} ≥{thr}", color=C.CATEGORY_COLORS[cat], fontsize=8)
    plt.xlabel("Final score"); plt.ylabel("Students")
    plt.title(f"Distribution of final scores (mean {df[C.TARGET_REG].mean():.1f})")
    save("01_score_distribution.png")

    # 2. Category counts
    plt.figure(figsize=(6.5, 4.2))
    bars = plt.bar(counts.index, counts.values, color=category_colors())
    for b, v in zip(bars, counts.values):
        plt.text(b.get_x() + b.get_width() / 2, v + 10, f"{v} ({v / len(df) * 100:.1f}%)", ha="center", fontsize=9)
    plt.ylabel("Students"); plt.title("Students per performance category"); plt.grid(axis="x", visible=False)
    save("02_category_counts.png")

    # 3. Correlation heatmap
    corr = df[C.NUMERIC_FEATURES + [C.TARGET_REG]].corr()
    labels = [C.FEATURE_LABELS.get(c, "Final score") for c in corr.columns]
    plt.figure(figsize=(8.5, 7))
    im = plt.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    plt.colorbar(im, fraction=0.046)
    plt.xticks(range(len(corr)), labels, rotation=55, ha="right", fontsize=8)
    plt.yticks(range(len(corr)), labels, fontsize=8)
    for i in range(len(corr)):
        for j in range(len(corr)):
            v = corr.iloc[i, j]
            plt.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                     color="white" if abs(v) > 0.6 else "#1E293B")
    plt.grid(False); plt.title("Correlation between numeric features")
    save("03_correlation_heatmap.png")
    target_corr = corr[C.TARGET_REG].drop(C.TARGET_REG).sort_values(ascending=False)
    lines += ["\nCorrelation of numeric features with final score:", target_corr.round(3).to_string()]

    # 4. Key scatter plots with trend line
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    for ax, col in zip(axes, ["attendance_pct", "internal_marks", "study_hours_per_week"]):
        d = df[[col, C.TARGET_REG]].dropna()
        ax.scatter(d[col], d[C.TARGET_REG], s=6, alpha=0.35, color=PRIMARY)
        m, b = np.polyfit(d[col], d[C.TARGET_REG], 1)
        xs = np.linspace(d[col].min(), d[col].max(), 50)
        ax.plot(xs, m * xs + b, color="#DC2626", lw=1.5)
        ax.set_xlabel(C.FEATURE_LABELS[col]); ax.set_ylabel("Final score")
        ax.set_title(f"{C.FEATURE_LABELS[col]} (r = {d.corr().iloc[0, 1]:.2f})")
    save("04_key_factors_scatter.png")

    # 5. Mean score by categorical factor
    fig, axes = plt.subplots(2, 4, figsize=(15, 7))
    for ax, col in zip(axes.ravel(), C.CATEGORICAL_FEATURES):
        means = df.groupby(col)[C.TARGET_REG].mean().sort_values()
        ax.barh(means.index.astype(str), means.values, color=ACCENT)
        ax.set_title(C.FEATURE_LABELS[col]); ax.set_xlim(55, means.max() + 5); ax.grid(axis="y", visible=False)
        for k, v in enumerate(means.values):
            ax.text(v + 0.3, k, f"{v:.1f}", va="center", fontsize=8)
    fig.suptitle("Average final score by group", fontweight="semibold")
    save("05_score_by_category_feature.png")
    lines.append("\nAverage score by group:")
    for col in C.CATEGORICAL_FEATURES:
        lines.append(f"  {col}: " + ", ".join(f"{k}={v:.1f}" for k, v in df.groupby(col)[C.TARGET_REG].mean().items()))

    # 6. Attendance bands vs risk
    bands = pd.cut(df["attendance_pct"], [0, 60, 75, 90, 100], labels=["<60%", "60–75%", "75–90%", "90%+"],
                   include_lowest=True)
    risk_rate = df.assign(band=bands).groupby("band", observed=True)[C.TARGET_CLS].apply(
        lambda s: (s == "At Risk").mean() * 100)
    plt.figure(figsize=(6.5, 4.2))
    bars = plt.bar(risk_rate.index.astype(str), risk_rate.values, color=C.CATEGORY_COLORS["At Risk"])
    for b, v in zip(bars, risk_rate.values):
        plt.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.1f}%", ha="center", fontsize=9)
    plt.xlabel("Attendance band"); plt.ylabel("% of students At Risk")
    plt.title("At-Risk rate by attendance"); plt.grid(axis="x", visible=False)
    save("06_risk_by_attendance.png")
    lines += ["\nAt-Risk % by attendance band:", risk_rate.round(1).to_string()]

    summary = "\n".join(lines)
    (C.REPORT_DIR / "eda_summary.txt").write_text(summary, encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(run_eda())
