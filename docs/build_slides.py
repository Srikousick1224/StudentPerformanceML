"""
Build the project presentation (PowerPoint .pptx, 16:9) from the real project results.
Native (editable) charts, speaker notes on every slide for the viva.

Run:  python docs/build_slides.py          -> docs/Project_Presentation.pptx
"""
import json
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import config as C  # noqa: E402
from src.predict import improvement_plan, predict_one  # noqa: E402
from src.preprocess import load_data  # noqa: E402

OUT = ROOT / "docs" / "Project_Presentation.pptx"
FIG, DIA, SHOT = C.FIG_DIR, C.DIAGRAM_DIR, ROOT / "docs" / "screenshots"

# ---- palette (indigo academic, matches the web app)
NAVY = RGBColor(0x1E, 0x1B, 0x4B)      # dominant dark
INDIGO = RGBColor(0x4F, 0x46, 0xE5)    # primary
LAV = RGBColor(0xC7, 0xD2, 0xFE)       # light accent on dark
TINT = RGBColor(0xEE, 0xF2, 0xFF)      # card tint
CARD = RGBColor(0xF5, 0xF7, 0xFB)
INK = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x47, 0x55, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
RED = RGBColor(0xDC, 0x26, 0x26)
GREEN = RGBColor(0x16, 0xA3, 0x4A)
BLUE = RGBColor(0x3B, 0x82, 0xF6)
HEAD, BODY = "Calibri", "Calibri"

info = json.loads((C.MODEL_DIR / "model_info.json").read_text())
reg = pd.read_csv(C.REPORT_DIR / "regression_results.csv")
cls = pd.read_csv(C.REPORT_DIR / "classification_results.csv")
imp = pd.read_csv(C.REPORT_DIR / "feature_importance.csv")
df = load_data()

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = 13.333, 7.5
n_slide = {"n": 0}


# ------------------------------------------------------------------ helpers
def new_slide(dark=False):
    s = prs.slides.add_slide(BLANK)
    n_slide["n"] += 1
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY if dark else WHITE
    if not dark and n_slide["n"] > 1:
        tb = text(s, W - 1.2, H - 0.5, 0.8, 0.3, str(n_slide["n"]), 10, color=MUTED, align=PP_ALIGN.RIGHT)
        tb.name = "Slide number"
        text(s, 0.6, H - 0.5, 8, 0.3, "Student Academic Achievement Prediction System", 10, color=MUTED)
    return s


