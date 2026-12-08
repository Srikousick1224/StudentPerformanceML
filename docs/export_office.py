"""
Use Microsoft Word / PowerPoint (Windows, via COM) to update the report's table of contents
and export the report and slides to PDF.

Run:  python docs/export_office.py
"""
import sys
from pathlib import Path

import win32com.client as win32

DOCS = Path(__file__).resolve().parent


def export_word(docx: Path):
    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        d = word.Documents.Open(str(docx))
        for toc in d.TablesOfContents:
            toc.Update()
        d.Fields.Update()
        for toc in d.TablesOfContents:   # page numbers may shift after the first update
            toc.Update()
        d.Save()
        d.ExportAsFixedFormat(str(docx.with_suffix(".pdf")), 17)   # wdExportFormatPDF
        print("PDF:", docx.with_suffix(".pdf").name, "| pages:", d.ComputeStatistics(2))
        d.Close(False)
    finally:
        word.Quit()


def export_ppt(pptx: Path):
    ppt = win32.DispatchEx("PowerPoint.Application")
    try:
        pres = ppt.Presentations.Open(str(pptx), WithWindow=False)
        pres.SaveAs(str(pptx.with_suffix(".pdf")), 32)              # ppSaveAsPDF
        print("PDF:", pptx.with_suffix(".pdf").name, "| slides:", pres.Slides.Count)
        pres.Close()
    finally:
        ppt.Quit()


if __name__ == "__main__":
    which = sys.argv[1:] or ["report", "slides"]
    if "report" in which and (DOCS / "Project_Report.docx").exists():
        export_word(DOCS / "Project_Report.docx")
    if "slides" in which and (DOCS / "Project_Presentation.pptx").exists():
        export_ppt(DOCS / "Project_Presentation.pptx")
