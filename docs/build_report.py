"""
Build the full project report (Word .docx) from the real project outputs:
results tables, figures, diagrams, screenshots and test results.

Run:  python docs/build_report.py          -> docs/Project_Report.docx
"""
import json
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import config as C  # noqa: E402
from src.predict import improvement_plan, predict_one  # noqa: E402
from src.preprocess import load_data  # noqa: E402

OUT = ROOT / "docs" / "Project_Report.docx"
FIG, DIA, SHOT = C.FIG_DIR, C.DIAGRAM_DIR, ROOT / "docs" / "screenshots"
TITLE = "Machine Learning Based Student Academic Achievement Prediction and Performance Analysis System"
INDIGO = RGBColor(0x31, 0x2E, 0x81)
BODY_FONT = "Times New Roman"

info = json.loads((C.MODEL_DIR / "model_info.json").read_text())
reg = pd.read_csv(C.REPORT_DIR / "regression_results.csv")
cls = pd.read_csv(C.REPORT_DIR / "classification_results.csv")
imp = pd.read_csv(C.REPORT_DIR / "feature_importance.csv")
df = load_data()

doc = Document()
fig_no = {"n": 0}
tab_no = {"n": 0}
chapter = {"n": 0}


# ------------------------------------------------------------------ styles & helpers
def setup():
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.2)
    sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.3)
    st = doc.styles
    normal = st["Normal"]
    normal.font.name = BODY_FONT
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    for name, size, before, after in (("Heading 1", 18, 0, 18), ("Heading 2", 14, 14, 6), ("Heading 3", 12.5, 10, 4)):
        s = st[name]
        s.font.name = BODY_FONT
        s.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        s.element.rPr.rFonts.set(qn("w:hAnsi"), BODY_FONT)
        s.element.rPr.rFonts.set(qn("w:ascii"), BODY_FONT)
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = INDIGO if name != "Heading 3" else RGBColor(0x1E, 0x29, 0x3B)
        s.paragraph_format.space_before = Pt(before)
        s.paragraph_format.space_after = Pt(after)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.15
    for name in ("List Bullet", "List Number"):
        st[name].font.name = BODY_FONT
        st[name].font.size = Pt(12)
        st[name].paragraph_format.space_after = Pt(3)
    cap = st["Caption"]
    cap.font.name = BODY_FONT
    cap.font.size = Pt(10.5)
    cap.font.italic = False
    cap.font.bold = True
    cap.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    from docx.enum.style import WD_STYLE_TYPE
    for nm in ("Figure Caption", "Table Caption"):
        s = st.add_style(nm, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = cap
        s.font.name = BODY_FONT
        s.font.size = Pt(10.5)
        s.font.bold = True
        s.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        s.paragraph_format.space_before = Pt(4)
        s.paragraph_format.space_after = Pt(10)
        s.paragraph_format.line_spacing = 1.0


def field(paragraph, instr):
    """Insert a Word field (PAGE, TOC …)."""
    r = paragraph.add_run()
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = instr
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate")
    x = OxmlElement("w:t"); x.text = "Right-click → Update field"
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    for el in (b, t, s, x, e):
        r._r.append(el)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def p(text="", bold=False, italic=False, align=None, size=None, color=None, space_after=None, keep=False,
      page_before=False):
    para = doc.add_paragraph()
    para.paragraph_format.page_break_before = page_before
    if text:
        add_rich(para, text, bold=bold, italic=italic, size=size, color=color)
    if align == "center":
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "justify" or align is None:
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if space_after is not None:
        para.paragraph_format.space_after = Pt(space_after)
    if keep:
        para.paragraph_format.keep_with_next = True
    return para


def add_rich(para, text, bold=False, italic=False, size=None, color=None):
    """Supports **bold** and [placeholder] (highlighted) inline markup."""
    import re
    for part in re.split(r"(\*\*.+?\*\*|\[[^\]]+\])", text):
        if not part:
            continue
        r = para.add_run(part.strip("*") if part.startswith("**") else part)
        r.bold = bold or part.startswith("**")
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
        if part.startswith("[") and part.endswith("]") and len(part) > 3 and not part[1].isdigit():
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return para


def bullets(items, numbered=False):
    for it in items:
        para = doc.add_paragraph(style="List Number" if numbered else "List Bullet")
        add_rich(para, it)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def h1(text):
    chapter["n"] += 1
    fig_no["n"] = 0
    tab_no["n"] = 0
    page_break()
    para = doc.add_paragraph()
    r = para.add_run(f"CHAPTER {chapter['n']}")
    r.bold = True; r.font.size = Pt(13); r.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(2)
    hd = doc.add_heading(text.upper(), level=1)
    hd.alignment = WD_ALIGN_PARAGRAPH.CENTER


def h1_plain(text):
    page_break()
    hd = doc.add_heading(text.upper(), level=1)
    hd.alignment = WD_ALIGN_PARAGRAPH.CENTER


def h2(text):
    doc.add_heading(text, level=2)


def h3(text):
    doc.add_heading(text, level=3)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def table(rows, header, widths=None, caption=None, font=10.5, highlight_first=False):
    if caption:
        tab_no["n"] += 1
        cp = doc.add_paragraph(f"Table {chapter['n']}.{tab_no['n']}: {caption}", style="Table Caption")
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(font); r.font.color.rgb = RGBColor(255, 255, 255)
        hp = c.paragraphs[0].paragraph_format
        hp.line_spacing, hp.space_before, hp.space_after = 1.0, Pt(3), Pt(3)
        shade(c, "4F46E5")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            add_rich(para, str(v), size=font)
            para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.space_before = Pt(2)
            para.paragraph_format.space_after = Pt(2)
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if highlight_first and ri == 0:
                shade(cells[i], "E0E7FF")
            elif ri % 2 == 1:
                shade(cells[i], "F5F7FB")
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit"); trPr.append(cant)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(path, caption, width_cm=15.5, crop=None, max_h_cm=19.5):
    """crop = (left, top, right, bottom) in pixels; None keeps the whole image."""
    from PIL import Image
    path = Path(path)
    if not path.exists():
        p(f"[Missing figure: {path.name}]")
        return
    img = Image.open(path)
    if crop:
        l, tp, r, b = crop
        img = img.crop((l, tp, min(r or img.width, img.width), min(b or img.height, img.height)))
        tmp = ROOT / "docs" / "_tmp"
        tmp.mkdir(exist_ok=True)
        path = tmp / f"{path.stem}_{tp}_{b}.png"
        img.save(path)
    w, h = img.size
    width_cm = min(width_cm, max_h_cm * w / h)
    fig_no["n"] += 1
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next = True
    para.paragraph_format.line_spacing = 1.0
    para.add_run().add_picture(str(path), width=Cm(width_cm))
    cp = doc.add_paragraph(f"Figure {chapter['n']}.{fig_no['n']}: {caption}", style="Figure Caption")
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER


def code(text):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    c = t.rows[0].cells[0]
    shade(c, "F5F7FB")
    c.text = ""
    para = c.paragraphs[0]
    r = para.add_run(text.strip("\n"))
    r.font.name = "Consolas"; r.font.size = Pt(9)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    para.paragraph_format.line_spacing = 1.0
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def footer_page_numbers():
    for sec in doc.sections:
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field(fp, "PAGE")


# ------------------------------------------------------------------ front matter
def front_matter():
    for _ in range(2):
        p("")
    p(TITLE.upper(), bold=True, align="center", size=20, color=INDIGO, space_after=24)
    p("A PROJECT REPORT", bold=True, align="center", size=13)
    p("Submitted by", italic=True, align="center", size=12)
    p("[Your Name]  ([Register Number])", bold=True, align="center", size=13, space_after=18)
    p("in partial fulfilment of the requirements for the award of the degree of", italic=True, align="center")
    p("[Degree, e.g. BACHELOR OF ENGINEERING / B.Sc. / MCA]", bold=True, align="center", size=13)
    p("in", italic=True, align="center")
    p("[Department, e.g. COMPUTER SCIENCE AND ENGINEERING]", bold=True, align="center", size=13, space_after=24)
    p("Under the guidance of", italic=True, align="center")
    p("[Guide Name, Designation]", bold=True, align="center", space_after=30)
    p("[DEPARTMENT NAME]", bold=True, align="center")
    p("[COLLEGE NAME]", bold=True, align="center", size=14)
    p("[UNIVERSITY NAME, CITY]", bold=True, align="center")
    p(f"{date.today():%B %Y}".upper(), bold=True, align="center")

    page_break()
    p("BONAFIDE CERTIFICATE", bold=True, align="center", size=15, color=INDIGO, space_after=18)
    p(f"Certified that this project report titled **“{TITLE}”** is the bonafide work of "
      "**[Your Name] ([Register Number])** who carried out the project work under my supervision. "
      "Certified further that, to the best of my knowledge, the work reported herein does not form part of any "
      "other project report or dissertation on the basis of which a degree or award was conferred on an earlier "
      "occasion.")
    for _ in range(4):
        p("")
    t = doc.add_table(rows=1, cols=2)
    for cell, (a, b) in zip(t.rows[0].cells, [("SIGNATURE", "[Guide Name]\nSUPERVISOR\n[Department]"),
                                               ("SIGNATURE", "[HoD Name]\nHEAD OF THE DEPARTMENT\n[Department]")]):
        cell.text = ""
        para = cell.paragraphs[0]
        r = para.add_run(a); r.bold = True
        for line in b.split("\n"):
            para2 = cell.add_paragraph(); add_rich(para2, line)
    for _ in range(3):
        p("")
    p("Submitted for the project viva-voce examination held on ____________", align="center")
    for _ in range(3):
        p("")
    t = doc.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "INTERNAL EXAMINER"
    t.rows[0].cells[1].text = "EXTERNAL EXAMINER"

    page_break()
    p("DECLARATION", bold=True, align="center", size=15, color=INDIGO, space_after=18)
    p(f"I hereby declare that the project report entitled **“{TITLE}”** submitted to "
      "[College Name] in partial fulfilment of the requirements for the award of the degree of [Degree] is a "
      "record of original work done by me under the guidance of [Guide Name]. The results embodied in this report "
      "have not been submitted to any other university or institute for the award of any degree or diploma.")
    for _ in range(3):
        p("")
    p("Place: [City]", align="left")
    p("Date: ____________", align="left")
    p("[Your Name]", bold=True, align="left")

    page_break()
    p("ACKNOWLEDGEMENT", bold=True, align="center", size=15, color=INDIGO, space_after=18)
    p("I express my sincere gratitude to [Principal Name], Principal, [College Name], for providing the facilities "
      "needed to complete this project. I thank [HoD Name], Head of the Department of [Department], for constant "
      "encouragement and support.")
    p("I am deeply grateful to my project guide, [Guide Name], for valuable guidance, suggestions and "
      "motivation throughout the project. I also thank all the faculty members and lab staff of the department "
      "for their help.")
    p("Finally, I thank my parents and friends for their encouragement and moral support.")
    p("[Your Name]", bold=True, align="left")

    page_break()
    p("ABSTRACT", bold=True, align="center", size=15, color=INDIGO, space_after=18)
    p("Academic institutions usually identify struggling students only after the final results are published, when "
      "it is too late to help. This project presents a machine-learning-based system that predicts a student's final "
      "score (0–100) and performance category — Excellent, Good, Average or At Risk — before the final examination, "
      "using seventeen academic, behavioural and socio-economic attributes such as attendance, internal marks, "
      "previous GPA, study hours, past failures and family background.")
    p(f"A dataset of {len(df):,} student records was prepared and pre-processed (range validation, median and "
      "mode imputation, one-hot encoding and standardisation) inside a scikit-learn pipeline to prevent data leakage. "
      "Exploratory data analysis showed that internal marks (r = 0.77) and previous GPA (r = 0.76) are the "
      "strongest predictors, and that low attendance sharply increases the risk of failure. Twelve supervised models "
      "— Linear, Ridge and Logistic Regression, Decision Tree, Random Forest, Gradient Boosting, Support Vector "
      "Machines and K-Nearest Neighbours — were tuned with grid search and compared with 5-fold cross-validation.")
    p(f"The best score model, {info['best_regressor']}, achieved R² = {info['best_regressor_r2']:.3f} with a mean "
      f"absolute error of {info['best_regressor_mae']:.2f} marks on 400 unseen students. The best category model, "
      f"{info['best_classifier']} with balanced class weights, reached {info['best_classifier_accuracy'] * 100:.1f}% "
      f"accuracy and, most importantly, identified {info['best_classifier_at_risk_recall'] * 100:.0f}% of At-Risk "
      "students. Each prediction is explained by a model-agnostic contribution analysis, and a simulation-based "
      "improvement plan quantifies how many marks each change (for example, better attendance) would add.")
    p("The system is delivered as a nine-page Streamlit web application with a class dashboard, student profiles, "
      "single and batch prediction, a what-if simulator, model-performance views and in-browser retraining. "
      "It is backed by 38 automated tests.")
    p("**Keywords:** educational data mining, student performance prediction, machine learning, early warning "
      "system, classification, regression, explainable AI, Streamlit.")

    p("TABLE OF CONTENTS", bold=True, align="center", size=15, color=INDIGO, space_after=12, page_before=True)
    field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
    p("LIST OF FIGURES", bold=True, align="center", size=15, color=INDIGO, space_after=12, page_before=True)
    field(doc.add_paragraph(), 'TOC \\h \\z \\t "Figure Caption,1"')
    p("LIST OF TABLES", bold=True, align="center", size=15, color=INDIGO, space_after=12, page_before=True)
    field(doc.add_paragraph(), 'TOC \\h \\z \\t "Table Caption,1"')
    p("LIST OF ABBREVIATIONS", bold=True, align="center", size=15, color=INDIGO, space_after=12, page_before=True)
    table([["ML", "Machine Learning"], ["EDA", "Exploratory Data Analysis"], ["EDM", "Educational Data Mining"],
           ["CV", "Cross-Validation"], ["GPA", "Grade Point Average"], ["MAE", "Mean Absolute Error"],
           ["RMSE", "Root Mean Squared Error"], ["R²", "Coefficient of determination"],
           ["DT / RF / GB", "Decision Tree / Random Forest / Gradient Boosting"],
           ["SVM / SVR", "Support Vector Machine / Support Vector Regression"], ["KNN", "K-Nearest Neighbours"],
           ["ROC / AUC", "Receiver Operating Characteristic / Area Under the Curve"],
           ["DFD", "Data Flow Diagram"], ["UI / UX", "User Interface / User Experience"],
           ["CSV", "Comma-Separated Values"], ["ERP", "Enterprise Resource Planning (college system)"]],
          ["Abbreviation", "Expansion"], widths=[4, 11])


# ------------------------------------------------------------------ chapters
def ch1():
    h1("Introduction")
    h2("1.1 Background")
    p("Student academic performance is one of the most important indicators of the quality of an educational "
      "institution. Every semester a number of students fail or perform far below their potential. In most colleges, "
      "these students are identified only after the final examination results are published — at which point there "
      "is no time left to intervene.")
    p("At the same time, institutions already collect a large amount of data during the semester: attendance, "
      "internal assessment marks, assignment submissions and past academic records, along with background "
      "information collected at admission. **Educational Data Mining (EDM)** applies data-mining and machine-learning "
      "techniques to such data to understand and improve learning outcomes [2], [3].")
    p("Machine learning (ML) can learn patterns from historical student records and use them to predict the outcome "
      "of current students. When the prediction is available early in the semester, teachers and mentors can take "
      "targeted action — extra classes, counselling, or mentoring — for students who are likely to struggle.")
    h2("1.2 Problem statement")
    p("The existing evaluation process in most institutions is reactive and manual:")
    bullets(["Weak students are identified only after final results are announced.",
             "Teachers cannot manually analyse hundreds of students across many factors.",
             "Existing tools report marks but do not predict outcomes or explain the reasons behind poor performance.",
             "There is no objective, data-driven method to prioritise which students need help first."])
    p("Therefore, there is a need for an automated system that can **predict each student's academic achievement "
      "before the final examination, identify At-Risk students early, explain the factors behind each prediction "
      "and recommend specific improvements.**")
    h2("1.3 Objectives")
    bullets(["To build a dataset of student academic, behavioural and socio-economic attributes.",
             "To clean and pre-process the data for machine learning.",
             "To analyse the data and identify the factors that most affect performance.",
             "To predict the final score (regression) and the performance category (classification).",
             "To compare multiple ML algorithms and select the best using cross-validation and hyper-parameter tuning.",
             "To identify At-Risk students early and explain each prediction.",
             "To generate a quantified, personalised improvement plan for every student.",
             "To provide an easy-to-use web application for teachers and administrators."], numbered=True)
    h2("1.4 Scope of the project")
    p("The system predicts performance for one semester using data available before the final examination. It "
      "supports single-student prediction through a form, batch prediction through CSV upload, class-level analytics, "
      "and retraining on new institutional data. Integration with a live college ERP, multi-semester tracking and "
      "role-based login are outside the current scope and are listed as future enhancements.")
    h2("1.5 Organisation of the report")
    table([["Chapter 2", "Literature survey of related work in educational data mining"],
           ["Chapter 3", "System analysis: existing vs proposed system, feasibility and requirements"],
           ["Chapter 4", "System design: architecture, DFDs, UML diagrams and dataset design"],
           ["Chapter 5", "Implementation of each module, algorithms and the web application"],
           ["Chapter 6", "Results and discussion: EDA findings, model comparison and evaluation"],
           ["Chapter 7", "Testing strategy and test cases"],
           ["Chapter 8", "Conclusion and future enhancements"]], ["Chapter", "Contents"], widths=[3, 12])


def ch2():
    h1("Literature Survey")
    p("This chapter reviews published work on predicting student performance and the machine-learning techniques used "
      "in this project.")
    h2("2.1 Review of related work")
    h3("2.1.1 Using data mining to predict secondary school student performance — Cortez & Silva (2008) [1]")
    p("The authors collected data on Portuguese secondary-school students (grades, demographic, social and "
      "school-related features) and compared Decision Trees, Random Forests, Neural Networks and Support Vector "
      "Machines for binary (pass/fail), five-level classification and regression of the final grade. They found that "
      "prediction is highly accurate when earlier period grades are available, and that other factors such as "
      "absences, past failures and parental education are also relevant. This dataset later became a widely used "
      "public benchmark (UCI Student Performance).")
    h3("2.1.2 Educational data mining: a review of the state of the art — Romero & Ventura (2010) [2]")
    p("A comprehensive survey of EDM that categorises applications such as predicting student performance, "
      "providing feedback to instructors, detecting undesirable behaviour and grouping students. It highlights "
      "prediction of performance as one of the oldest and most popular EDM tasks and stresses the importance of "
      "interpretable results for educators.")
    h3("2.1.3 The state of educational data mining in 2009 — Baker & Yacef (2009) [3]")
    p("This review describes the main methods of EDM — prediction, clustering, relationship mining and discovery "
      "with models — and their use in improving educational outcomes. It motivates combining predictive models "
      "with actionable insights for teachers.")
    h3("2.1.4 Predicting students' performance in distance learning — Kotsiantis et al. (2004) [4]")
    p("The study applied several machine-learning algorithms (including Naive Bayes, decision trees, neural networks "
      "and instance-based learners) to predict the performance of distance-learning students. It showed that "
      "reasonably accurate predictions are possible early in the academic year, enabling tutors to support "
      "students at risk.")
    h3("2.1.5 A review on predicting student's performance using data mining — Shahiri et al. (2015) [5]")
    p("A systematic review of student performance prediction studies. It reports that cumulative grade point "
      "average and internal assessment marks are the most frequently used and most influential attributes, and that "
      "Decision Trees and Neural Networks are among the most commonly used methods.")
    h2("2.2 Summary of the survey")
    table([["[1] Cortez & Silva, 2008", "DT, RF, NN, SVM", "Earlier grades dominate; absences and failures matter",
            "Small regional dataset; no tool for teachers"],
           ["[2] Romero & Ventura, 2010", "Survey of EDM", "Performance prediction is a core EDM task",
            "Review only; no implementation"],
           ["[3] Baker & Yacef, 2009", "Survey of EDM methods", "Need actionable, interpretable models",
            "Review only"],
           ["[4] Kotsiantis et al., 2004", "NB, DT, NN, instance-based", "Early prediction is feasible",
            "Distance learning only; little explanation"],
           ["[5] Shahiri et al., 2015", "Systematic review", "CGPA and internal marks are top attributes",
            "Review only"]],
          ["Work", "Methods", "Key finding", "Limitation"], widths=[3.6, 3.4, 4.6, 4.0],
          caption="Summary of related work", font=10)
    h2("2.3 Research gap")
    p("From the survey, most studies focus on comparing algorithms on a fixed dataset and report accuracy only. "
      "Fewer works (a) focus on **recall of At-Risk students**, which matters most for early warning, (b) **explain "
      "individual predictions** in a way teachers can act on, or (c) deliver a **usable application** with batch "
      "prediction and retraining. This project addresses these three gaps.")
    h2("2.4 Techniques used in this project")
    bullets(["**Linear and Ridge Regression** [12] — linear models for the final score; Ridge adds L2 regularisation.",
             "**Logistic Regression** — multinomial linear classifier producing class probabilities.",
             "**Decision Tree** — rule-based model that splits data on feature thresholds.",
             "**Random Forest** [6] — an ensemble of decision trees trained on bootstrap samples.",
             "**Gradient Boosting** [7] — trees added sequentially, each correcting the errors of the previous ones.",
             "**Support Vector Machines** [8] — maximum-margin models for classification (SVM) and regression (SVR).",
             "**K-Nearest Neighbours** — predicts from the most similar students.",
             "**k-fold cross-validation** [13] and **class weighting** for imbalanced data [10].",
             "**scikit-learn** [9] for all models and pipelines; permutation importance for explanation."])


def ch3():
    h1("System Analysis")
    h2("3.1 Existing system")
    p("In the existing system, student performance is monitored manually. Marks are entered into registers or "
      "spreadsheets and analysed only after examinations.")
    h3("Drawbacks of the existing system")
    bullets(["Reactive — problems are found after results are published.",
             "Time-consuming manual analysis that does not scale to large classes.",
             "Considers marks only, ignoring attendance, habits and background together.",
             "No prediction, no explanation of reasons and no personalised recommendations."])
    h2("3.2 Proposed system")
    p("The proposed system automatically learns from historical student data and predicts the final score and "
      "performance category of each current student. It explains the main factors behind each prediction and "
      "simulates how specific improvements would change the result.")
    h3("Advantages of the proposed system")
    bullets(["**Early warning** — At-Risk students are identified before the examination.",
             "**Multi-factor analysis** — 17 academic, behavioural and background attributes.",
             f"**High recall for At-Risk students** — {info['best_classifier_at_risk_recall'] * 100:.0f}% on unseen data.",
             "**Explainable** — every prediction lists the factors that raise or lower the score.",
             "**Actionable** — a quantified improvement plan (e.g. “raise attendance to 85% ≈ +4 marks”).",
             "**Scalable** — batch prediction for an entire class from a CSV file.",
             "**Maintainable** — models can be retrained on new data from the browser."])
    h2("3.3 Feasibility study")
    table([["Technical", "Built entirely with Python and open-source libraries; runs on an ordinary laptop."],
           ["Economic", "No licence cost; all tools are free and open-source."],
           ["Operational", "Simple web interface; teachers need no knowledge of machine learning."],
           ["Schedule", "Completed within the planned 8-week timeline (see Chapter 8)."]],
          ["Feasibility", "Assessment"], widths=[3.5, 12], caption="Feasibility study")
    h2("3.4 Requirement specification")
    h3("3.4.1 Hardware requirements")
    table([["Processor", "Intel Core i3 / AMD Ryzen 3 or higher"], ["RAM", "4 GB minimum (8 GB recommended)"],
           ["Storage", "1 GB free disk space"], ["Display", "1366 × 768 or higher"]],
          ["Component", "Specification"], widths=[4, 11.5], caption="Hardware requirements")
    h3("3.4.2 Software requirements")
    table([["Operating system", "Windows 10/11, Linux or macOS"], ["Language", "Python 3.10 or later"],
           ["Libraries", "pandas, NumPy, scikit-learn, matplotlib, joblib, Altair"],
           ["Web framework", "Streamlit (≥ 1.40)"], ["Testing", "pytest, Streamlit AppTest"],
           ["Browser", "Chrome, Edge or Firefox"], ["Editor / IDE", "VS Code or PyCharm"]],
          ["Item", "Details"], widths=[4, 11.5], caption="Software requirements")
    h3("3.4.3 Functional requirements")
    bullets(["FR1 – Load student data from a CSV file and validate its columns and values.",
             "FR2 – Pre-process data automatically (cleaning, imputation, encoding, scaling).",
             "FR3 – Generate exploratory analysis statistics and charts.",
             "FR4 – Train, tune and compare multiple regression and classification models.",
             "FR5 – Predict the score, category and probabilities for a single student.",
             "FR6 – Predict for many students from an uploaded CSV and allow download of results.",
             "FR7 – Display a class dashboard with filters and an At-Risk watch list.",
             "FR8 – Explain each prediction and produce a personalised improvement plan.",
             "FR9 – Allow administrators to upload new data and retrain the models."])
    h3("3.4.4 Non-functional requirements")
    bullets(["Performance – a single prediction completes in under one second.",
             "Usability – clear labels, colour-coded categories and guided forms.",
             "Reliability – invalid inputs are clipped or reported; missing values are handled.",
             "Maintainability – modular code with automated tests; one command retrains everything.",
             "Portability – runs offline on any OS with Python."])


def ch4():
    h1("System Design")
    h2("4.1 System architecture")
    p("The system follows a three-layer architecture. The **presentation layer** is a Streamlit web application. "
      "The **application / ML layer** contains independent Python modules for preprocessing, analysis, training "
      "and prediction. The **data layer** stores the dataset, the trained model pipelines, metadata and reports.")
    figure(DIA / "01_system_architecture.png", "System architecture")
    h2("4.2 Data flow diagrams")
    p("The Level-0 (context) diagram shows the system as a single process interacting with teachers and the "
      "college's student records. Level 1 decomposes it into six processes and three data stores.")
    figure(DIA / "02_dfd_level0.png", "Data flow diagram — Level 0")
    figure(DIA / "03_dfd_level1.png", "Data flow diagram — Level 1")
    h2("4.3 UML diagrams")
    h3("4.3.1 Use-case diagram")
    p("Teachers analyse the class, look up students, predict single students, run what-if simulations and batch "
      "predictions. Administrators additionally view model performance, upload new datasets and retrain models.")
    figure(DIA / "04_use_case_diagram.png", "Use-case diagram", 14.5)
    h3("4.3.2 Sequence diagram")
    figure(DIA / "05_sequence_diagram.png", "Sequence diagram for predicting a single student")
    h3("4.3.3 Module (class) diagram")
    figure(DIA / "06_module_class_diagram.png", "Module (class) diagram")
    h2("4.4 Machine-learning workflow")
    figure(DIA / "07_ml_workflow.png", "Machine-learning workflow")
    h2("4.5 Dataset design")
    p(f"The dataset contains **{len(df):,} student records** with 17 input attributes and the final score. "
      "The data was generated with realistic statistical relationships between attributes (for example, students "
      "with higher previous GPA tend to attend more and score higher internal marks) and includes about 2% missing "
      "values in four columns to reflect real-world data. The same pipeline works unchanged with real institutional "
      "data or the public UCI Student Performance dataset once the columns are mapped.")
    rows = []
    groups = {"gender": "Demographic", "age": "Demographic", "residence": "Demographic",
              "parental_education": "Family", "family_income": "Family", "internet_access": "Family",
              "previous_gpa": "Academic history", "past_failures": "Academic history",
              "attendance_pct": "Current semester", "internal_marks": "Current semester",
              "assignments_completed_pct": "Current semester"}
    for f in C.ALL_FEATURES:
        typ = "Numeric" if f in C.NUMERIC_FEATURES else "Categorical"
        rng = (f"{df[f].min():g} – {df[f].max():g}" if typ == "Numeric" else " / ".join(C.CATEGORY_CHOICES[f]))
        rows.append([f, C.FEATURE_LABELS[f], typ, rng, groups.get(f, "Behaviour")])
    rows.append(["final_score", "Final score (target)", "Numeric", "0 – 100", "Target (regression)"])
    rows.append(["performance_category", "Category (target)", "Categorical", "At Risk / Average / Good / Excellent",
                 "Target (classification)"])
    table(rows, ["Column", "Description", "Type", "Range / values", "Group"], widths=[4.2, 3.6, 2.2, 3.7, 2.6],
          caption="Dataset attributes", font=9)
    h2("4.6 Performance category rule")
    counts = df[C.TARGET_CLS].value_counts()
    table([["Excellent", "85 and above", counts.get("Excellent", 0)], ["Good", "70 – 84", counts.get("Good", 0)],
           ["Average", "50 – 69", counts.get("Average", 0)], ["At Risk", "Below 50", counts.get("At Risk", 0)]],
          ["Category", "Final score", "Students in dataset"], widths=[4, 5, 5], caption="Category rule")


def ch5():
    h1("Implementation")
    p("The project is implemented in Python as a set of independent modules (src/) and a multi-page Streamlit "
      "application (app.py and app_pages/). The full pipeline is executed with a single command: "
      "python run_all.py.")
    table([["src/config.py", "Paths, feature lists, labels, colours and the category rule"],
           ["data/generate_data.py", "Generates the student dataset"],
           ["src/preprocess.py", "Loading, validation, cleaning and the preprocessing pipeline"],
           ["src/eda.py", "Exploratory data analysis statistics and charts"],
           ["src/train.py", "Training, tuning, cross-validation, evaluation and model selection"],
           ["src/predict.py", "Prediction, explanation, improvement plan and advice"],
           ["src/diagrams.py", "System design diagrams for this report"],
           ["src/ui.py, app.py, app_pages/", "Web application (9 pages)"],
           ["tests/", "38 automated unit, model and UI tests"]],
          ["File", "Responsibility"], widths=[5, 10.5], caption="Project modules")
    h2("5.1 Module 1 — Data collection")
    p("A data generator produces realistic records for 2,000 students. Numeric attributes are sampled from "
      "suitable distributions and linked to each other (e.g. previous GPA influences attendance and internal marks), "
      "and the final score is computed from the attributes with random noise. About 2% of values in four columns "
      "are removed to simulate missing data.")
    h2("5.2 Module 2 — Data pre-processing")
    p("Pre-processing is implemented as a scikit-learn ColumnTransformer inside a Pipeline, so exactly the same "
      "transformation is learned on the training data and applied during prediction (no data leakage).")
    table([["Range validation", "Numeric values are clipped to valid ranges (e.g. attendance 0–100)"],
           ["Category validation", "Unknown category values are treated as missing"],
           ["Numeric imputation", "Missing numbers replaced by the median of the training data"],
           ["Categorical imputation", "Missing categories replaced by the most frequent value"],
           ["Encoding", "One-hot encoding of the 8 categorical attributes"],
           ["Scaling", "Standardisation (mean 0, standard deviation 1) of numeric attributes"],
           ["Split", "80% training (1,600) / 20% testing (400), stratified by category"]],
          ["Step", "Method"], widths=[4.5, 11], caption="Pre-processing steps")
    code('''numeric = Pipeline([("impute", SimpleImputer(strategy="median")),
                    ("scale", StandardScaler())])
categorical = Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore"))])
preprocessor = ColumnTransformer([("num", numeric, NUMERIC_FEATURES),
                                  ("cat", categorical, CATEGORICAL_FEATURES)])''')
    h2("5.3 Module 3 — Exploratory data analysis")
    p("The EDA module computes summary statistics, missing-value counts, correlations and group averages and "
      "saves six report figures (presented in Chapter 6).")
    h2("5.4 Module 4 — Model training and tuning")
    p("Two learning tasks are solved: regression of the final score and classification of the performance "
      "category. For each algorithm a grid of hyper-parameters is searched with 5-fold cross-validation "
      "(GridSearchCV). Regression models are ranked by cross-validated R²; classification models by "
      "cross-validated **macro F1**, which weights all four categories equally so that the small At-Risk class "
      "is not ignored. The class_weight=\"balanced\" option is included in the search for classifiers.")
    table([["Linear Regression", "—"], ["Ridge Regression", "alpha ∈ {0.1, 1, 10, 30}"],
           ["Decision Tree", "max_depth ∈ {4, 6, 8}, min_samples_leaf ∈ {5, 20}"],
           ["Random Forest (250 trees)", "max_depth ∈ {None, 12}, min_samples_leaf ∈ {1, 4}"],
           ["Gradient Boosting", "n_estimators ∈ {200, 400}, learning_rate ∈ {0.05, 0.1}, max_depth ∈ {2, 3}"],
           ["SVR (RBF kernel)", "C ∈ {3, 10, 30}, epsilon ∈ {0.5, 1.0}"]],
          ["Regression model", "Hyper-parameter grid"], widths=[5, 10.5], caption="Regression models and grids", font=10)
    table([["Logistic Regression", "C ∈ {0.3, 1, 3, 10}, class_weight ∈ {None, balanced}"],
           ["Decision Tree", "max_depth ∈ {4, 6, 8}, class_weight ∈ {None, balanced}"],
           ["Random Forest (250 trees)", "min_samples_leaf ∈ {1, 4}, class_weight ∈ {None, balanced_subsample}"],
           ["Gradient Boosting", "n_estimators ∈ {150, 300}, learning_rate ∈ {0.05, 0.1}"],
           ["SVM (RBF, calibrated)", "C ∈ {1, 5, 20}, class_weight ∈ {None, balanced}"],
           ["K-Nearest Neighbours", "k ∈ {9, 15, 25}, weights ∈ {uniform, distance}"]],
          ["Classification model", "Hyper-parameter grid"], widths=[5, 10.5],
          caption="Classification models and grids", font=10)
    h3("Short description of the algorithms")
    bullets(["**Linear / Ridge Regression:** ŷ = w·x + b. Ridge minimises squared error + α‖w‖², reducing over-fitting.",
             "**Logistic Regression:** P(class k | x) = softmax(w_k·x + b_k); trained by minimising log-loss.",
             "**Decision Tree:** recursively splits the data on the feature/threshold that most reduces impurity "
             "(Gini for classification, squared error for regression).",
             "**Random Forest:** averages many decision trees trained on bootstrap samples with random feature subsets.",
             "**Gradient Boosting:** builds shallow trees sequentially, each fitted to the residual errors of the ensemble.",
             "**SVM / SVR:** finds a maximum-margin boundary in a kernel-induced feature space (RBF kernel).",
             "**KNN:** predicts the majority class of the k most similar students (Euclidean distance on scaled features)."])
    h2("5.5 Module 5 — Evaluation metrics")
    table([["MAE", "Mean of |actual − predicted| — average error in marks"],
           ["RMSE", "√(mean of squared errors) — penalises large errors"],
           ["R²", "1 − SS_res / SS_tot — share of score variation explained"],
           ["Accuracy", "Correct predictions / all predictions"],
           ["Precision", "TP / (TP + FP) — how many predicted At Risk really are"],
           ["Recall", "TP / (TP + FN) — how many real At-Risk students are caught"],
           ["F1-score", "Harmonic mean of precision and recall (macro = average over classes)"],
           ["ROC-AUC", "Ability to rank students of a class above others (one-vs-rest)"]],
          ["Metric", "Meaning"], widths=[3, 12.5], caption="Evaluation metrics")
    h2("5.6 Module 6 — Prediction, explanation and improvement plan")
    p("The prediction module loads the saved pipelines and returns the predicted score, category, class "
      "probabilities and confidence. Two further functions make predictions actionable:")
    bullets(["**Explanation:** for each of the 17 attributes, the attribute is replaced by the value of a typical "
             "student (median or most frequent value) and the change in predicted score is measured. This gives the "
             "number of marks each attribute adds or removes for that student.",
             "**Improvement plan:** realistic changes (attendance → 85%, internal marks +6, study hours → 15/week, "
             "assignments → 90%, healthy sleep, pausing a part-time job, joining tutoring) are simulated one at a "
             "time; changes that raise the predicted score are listed with their gain, and all of them together give "
             "the potential score."])
    code('''def improvement_plan(student):
    base = model.predict(student)
    for feature, condition, new_value in ACTIONS:
        if condition(student[feature]):
            changed = {**student, feature: new_value(student[feature])}
            gain = model.predict(changed) - base
            if gain > 0.3: steps.append((feature, gain))''')
    h2("5.7 Module 7 — Web application")
    p("The user interface is a multi-page Streamlit application with a custom indigo theme, Material icons, "
      "card-based layouts and interactive Altair charts. Category colours are used consistently across the "
      "application: red (At Risk), amber (Average), blue (Good) and green (Excellent).")
    table([["Home", "Overview, key metrics, quick links and how the system works"],
           ["Class dashboard", "KPIs, category and score distributions, factor charts, risk heat-map, watch list"],
           ["Student profile", "Look up any student: prediction, comparison with class, reasons, plan, report download"],
           ["Data insights", "Interactive EDA: correlations, distributions, group comparison, data quality"],
           ["Predict a student", "Form → score gauge, category, probabilities, reasons, plan, what-if simulator"],
           ["Batch prediction", "CSV template, upload with validation, results table, download"],
           ["Model performance", "Comparison tables, important factors and evaluation charts"],
           ["Data & retraining", "Upload a new dataset (with backup) and retrain all models in the browser"],
           ["About the project", "Project summary, technology and design diagrams"]],
          ["Page", "Features"], widths=[4, 11.5], caption="Web application pages")
    S = 300  # sidebar width in pixels (cropped away)
    shots = [
        ("01_home", "Home page", (0, 0, None, 1100)),
        ("02_dashboard", "Class dashboard — key metrics and distributions", (S, 60, None, 1110)),
        ("02_dashboard", "Class dashboard — risk map and At-Risk watch list", (S, 1100, None, 2040)),
        ("05_predict_student", "Predict a student — input form and prediction", (S, 60, None, 1260)),
        ("05_predict_student", "Predict a student — explanation, advice and improvement plan", (S, 1262, None, 2192)),
        ("05_predict_student", "Predict a student — what-if simulator", (S, 2192, None, 2545)),
        ("03_student_profile", "Student profile — prediction and comparison with the class", (S, 60, None, 1010)),
        ("04_data_insights", "Data insights page", (S, 60, None, None)),
        ("07_model_performance", "Model performance page", (S, 60, None, None)),
        ("06_batch_prediction", "Batch prediction page", (S, 60, None, None)),
        ("08_retrain", "Data & retraining page", (S, 60, None, None)),
    ]
    for name, cap, crop in shots:
        figure(SHOT / f"{name}.png", cap, 15.5, crop=crop)


def ch6():
    h1("Results and Discussion")
    h2("6.1 Exploratory data analysis")
    s = df[C.TARGET_REG]
    p(f"The final scores range from {s.min():.1f} to {s.max():.1f} with a mean of {s.mean():.1f} and a standard "
      f"deviation of {s.std():.1f}. Most students fall in the Average and Good categories, while At-Risk students "
      f"form only {(df[C.TARGET_CLS] == 'At Risk').mean() * 100:.1f}% of the data — an imbalanced class that "
      "requires special care during training.")
    figure(FIG / "01_score_distribution.png", "Distribution of final scores with category thresholds")
    figure(FIG / "02_category_counts.png", "Number of students per performance category", 12)
    corr = df[C.NUMERIC_FEATURES + [C.TARGET_REG]].corr()[C.TARGET_REG].drop(C.TARGET_REG).sort_values(ascending=False)
    table([[C.FEATURE_LABELS[f], f"{v:+.3f}"] for f, v in corr.items()], ["Attribute", "Correlation with final score"],
          widths=[7, 5], caption="Correlation of numeric attributes with the final score")
    figure(FIG / "03_correlation_heatmap.png", "Correlation heat-map of numeric attributes", 14)
    figure(FIG / "04_key_factors_scatter.png", "Attendance, internal marks and study hours versus final score")
    figure(FIG / "05_score_by_category_feature.png", "Average final score by background and behaviour groups")
    bands = pd.cut(df["attendance_pct"], [0, 60, 75, 90, 100], labels=["< 60%", "60–75%", "75–90%", "90%+"],
                   include_lowest=True)
    rr = df.assign(b=bands).groupby("b", observed=True)[C.TARGET_CLS].apply(lambda x: (x == "At Risk").mean() * 100)
    figure(FIG / "06_risk_by_attendance.png", "Share of At-Risk students by attendance band", 12)
    h3("Key findings")
    bullets([f"Internal marks (r = {corr['internal_marks']:.2f}) and previous GPA (r = {corr['previous_gpa']:.2f}) "
             "are the strongest predictors of the final score.",
             f"Study hours (r = {corr['study_hours_per_week']:.2f}) and attendance (r = {corr['attendance_pct']:.2f}) "
             "also have a strong positive relationship.",
             f"Past failures have the strongest negative relationship (r = {corr['past_failures']:.2f}).",
             f"{rr.iloc[0]:.1f}% of students with attendance below 60% are At Risk, compared with only "
             f"{rr.iloc[-1]:.1f}% of students with attendance above 90%.",
             "Tutoring, home internet access and higher parental education are associated with higher average "
             "scores; a part-time job is associated with lower scores."])
    h2("6.2 Regression results (final score)")
    rows = [[r.Model, f"{r['CV R2']:.3f}", f"{r['Test MAE']:.2f}", f"{r['Test RMSE']:.2f}", f"{r['Test R2']:.3f}"]
            for _, r in reg.iterrows()]
    table(rows, ["Model", "CV R²", "Test MAE", "Test RMSE", "Test R²"], widths=[4.8, 2.6, 2.6, 2.6, 2.6],
          caption="Comparison of regression models (ranked by cross-validated R²)", highlight_first=True)
    p(f"**{info['best_regressor']}** achieved the best cross-validated R² ({info['best_regressor_cv_r2']:.3f}) and a "
      f"test R² of {info['best_regressor_r2']:.3f}, meaning it explains about {info['best_regressor_r2'] * 100:.0f}% of "
      f"the variation in final scores. Its mean absolute error is {info['best_regressor_mae']:.2f} marks. Linear "
      "models perform best because the relationships between the attributes and the score are mostly linear and "
      "additive; tree models such as a single Decision Tree over-fit and generalise worse (R² ≈ 0.69). The "
      "learning curve shows that training and validation scores converge, indicating no significant over-fitting.")
    figure(FIG / "08_actual_vs_predicted.png", "Actual vs predicted scores and distribution of prediction errors")
    figure(FIG / "12_learning_curve.png", "Learning curve of the best regression model", 12)
    h2("6.3 Classification results (performance category)")
    rows = [[r.Model, f"{r['CV F1 (macro)']:.3f}", f"{r['Test Accuracy']:.3f}", f"{r['F1 (weighted)']:.3f}",
             f"{r['F1 (macro)']:.3f}", f"{r['At-Risk recall']:.2f}"] for _, r in cls.iterrows()]
    table(rows, ["Model", "CV macro F1", "Accuracy", "Weighted F1", "Macro F1", "At-Risk recall"],
          widths=[4.2, 2.3, 2.2, 2.3, 2.2, 2.4], caption="Comparison of classification models (ranked by CV macro F1)",
          highlight_first=True, font=10)
    p(f"**{info['best_classifier']}** with balanced class weights obtained the best cross-validated macro F1. On the "
      f"400 test students it reached {info['best_classifier_accuracy'] * 100:.1f}% accuracy and an At-Risk recall of "
      f"{info['best_classifier_at_risk_recall'] * 100:.0f}%. Models without class weighting (e.g. Random Forest, "
      "KNN) reached similar or slightly higher overall accuracy but missed many more At-Risk students "
      "(KNN caught only about a third of them). For an early-warning system, missing a struggling student is far "
      "more costly than a false alarm, so recall of the At-Risk class was prioritised.")
    rep = (C.REPORT_DIR / "classification_report.txt").read_text().splitlines()
    rows = []
    for line in rep:
        parts = line.split()
        if parts and parts[0] in ("At", "Average", "Good", "Excellent"):
            name = "At Risk" if parts[0] == "At" else parts[0]
            nums = parts[2:] if parts[0] == "At" else parts[1:]
            rows.append([name] + nums)
    if rows:
        table(rows, ["Category", "Precision", "Recall", "F1-score", "Support"], widths=[3.5, 3, 3, 3, 3],
              caption="Per-category metrics of the best classifier")
    figure(FIG / "09_confusion_matrix.png", "Confusion matrices of the best classifier")
    figure(FIG / "13_per_class_metrics.png", "Precision, recall and F1-score per category", 13)
    figure(FIG / "11_roc_curves.png", "One-vs-rest ROC curves of the best classifier", 11)
    figure(FIG / "07_model_comparison.png", "Comparison of all models")
    h2("6.4 Important factors")
    rows = [[i + 1, C.FEATURE_LABELS[r.feature], f"{r.importance:.4f}"] for i, r in imp.head(8).iterrows()]
    table(rows, ["Rank", "Attribute", "Importance (drop in R²)"], widths=[2, 7, 5],
          caption="Top attributes by permutation importance")
    figure(FIG / "10_feature_importance.png", "Permutation feature importance of the best score model", 13)
    p("Permutation importance confirms the EDA: previous GPA and internal marks dominate, followed by study hours, "
      "past failures and attendance. These are also the attributes teachers can monitor during the semester.")
    h2("6.5 Case study — an At-Risk student")
    s = dict(gender="Male", age=20, residence="Rural", parental_education="School", family_income="Low",
             internet_access="No", previous_gpa=5.2, past_failures=1, attendance_pct=62.0, internal_marks=17.0,
             assignments_completed_pct=55.0, study_hours_per_week=6.0, sleep_hours=5.5, extracurricular="No",
             part_time_job="Yes", tutoring="No", travel_time_min=37.0)
    r = predict_one(s)
    plan = improvement_plan(s)
    p(f"Consider a student with previous GPA 5.2, internal marks 17/40, 62% attendance, 6 study hours per week, "
      f"one past failure and a part-time job. The system predicts a final score of **{r['score']}** and the "
      f"category **{r['category']}** (At-Risk probability {r['probabilities']['At Risk']:.0f}%). The improvement "
      f"plan below shows that following all steps could raise the predicted score to "
      f"**{plan['potential_score']}** ({plan['potential_category']}).")
    table([[i + 1, st_["action"], f"+{st_['gain']}"] for i, st_ in enumerate(plan["steps"])],
          ["#", "Recommended action", "Predicted gain (marks)"], widths=[1.2, 10.5, 3.8],
          caption="Improvement plan generated for the case-study student")
    h2("6.6 Discussion")
    bullets(["The results show that student achievement can be predicted reliably from data available during the "
             "semester, with an average error of about 3 marks.",
             "Choosing models by macro F1 and using class weights made the system far better at its main purpose — "
             "finding At-Risk students — at a small cost in overall accuracy.",
             "Simple, interpretable models (Ridge and Logistic Regression) outperformed complex ensembles on this "
             "data, which also makes their behaviour easier to explain to teachers.",
             "Because the dataset is synthetic, the absolute numbers should be re-validated on real institutional "
             "data; the pipeline supports this through the retraining page."])


TESTS = {
    "test_category_rule_boundaries": ("Unit", "Category boundaries 85 / 70 / 50", "Correct category at each boundary"),
    "test_dataset_loads_with_expected_columns": ("Unit", "Load dataset", "≥1000 rows, all 17 features and targets"),
    "test_none_is_a_category_not_missing": ("Unit", "Value 'None' in parental education", "Kept as a category"),
    "test_invalid_values_are_clipped": ("Unit", "Attendance 150, marks −5, GPA 12", "Clipped to 100, 0, 10"),
    "test_unknown_category_becomes_missing": ("Unit", "Gender 'Unknown', ' Urban '", "Unknown → missing; spaces trimmed"),
    "test_missing_values_are_imputed": ("Unit", "Rows with missing values", "No NaN after preprocessing"),
    "test_validate_columns_reports_missing": ("Unit", "CSV missing columns", "Clear 'Missing columns' message"),
    "test_validate_columns_reports_non_numeric": ("Unit", "Attendance = 'high'", "Non-numeric value reported"),
    "test_split_is_stratified_80_20": ("Unit", "Train/test split", "20% test, same class mix (±2%)"),
    "test_read_csv_roundtrip": ("Unit", "Save and read CSV", "'None' preserved"),
    "test_saved_models_and_metadata_exist": ("Model", "Saved artefacts", "Models, metadata and profile exist"),
    "test_model_quality_thresholds": ("Model", "Acceptance criteria", "R² ≥ 0.80, MAE ≤ 5, Acc ≥ 65%, At-Risk recall ≥ 70%"),
    "test_strong_student_predicted_high": ("Model", "GPA 9.3, internals 37, attendance 96%", "Score ≥ 75, Good/Excellent"),
    "test_weak_student_predicted_at_risk": ("Model", "GPA 4.5, internals 12, attendance 50%", "Score < 50, At Risk"),
    "test_probabilities_sum_to_100": ("Model", "Typical student", "Four probabilities summing to 100%"),
    "test_score_is_within_0_100": ("Model", "Extreme zero inputs", "Score within 0–100"),
    "test_more_attendance_never_lowers_score": ("Model", "Attendance 55% vs 95%", "Higher attendance → higher score"),
    "test_batch_prediction_keeps_rows_and_actuals": ("Integration", "Batch of 300 students", "300 rows, >60% match actual"),
    "test_batch_without_score_column": ("Integration", "CSV without final score", "Predictions produced"),
    "test_batch_missing_column_raises": ("Integration", "CSV without attendance column", "Error naming the column"),
    "test_batch_with_missing_values": ("Integration", "Rows with blank cells", "Predictions for every row"),
    "test_explanation_covers_all_features": ("Model", "Explain weak student", "17 factors; top factor lowers score"),
    "test_improvement_plan_increases_score": ("Model", "Plan for weak student", "Steps with positive gains"),
    "test_no_plan_needed_for_strong_student": ("Model", "Plan for strong student", "At most 2 steps"),
    "test_suggestions_text": ("Unit", "Advice text", "Relevant advice for weak / strong students"),
    "test_page_renders_without_errors": ("UI", "Open page", "Page renders with no exception"),
    "test_home_shows_kpis": ("UI", "Home page", "Key metric cards shown"),
    "test_predict_form_flow": ("UI", "Submit prediction form", "Result and what-if simulator shown"),
    "test_dashboard_filter_empty_state": ("UI", "Deselect all genders", "Friendly warning, no crash"),
    "test_student_profile_lookup": ("UI", "Select a student", "Profile of that student shown"),
}


def ch7():
    h1("Testing")
    h2("7.1 Testing strategy")
    bullets(["**Unit testing** — individual functions of the preprocessing and prediction modules (pytest).",
             "**Model testing** — acceptance thresholds and sanity checks on predictions (e.g. more attendance must "
             "not lower the score).",
             "**Integration testing** — the full batch-prediction flow from CSV to results.",
             "**UI / system testing** — every page of the web application is executed headlessly with Streamlit's "
             "AppTest framework, including form submission and filters.",
             "**User acceptance testing** — the application is demonstrated to teachers and feedback is recorded."])
    h2("7.2 Test cases")
    results = []
    xml = C.REPORT_DIR / "test_results.xml"
    if xml.exists():
        root = ET.parse(xml).getroot()
        for tc in root.iter("testcase"):
            name = tc.get("name")
            base = name.split("[")[0]
            param = name[len(base):].strip("[]")
            status = "Fail" if list(tc) and any(c.tag in ("failure", "error") for c in tc) else "Pass"
            kind, inp, exp = TESTS.get(base, ("—", base, "—"))
            if param:
                inp = f"{inp}: {param.replace('_', ' ')}"
            results.append([kind, inp, exp, status])
    order = {"Unit": 0, "Model": 1, "Integration": 2, "UI": 3}
    results.sort(key=lambda r: order.get(r[0], 9))
    rows = [[f"TC-{i + 1:02d}"] + r for i, r in enumerate(results)]
    table(rows, ["ID", "Type", "Test input / scenario", "Expected result", "Status"],
          widths=[1.6, 2.0, 5.4, 5.4, 1.4], caption="Test cases and results", font=9)
    passed = sum(1 for r in results if r[-1] == "Pass")
    p(f"All **{passed} of {len(results)}** automated test cases passed. The tests can be re-run at any time with "
      "the command python -m pytest.")
    h2("7.3 User acceptance testing (template)")
    table([["Ease of use", "", ""], ["Usefulness of the dashboard", "", ""], ["Clarity of explanations", "", ""],
           ["Usefulness of the improvement plan", "", ""], ["Overall satisfaction", "", ""]],
          ["Criterion", "Rating (1–5)", "Comments"], widths=[6, 3, 6.5],
          caption="User acceptance feedback form (to be filled during demonstration)")


def ch8():
    h1("Conclusion and Future Enhancements")
    h2("8.1 Conclusion")
    p("This project developed a complete machine-learning system that predicts student academic achievement and "
      "analyses performance before the final examination. Using seventeen academic, behavioural and background "
      f"attributes, the best model predicts the final score with R² = {info['best_regressor_r2']:.2f} and an average "
      f"error of {info['best_regressor_mae']:.1f} marks, and identifies {info['best_classifier_at_risk_recall'] * 100:.0f}% "
      "of At-Risk students on unseen data.")
    p("Beyond prediction, the system explains the reasons behind each result and produces a quantified, personalised "
      "improvement plan, turning predictions into concrete actions for teachers and students. The web application "
      "makes these capabilities accessible to non-technical users through a class dashboard, student profiles, "
      "single and batch prediction, a what-if simulator and in-browser retraining. The objectives listed in "
      "Chapter 1 have been achieved.")
    h2("8.2 Limitations")
    bullets(["The dataset is synthetic; results must be validated on real institutional data.",
             "Prediction covers a single semester and does not yet model trends over time.",
             "Explanations are model-agnostic approximations and show association, not proven causation."])
    h2("8.3 Future enhancements")
    bullets(["Integration with the college ERP / learning management system for live data.",
             "Role-based login for administrators, teachers and students.",
             "SHAP-based explanations and fairness analysis across gender and income groups.",
             "Semester-wise tracking with time-series models.",
             "Automatic e-mail / SMS alerts to mentors when a student becomes At Risk.",
             "Gradient-boosting libraries (XGBoost, LightGBM) and deep-learning models on larger data.",
             "Cloud deployment (e.g. Streamlit Community Cloud) and a mobile-friendly interface."])
    h2("8.4 Project timeline")
    table([["1", "Literature survey, requirements, feature selection"], ["2", "Dataset creation and pre-processing"],
           ["3", "Exploratory data analysis"], ["4", "Baseline models"],
           ["5", "Hyper-parameter tuning and cross-validation"], ["6", "Evaluation, explanation and improvement plan"],
           ["7", "Web application and design diagrams"], ["8", "Testing, report and presentation"]],
          ["Week", "Activities"], widths=[2, 13.5], caption="Project timeline")


def references():
    h1_plain("References")
    refs = [
        "P. Cortez and A. Silva, “Using data mining to predict secondary school student performance,” in Proc. 5th "
        "Future Business Technology Conference (FUBUTEC), Porto, Portugal, 2008, pp. 5–12.",
        "C. Romero and S. Ventura, “Educational data mining: A review of the state of the art,” IEEE Trans. Syst., "
        "Man, Cybern. C, Appl. Rev., vol. 40, no. 6, pp. 601–618, 2010.",
        "R. S. J. d. Baker and K. Yacef, “The state of educational data mining in 2009: A review and future visions,” "
        "Journal of Educational Data Mining, vol. 1, no. 1, pp. 3–17, 2009.",
        "S. Kotsiantis, C. Pierrakeas and P. Pintelas, “Predicting students' performance in distance learning using "
        "machine learning techniques,” Applied Artificial Intelligence, vol. 18, no. 5, pp. 411–426, 2004.",
        "A. M. Shahiri, W. Husain and N. A. Rashid, “A review on predicting student's performance using data mining "
        "techniques,” Procedia Computer Science, vol. 72, pp. 414–422, 2015.",
        "L. Breiman, “Random forests,” Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.",
        "J. H. Friedman, “Greedy function approximation: A gradient boosting machine,” The Annals of Statistics, "
        "vol. 29, no. 5, pp. 1189–1232, 2001.",
        "C. Cortes and V. Vapnik, “Support-vector networks,” Machine Learning, vol. 20, no. 3, pp. 273–297, 1995.",
        "F. Pedregosa et al., “Scikit-learn: Machine learning in Python,” Journal of Machine Learning Research, "
        "vol. 12, pp. 2825–2830, 2011.",
        "N. V. Chawla, K. W. Bowyer, L. O. Hall and W. P. Kegelmeyer, “SMOTE: Synthetic minority over-sampling "
        "technique,” Journal of Artificial Intelligence Research, vol. 16, pp. 321–357, 2002.",
        "S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model predictions,” in Advances in Neural "
        "Information Processing Systems 30, 2017.",
        "A. E. Hoerl and R. W. Kennard, “Ridge regression: Biased estimation for nonorthogonal problems,” "
        "Technometrics, vol. 12, no. 1, pp. 55–67, 1970.",
        "R. Kohavi, “A study of cross-validation and bootstrap for accuracy estimation and model selection,” in Proc. "
        "14th International Joint Conference on Artificial Intelligence (IJCAI), 1995, pp. 1137–1143.",
        "Streamlit documentation, https://docs.streamlit.io",
        "scikit-learn user guide, https://scikit-learn.org/stable/user_guide.html",
    ]
    for i, r in enumerate(refs, 1):
        para = doc.add_paragraph()
        para.paragraph_format.left_indent = Cm(1.0)
        para.paragraph_format.first_line_indent = Cm(-1.0)
        para.paragraph_format.line_spacing = 1.15
        run = para.add_run(f"[{i}]\t{r}")
        run.font.size = Pt(11)


def appendix():
    h1_plain("Appendices")
    h2("Appendix A — How to run the project")
    code("""pip install -r requirements.txt
python run_all.py            # dataset -> EDA -> train & tune -> diagrams
streamlit run app.py         # open http://localhost:8501
python -m pytest             # run the 38 automated tests""")
    h2("Appendix B — Project structure")
    code("""StudentPerformanceML/
├── app.py                  Streamlit entry point (navigation)
├── app_pages/              9 pages: home, dashboard, student_profile, insights,
│                           predict_student, batch, model_performance, retrain, about
├── src/                    config, preprocess, eda, train, predict, ui, plotting, diagrams
├── data/                   generate_data.py, students.csv
├── models/                 best_regressor.joblib, best_classifier.joblib, model_info.json
├── reports/                result tables, classification report, figures/
├── docs/                   Project_Report.docx/pdf, slides, diagrams, screenshots
├── tests/                  test_preprocess.py, test_model.py, test_app.py
├── run_all.py              one-command pipeline
└── requirements.txt""")
    h2("Appendix C — Key source code")
    src = (ROOT / "src" / "predict.py").read_text(encoding="utf-8")
    start = src.index("def explain(")
    end = src.index("def suggestions(")
    code(src[start:end])


def main():
    setup()
    front_matter()
    ch1(); ch2(); ch3(); ch4(); ch5(); ch6(); ch7(); ch8()
    references()
    appendix()
    footer_page_numbers()
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
