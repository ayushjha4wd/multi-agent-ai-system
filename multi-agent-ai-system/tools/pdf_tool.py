"""
PDF export for the final report (Mini Challenge #4: "PDF generation for
reports"). Uses fpdf2, a pure-Python dependency with no system libraries
required.
"""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import XPos, YPos


def _line(pdf: FPDF, height: float, text: str) -> None:
    """multi_cell that always resets the cursor back to the left margin,
    so repeated calls don't drift off the page width (a common fpdf2
    gotcha that raises 'Not enough horizontal space...')."""
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(0, height, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def report_to_pdf(title: str, report_markdown: str, output_path: str) -> str:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    _line(pdf, 10, _latin1(title))
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 11)
    for line in report_markdown.splitlines():
        clean = _latin1(line)
        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 14)
            _line(pdf, 8, clean[2:])
            pdf.set_font("Helvetica", "", 11)
        elif line.startswith("## "):
            pdf.set_font("Helvetica", "B", 12)
            _line(pdf, 8, clean[3:])
            pdf.set_font("Helvetica", "", 11)
        elif line.strip() == "":
            pdf.ln(4)
        else:
            _line(pdf, 6, clean)

    pdf.output(output_path)
    return output_path


def _latin1(text: str) -> str:
    """fpdf2's core fonts are latin-1 only; degrade gracefully for other text."""
    return text.encode("latin-1", "replace").decode("latin-1")
