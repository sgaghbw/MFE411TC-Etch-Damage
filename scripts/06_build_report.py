"""Step 6 - build the submission-ready report from the Markdown draft.

The module template is an IEEE two-column paper.  This script reproduces that
layout programmatically so the report can be regenerated after any change in the
results, with no manual copy-paste step:

* page 1       - XJTLU cover sheet (single column)
* page 2 top   - title, abstract and keywords spanning both columns
* page 2 onward- two-column body, tables and figures

Output
------
reports/MFE411TC_Report_<name>.docx

Convert it to PDF with:

    powershell -File scripts/docx_to_pdf.ps1

Run
---
    python scripts/06_build_report.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DRAFT = PROJECT_ROOT / "reports" / "report_draft.md"
OUTPUT = PROJECT_ROOT / "reports" / "MFE411TC_Report.docx"

BODY_FONT = "Times New Roman"
BODY_SIZE = Pt(10)

# Cover-sheet fields - edit these before submission.
STUDENT_NAME = "Bowen Huang"
STUDENT_ID = "2685578"
SCHOOL_EMAIL = "Bowen.Huang26@student.xjtlu.edu.cn"

LEARNING_OUTCOMES = [
    "A. Critically explain general concepts, processes, algorithms and methodologies in data mining and big data analytics.",
    "B. Determine appropriate platforms, architectures, algorithms, and techniques to design and implement data-driven solutions to real-world manufacturing and engineering problems.",
    "C. Develop practical skills in using advanced data mining and analytics tools for diverse tasks, including data exploration, machine learning, visualization, and predictive modeling in industrial contexts.",
    "D. Elaborate on the awareness of privacy, security, reliability, and ethical issues in managing and deploying big data solutions in industrial environments.",
    "E. Critically identify challenges and opportunities in intelligent manufacturing and recommend appropriate big data solutions to improve efficiency, quality, and decision-making.",
]


# --------------------------------------------------------------------------- #
# Low-level formatting helpers
# --------------------------------------------------------------------------- #
def set_columns(section, count: int = 2, space_twips: int = 400) -> None:
    """Set the number of text columns on a section."""
    sect_pr = section._sectPr
    columns = sect_pr.find(qn("w:cols"))
    if columns is None:
        columns = OxmlElement("w:cols")
        sect_pr.append(columns)
    columns.set(qn("w:num"), str(count))
    columns.set(qn("w:space"), str(space_twips))


def set_small_caps(run) -> None:
    """Apply the small-caps character property used by IEEE headings."""
    properties = run._element.get_or_add_rPr()
    small_caps = OxmlElement("w:smallCaps")
    properties.append(small_caps)


def style_paragraph(paragraph, size=BODY_SIZE, space_before=0, space_after=0, align=None, line=1.0):
    """Apply consistent paragraph spacing and typography."""
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after = Pt(space_after)
    fmt.line_spacing = line
    if align is not None:
        paragraph.alignment = align


INLINE_PATTERN = re.compile(r"(\*\*.+?\*\*|`.+?`|\*[^*]+?\*)")


def add_inline(paragraph, text: str, size=BODY_SIZE, base_italic: bool = False) -> None:
    """Add text to a paragraph, honouring **bold**, *italic* and `code` markers."""
    for token in INLINE_PATTERN.split(text):
        if not token:
            continue
        bold = italic = code = False
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            token, bold = token[2:-2], True
        elif token.startswith("`") and token.endswith("`") and len(token) > 2:
            token, code = token[1:-1], True
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            token, italic = token[1:-1], True

        run = paragraph.add_run(token)
        run.font.size = size
        run.font.name = "Courier New" if code else BODY_FONT
        run.bold = bold
        run.italic = italic or base_italic


# --------------------------------------------------------------------------- #
# Cover sheet
# --------------------------------------------------------------------------- #
def build_cover(document: Document) -> None:
    """Reproduce the XJTLU cover sheet as page 1."""
    def heading(text: str, size=Pt(14), bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=4):
        paragraph = document.add_paragraph()
        run = paragraph.add_run(text)
        run.bold = bold
        run.font.size = size
        run.font.name = BODY_FONT
        style_paragraph(paragraph, size=size, space_before=before, space_after=after, align=align)
        return paragraph

    heading("Xi'an Jiaotong-Liverpool University", Pt(16), True, WD_ALIGN_PARAGRAPH.CENTER, 0, 6)
    heading("XJTLU Entrepreneur College (Taicang) Cover Sheet", Pt(12), True, WD_ALIGN_PARAGRAPH.CENTER, 0, 6)
    heading("2026-27 Semester 1 - Coursework 1", Pt(11), False, WD_ALIGN_PARAGRAPH.CENTER, 0, 2)
    heading("Postgraduate - Year 1", Pt(11), False, WD_ALIGN_PARAGRAPH.CENTER, 0, 2)
    heading("MFE411TC - Big Data Analysis for Manufacturing", Pt(11), True, WD_ALIGN_PARAGRAPH.CENTER, 0, 2)
    heading("Submission Deadline: 14 December 2026", Pt(10), False, WD_ALIGN_PARAGRAPH.CENTER, 0, 10)

    module_table = document.add_table(rows=2, cols=4)
    module_table.style = "Table Grid"
    module_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header = ["Paper CODE", "Module Leader", "Department", "Email"]
    values = ["MFE411TC", "Nieqing Cao", "School of Intelligent Manufacturing Ecosystem", "Nieqing.Cao@xjtlu.edu.cn"]
    for index, text in enumerate(header):
        cell = module_table.cell(0, index)
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(8)
        run.font.name = BODY_FONT
    for index, text in enumerate(values):
        cell = module_table.cell(1, index)
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.font.size = Pt(8)
        run.font.name = BODY_FONT

    def add_header_value_table(headers, values):
        """Header row plus a value row, matching the cover-sheet layout."""
        table = document.add_table(rows=2, cols=2)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for column, text in enumerate(headers):
            cell = table.cell(0, column)
            cell.text = ""
            run = cell.paragraphs[0].add_run(text)
            run.bold = True
            run.font.size = Pt(9)
            run.font.name = BODY_FONT
        for column, text in enumerate(values):
            cell = table.cell(1, column)
            cell.text = ""
            run = cell.paragraphs[0].add_run(text)
            run.font.size = Pt(9)
            run.font.name = BODY_FONT
        return table

    document.add_paragraph()
    add_header_value_table(["Student Name", "Student ID"], [STUDENT_NAME, STUDENT_ID])

    document.add_paragraph()
    add_header_value_table(
        ["School", "Email"],
        ["School of Intelligent Manufacturing Ecosystem, XJTLU", SCHOOL_EMAIL],
    )

    document.add_paragraph()
    heading("LEARNING OUTCOMES", Pt(10), True, WD_ALIGN_PARAGRAPH.LEFT, 10, 4)
    for outcome in LEARNING_OUTCOMES:
        paragraph = document.add_paragraph()
        run = paragraph.add_run(outcome)
        run.font.size = Pt(9)
        run.font.name = BODY_FONT
        style_paragraph(paragraph, space_after=2)

    document.add_paragraph()
    heading("DECLARATION", Pt(10), True, WD_ALIGN_PARAGRAPH.LEFT, 10, 4)
    declaration = (
        "I certify that I have read and understood the University's Policy for dealing with Plagiarism, "
        "Collusion and the Fabrication of Data. With reference to this policy I certify that my work does "
        "not contain any instances of plagiarism and/or collusion, and does not contain any fabricated data. "
        "By submitting this assignment I formally declare that all of the above information is true to the "
        "best of my knowledge and belief."
    )
    paragraph = document.add_paragraph()
    add_inline(paragraph, declaration, size=Pt(9))
    style_paragraph(paragraph, space_after=6)


# --------------------------------------------------------------------------- #
# Markdown parsing
# --------------------------------------------------------------------------- #
def parse_markdown(text: str):
    """Yield (kind, payload) tuples: heading levels, tables, figures and paragraphs."""
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()

        if not line.strip():
            index += 1
            continue

        if line.startswith("# "):
            index += 1
            continue  # the title is added explicitly by the caller

        if line.startswith("### "):
            yield ("h3", line[4:].strip())
            index += 1
            continue

        if line.startswith("## "):
            yield ("h2", line[3:].strip())
            index += 1
            continue

        if line.startswith("|"):
            block = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                block.append(lines[index])
                index += 1
            yield ("table", block)
            continue

        image = re.match(r"!\[(.+?)\]\((.+?)\)", line.strip())
        if image:
            yield ("figure", (image.group(1), image.group(2)))
            index += 1
            continue

        paragraph_lines = []
        while index < len(lines) and lines[index].strip() and not lines[index].startswith(("#", "|", "!")):
            paragraph_lines.append(lines[index].strip())
            index += 1
        yield ("paragraph", " ".join(paragraph_lines))


def add_table(document: Document, block) -> None:
    """Render a Markdown pipe table as a Word table with 8 pt text."""
    rows = []
    for raw in block:
        cells = [cell.strip() for cell in raw.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells if cell):
            continue  # separator row
        rows.append(cells)

    if not rows:
        return

    n_columns = max(len(row) for row in rows)
    table = document.add_table(rows=len(rows), cols=n_columns)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for row_index, row in enumerate(rows):
        for column_index in range(n_columns):
            text = row[column_index] if column_index < len(row) else ""
            cell = table.cell(row_index, column_index)
            cell.text = ""
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(text)
            run.font.size = Pt(8)
            run.font.name = BODY_FONT
            run.bold = row_index == 0
            style_paragraph(paragraph, size=Pt(8))

    document.add_paragraph()


def add_figure(document: Document, caption: str, relative_path: str) -> None:
    """Insert a centred figure followed by its 8 pt caption."""
    image_path = (PROJECT_ROOT / relative_path.replace("../", "")).resolve()
    if not image_path.exists():
        print(f"  warning: figure not found, skipped: {image_path}")
        return

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image_path), width=Cm(8.4))
    style_paragraph(paragraph, space_before=4, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)

    caption_paragraph = document.add_paragraph()
    run = caption_paragraph.add_run(caption)
    run.font.size = Pt(8)
    run.font.name = BODY_FONT
    style_paragraph(caption_paragraph, space_after=8, align=WD_ALIGN_PARAGRAPH.JUSTIFY)


def main() -> int:
    if not DRAFT.exists():
        print(f"draft not found: {DRAFT}")
        return 1

    text = DRAFT.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ").strip()

    document = Document()
    style = document.styles["Normal"]
    style.font.name = BODY_FONT
    style.font.size = BODY_SIZE
    style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    section = document.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    for attribute in ("top_margin", "bottom_margin"):
        setattr(section, attribute, Cm(1.9))
    section.left_margin = Cm(1.6)
    section.right_margin = Cm(1.6)
    set_columns(section, count=1)

    build_cover(document)

    # ---- title block, spanning both columns -------------------------------- #
    title_section = document.add_section(WD_SECTION.NEW_PAGE)
    set_columns(title_section, count=1)
    for attribute in ("top_margin", "bottom_margin"):
        setattr(title_section, attribute, Cm(1.9))
    title_section.left_margin = Cm(1.6)
    title_section.right_margin = Cm(1.6)

    title_paragraph = document.add_paragraph()
    title_run = title_paragraph.add_run(title)
    # Template: paper title 24 pt.
    title_run.font.size = Pt(24)
    title_run.font.name = BODY_FONT
    style_paragraph(title_paragraph, space_after=8, align=WD_ALIGN_PARAGRAPH.CENTER)

    # Template: author name 11 pt, affiliation 10 pt italic, e-mail 9 pt Courier.
    author_paragraph = document.add_paragraph()
    name_run = author_paragraph.add_run(f"{STUDENT_NAME}\n")
    name_run.font.size = Pt(11)
    name_run.font.name = BODY_FONT

    affiliation_run = author_paragraph.add_run("School of Intelligent Manufacturing Ecosystem, XJTLU\n")
    affiliation_run.font.size = Pt(10)
    affiliation_run.italic = True
    affiliation_run.font.name = BODY_FONT

    email_run = author_paragraph.add_run(SCHOOL_EMAIL)
    email_run.font.size = Pt(9)
    email_run.font.name = "Courier New"

    style_paragraph(author_paragraph, space_after=10, align=WD_ALIGN_PARAGRAPH.CENTER)

    # ---- body --------------------------------------------------------------- #
    # The abstract and keywords span the full page width, as in the IEEE
    # template, so the two-column section is only created when the first real
    # section heading is reached.
    body_section = None
    in_references = False

    def start_body_columns():
        section = document.add_section(WD_SECTION.CONTINUOUS)
        set_columns(section, count=2, space_twips=400)
        for attribute in ("top_margin", "bottom_margin"):
            setattr(section, attribute, Cm(1.9))
        section.left_margin = Cm(1.6)
        section.right_margin = Cm(1.6)
        return section

    for kind, payload in parse_markdown(text):
        if kind == "h2":
            in_references = payload.lower().startswith("references")
            # The abstract is introduced by an inline "Abstract-" run instead of
            # a section heading, matching the module template.
            if payload.lower() == "abstract":
                continue
            if body_section is None:
                body_section = start_body_columns()
            paragraph = document.add_paragraph()
            run = paragraph.add_run(payload.upper() if payload.lower() not in {"references", "appendix"} else payload)
            run.font.size = Pt(10)
            run.font.name = BODY_FONT
            if payload.lower() not in {"references", "appendix"}:
                set_small_caps(run)
            style_paragraph(paragraph, space_before=10, space_after=3, align=WD_ALIGN_PARAGRAPH.CENTER)
            in_abstract = False
            continue

        if kind == "h3":
            paragraph = document.add_paragraph()
            run = paragraph.add_run(payload)
            run.italic = True
            run.font.size = Pt(10)
            run.font.name = BODY_FONT
            style_paragraph(paragraph, space_before=8, space_after=2, align=WD_ALIGN_PARAGRAPH.LEFT)
            continue

        if kind == "table":
            add_table(document, payload)
            continue

        if kind == "figure":
            caption, path = payload
            add_figure(document, caption, path)
            continue

        # paragraph
        text_payload = payload
        if text_payload.startswith("**Keywords**"):
            paragraph = document.add_paragraph()
            add_inline(paragraph, text_payload, size=Pt(9), base_italic=True)
            style_paragraph(paragraph, space_before=4, space_after=8, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            continue

        if in_references:
            paragraph = document.add_paragraph()
            add_inline(paragraph, text_payload, size=Pt(8))
            fmt = paragraph.paragraph_format
            fmt.left_indent = Cm(0.6)
            fmt.first_line_indent = Cm(-0.6)
            style_paragraph(paragraph, space_after=2, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            continue

        if text_payload.startswith("A surge"):
            # Abstract paragraph: 9 pt, prefixed with the template's italic bold
            # "Abstract-" label, kept in the single-column section.
            paragraph = document.add_paragraph()
            prefix = paragraph.add_run("Abstract\u2014")
            prefix.italic = True
            prefix.bold = True
            prefix.font.size = Pt(9)
            prefix.font.name = BODY_FONT
            add_inline(paragraph, text_payload, size=Pt(9))
            style_paragraph(paragraph, space_after=6, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            continue

        if text_payload.startswith("**TABLE"):
            # Template: table caption 8 pt in small caps (not bold).
            paragraph = document.add_paragraph()
            add_inline(paragraph, text_payload, size=Pt(8))
            for run in paragraph.runs:
                run.font.size = Pt(8)
                run.bold = False
                set_small_caps(run)
            style_paragraph(paragraph, space_before=8, space_after=3, align=WD_ALIGN_PARAGRAPH.CENTER)
            continue

        paragraph = document.add_paragraph()
        add_inline(paragraph, text_payload, size=BODY_SIZE)
        style_paragraph(paragraph, space_after=4, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT)
    print(f"report written: {OUTPUT}")
    print("convert to PDF with: powershell -File scripts/docx_to_pdf.ps1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