def text(s, x, y, w, h, content, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT, font=BODY,
         anchor=MSO_ANCHOR.TOP, italic=False, line_spacing=1.1):
    """content: str or list of paragraphs; a paragraph is str or list of (text, {bold,color,size}) runs."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0)
    tf.margin_top = tf.margin_bottom = Inches(0)
    tf.vertical_anchor = anchor
    paras = content if isinstance(content, list) else [content]
    for i, para in enumerate(paras):
        pg = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pg.alignment = align
        pg.line_spacing = line_spacing
        runs = para if isinstance(para, list) else [(para, {})]
        for t, opt in runs:
            r = pg.add_run()
            r.text = t
            f = r.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("size", size))
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", italic)
            f.color.rgb = opt.get("color", color)
    return tb


def bullets(s, x, y, w, h, items, size=16, color=INK, gap=8):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    for i, it in enumerate(items):
        pg = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pg.space_after = Pt(gap)
        pPr = pg._p.get_or_add_pPr()
        pPr.set("marL", str(Emu(Inches(0.28))))
        pPr.set("indent", str(-Emu(Inches(0.28))))
        bu = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
        pPr.append(bu)
        runs = it if isinstance(it, list) else [(it, {})]
        for t, opt in runs:
            r = pg.add_run()
            r.text = t
            r.font.name = BODY
            r.font.size = Pt(opt.get("size", size))
            r.font.bold = opt.get("bold", False)
            r.font.color.rgb = opt.get("color", color)
    return tb


def box(s, x, y, w, h, fill=CARD, line=None, radius=0.08, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line:
        sh.line.color.rgb = line
        sh.line.width = Pt(1.25)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def badge(s, x, y, d, label, fill=INDIGO, color=WHITE, size=16):
    c = box(s, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pg = tf.paragraphs[0]
    pg.alignment = PP_ALIGN.CENTER
    r = pg.add_run()
    r.text = label
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = HEAD
    r.font.color.rgb = color
    return c


def title(s, t, sub=None, dark=False):
    text(s, 0.6, 0.45, W - 1.2, 0.8, t, 34, bold=True, color=WHITE if dark else NAVY, font=HEAD)
    if sub:
        text(s, 0.6, 1.2, W - 1.2, 0.5, sub, 16, color=LAV if dark else MUTED)


def picture(s, path, x, y, w=None, h=None):
    path = Path(path)
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return s.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


def crop_img(path, box_px, name):
    from PIL import Image
    tmp = ROOT / "docs" / "_tmp"
    tmp.mkdir(exist_ok=True)
    im = Image.open(path)
    l, t, r, b = box_px
    im = im.crop((l, t, r or im.width, b or im.height))
    out = tmp / name
    im.save(out)
    return out


def stat(s, x, y, w, value, label, color=INDIGO, vsize=44):
    text(s, x, y, w, 0.8, value, vsize, bold=True, color=color, font=HEAD)
    text(s, x, y + 0.85, w, 0.6, label, 13, color=MUTED)


def style_chart(chart, colors=None, legend=False, number_format='0.00', label_size=11):
    chart.font.size = Pt(11)
    chart.font.name = BODY
    chart.font.color.rgb = MUTED
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(12)
    plot = chart.plots[0]
    plot.gap_width = 60
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = number_format
    dl.number_format_is_linked = False
    dl.font.size = Pt(label_size)
    dl.font.bold = True
    dl.font.color.rgb = INK
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(11)
    ca = chart.category_axis
    ca.format.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    ca.tick_labels.font.size = Pt(12)
    ca.tick_labels.font.color.rgb = INK
    for ser in plot.series:
        ser.invert_if_negative = False
    if colors:
        for ser, col in zip(plot.series, colors):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col


# ------------------------------------------------------------------ slides
def s_title():
    s = new_slide(dark=True)
    badge(s, 0.75, 0.8, 0.9, "ML", fill=INDIGO, size=22)
    text(s, 0.75, 2.0, 11.5, 2.2,
         "Machine Learning Based Student Academic Achievement Prediction and Performance Analysis System",
         40, bold=True, color=WHITE, font=HEAD, line_spacing=1.0)
    text(s, 0.75, 4.35, 11, 0.5, "Predict who needs help — before the final exam", 20, color=LAV, italic=True)
    text(s, 0.75, 5.5, 7, 1.2, [[("[Your Name]", {"bold": True, "color": WHITE, "size": 18}),
                                 ("   ·   [Register Number]", {"color": LAV, "size": 16})],
                                [("Guide: [Guide Name]  ·  [Department], [College Name]", {"color": LAV, "size": 15})]])
    s.notes_slide.notes_text_frame.text = (
        "Good morning. My project is a machine-learning system that predicts each student's final result before the "
        "exam, explains the reasons, and suggests what would help most.")


def s_problem():
    s = new_slide()
    title(s, "The problem: help arrives too late", "Weak students are usually identified only after final results")
    risk = (df[C.TARGET_CLS] == "At Risk").mean() * 100
    cards = [("1", "Reactive", "Struggling students are discovered only after results are published — no time left to act."),
             ("2", "Manual", "Teachers cannot analyse hundreds of students across 17 factors by hand."),
             ("3", "No reasons", "Marks show *what* happened, not *why* — or what would change the outcome.")]
    for i, (n, h, t) in enumerate(cards):
        x = 0.6 + i * 4.1
        box(s, x, 2.0, 3.8, 3.0, fill=CARD)
        badge(s, x + 0.35, 2.35, 0.6, n)
        text(s, x + 0.35, 3.15, 3.2, 0.5, h, 22, bold=True, color=NAVY)
        text(s, x + 0.35, 3.75, 3.15, 1.2, t.replace("*", ""), 15, color=MUTED)
    box(s, 0.6, 5.35, 12.1, 1.15, fill=TINT)
    text(s, 0.95, 5.55, 11.5, 0.8, [[(f"{risk:.0f}% ", {"bold": True, "color": RED, "size": 28}),
                                      ("of students in our data are At Risk — a small group the system must find early.",
                                       {"size": 18, "color": INK})]],
         anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = ("Three problems: it's reactive, it's manual, and marks alone don't explain "
                                           "why. At-Risk students are a small group, which makes them hard to detect.")


def s_objectives():
    s = new_slide()
    title(s, "Objectives")
    objs = ["Build a dataset of academic, behavioural and background attributes",
            "Clean and pre-process the data for machine learning",
            "Find the factors that drive performance (EDA)",
            "Predict the final score and the performance category",
            "Compare 12 algorithms with tuning and cross-validation",
            "Explain every prediction and plan improvements",
            "Deliver an easy web application for teachers"]
    for i, o in enumerate(objs):
        col, row = i % 2, i // 2
        x, y = 0.6 + col * 6.15, 1.55 + row * 1.35
        box(s, x, y, 5.9, 1.1, fill=CARD)
        badge(s, x + 0.25, y + 0.22, 0.66, str(i + 1), size=18)
        text(s, x + 1.15, y, 4.55, 1.1, o, 17, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = "These seven objectives guided every phase of the project."


def s_lit():
    s = new_slide()
    title(s, "Literature survey and research gap", "What earlier work did — and what it left open")
    rows = [("Cortez & Silva, 2008", "DT, RF, NN, SVM", "Earlier grades dominate prediction"),
            ("Romero & Ventura, 2010", "EDM survey", "Performance prediction is a core EDM task"),
            ("Baker & Yacef, 2009", "EDM review", "Models must give actionable insight"),
            ("Kotsiantis et al., 2004", "NB, DT, NN", "Early prediction is feasible"),
            ("Shahiri et al., 2015", "Systematic review", "CGPA & internal marks are key attributes")]
    tbl = s.shapes.add_table(len(rows) + 1, 3, Inches(0.6), Inches(1.85), Inches(7.4), Inches(3.9)).table
    for j, (h, w) in enumerate(zip(["Study", "Methods", "Key finding"], [2.4, 1.9, 3.1])):
        tbl.columns[j].width = Inches(w)
        c = tbl.cell(0, j)
        c.text = h
        c.fill.solid(); c.fill.fore_color.rgb = INDIGO
        for r in c.text_frame.paragraphs[0].runs:
            r.font.bold = True; r.font.size = Pt(14); r.font.color.rgb = WHITE; r.font.name = BODY
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.text = v
            c.fill.solid(); c.fill.fore_color.rgb = CARD if i % 2 else WHITE
            for r in c.text_frame.paragraphs[0].runs:
                r.font.size = Pt(13); r.font.color.rgb = INK; r.font.name = BODY
    text(s, 8.5, 1.85, 4.3, 0.5, "Gaps this project fills", 20, bold=True, color=NAVY)
    gaps = [("Recall of At-Risk students", "not just overall accuracy"),
            ("Explain each prediction", "in marks teachers understand"),
            ("A usable application", "batch prediction + retraining")]
    for i, (a, b) in enumerate(gaps):
        y = 2.5 + i * 1.12
        box(s, 8.5, y, 4.25, 0.95, fill=TINT)
        badge(s, 8.7, y + 0.2, 0.55, "✓", fill=GREEN, size=16)
        text(s, 9.45, y + 0.12, 3.2, 0.4, a, 15, bold=True, color=INK)
        text(s, 9.45, y + 0.5, 3.2, 0.4, b, 13, color=MUTED)
    s.notes_slide.notes_text_frame.text = ("Earlier studies mostly compared algorithms on accuracy. We focus on "
                                           "catching At-Risk students, explaining predictions and delivering a real tool.")


def s_existing_proposed():
    s = new_slide()
    title(s, "Existing system vs proposed system")
    for i, (head, fill, col, items) in enumerate([
        ("Existing system", CARD, MUTED, ["Problems found after results", "Manual spreadsheet analysis",
                                          "Marks only — no other factors", "No prediction, no reasons",
                                          "No personalised guidance"]),
        ("Proposed system", TINT, INDIGO, ["Early warning before the exam", "Automatic analysis of 2,000+ students",
                                           "17 academic, habit & background factors",
                                           f"{info['best_classifier_at_risk_recall'] * 100:.0f}% of At-Risk students caught",
                                           "Reasons + quantified improvement plan"])]):
        x = 0.6 + i * 6.25
        box(s, x, 1.6, 5.85, 5.0, fill=fill)
        text(s, x + 0.45, 1.9, 5, 0.6, head, 24, bold=True, color=col)
        bullets(s, x + 0.45, 2.75, 5.0, 3.6, items, 18, gap=12)
    s.notes_slide.notes_text_frame.text = "The proposed system is proactive, automatic, multi-factor and explainable."


def s_architecture():
    s = new_slide()
    title(s, "System architecture", "Three layers: web app · ML modules · data")
    picture(s, DIA / "01_system_architecture.png", 1.45, 1.65, h=5.3)
    s.notes_slide.notes_text_frame.text = ("The presentation layer is a 9-page Streamlit app. The ML layer has separate "
                                           "modules for preprocessing, EDA, training and prediction. The data layer "
                                           "stores the dataset, trained pipelines and reports.")


def s_dataset():
    s = new_slide()
    title(s, "Dataset: 2,000 students, 17 attributes")
    stat(s, 0.6, 1.6, 3.2, f"{len(df):,}", "student records")
    stat(s, 0.6, 3.1, 3.2, "17", "input attributes")
    stat(s, 0.6, 4.6, 3.2, "2", "targets: score + category")
    groups = [("Academic", "Previous GPA · past failures · attendance · internal marks · assignments"),
              ("Habits", "Study hours · sleep · extracurricular · part-time job · tutoring · travel time"),
              ("Family", "Parental education · family income · internet access"),
              ("Demographic", "Gender · age · residence")]
    for i, (g, t) in enumerate(groups):
        y = 1.6 + i * 1.18
        box(s, 4.2, y, 8.5, 1.0, fill=CARD)
        text(s, 4.5, y, 2.1, 1.0, g, 18, bold=True, color=INDIGO, anchor=MSO_ANCHOR.MIDDLE)
        text(s, 6.6, y, 5.9, 1.0, t, 15, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    cats = [("Excellent ≥ 85", GREEN), ("Good 70–84", BLUE), ("Average 50–69", AMBER), ("At Risk < 50", RED)]
    for i, (c, col) in enumerate(cats):
        x = 4.2 + i * 2.15
        box(s, x, 6.4, 2.0, 0.5, fill=col, radius=0.3)
        text(s, x, 6.4, 2.0, 0.5, c, 13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = ("The dataset is synthetic but built with realistic relationships, with 2% "
                                           "missing values. Real college data can replace it with the same columns.")


def s_preprocess():
    s = new_slide()
    title(s, "Pre-processing pipeline", "Learned on training data only — the same steps run at prediction time")
    steps = [("Validate", "clip to valid ranges"), ("Impute", "median / most frequent"),
             ("Encode", "one-hot categories"), ("Scale", "standardise numbers"), ("Split", "80 / 20, stratified")]
    for i, (h, t) in enumerate(steps):
        x = 0.6 + i * 2.5
        box(s, x, 2.3, 2.2, 2.2, fill=TINT)
        badge(s, x + 0.75, 2.55, 0.7, str(i + 1), size=18)
        text(s, x, 3.45, 2.2, 0.45, h, 19, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        text(s, x + 0.1, 3.95, 2.0, 0.5, t, 13, color=MUTED, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.23), Inches(3.25), Inches(0.24), Inches(0.3))
            a.fill.solid(); a.fill.fore_color.rgb = INDIGO; a.line.fill.background()
    box(s, 0.6, 5.1, 12.1, 1.3, fill=CARD)
    text(s, 0.95, 5.1, 11.5, 1.3, [[("No data leakage: ", {"bold": True, "color": INDIGO}),
                                     ("all steps live inside one scikit-learn Pipeline, fitted only on the 1,600 training "
                                      "students and reused unchanged for the 400 test students and every new prediction.",
                                      {})]], 16, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = ("Validation, imputation, one-hot encoding and scaling are inside one pipeline "
                                           "so the model never sees test data during training.")


def s_eda():
    s = new_slide()
    title(s, "What the data says", "Exploratory data analysis")
    corr = df[C.NUMERIC_FEATURES + [C.TARGET_REG]].corr()[C.TARGET_REG].drop(C.TARGET_REG).sort_values()
    cd = CategoryChartData()
    cd.categories = [C.FEATURE_LABELS[f] for f in corr.index]
    cd.add_series("Correlation with final score", [round(v, 2) for v in corr.values])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.6), Inches(6.9), Inches(5.3), cd)
    ch = gf.chart
    style_chart(ch, [INDIGO])
    ch.has_title = True
    ch.chart_title.text_frame.text = "Correlation with final score (r)"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    for idx, v in enumerate(corr.values):
        pt = ch.plots[0].series[0].points[idx]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = RED if v < 0 else INDIGO
    # per-point formatting re-enables "invert if negative" in PowerPoint; switch it off on every point
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
    for dpt in ch.plots[0].series[0]._element.findall(f"{ns}dPt"):
        if dpt.find(f"{ns}invertIfNegative") is None:
            inv = dpt.makeelement(f"{ns}invertIfNegative", {"val": "0"})
            dpt.find(f"{ns}idx").addnext(inv)
    bands = pd.cut(df["attendance_pct"], [0, 60, 90, 100], labels=["lo", "mid", "hi"], include_lowest=True)
    rr = df.assign(b=bands).groupby("b", observed=True)[C.TARGET_CLS].apply(lambda x: (x == "At Risk").mean() * 100)
    box(s, 7.8, 1.6, 4.95, 1.6, fill=TINT)
    stat(s, 8.1, 1.75, 4.5, f"r = {corr['internal_marks']:.2f}", "internal marks — the strongest link to the final score", vsize=34)
    box(s, 7.8, 3.45, 4.95, 1.6, fill=RGBColor(0xFE, 0xE2, 0xE2))
    stat(s, 8.1, 3.6, 4.5, f"{rr['lo']:.0f}% vs {rr['hi']:.0f}%", "At Risk with attendance < 60% vs ≥ 90%",
         color=RED, vsize=34)
    box(s, 7.8, 5.3, 4.95, 1.6, fill=CARD)
    stat(s, 8.1, 5.45, 4.5, f"r = {corr['past_failures']:.2f}", "past failures — the strongest negative factor",
         color=NAVY, vsize=34)
    s.notes_slide.notes_text_frame.text = ("Internal marks and previous GPA correlate about 0.77 with the final score. "
                                           "Low attendance multiplies the risk of failing.")


def s_models():
    s = new_slide()
    title(s, "Models and training", "12 models · grid search · 5-fold cross-validation")
    for i, (head, items, metric) in enumerate([
        ("Task A — Final score (regression)", ["Linear Regression", "Ridge Regression", "Decision Tree",
                                                "Random Forest", "Gradient Boosting", "Support Vector Regression"],
         "Ranked by cross-validated R²"),
        ("Task B — Category (classification)", ["Logistic Regression", "Decision Tree", "Random Forest",
                                                 "Gradient Boosting", "Support Vector Machine", "K-Nearest Neighbours"],
         "Ranked by cross-validated macro F1")]):
        x = 0.6 + i * 6.25
        box(s, x, 1.65, 5.85, 4.1, fill=CARD)
        text(s, x + 0.4, 1.9, 5.2, 0.5, head, 20, bold=True, color=NAVY)
        for k, it in enumerate(items):
            col, row = k % 2, k // 2
            bx, by = x + 0.4 + col * 2.6, 2.6 + row * 0.95
            box(s, bx, by, 2.45, 0.75, fill=WHITE, line=LAV)
            text(s, bx, by, 2.45, 0.75, it, 14, color=INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.4, 5.3, 5.2, 0.4, metric, 13, italic=True, color=MUTED)
    box(s, 0.6, 6.0, 12.1, 0.8, fill=TINT)
    text(s, 0.95, 6.0, 11.5, 0.8, [[("Class imbalance handled: ", {"bold": True, "color": INDIGO}),
                                     ("class_weight = \"balanced\" is part of the search, so the rare At-Risk class "
                                      "is not ignored.", {})]], 16, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = ("Each model is tuned with GridSearchCV. Classifiers are ranked by macro F1 so "
                                           "that all four categories count equally.")


def s_reg_results():
    s = new_slide()
    title(s, f"Score prediction: {info['best_regressor']} wins", "Test R² on 400 unseen students")
    r = reg.sort_values("Test R2")
    cd = CategoryChartData()
    cd.categories = list(r["Model"])
    cd.add_series("Test R²", [round(v, 3) for v in r["Test R2"]])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.65), Inches(7.6), Inches(5.2), cd).chart
    style_chart(ch, [LAV], number_format="0.000")
    ch.value_axis.maximum_scale = 1.0
    ch.value_axis.minimum_scale = 0.0
    pts = ch.plots[0].series[0].points
    pts[len(r) - 1].format.fill.solid()
    pts[len(r) - 1].format.fill.fore_color.rgb = INDIGO
    stat(s, 8.6, 1.8, 4.2, f"{info['best_regressor_r2']:.2f}", "R² — explains 86% of score variation")
    stat(s, 8.6, 3.5, 4.2, f"±{info['best_regressor_mae']:.1f}", "marks average error (MAE)")
    stat(s, 8.6, 5.2, 4.2, f"{info['best_regressor_cv_r2']:.3f}", "cross-validated R² — stable, no over-fitting",
         color=NAVY)
    s.notes_slide.notes_text_frame.text = ("Linear models win because the relationships are mostly linear. A single "
                                           "decision tree over-fits. Average error is about 3.3 marks.")


def s_cls_results():
    s = new_slide()
    title(s, "Category prediction: catching At-Risk students", "Accuracy vs At-Risk recall on 400 unseen students")
    c = cls.copy()
    cd = CategoryChartData()
    cd.categories = list(c["Model"])
    cd.add_series("Accuracy", [round(v, 2) for v in c["Test Accuracy"]])
    cd.add_series("At-Risk recall", [round(v, 2) for v in c["At-Risk recall"]])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.65), Inches(8.2), Inches(5.2), cd).chart
    style_chart(ch, [INDIGO, RED], legend=True, number_format="0%", label_size=10)
    ch.value_axis.maximum_scale = 1.1
    ch.value_axis.minimum_scale = 0
    ch.value_axis.tick_labels.number_format = "0%"
    ch.value_axis.tick_labels.number_format_is_linked = False
    ch.category_axis.tick_labels.font.size = Pt(11)
    box(s, 9.05, 1.75, 3.75, 5.0, fill=TINT)
    text(s, 9.35, 1.95, 3.2, 0.5, info["best_classifier"], 18, bold=True, color=NAVY)
    text(s, 9.35, 2.4, 3.2, 0.4, "with balanced class weights", 13, color=MUTED, italic=True)
    stat(s, 9.35, 3.0, 3.2, f"{info['best_classifier_at_risk_recall'] * 100:.0f}%", "of At-Risk students caught", color=RED)
    stat(s, 9.35, 4.6, 3.2, f"{info['best_classifier_accuracy'] * 100:.1f}%", "overall accuracy")
    s.notes_slide.notes_text_frame.text = ("Some models have higher accuracy but miss many At-Risk students — KNN catches "
                                           "only about a third. For early warning, a missed student costs more than a "
                                           "false alarm, so we chose the model with the best macro F1 and recall.")


def s_explain():
    s = new_slide()
    title(s, "Explain the prediction, then plan the fix", "Case study: a struggling student")
    st = dict(gender="Male", age=20, residence="Rural", parental_education="School", family_income="Low",
              internet_access="No", previous_gpa=5.2, past_failures=1, attendance_pct=62.0, internal_marks=17.0,
              assignments_completed_pct=55.0, study_hours_per_week=6.0, sleep_hours=5.5, extracurricular="No",
              part_time_job="Yes", tutoring="No", travel_time_min=37.0)
    r = predict_one(st)
    plan = improvement_plan(st)
    box(s, 0.6, 1.65, 3.6, 5.2, fill=CARD)
    text(s, 0.9, 1.9, 3.1, 0.4, "Prediction", 16, bold=True, color=MUTED)
    text(s, 0.9, 2.3, 3.1, 0.9, f"{r['score']:.1f}", 54, bold=True, color=RED, font=HEAD)
    text(s, 0.9, 3.3, 3.1, 0.4, f"{r['category']} · {r['probabilities']['At Risk']:.0f}% risk", 15, bold=True, color=RED)
    text(s, 0.9, 4.05, 3.1, 0.4, "Potential with plan", 16, bold=True, color=MUTED)
    text(s, 0.9, 4.45, 3.1, 0.9, f"{plan['potential_score']:.1f}", 54, bold=True, color=GREEN, font=HEAD)
    text(s, 0.9, 5.45, 3.1, 0.8, f"{plan['potential_category']} — +{plan['potential_score'] - plan['current_score']:.1f} marks",
         15, bold=True, color=GREEN)
    steps = plan["steps"][::-1]
    cd = CategoryChartData()
    short = {"attendance_pct": "Attendance 62% → 85%", "internal_marks": "Internal marks 17 → 23",
             "study_hours_per_week": "Study 6 → 15 h/week", "assignments_completed_pct": "Assignments 55% → 90%",
             "part_time_job": "Pause part-time job", "tutoring": "Join tutoring", "sleep_hours": "Sleep 5.5 → 7.5 h"}
    cd.categories = [short.get(x["feature"], x["feature"]) for x in steps]
    cd.add_series("Predicted gain (marks)", [x["gain"] for x in steps])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(4.6), Inches(1.65), Inches(8.2), Inches(5.2), cd).chart
    style_chart(ch, [GREEN], number_format='+0.0')
    ch.has_title = True
    ch.chart_title.text_frame.text = "Improvement plan — predicted gain per action (marks)"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    s.notes_slide.notes_text_frame.text = ("For each action we change one factor, re-predict, and report the gain in "
                                           "marks. Following all steps moves this student from At Risk to Average.")


def s_app():
    s = new_slide()
    title(s, "The web application", "9 pages · built with Streamlit · works offline")
    dash = crop_img(SHOT / "02_dashboard.png", (300, 60, None, 1110), "slide_dash.png")
    pred = crop_img(SHOT / "05_predict_student.png", (300, 862, None, 1258), "slide_pred.png")
    box(s, 0.55, 1.6, 6.6, 5.3, fill=CARD)
    pic = picture(s, dash, 0.75, 1.8, h=4.5)
    pic.left = Inches(0.55 + (6.6 - pic.width / 914400) / 2)
    text(s, 0.75, 6.4, 6.2, 0.35, "Class dashboard — KPIs, distributions and factor charts", 12, color=MUTED,
         align=PP_ALIGN.CENTER)
    box(s, 7.4, 1.6, 5.4, 2.6, fill=CARD)
    picture(s, pred, 7.6, 1.8, w=5.0)
    text(s, 7.6, 3.72, 5.0, 0.35, "Predict a student — gauge, category, probabilities", 12, color=MUTED,
         align=PP_ALIGN.CENTER)
    pages = ["Home", "Class dashboard", "Student profile", "Data insights", "Predict a student",
             "Batch prediction", "Model performance", "Data & retraining", "About"]
    for i, pgn in enumerate(pages):
        col, row = i % 3, i // 3
        x, y = 7.4 + col * 1.83, 4.5 + row * 0.82
        box(s, x, y, 1.73, 0.62, fill=TINT, radius=0.3)
        text(s, x, y, 1.73, 0.62, pgn, 11, color=NAVY, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = ("Live demo: open the dashboard, look at the watch list, open a student profile, "
                                           "then predict a new student and use the what-if sliders.")


def s_testing():
    s = new_slide()
    title(s, "Testing", "Automated with pytest and Streamlit AppTest")
    import xml.etree.ElementTree as ET
    root = ET.parse(C.REPORT_DIR / "test_results.xml").getroot()
    cases = list(root.iter("testcase"))
    failed = sum(1 for t in cases if any(c.tag in ("failure", "error") for c in t))
    files = {"test_preprocess": "Unit (data)", "test_model": "Model & integration", "test_app": "UI pages"}
    counts = {}
    for t in cases:
        k = files.get(t.get("classname", "").split(".")[-1], "Other")
        counts[k] = counts.get(k, 0) + 1
    box(s, 0.6, 1.65, 4.6, 5.2, fill=TINT)
    text(s, 0.6, 2.2, 4.6, 1.6, f"{len(cases) - failed}/{len(cases)}", 80, bold=True, color=GREEN, font=HEAD,
         align=PP_ALIGN.CENTER)
    text(s, 0.6, 3.9, 4.6, 0.5, "tests passed", 20, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(s, 0.9, 4.7, 4.0, 1.8, "Acceptance criteria checked automatically: R² ≥ 0.80, MAE ≤ 5, accuracy ≥ 65%, "
                                "At-Risk recall ≥ 70%", 14, color=MUTED, align=PP_ALIGN.CENTER)
    cd = CategoryChartData()
    cd.categories = list(counts)
    cd.add_series("Test cases", list(counts.values()))
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(5.6), Inches(1.65), Inches(7.2), Inches(3.2), cd).chart
    style_chart(ch, [INDIGO], number_format="0")
    bullets(s, 5.7, 5.15, 7.0, 1.8, ["Invalid values (attendance 150) are clipped; missing values are imputed",
                                     "Weak student → At Risk, strong student → Good/Excellent",
                                     "Every one of the 9 pages renders without errors"], 15, gap=6)
    s.notes_slide.notes_text_frame.text = "All tests pass. They cover data cleaning, model quality and every UI page."


def s_conclusion():
    s = new_slide(dark=True)
    title(s, "Conclusion and future work", dark=True)
    pts = [f"Predicts the final score with R² {info['best_regressor_r2']:.2f} (±{info['best_regressor_mae']:.1f} marks)",
           f"Catches {info['best_classifier_at_risk_recall'] * 100:.0f}% of At-Risk students before the exam",
           "Explains every prediction and quantifies the fix",
           "Usable by teachers through a 9-page web app"]
    for i, t in enumerate(pts):
        y = 1.7 + i * 1.05
        badge(s, 0.75, y, 0.6, "✓", fill=GREEN, size=16)
        text(s, 1.6, y - 0.02, 5.3, 0.7, t, 17, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 7.4, 1.6, 5.4, 0.5, "Future enhancements", 20, bold=True, color=LAV)
    fut = ["Live connection to the college ERP", "Role-based login (admin / teacher / student)",
           "SHAP explanations and fairness checks", "Semester-wise trend tracking",
           "SMS / e-mail alerts to mentors", "Cloud deployment"]
    for i, t in enumerate(fut):
        y = 2.25 + i * 0.72
        box(s, 7.4, y, 5.4, 0.58, fill=RGBColor(0x31, 0x2E, 0x81), radius=0.25)
        text(s, 7.65, y, 5.0, 0.58, t, 15, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = "In summary, the objectives are met. Next steps are real data and deployment."


def s_thanks():
    s = new_slide(dark=True)
    text(s, 0.6, 2.4, W - 1.2, 1.2, "Thank you", 60, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font=HEAD)
    text(s, 0.6, 3.7, W - 1.2, 0.6, "Questions?", 26, color=LAV, align=PP_ALIGN.CENTER)
    text(s, 0.6, 5.6, W - 1.2, 0.5, "[Your Name]  ·  [College Name]", 16, color=LAV, align=PP_ALIGN.CENTER)
    s.notes_slide.notes_text_frame.text = "Thank you. I'm happy to take questions or show the live demo."


def main():
    for f in (s_title, s_problem, s_objectives, s_lit, s_existing_proposed, s_architecture, s_dataset,
              s_preprocess, s_eda, s_models, s_reg_results, s_cls_results, s_explain, s_app, s_testing,
              s_conclusion, s_thanks):
        f()
    prs.core_properties.title = "Student Academic Achievement Prediction System"
    prs.save(OUT)
    print("saved", OUT, "| slides:", len(prs.slides))


if __name__ == "__main__":
    main()
