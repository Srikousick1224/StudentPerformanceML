"""
Generate system-design diagrams (PNG) for the project report:
architecture, DFD level 0 / level 1, use-case, sequence, module (class) and ML-pipeline flowchart.

Run:  python -m src.diagrams
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

from src import config as C

INK = "#1E293B"
INDIGO = "#4F46E5"
INDIGO_BG = "#EEF2FF"
SKY_BG = "#E0F2FE"
GREEN_BG = "#DCFCE7"
AMBER_BG = "#FEF3C7"
ROSE_BG = "#FFE4E6"
GRAY_BG = "#F1F5F9"
FONT = "DejaVu Sans"


def _canvas(w=16, h=9, xmax=160, ymax=90, title=None):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    if title:
        ax.text(xmax / 2, ymax - 3, title, ha="center", va="top", fontsize=17, fontweight="bold",
                color=INK, family=FONT)
    return fig, ax


def _save(fig, name):
    fig.savefig(C.DIAGRAM_DIR / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, text, fc=INDIGO_BG, ec=INDIGO, fs=10.5, bold=False, radius=1.5, sub=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.2,rounding_size={radius}",
                                fc=fc, ec=ec, lw=1.6))
    if sub:
        ax.text(x + w / 2, y + h * 0.64, text, ha="center", va="center", fontsize=fs,
                fontweight="bold", color=INK, family=FONT)
        ax.text(x + w / 2, y + h * 0.3, sub, ha="center", va="center", fontsize=fs - 2,
                color="#475569", family=FONT, linespacing=1.3)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                fontweight="bold" if bold else "normal", color=INK, family=FONT, linespacing=1.35)
    return (x, y, w, h)


def arrow(ax, p1, p2, label=None, color=INK, style="-|>", ls="-", rad=0.0, fs=9, lpos=0.5, loff=(0, 1.2)):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=14, color=color, lw=1.4,
                        linestyle=ls, connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    if label:
        mx = p1[0] + (p2[0] - p1[0]) * lpos + loff[0]
        my = p1[1] + (p2[1] - p1[1]) * lpos + loff[1]
        ax.text(mx, my, label, ha="center", va="bottom", fontsize=fs, color="#334155", family=FONT,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))


def process(ax, cx, cy, r, num, text, fc=SKY_BG):
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec="#0284C7", lw=1.6))
    ax.text(cx, cy + r * 0.45, num, ha="center", va="center", fontsize=9, color="#0369A1",
            fontweight="bold", family=FONT)
    ax.text(cx, cy - r * 0.08, text, ha="center", va="center", fontsize=9.5, color=INK, family=FONT,
            linespacing=1.25)


def datastore(ax, x, y, w, h, code, text):
    ax.add_patch(Rectangle((x, y), w, h, fc=AMBER_BG, ec="none"))
    ax.plot([x, x + w], [y + h, y + h], color="#B45309", lw=1.6)
    ax.plot([x, x + w], [y, y], color="#B45309", lw=1.6)
    ax.plot([x + 7, x + 7], [y, y + h], color="#B45309", lw=1.2)
    ax.text(x + 3.5, y + h / 2, code, ha="center", va="center", fontsize=9.5, fontweight="bold",
            color="#92400E", family=FONT)
    ax.text(x + 7 + (w - 7) / 2, y + h / 2, text, ha="center", va="center", fontsize=9.5, color=INK,
            family=FONT)


def actor(ax, x, y, name, s=1.0):
    ax.add_patch(Circle((x, y + 6 * s), 1.6 * s, fc="white", ec=INK, lw=1.5))
    ax.plot([x, x], [y + 4.4 * s, y + 0.5 * s], color=INK, lw=1.5)
    ax.plot([x - 2.6 * s, x + 2.6 * s], [y + 3.2 * s, y + 3.2 * s], color=INK, lw=1.5)
    ax.plot([x, x - 2.2 * s], [y + 0.5 * s, y - 3 * s], color=INK, lw=1.5)
    ax.plot([x, x + 2.2 * s], [y + 0.5 * s, y - 3 * s], color=INK, lw=1.5)
    ax.text(x, y - 5 * s, name, ha="center", va="top", fontsize=10.5, fontweight="bold", color=INK,
            family=FONT)


# ------------------------------------------------------------------ 1 architecture
def architecture():
    fig, ax = _canvas(16, 9.5, 160, 96, title="System architecture")
    # layers
    layers = [(66, "Presentation layer", ROSE_BG), (40, "Application / ML layer", INDIGO_BG),
              (12, "Data layer", AMBER_BG)]
    for y, name, col in layers:
        ax.add_patch(FancyBboxPatch((3, y), 154, 20, boxstyle="round,pad=0.3,rounding_size=2",
                                    fc=col, ec="none", alpha=0.45))
        ax.text(5, y + 18.6, name, fontsize=10, color="#475569", fontweight="bold", va="top", family=FONT)

    # presentation
    actor(ax, 14, 72, "Teacher /\nAdmin", s=0.9)
    ui = [("Class\ndashboard", 30), ("Student\nprofile", 50), ("Predict a\nstudent", 70), ("Batch\nprediction", 90),
          ("Model\nperformance", 110), ("Data &\nretraining", 130)]
    for name, x in ui:
        box(ax, x, 69, 16, 10, name, fc="white", ec="#E11D48", fs=9.5)
    ax.text(88, 81.5, "Streamlit web application  (app.py + app_pages/)", ha="center", fontsize=10,
            color="#9F1239", family=FONT)
    arrow(ax, (19, 74), (29.5, 74), style="<|-|>")

    # application layer
    mods = [("preprocess.py", "clean · impute · encode\n· scale · split", 8),
            ("eda.py", "statistics &\nanalysis charts", 39),
            ("train.py", "12 models · grid search\n· 5-fold CV · select best", 70),
            ("predict.py", "predict · explain ·\nimprovement plan", 101),
            ("ui.py / diagrams.py", "charts · forms ·\nreport figures", 132)]
    for name, sub, x in mods:
        box(ax, x, 43, 25, 13, name, sub=sub, fc="white", ec=INDIGO, fs=10)
    for x1, x2 in [(33, 39), (64, 70), (95, 101)]:
        arrow(ax, (x1 + 0.4, 49.5), (x2 - 0.4, 49.5))
    arrow(ax, (113.5, 68.6), (113.5, 56.6), style="<|-|>")
    arrow(ax, (85, 68.6), (85, 56.6), style="<|-|>", color="#64748B")

    # data layer
    stores = [("students.csv", "student dataset\n(17 features + score)", 8),
              ("reports/", "metrics CSV · figures\n· EDA summary", 44),
              ("models/*.joblib", "best regressor &\nclassifier pipelines", 86),
              ("model_info.json", "metadata &\nreference profile", 125)]
    for name, sub, x in stores:
        box(ax, x, 15, 27, 12, name, sub=sub, fc="white", ec="#B45309", fs=10)
    arrow(ax, (20, 27.6), (20, 42.6), style="<|-|>")
    arrow(ax, (51, 42.6), (55, 27.6), label="write")
    arrow(ax, (76, 42.6), (66, 27.6), label="write")
    arrow(ax, (89, 42.6), (95, 27.6), label="save")
    arrow(ax, (108, 27.6), (110, 42.6), label="load", color="#64748B")
    arrow(ax, (138, 27.6), (138, 42.6), style="<|-|>")
    _save(fig, "01_system_architecture.png")


# ------------------------------------------------------------------ 2 DFD level 0
def dfd0():
    fig, ax = _canvas(16, 7, 160, 70, title="Data flow diagram — Level 0 (context diagram)")
    box(ax, 6, 27, 26, 14, "Teacher / Admin", fc=GRAY_BG, ec=INK, bold=True, fs=12, radius=0.3)
    box(ax, 128, 27, 26, 14, "College records\n(ERP / CSV)", fc=GRAY_BG, ec=INK, bold=True, fs=11, radius=0.3)
    process(ax, 80, 34, 17, "0", "Student Academic\nAchievement Prediction\n& Analysis System")
    arrow(ax, (32.4, 38), (63, 38), "student details,\nCSV upload, filters", loff=(0, 0.8))
    arrow(ax, (63, 30), (32.4, 30), "predicted score, category,\nreasons, plan, dashboards", loff=(0, -7.5))
    arrow(ax, (127.6, 34), (97.2, 34), "historical student data\n(features + final scores)", loff=(0, 0.8))
    _save(fig, "02_dfd_level0.png")


# ------------------------------------------------------------------ 3 DFD level 1
def dfd1():
    fig, ax = _canvas(16, 10, 160, 100, title="Data flow diagram — Level 1")
    box(ax, 4, 74, 22, 11, "Teacher /\nAdmin", fc=GRAY_BG, ec=INK, bold=True, radius=0.3)
    box(ax, 4, 12, 22, 11, "College\nrecords", fc=GRAY_BG, ec=INK, bold=True, radius=0.3)
    process(ax, 48, 79, 9.5, "1.0", "Input student\ndata")
    process(ax, 48, 17, 9.5, "2.0", "Pre-process\ndata")
    process(ax, 85, 17, 9.5, "3.0", "Train & evaluate\nmodels")
    process(ax, 85, 79, 9.5, "4.0", "Predict score\n& category")
    process(ax, 122, 79, 9.5, "5.0", "Explain &\nplan")
    process(ax, 15, 48, 9, "6.0", "Analytics\ndashboard")
    datastore(ax, 30, 46, 32, 7, "D1", "Student dataset")
    datastore(ax, 72, 46, 30, 7, "D2", "Trained models")
    datastore(ax, 132, 14, 26, 7, "D3", "Reports & charts")

    arrow(ax, (26.4, 80), (38.4, 80), "details / CSV", loff=(0, 0.6))
    arrow(ax, (26.4, 17.5), (38.4, 17.5), "raw data", loff=(0, 0.6))
    arrow(ax, (57.6, 79), (75.4, 79), "validated\nrecord", loff=(0, 0.6))
    arrow(ax, (46, 69.4), (46, 53.2), "save", lpos=0.5, loff=(-3.5, -1))
    arrow(ax, (46, 45.8), (46, 26.6), "records", loff=(-4.5, -1))
    arrow(ax, (57.6, 17), (75.4, 17), "clean\nfeatures", loff=(0, 0.6))
    arrow(ax, (85, 26.6), (85, 45.8), "best\nmodels", loff=(4, -2))
    arrow(ax, (85, 53.2), (85, 69.4), "load", loff=(3.5, -1))
    arrow(ax, (94.6, 79), (112.4, 79), "score,\nprobabilities", loff=(0, 0.6))
    arrow(ax, (94.4, 15), (131.6, 15), "metrics, figures", loff=(0, 0.6))
    arrow(ax, (29.6, 49.5), (24.2, 48.5), None)
    ax.text(27, 53, "all students", ha="center", fontsize=9, color="#334155", family=FONT)
    arrow(ax, (15, 57.2), (15, 73.6), "dashboards,\nAt-Risk list", loff=(-7.5, -3), color="#64748B")
    arrow(ax, (122, 88.6), (26.4, 84), "prediction, reasons,\nimprovement plan", rad=0.12, loff=(0, 3.4), lpos=0.5)
    _save(fig, "03_dfd_level1.png")


# ------------------------------------------------------------------ 4 use case
def use_case():
    fig, ax = _canvas(16, 10, 160, 100, title="Use-case diagram")
    ax.add_patch(FancyBboxPatch((40, 6), 82, 82, boxstyle="round,pad=0.4,rounding_size=2",
                                fc="#FAFAFF", ec=INDIGO, lw=1.6))
    ax.text(81, 85, "EduPredict system", ha="center", fontsize=12, fontweight="bold", color=INDIGO, family=FONT)
    actor(ax, 18, 56, "Teacher", s=1.3)
    actor(ax, 142, 56, "Admin", s=1.3)
    cases_t = ["View class dashboard", "Look up student profile", "Predict a single student",
               "Run what-if simulation", "Batch predict from CSV", "Download reports"]
    cases_a = ["View model performance", "Upload new dataset", "Retrain models"]
    ys = [77, 66, 55, 44, 33, 22]
    for y, c in zip(ys, cases_t):
        ax.add_patch(Ellipse((63, y), 34, 8, fc=SKY_BG, ec="#0284C7", lw=1.4))
        ax.text(63, y, c, ha="center", va="center", fontsize=10, family=FONT, color=INK)
        ax.plot([21.5, 46], [60, y], color="#64748B", lw=1)
    for y, c in zip([66, 44, 22], cases_a):
        ax.add_patch(Ellipse((103, y), 28, 8, fc=GREEN_BG, ec="#16A34A", lw=1.4))
        ax.text(103, y, c, ha="center", va="center", fontsize=9.5, family=FONT, color=INK)
        ax.plot([138.5, 117], [60, y], color="#64748B", lw=1)
    # include / extend
    arrow(ax, (63, 51), (63, 48), color="#7C3AED", ls="--")
    ax.text(65, 49.2, "«extend»", fontsize=8.5, color="#7C3AED", family=FONT)
    arrow(ax, (103, 26), (103, 40), color="#7C3AED", ls="--")
    ax.text(104.5, 32, "«include»\nvalidate data", fontsize=8.5, color="#7C3AED", family=FONT)
    ax.plot([131, 138.5], [10, 50], color="white", lw=0)  # spacing
    ax.text(142, 40, "(Admin also inherits\nall Teacher use cases)", ha="center", fontsize=8.5,
            color="#475569", family=FONT, style="italic")
    _save(fig, "04_use_case_diagram.png")


# ------------------------------------------------------------------ 5 sequence
def sequence():
    fig, ax = _canvas(16, 10, 160, 100, title="Sequence diagram — predicting a single student")
    parts = [("Teacher", 12), ("Web UI\n(predict page)", 42), ("predict.py", 72), ("Preprocessor\n(pipeline)", 102),
             ("Saved models", 132)]
    top, bottom = 84, 6
    for name, x in parts:
        if name == "Teacher":
            actor(ax, x, top - 1, "", s=0.8)
            ax.text(x, top - 7, name, ha="center", fontsize=10, fontweight="bold", family=FONT)
            start = top - 9
        else:
            box(ax, x - 11, top - 6, 22, 8, name, fc=INDIGO_BG, ec=INDIGO, fs=9.5, bold=True, radius=0.6)
            start = top - 6.4
        ax.plot([x, x], [start, bottom], color="#94A3B8", lw=1.2, ls=(0, (5, 4)))
    msgs = [
        (12, 42, 70, "1: enter details & click Predict", False),
        (42, 72, 63, "2: predict_one(student)", False),
        (72, 102, 56, "3: clean() + transform()", False),
        (102, 72, 50, "4: feature matrix", True),
        (72, 132, 44, "5: regressor.predict() / classifier.predict_proba()", False),
        (132, 72, 38, "6: score, probabilities", True),
        (42, 72, 31, "7: explain() + improvement_plan()", False),
        (72, 132, 25, "8: what-if re-predictions", False),
        (72, 42, 19, "9: result, reasons, plan", True),
        (42, 12, 12, "10: gauge, charts, advice, download", True),
    ]
    for x1, x2, y, label, ret in msgs:
        arrow(ax, (x1, y), (x2, y), label, ls="--" if ret else "-", color="#475569" if ret else INK,
              fs=8.8, loff=(0, 0.3))
    for x, y0, y1 in [(42, 10, 72), (72, 17, 65), (102, 48, 58), (132, 23, 46)]:
        ax.add_patch(Rectangle((x - 1, y0), 2, y1 - y0, fc="white", ec=INDIGO, lw=1.2, zorder=3))
    _save(fig, "05_sequence_diagram.png")


# ------------------------------------------------------------------ 6 module / class diagram
def modules():
    fig, ax = _canvas(16, 10, 160, 100, title="Module (class) diagram")

    def cls(x, y, w, name, attrs, methods, fc=INDIGO_BG, ec=INDIGO):
        line_h = 3.2
        h = 5 + line_h * (len(attrs) + len(methods)) + 2
        ax.add_patch(Rectangle((x, y - h), w, h, fc="white", ec=ec, lw=1.5))
        ax.add_patch(Rectangle((x, y - 5), w, 5, fc=fc, ec=ec, lw=1.5))
        ax.text(x + w / 2, y - 2.5, name, ha="center", va="center", fontsize=10.5, fontweight="bold",
                family=FONT, color=INK)
        yy = y - 7
        for a in attrs:
            ax.text(x + 1.2, yy, a, fontsize=8.6, family="DejaVu Sans Mono", color="#334155", va="center")
            yy -= line_h
        ax.plot([x, x + w], [yy + 1.5, yy + 1.5], color=ec, lw=1)
        yy -= 0.6
        for m in methods:
            ax.text(x + 1.2, yy, m, fontsize=8.6, family="DejaVu Sans Mono", color=INK, va="center")
            yy -= line_h
        return (x, y - h, w, h)

    cfg = cls(62, 92, 36, "config", ["DATA_PATH, MODEL_DIR", "NUMERIC_FEATURES", "CATEGORICAL_FEATURES",
                                     "CATEGORY_ORDER / COLORS"], ["score_to_category(score)"], fc=GRAY_BG, ec="#475569")
    pre = cls(4, 66, 42, "preprocess", ["NUMERIC_RANGES"], ["read_csv(path)", "load_data()", "validate_columns(df)",
                                                             "clean(df)", "build_preprocessor()", "split(df)",
                                                             "reference_profile(X)"])
    eda = cls(4, 24, 42, "eda", [], ["run_eda(df) -> summary"], fc=SKY_BG, ec="#0284C7")
    trn = cls(59, 58, 44, "train", ["REGRESSORS (6)", "CLASSIFIERS (6)"],
              ["train_regression(...)", "train_classification(...)", "feature_importance(...)",
               "run_training(df) -> meta"])
    prd = cls(114, 66, 42, "predict", ["ModelNotTrainedError"],
              ["load_models()", "predict(df)", "predict_one(student)", "explain(student)",
               "improvement_plan(student)", "suggestions(student)"])
    ui = cls(114, 24, 42, "ui  (Streamlit)", [], ["get_data() / get_scored_data()", "student_form(defaults)",
                                                   "gauge(), explanation_chart()", "student_report_md(...)"],
             fc=ROSE_BG, ec="#E11D48")
    app = cls(59, 22, 44, "app.py + app_pages/*", ["9 pages via st.navigation"], ["home, dashboard, profile, ...",
                                                                                     "predict, batch, retrain"],
              fc=ROSE_BG, ec="#E11D48")
    dep = "-|>"
    arrow(ax, (25, 66.2), (61.6, 84), style=dep, color="#64748B")
    arrow(ax, (81, 58.2), (81, 68.6), style=dep, color="#64748B")
    arrow(ax, (135, 66.2), (98.4, 84), style=dep, color="#64748B")
    arrow(ax, (58.6, 48), (46.4, 48), "uses", style=dep)
    arrow(ax, (25, 24.4), (25, 33), "uses", style=dep, loff=(3, -1))
    arrow(ax, (113.6, 45), (103.4, 45), "loads\nmodels", style=dep, loff=(0, -7.5))
    arrow(ax, (135, 24.4), (135, 36.4), "uses", style=dep, loff=(3, -1))
    arrow(ax, (103.4, 12), (113.6, 12), "uses", style=dep)
    arrow(ax, (81, 22.4), (81, 31.4), "retrain", style=dep, loff=(5, -2))
    ax.text(80, 1.5, "Arrows show 'depends on / uses'.  All modules live in src/; pages in app_pages/.",
            ha="center", fontsize=9, color="#475569", family=FONT, style="italic")
    _save(fig, "06_module_class_diagram.png")


# ------------------------------------------------------------------ 7 ML pipeline flowchart
def ml_pipeline():
    fig, ax = _canvas(16, 7.6, 160, 76, title="Machine-learning workflow")
    steps = [
        ("Collect data", "2,000 students\n17 features", AMBER_BG, "#B45309"),
        ("Pre-process", "clip · impute ·\none-hot · scale", SKY_BG, "#0284C7"),
        ("EDA", "distributions ·\ncorrelations", SKY_BG, "#0284C7"),
        ("Split 80 / 20", "stratified by\ncategory", INDIGO_BG, INDIGO),
        ("Train & tune", "12 models · grid\nsearch · 5-fold CV", INDIGO_BG, INDIGO),
        ("Evaluate", "R², MAE · accuracy,\nF1, At-Risk recall", GREEN_BG, "#16A34A"),
        ("Deploy", "save best models ·\nStreamlit app", ROSE_BG, "#E11D48"),
    ]
    w, gap, y = 19, 3.2, 38
    for i, (t, s, fc, ec) in enumerate(steps):
        x = 4 + i * (w + gap)
        box(ax, x, y, w, 16, t, sub=s, fc=fc, ec=ec, fs=10.5)
        if i:
            arrow(ax, (x - gap + 0.2, y + 8), (x - 0.2, y + 8))
    # two branches under train
    box(ax, 72, 10, 34, 14, "Task A · Regression", sub="final score 0–100\nLinear, Ridge, DT, RF, GB, SVR",
        fc="white", ec=INDIGO, fs=10)
    box(ax, 112, 10, 40, 14, "Task B · Classification", sub="At Risk / Average / Good / Excellent\n"
                                                             "Logistic, DT, RF, GB, SVM, KNN", fc="white", ec=INDIGO, fs=10)
    arrow(ax, (99, 37.6), (89, 24.4))
    arrow(ax, (101, 37.6), (130, 24.4))
    ax.text(30, 18, "Best model per task chosen by\ncross-validated score (R² / macro F1)", ha="center",
            fontsize=10, color="#334155", family=FONT, style="italic")
    _save(fig, "07_ml_workflow.png")


def run_all():
    architecture()
    dfd0()
    dfd1()
    use_case()
    sequence()
    modules()
    ml_pipeline()
    return sorted(p.name for p in C.DIAGRAM_DIR.glob("*.png"))


if __name__ == "__main__":
    print(run_all())
