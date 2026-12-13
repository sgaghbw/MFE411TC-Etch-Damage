"""Step 8 - Chinese-language study version of the presentation deck.

This deck is a *practice aid*, not a submission artefact.  It carries the same
eight slides and the same numbers as the English deck, translated into Chinese so
the presenter can rehearse the argument before delivering it in English.

Design differences from `07_build_slides.py`
--------------------------------------------
* body font is Microsoft YaHei (Arial has no CJK glyphs);
* text is set slightly larger because Chinese characters carry more visual
  weight per line;
* technical terms keep the English term in brackets on first use so the spoken
  English wording stays recognisable.

Run
---
    python scripts/08_build_slides_cn.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIGURES = PROJECT_ROOT / "outputs" / "figures"
OUTPUT = PROJECT_ROOT / "reports" / "MFE411TC_Presentation_CN.pptx"

DARK = RGBColor(0x0F, 0x2A, 0x44)
ACCENT = RGBColor(0xE6, 0x9F, 0x00)
GREY = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xD5, 0x5E, 0x00)
GREEN = RGBColor(0x00, 0x9E, 0x73)

FONT = "Microsoft YaHei"
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)


def apply_font(run, size: int, bold: bool = False, colour=DARK, italic: bool = False) -> None:
    """Set size, colour and a CJK-capable typeface on a run.

    python-pptx only writes the Latin typeface, so the East Asian typeface is
    added explicitly; without it PowerPoint may fall back to a font that renders
    Chinese with the wrong metrics.
    """
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = colour
    run.font.name = FONT
    properties = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        element = properties.find(qn(tag))
        if element is None:
            element = etree.SubElement(properties, qn(tag))
        element.set("typeface", FONT)


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def band(slide):
    shape = slide.shapes.add_shape(1, 0, 0, SLIDE_WIDTH, Inches(0.09))
    shape.fill.solid()
    shape.fill.fore_color.rgb = ACCENT
    shape.line.fill.background()


def footer(slide, page: int):
    box = slide.shapes.add_textbox(Inches(0.6), Inches(6.95), Inches(9.0), Inches(0.3))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = "Bowen Huang  |  2685578  |  MFE411TC Coursework 1"
    apply_font(run, 10, colour=GREY)

    number = slide.shapes.add_textbox(Inches(11.9), Inches(6.95), Inches(0.9), Inches(0.3))
    paragraph = number.text_frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.RIGHT
    run = paragraph.add_run()
    run.text = f"{page} / 8"
    apply_font(run, 10, colour=GREY)


def title(slide, text: str, size: int = 30):
    box = slide.shapes.add_textbox(Inches(0.6), Inches(0.42), Inches(12.1), Inches(0.95))
    frame = box.text_frame
    frame.word_wrap = True
    run = frame.paragraphs[0].add_run()
    run.text = text
    apply_font(run, size, bold=True)

    line = slide.shapes.add_shape(1, Inches(0.62), Inches(1.28), Inches(1.1), Inches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()


def bullets(slide, items, left, top, width, height, size=16, spacing=10):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.TOP

    first = True
    for text, level in items:
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        paragraph.space_after = Pt(spacing)
        paragraph.line_spacing = 1.15

        run = paragraph.add_run()
        if not text.strip():
            run.text = ""
            apply_font(run, size)
        elif level == 0:
            run.text = f"\u25aa  {text}"
            apply_font(run, size, bold=True)
        else:
            run.text = f"      \u2013  {text}"
            apply_font(run, size - 2, colour=GREY)


def stat(slide, left, value, label, colour=ACCENT):
    value_box = slide.shapes.add_textbox(Inches(left), Inches(1.45), Inches(2.9), Inches(0.95))
    value_box.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    run = value_box.text_frame.paragraphs[0].add_run()
    run.text = value
    apply_font(run, 40, bold=True, colour=colour)

    label_box = slide.shapes.add_textbox(Inches(left), Inches(2.37), Inches(2.9), Inches(0.5))
    label_box.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    run = label_box.text_frame.paragraphs[0].add_run()
    run.text = label
    apply_font(run, 12, colour=GREY)


def picture(slide, name: str, left, top, max_width, max_height):
    path = FIGURES / name
    if not path.exists():
        print(f"  warning: missing {name}")
        return
    from PIL import Image

    with Image.open(path) as image:
        width_px, height_px = image.size
    ratio = height_px / width_px
    width_in = max_width
    height_in = width_in * ratio
    if height_in > max_height:
        height_in = max_height
        width_in = height_in / ratio
    slide.shapes.add_picture(
        str(path),
        Inches(left + (max_width - width_in) / 2),
        Inches(top + (max_height - height_in) / 2),
        width=Inches(width_in),
        height=Inches(height_in),
    )


# --------------------------------------------------------------------------- #
def slide_title(prs):
    slide = blank(prs)
    background = slide.shapes.add_shape(1, 0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
    background.fill.solid()
    background.fill.fore_color.rgb = DARK
    background.line.fill.background()

    box = slide.shapes.add_textbox(Inches(0.9), Inches(1.75), Inches(11.5), Inches(2.0))
    frame = box.text_frame
    frame.word_wrap = True
    run = frame.paragraphs[0].add_run()
    run.text = "干法刻蚀工序中 E-SD-Damage 的分机台驱动因子分析"
    apply_font(run, 38, bold=True, colour=WHITE)

    rule = slide.shapes.add_shape(1, Inches(0.95), Inches(3.85), Inches(2.0), Inches(0.06))
    rule.fill.solid()
    rule.fill.fore_color.rgb = ACCENT
    rule.line.fill.background()

    subtitle = slide.shapes.add_textbox(Inches(0.9), Inches(4.15), Inches(11.5), Inches(0.7))
    subtitle.text_frame.word_wrap = True
    run = subtitle.text_frame.paragraphs[0].add_run()
    run.text = "哪些工艺参数驱动了在线缺陷数？这一结论能否跨机台迁移？"
    apply_font(run, 18, colour=RGBColor(0xC9, 0xD3, 0xDE))

    author = slide.shapes.add_textbox(Inches(0.9), Inches(5.55), Inches(11.5), Inches(1.0))
    frame = author.text_frame
    run = frame.paragraphs[0].add_run()
    run.text = "Bowen Huang  |  2685578"
    apply_font(run, 17, bold=True, colour=WHITE)

    second = frame.add_paragraph()
    run = second.add_run()
    run.text = "MFE411TC 制造大数据分析  |  Coursework 1"
    apply_font(run, 13, colour=RGBColor(0x9A, 0xAA, 0xBB))


def slide_problem(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "问题：一个会掩盖其他缺陷的缺陷计数")

    bullets(
        slide,
        [
            ("SD-ICP 站点 E-SD-Damage 爆量", 0),
            ("掩盖其他在线缺陷类型，拉低良率", 1),
            ("增加每批次的判片时间", 1),
            ("", 0),
            ("场景包给出的机理", 0),
            ("刻蚀残留氯与水分反应", 1),
            ("铝的循环腐蚀推高计数", 1),
            ("", 0),
            ("运行规则：Y > 400 判为 NG", 0),
        ],
        0.6,
        1.55,
        5.9,
        4.6,
        size=16,
    )

    bullets(
        slide,
        [
            ("研究问题", 0),
            ("Y = E-SD-Damage 计数；X = 90 个工艺变量；6 台机", 1),
            ("", 0),
            ("目标", 0),
            ("按影响力对 X 因子排序", 1),
            ("而非追求预测精度", 1),
            ("", 0),
            ("为什么重要", 0),
            ("答案必须指向工程师能实际调节的输入", 1),
            ("且必须对将要应用的那台机成立", 1),
        ],
        6.9,
        1.55,
        5.8,
        4.6,
        size=16,
    )

    note = slide.shapes.add_textbox(Inches(0.6), Inches(6.2), Inches(12.1), Inches(0.6))
    note.text_frame.word_wrap = True
    run = note.text_frame.paragraphs[0].add_run()
    run.text = "任务原话：「找出对 Y 影响最大的 X 因素」—— 是归因，不只是预测。"
    apply_font(run, 14, italic=True, colour=ACCENT)
    footer(slide, 2)


def slide_data(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "数据：表面干净，底层有约束")

    stat(slide, 0.55, "2,358", "生产运行批次")
    stat(slide, 3.35, "93", "列（其中 90 个是 X）")
    stat(slide, 6.15, "0", "缺失值", GREEN)
    stat(slide, 8.95, "11.5%", "NG 率（Y > 400）", RED)

    bullets(
        slide,
        [
            ("CF4 + O2 在每次运行中恒为 4,000", 0),
            ("相关系数恰好 −1.000：只有一个自由度，不是两个", 1),
            ("已替换为 cf4_share = CF4 / (CF4 + O2)", 1),
            ("", 0),
            ("机台之间不可互换", 0),
            ("NG 率从 4.4% 到 24.0%，相差 19.6 个百分点", 1),
            ("", 0),
            ("14 行特征向量相同但结果不同", 0),
            ("构成不可消除的噪声下限，限制可达 R²", 1),
        ],
        0.6,
        3.0,
        5.9,
        3.5,
        size=15,
    )

    picture(slide, "audit_gas_effect.png", 6.85, 2.85, 5.9, 3.0)
    footer(slide, 3)


def slide_method(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "方法：四种协议，回答四个不同问题")

    rows = [
        ("随机 K 折", "模型能否拟合这张表？", "乐观，泄漏机台身份"),
        ("留一机台", "能否迁移到未见过的机台？", "最难，对应新设备部署"),
        ("机台内 K 折", "能否预测本机台的下一次运行？", "真实的监测场景"),
        ("机台内 + 池化", "借用其他机台是否有帮助？", "带机台效应的部分池化"),
    ]
    for index, (name, question, note) in enumerate(rows):
        y = 1.5 + index * 0.72
        tag = slide.shapes.add_textbox(Inches(0.6), Inches(y), Inches(3.0), Inches(0.55))
        run = tag.text_frame.paragraphs[0].add_run()
        run.text = name
        apply_font(run, 15, bold=True, colour=ACCENT)

        body = slide.shapes.add_textbox(Inches(3.7), Inches(y), Inches(4.3), Inches(0.55))
        run = body.text_frame.paragraphs[0].add_run()
        run.text = question
        apply_font(run, 14)

        hint = slide.shapes.add_textbox(Inches(8.1), Inches(y), Inches(4.6), Inches(0.55))
        run = hint.text_frame.paragraphs[0].add_run()
        run.text = note
        apply_font(run, 12, colour=GREY)

    bullets(
        slide,
        [
            ("八个模型，每种协议同一套切分", 0),
            ("均值、气体规则、岭回归、Lasso、负二项、随机森林、梯度提升、机台固定效应", 1),
            ("", 0),
            ("三种归因方法，作用在同一个模型上", 0),
            ("SHAP ＋ 置换重要性 ＋ 增量 R²", 1),
        ],
        0.6,
        4.6,
        12.1,
        2.0,
        size=15,
    )
    footer(slide, 4)


def slide_protocol_result(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "结果一：切分协议改变了结论")

    stat(slide, 0.55, "0.345", "随机切分 R²", GREY)
    stat(slide, 3.35, "0.024", "留出整台机 R²", RED)
    stat(slide, 6.15, "0.441", "机台内 R²", GREEN)
    stat(slide, 8.95, "0.396", "机台感知池化", ACCENT)

    bullets(
        slide,
        [
            ("随机切分主要测的是「认机器」", 0),
            ("加入 EQP_ID 后从 0.308 升到 0.428（+39%）", 1),
            ("同一标识符对机台内分数的影响为零", 1),
            ("", 0),
            ("跨机台时工艺模型解释不了任何东西", 0),
            ("所有灵活学习器的 R² 都在 0 或以下", 1),
            ("", 0),
            ("机台内数据确实有信息", 0),
            ("去除各机台均值后仍有 32.9% 被解释", 1),
        ],
        0.6,
        3.15,
        5.9,
        3.4,
        size=15,
    )

    picture(slide, "results_protocol_comparison.png", 6.85, 2.95, 5.9, 3.4)
    footer(slide, 5)


def slide_heterogeneity(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "结果二：气体效应存在，但符号随机台而变")

    picture(slide, "explain_heterogeneity_gas.png", 0.45, 1.5, 7.4, 4.5)

    rows = [
        ("机台", "斜率", "95% 置信区间"),
        ("ANMORB00", "-1631", "[-1805, -1457]"),
        ("ANMORD00", "-1749", "[-2175, -1322]"),
        ("ANMORA00", "-1470", "[-1644, -1295]"),
        ("ANMOR900", "+497", "[+140, +854]"),
        ("ANMORC00", "+209", "[-141, +559]"),
        ("ANMORE00", "不适用", "配方恒定"),
    ]
    for row_index, row in enumerate(rows):
        for column_index, text in enumerate(row):
            x = 8.0 + column_index * (2.55 if column_index == 0 else 1.75)
            box = slide.shapes.add_textbox(Inches(x), Inches(1.62 + row_index * 0.44), Inches(2.4), Inches(0.4))
            run = box.text_frame.paragraphs[0].add_run()
            run.text = text
            if row_index == 0:
                apply_font(run, 12, colour=GREY)
            elif row_index == 4:
                apply_font(run, 12, bold=True, colour=RED)
            else:
                apply_font(run, 12)

    bullets(
        slide,
        [
            ("三台机：强负效应，估计精确", 0),
            ("一台机：显著为正；一台：不显著", 0),
            ("合并斜率 −922 无法描述其中任何一台", 0),
        ],
        8.0,
        5.05,
        4.8,
        1.5,
        size=13,
    )
    footer(slide, 6)


def slide_importance(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "结果三：三种方法，三个不同的第一")

    picture(slide, "explain_shap_family.png", 0.45, 1.5, 6.2, 4.7)

    bullets(
        slide,
        [
            ("SHAP：背吹流量 18.0%、气体配比 16.4%、APC 12.2%", 0),
            ("置换重要性：RF 源 25.0%、温度 19.9%、驻留时间 19.5%", 0),
            ("增量 R²：气体配比单独 20.5%", 0),
            ("", 0),
            ("为什么三种结果不同：中介效应", 0),
            ("气体改变等离子体，等离子体再改变传感器读数", 1),
            ("", 0),
            ("但 APC 阀从来不是第一：分别排第 3、第 6、第 3", 0),
            ("气体＝可操作；RF 与温度＝可观测", 0),
        ],
        7.0,
        1.55,
        5.7,
        4.9,
        size=14,
    )
    footer(slide, 7)


def slide_interpretation(prs):
    slide = blank(prs)
    band(slide)
    title(slide, "证据支持什么，不支持什么")

    columns = [
        (
            0.6,
            "支持",
            GREEN,
            [
                "机台内 32.9% 的批间方差可在折外被解释",
                "CF4 份额是首要可调输入，四台可识别机台中三台为负",
                "效应具机台特异性，单一全局配方站不住脚",
            ],
        ),
        (
            4.75,
            "不支持",
            RED,
            [
                "把池化模型用于新装机台：留出 R² 约为 0",
                "任何因果论断：数据是观测性的，未随机化",
                "默认以 400 设报警阈值：应由成本比决定",
            ],
        ),
        (
            8.9,
            "建议这样处理",
            ACCENT,
            [
                "在 B / D / A 三台机上提高 CF4 份额，一次只动一台，跑一批做对比",
                "先不要动 ANMOR900：它的斜率是正的，同样调整会让结果变差",
                "把模型按机台部署成监测工具，而不是配方预测器",
                "任何产线变更之前，先做一次验证性试验",
            ],
        ),
    ]

    for left, heading, colour, items in columns:
        header = slide.shapes.add_textbox(Inches(left), Inches(1.45), Inches(3.9), Inches(0.5))
        run = header.text_frame.paragraphs[0].add_run()
        run.text = heading
        apply_font(run, 15, bold=True, colour=colour)

        rule = slide.shapes.add_shape(1, Inches(left), Inches(1.9), Inches(1.0), Inches(0.045))
        rule.fill.solid()
        rule.fill.fore_color.rgb = colour
        rule.line.fill.background()

        bullets(slide, [(text, 0) for text in items], left, 2.1, 3.85, 3.4, size=15)
    verdict = slide.shapes.add_textbox(Inches(0.6), Inches(5.3), Inches(12.1), Inches(0.7))
    verdict.text_frame.word_align = None
    paragraph = verdict.text_frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = "底线：把它作为分机台监测工具部署，而不是通用配方预测器。"
    apply_font(run, 19, bold=True)

    note = slide.shapes.add_textbox(Inches(0.6), Inches(6.2), Inches(12.1), Inches(0.6))
    note.text_frame.word_wrap = True
    run = note.text_frame.paragraphs[0].add_run()
    run.text = "负责任使用：仅报告聚合结果，受限数据未离开工作区，模型只排序供人工复核，不做自动处置。"
    apply_font(run, 12, italic=True, colour=GREY)
    footer(slide, 8)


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
    print(f"Chinese deck written: {OUTPUT}")
    print("slides: 8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
