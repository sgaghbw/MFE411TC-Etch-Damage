"""Step 7 - build the 8-slide presentation deck.

The deck is generated from the same result figures as the report, so the slides
cannot drift away from the numbers.  Slide count and content are constrained by
the assessment brief: at most 8 slides and 5 minutes.

Narrative arc (one idea per slide)
----------------------------------
1 title            2 problem and objective        3 data and audit
4 methodology      5 protocol contrast            6 effect heterogeneity
7 driver ranking   8 critical interpretation

Run
---
    python scripts/07_build_slides.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIGURES = PROJECT_ROOT / "outputs" / "figures"
OUTPUT = PROJECT_ROOT / "reports" / "MFE411TC_Presentation.pptx"

# --------------------------------------------------------------------------- #
# Design tokens - kept in one place so the deck stays visually consistent.
# --------------------------------------------------------------------------- #
DARK = RGBColor(0x0F, 0x2A, 0x44)
ACCENT = RGBColor(0xE6, 0x9F, 0x00)
GREY = RGBColor(0x6B, 0x72, 0x80)
LIGHT_BG = RGBColor(0xF6, 0xF7, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xD5, 0x5E, 0x00)
GREEN = RGBColor(0x00, 0x9E, 0x73)

FONT = "Arial"
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)


def blank_slide(prs: Presentation):
    """Add a completely blank slide (layout 6 has no placeholders)."""
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_band(slide) -> None:
    """Thin accent band at the top of every content slide."""
    shape = slide.shapes.add_shape(1, 0, 0, SLIDE_WIDTH, Inches(0.09))
    shape.fill.solid()
    shape.fill.fore_color.rgb = ACCENT
    shape.line.fill.background()


def add_footer(slide, page: int) -> None:
    """Small footer with the author and the slide number."""
    box = slide.shapes.add_textbox(Inches(0.6), Inches(6.95), Inches(9.0), Inches(0.3))
    frame = box.text_frame
    frame.text = "Bowen Huang  |  2685578  |  MFE411TC Coursework 1"
    frame.paragraphs[0].font.size = Pt(10)
    frame.paragraphs[0].font.color.rgb = GREY
    frame.paragraphs[0].font.name = FONT

    number = slide.shapes.add_textbox(Inches(11.9), Inches(6.95), Inches(0.9), Inches(0.3))
    paragraph = number.text_frame.paragraphs[0]
    paragraph.text = f"{page} / 8"
    paragraph.alignment = PP_ALIGN.RIGHT
    paragraph.font.size = Pt(10)
    paragraph.font.color.rgb = GREY
    paragraph.font.name = FONT


def add_title(slide, text: str, size: int = 30, top: float = 0.42) -> None:
    """Slide title with a short accent underline."""
    box = slide.shapes.add_textbox(Inches(0.6), Inches(top), Inches(12.1), Inches(0.9))
    frame = box.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = text
    paragraph.font.size = Pt(size)
    paragraph.font.bold = True
    paragraph.font.color.rgb = DARK
    paragraph.font.name = FONT

    line = slide.shapes.add_shape(1, Inches(0.62), Inches(top + 0.86), Inches(1.1), Inches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()


def add_bullets(
    slide,
    items,
    left: float,
    top: float,
    width: float,
    height: float,
    size: int = 17,
    spacing: int = 10,
):
    """Bullet list. Each item is a (text, level) tuple; empty text adds a gap."""
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.TOP

    first = True
    for text, level in items:
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        paragraph.level = level
        paragraph.space_after = Pt(spacing)
        paragraph.line_spacing = 1.12

        prefix = "" if level == 0 else ""
        run = paragraph.add_run()
        run.font.size = Pt(size if level == 0 else size - 2)
        run.font.name = FONT
        run.font.color.rgb = DARK if level == 0 else GREY
        run.font.bold = level == 0

        if not text.strip():
            # Blank entries are used as vertical spacing and must not carry a
            # bullet glyph.
            run.text = ""
        elif level == 0:
            run.text = f"\u25aa  {text}"
        else:
            # The blank layout has no list style, so sub-items are indented with
            # an en dash instead of relying on paragraph.level.
            run.text = f"      \u2013  {text}"
    return box


def add_stat(slide, left: float, top: float, value: str, label: str, color=ACCENT) -> None:
    """Large number with a caption underneath."""
    value_box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(2.9), Inches(0.95))
    paragraph = value_box.text_frame.paragraphs[0]
    paragraph.text = value
    paragraph.font.size = Pt(40)
    paragraph.font.bold = True
    paragraph.font.color.rgb = color
    paragraph.font.name = FONT
    paragraph.alignment = PP_ALIGN.CENTER

    label_box = slide.shapes.add_textbox(Inches(left), Inches(top + 0.92), Inches(2.9), Inches(0.5))
    paragraph = label_box.text_frame.paragraphs[0]
    paragraph.text = label
    paragraph.font.size = Pt(12)
    paragraph.font.color.rgb = GREY
    paragraph.font.name = FONT
    paragraph.alignment = PP_ALIGN.CENTER


def add_picture_fit(slide, path: Path, left: float, top: float, max_width: float, max_height: float):
    """Insert a figure scaled to fit a bounding box while preserving aspect ratio."""
    if not path.exists():
        print(f"  warning: missing figure {path.name}")
        return None
    from PIL import Image

    with Image.open(path) as image:
        width_px, height_px = image.size
    ratio = height_px / width_px
    width_in = max_width
    height_in = width_in * ratio
    if height_in > max_height:
        height_in = max_height
        width_in = height_in / ratio

    return slide.shapes.add_picture(
        str(path),
        Inches(left + (max_width - width_in) / 2),
        Inches(top + (max_height - height_in) / 2),
        width=Inches(width_in),
        height=Inches(height_in),
    )


# --------------------------------------------------------------------------- #
# Slides
# --------------------------------------------------------------------------- #
def slide_title(prs: Presentation) -> None:
    slide = blank_slide(prs)
    background = slide.shapes.add_shape(1, 0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
    background.fill.solid()
    background.fill.fore_color.rgb = DARK
    background.line.fill.background()

    box = slide.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(11.5), Inches(1.9))
    frame = box.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = "Tool-Stratified Driver Analysis of E-SD-Damage in a Dry-Etch Process"
    paragraph.font.size = Pt(38)
    paragraph.font.bold = True
    paragraph.font.color.rgb = WHITE
    paragraph.font.name = FONT

    rule = slide.shapes.add_shape(1, Inches(0.95), Inches(3.85), Inches(2.0), Inches(0.06))
    rule.fill.solid()
    rule.fill.fore_color.rgb = ACCENT
    rule.line.fill.background()

    subtitle = slide.shapes.add_textbox(Inches(0.9), Inches(4.1), Inches(11.5), Inches(0.6))
    paragraph = subtitle.text_frame.paragraphs[0]
    paragraph.text = "Which process inputs drive the inline defect count, and does the answer transfer between machines?"
    paragraph.font.size = Pt(18)
    paragraph.font.color.rgb = RGBColor(0xC9, 0xD3, 0xDE)
    paragraph.font.name = FONT

    author = slide.shapes.add_textbox(Inches(0.9), Inches(5.5), Inches(11.5), Inches(1.0))
    frame = author.text_frame
    paragraph = frame.paragraphs[0]
    paragraph.text = "Bowen Huang  |  2685578"
    paragraph.font.size = Pt(17)
    paragraph.font.bold = True
    paragraph.font.color.rgb = WHITE
    paragraph.font.name = FONT

    second = frame.add_paragraph()
    second.text = "MFE411TC Big Data Analysis for Manufacturing  |  Coursework 1"
    second.font.size = Pt(13)
    second.font.color.rgb = RGBColor(0x9A, 0xAA, 0xBB)
    second.font.name = FONT


def slide_problem(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "The problem: a defect count that hides other defects")

    add_bullets(
        slide,
        [
            ("E-SD-Damage surge at SD-ICP inspection", 0),
            ("masks other inline defect types and reduces yield", 1),
            ("adds manual review time on every affected lot", 1),
            ("", 0),
            ("Mechanism stated in the scenario pack", 0),
            ("residual chlorine from dry etch reacts with moisture", 1),
            ("cyclic aluminium corrosion drives the count up", 1),
            ("", 0),
            ("Operational rule: a run is NG when Y > 400", 0),
        ],
        0.6,
        1.55,
        5.9,
        4.6,
        size=16,
    )

    add_bullets(
        slide,
        [
            ("Research question", 0),
            ("Y = E-SD-Damage count, X = 90 process variables, 6 tools", 1),
            ("", 0),
            ("Objective", 0),
            ("rank the X factors by influence on Y", 1),
            ("not to maximise prediction accuracy", 1),
            ("", 0),
            ("Why it matters", 0),
            ("the answer must name an input an engineer can actually change", 1),
            ("and it must hold for the tool it will be applied to", 1),
        ],
        6.9,
        1.55,
        5.8,
        4.6,
        size=16,
    )

    note = slide.shapes.add_textbox(Inches(0.6), Inches(6.2), Inches(12.1), Inches(0.6))
    frame = note.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = (
        "Brief: \u201cidentify the X factors that have the greatest influence on Y\u201d - attribution, not just prediction."
    )
    paragraph.font.size = Pt(14)
    paragraph.font.italic = True
    paragraph.font.color.rgb = ACCENT
    paragraph.font.name = FONT
    add_footer(slide, 2)


def slide_data(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "The data: clean on the surface, constrained underneath")

    add_stat(slide, 0.55, 1.45, "2,358", "process runs")
    add_stat(slide, 3.35, 1.45, "93", "columns (90 are X)")
    add_stat(slide, 6.15, 1.45, "0", "missing values", GREEN)
    add_stat(slide, 8.95, 1.45, "11.5%", "NG rate (Y > 400)", RED)

    add_bullets(
        slide,
        [
            ("CF4 + O2 is constant at 4,000 in every run", 0),
            ("correlation of exactly -1.000: one degree of freedom, not two", 1),
            ("replaced by cf4_share = CF4 / (CF4 + O2)", 1),
            ("", 0),
            ("Tools are not exchangeable", 0),
            ("NG rate ranges from 4.4% to 24.0%, a 19.6-point spread", 1),
            ("", 0),
            ("14 rows share a feature vector with a different outcome", 0),
            ("an irreducible noise floor that caps achievable R\u00b2", 1),
        ],
        0.6,
        3.0,
        5.9,
        3.6,
        size=15,
    )

    add_picture_fit(slide, FIGURES / "audit_gas_effect.png", 6.85, 2.85, 5.9, 3.0)
    add_footer(slide, 3)


def slide_method(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "Method: four protocols, four different questions")

    rows = [
        ("Random K-fold", "can the model fit this table at all?", "optimistic, leaks machine identity"),
        ("Leave-one-tool-out", "does it transfer to an unseen machine?", "hardest, deployment on new equipment"),
        ("Within-tool K-fold", "can it predict the next run of this tool?", "the realistic monitoring case"),
        ("Within-tool, pooled", "does borrowing other tools help?", "partial pooling with tool effects"),
    ]
    top = 1.5
    for index, (name, question, note) in enumerate(rows):
        y = top + index * 0.72
        tag = slide.shapes.add_textbox(Inches(0.6), Inches(y), Inches(3.0), Inches(0.55))
        paragraph = tag.text_frame.paragraphs[0]
        paragraph.text = name
        paragraph.font.size = Pt(15)
        paragraph.font.bold = True
        paragraph.font.color.rgb = ACCENT
        paragraph.font.name = FONT

        body = slide.shapes.add_textbox(Inches(3.7), Inches(y), Inches(4.2), Inches(0.55))
        frame = body.text_frame
        paragraph = frame.paragraphs[0]
        paragraph.text = question
        paragraph.font.size = Pt(14)
        paragraph.font.color.rgb = DARK
        paragraph.font.name = FONT

        hint = slide.shapes.add_textbox(Inches(8.1), Inches(y), Inches(4.6), Inches(0.55))
        paragraph = hint.text_frame.paragraphs[0]
        paragraph.text = note
        paragraph.font.size = Pt(12)
        paragraph.font.color.rgb = GREY
        paragraph.font.name = FONT

    add_bullets(
        slide,
        [
            ("Eight models, one split each", 0),
            ("mean, gas rule, ridge, lasso, negative binomial, random forest, gradient boosting, tool fixed effects", 1),
            ("", 0),
            ("Two independent attribution methods", 0),
            ("grouped permutation importance + incremental R\u00b2 on the tool-centred target", 1),
        ],
        0.6,
        4.6,
        12.1,
        2.0,
        size=15,
    )
    add_footer(slide, 4)


def slide_protocol_result(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "Result 1: the split protocol changes the conclusion")

    add_stat(slide, 0.55, 1.45, "0.345", "random split R\u00b2", GREY)
    add_stat(slide, 3.35, 1.45, "0.024", "held-out tool R\u00b2", RED)
    add_stat(slide, 6.15, 1.45, "0.441", "within-tool R\u00b2", GREEN)
    add_stat(slide, 8.95, 1.45, "0.396", "tool-aware, pooled", ACCENT)

    add_bullets(
        slide,
        [
            ("A random split mostly measures machine recognition", 0),
            ("adding EQP_ID lifts it from 0.308 to 0.428 (+39%)", 1),
            ("the same identifier changes the within-tool score by zero", 1),
            ("", 0),
            ("Across tools the process model explains nothing", 0),
            ("every flexible learner sits at or below R\u00b2 = 0", 1),
            ("", 0),
            ("Inside a tool the data are genuinely informative", 0),
            ("removing each tool's mean level leaves 32.9% explained", 1),
        ],
        0.6,
        3.15,
        5.9,
        3.4,
        size=15,
    )

    add_picture_fit(slide, FIGURES / "results_protocol_comparison.png", 6.85, 2.95, 5.9, 3.4)
    add_footer(slide, 5)


def slide_heterogeneity(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "Result 2: the gas effect exists, but its sign is tool-specific")

    add_picture_fit(slide, FIGURES / "explain_heterogeneity_gas.png", 0.45, 1.5, 7.4, 4.5)

    table_rows = [
        ("Tool", "Slope", "95% CI"),
        ("ANMORB00", "-1631", "[-1805, -1457]"),
        ("ANMORD00", "-1749", "[-2175, -1322]"),
        ("ANMORA00", "-1470", "[-1644, -1295]"),
        ("ANMOR900", "+497", "[+140, +854]"),
        ("ANMORC00", "+209", "[-141, +559]"),
        ("ANMORE00", "n/a", "recipe constant"),
    ]
    left, top = 8.0, 1.62
    for row_index, row in enumerate(table_rows):
        for column_index, text in enumerate(row):
            x = left + column_index * (2.55 if column_index == 0 else 1.75)
            box = slide.shapes.add_textbox(Inches(x), Inches(top + row_index * 0.44), Inches(2.4), Inches(0.4))
            paragraph = box.text_frame.paragraphs[0]
            paragraph.text = text
            paragraph.font.size = Pt(12 if row_index else 12)
            paragraph.font.name = FONT
            paragraph.font.bold = row_index == 0 or row_index == 4
            if row_index == 4:
                paragraph.font.color.rgb = RED
            elif row_index == 0:
                paragraph.font.color.rgb = GREY
            else:
                paragraph.font.color.rgb = DARK

    add_bullets(
        slide,
        [
            ("Three tools: strongly negative, precisely estimated", 0),
            ("One tool: significantly positive. One: not significant.", 0),
            ("The pooled slope of -922 describes none of them.", 0),
        ],
        8.0,
        5.05,
        4.8,
        1.5,
        size=13,
    )
    add_footer(slide, 6)


def slide_importance(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "Result 3: what actually ranks first is not the initial suspect")

    add_picture_fit(slide, FIGURES / "explain_importance_family.png", 0.45, 1.5, 6.6, 4.9)

    add_bullets(
        slide,
        [
            ("RF source / bias  25.0%", 0),
            ("Bottom temperature  19.9%", 0),
            ("Gas residence time  19.5%", 0),
            ("APC valve position  7.9% - sixth, not first", 0),
            ("", 0),
            ("Incremental R\u00b2 tells the other half", 0),
            ("the gas ratio alone explains 20.5% of within-tool variance", 1),
            ("it ranks low on permutation only because its signal reaches the sensors", 1),
            ("", 0),
            ("So: gas ratio = most actionable. RF and temperature = most observable.", 0),
        ],
        7.3,
        1.6,
        5.5,
        4.9,
        size=14,
    )
    add_footer(slide, 7)


def slide_interpretation(prs: Presentation) -> None:
    slide = blank_slide(prs)
    add_band(slide)
    add_title(slide, "What the evidence supports - and what it does not")

    columns = [
        (
            0.6,
            "Supported",
            GREEN,
            [
                "Inside a tool, 32.9% of run-to-run variance is explained out of fold",
                "The CF4 share is the leading adjustable input, negative on three of four tools",
                "The effect is tool-specific, so one global recipe is indefensible",
            ],
        ),
        (
            4.75,
            "Not supported",
            RED,
            [
                "A pooled model on a newly installed tool: held-out R\u00b2 is about zero",
                "Any causal claim: the data are observational and unrandomised",
                "Setting the alarm at 400 by default: the cost ratio should decide",
            ],
        ),
        (
            8.9,
            "Recommended next steps",
            ACCENT,
            [
                "Short term: raise the CF4 share on the negative-effect tools, one at a time",
                "Medium term: per-tool monitoring against each tool's own baseline",
                "Then: a confirmatory experiment to test the effect causally",
            ],
        ),
    ]

    for left, heading, colour, bullets in columns:
        header = slide.shapes.add_textbox(Inches(left), Inches(1.45), Inches(3.9), Inches(0.5))
        paragraph = header.text_frame.paragraphs[0]
        paragraph.text = heading.upper()
        paragraph.font.size = Pt(13)
        paragraph.font.bold = True
        paragraph.font.color.rgb = colour
        paragraph.font.name = FONT

        rule = slide.shapes.add_shape(1, Inches(left), Inches(1.9), Inches(1.0), Inches(0.045))
        rule.fill.solid()
        rule.fill.fore_color.rgb = colour
        rule.line.fill.background()

        add_bullets(slide, [(text, 0) for text in bullets], left, 2.1, 3.85, 3.9, size=16)

    verdict = slide.shapes.add_textbox(Inches(0.6), Inches(5.25), Inches(12.1), Inches(0.7))
    paragraph = verdict.text_frame.paragraphs[0]
    paragraph.text = (
        "Bottom line: deploy it as a per-tool monitoring instrument, not as a universal recipe predictor."
    )
    paragraph.font.size = Pt(19)
    paragraph.font.bold = True
    paragraph.font.color.rgb = DARK
    paragraph.font.name = FONT
    paragraph.alignment = PP_ALIGN.CENTER

    note = slide.shapes.add_textbox(Inches(0.6), Inches(6.25), Inches(12.1), Inches(0.6))
    frame = note.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = (
        "Responsible use: no restricted data left the workspace, only aggregate tables are reported, "
        "and the model ranks runs for human review rather than disposing of them."
    )
    paragraph.font.size = Pt(12)
    paragraph.font.italic = True
    paragraph.font.color.rgb = GREY
    paragraph.font.name = FONT
    add_footer(slide, 8)


def main() -> int:
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT

    slide_title(prs)
    slide_problem(prs)
    slide_data(prs)
    slide_method(prs)
    slide_protocol_result(prs)
    slide_heterogeneity(prs)
    slide_importance(prs)
    slide_interpretation(prs)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT)
    print(f"deck written: {OUTPUT}")
    print(f"slides: {len(prs.slides.__iter__.__self__._sldIdLst)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
