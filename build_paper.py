# -*- coding: utf-8 -*-
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph as RLParagraph, Spacer, PageBreak,
    Table, TableStyle, Image as RLImage, KeepTogether, NextPageTemplate,
)

BASE = Path(__file__).resolve().parent
EQ = BASE / "eqs"
EQ.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------------
pdfmetrics.registerFont(TTFont("YaHei", r"C:\Windows\Fonts\msyh.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("YaHeiBold", r"C:\Windows\Fonts\msyhbd.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("CambriaMath", r"C:\Windows\Fonts\cambria.ttc", subfontIndex=1))
pdfmetrics.registerFont(TTFont("Cambria", r"C:\Windows\Fonts\cambria.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("Consolas", r"C:\Windows\Fonts\consola.ttf"))
pdfmetrics.registerFont(TTFont("ConsolasBold", r"C:\Windows\Fonts\consolab.ttf"))
pdfmetrics.registerFont(TTFont(
    "Mono",
    os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSansMono.ttf"),
))
pdfmetrics.registerFont(TTFont(
    "DejaVuSans",
    os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf"),
))
pdfmetrics.registerFontFamily("YaHei", normal="YaHei", bold="YaHeiBold", italic="YaHei", boldItalic="YaHeiBold")

MATH_CHARS = set(
    "∃∀∈ℕℝℂℤℚℍ≤≥⌊⌋∧→¬×·∑√∞π≠₊∣⊂⊆∪∩≈"
    "αβγδεθλμρστφχψω"
)


TAG_RE = re.compile(r"(<[^>]+>)")


def rich(s: str, kinsoku: bool = True) -> str:
    """Keep ReportLab tags, escape ampersands, and wrap math glyphs in DejaVu Sans."""
    out = []
    for part in TAG_RE.split(s):
        if part.startswith("<") and part.endswith(">"):
            out.append(part)
        else:
            # Preserve existing XML entities such as &gt;, &lt;, &amp;.
            part = re.sub(r"&(?!(?:gt|lt|amp|quot|#\d+|#x[0-9A-Fa-f]+);)", "&amp;", part)
            for ch in part:
                if ch in "⌊⌋":
                    out.append(f'<font name="DejaVuSans" size="10">{ch}</font>')
                elif ch in MATH_CHARS:
                    out.append(f'<font name="DejaVuSans">{ch}</font>')
                else:
                    out.append(ch)
    return "".join(out)


class Paragraph(RLParagraph):
    """Paragraph that automatically applies the math-glyph font fallback."""

    def __init__(self, text, style=None, *args, **kwargs):
        s = str(text)
        if '<font name="DejaVuSans">' not in s and '<font name="CambriaMath">' not in s:
            s = rich(s)
        super().__init__(s, style, *args, **kwargs)


# ----------------------------------------------------------------------------
# Equation images
# ----------------------------------------------------------------------------
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.family"] = "STIXGeneral"


def make_eq(name: str, tex: str, fontsize: float = 12.0) -> Path:
    path = EQ / f"{name}.png"
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${tex}$", fontsize=fontsize, color="black")
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.035,
                facecolor="white", transparent=False)
    plt.close(fig)
    return path


eq_target = make_eq(
    "target",
    r"\exists c>0\ \forall x\in\mathbb{N},\ x\geq 10^6:\ "
    r"\#\{n\in(x,x+123L(x)^2]\cap\mathbb{N}:R(n)>0\}\ \geq\ 1+\lfloor cL(x)^2\rfloor",
    11.5,
)
eq_density = make_eq(
    "density",
    r"\frac{G(x)}{|E(x)|}\ \geq\ \frac{1+\lfloor cL(x)^2\rfloor}{61.5L(x)^2+1}"
    r"\ \longrightarrow\ \frac{2c}{123}",
    13.0,
)
eq_step = make_eq(
    "step",
    r"s(y)=y+123L(y)^2,\qquad s^{[k]}(x)\ \geq\ x+123kL(x)^2",
    13.0,
)
eq_grh = make_eq(
    "grh",
    r"N^2\leq H^3,\qquad H=123L(N)^2\ \Longrightarrow\ N\leq 123^{3/2}L(N)^3",
    13.0,
)
eq_exception = make_eq(
    "exception",
    r"\frac{Cx/(\log x)^{21}}{123(\log x)^2}"
    r"=\frac{Cx}{123(\log x)^{23}}\longrightarrow\infty",
    13.0,
)
eq_finite = make_eq(
    "finite",
    r"\forall n\leq 4\cdot10^{18},\ 2\mid n,\ n\geq 4"
    r"\ \Longrightarrow\ \exists p,q\ \mathrm{prime}:\ n=p+q",
    12.5,
)

from PIL import Image as PILImage

# ReportLab's built-in CJK "cannot start line" table covers Japanese punctuation
# but not the full-width Chinese comma/semicolon/colon.  Extend it so a line never
# begins with these characters (they hang at the end of the previous line).
import reportlab.lib.textsplit as _textsplit
import reportlab.platypus.paragraph as _rl_paragraph
_textsplit.ALL_CANNOT_START += "，；：、”’」』》"
_rl_paragraph.ALL_CANNOT_START = _textsplit.ALL_CANNOT_START


def eq_flowable(path: Path, number: str, max_width: float):
    im = RLImage(str(path))
    iw, ih = im.imageWidth, im.imageHeight
    natural_w = iw * 72.0 / 300.0
    w = min(max_width, natural_w)
    h = ih * w / iw
    im = RLImage(str(path), width=w, height=h)
    num = Paragraph(f"({number})", eqnum_style)
    tbl = Table([[im, num]], colWidths=[max_width - 26, 26])
    tbl.setStyle(TableStyle([
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


# ----------------------------------------------------------------------------
# Styles
# ----------------------------------------------------------------------------
NAVY = colors.HexColor("#1F3864")
BLUE = colors.HexColor("#2F5597")
GRAY = colors.HexColor("#666666")
LIGHT = colors.HexColor("#F3F5F9")
BORDER = colors.HexColor("#C9D3E0")

styles = getSampleStyleSheet()

body = ParagraphStyle(
    "body", fontName="YaHei", fontSize=10.5, leading=18.2,
    alignment=TA_JUSTIFY, firstLineIndent=21, spaceAfter=7,
    wordWrap="CJK", splitLongWords=1, textColor=colors.black,
)
body_noindent = ParagraphStyle(
    "body_noindent", parent=body, firstLineIndent=0,
)
body_small = ParagraphStyle(
    "body_small", parent=body, fontSize=9.6, leading=16.2, firstLineIndent=19,
)
abstract_style = ParagraphStyle(
    "abstract", fontName="YaHei", fontSize=9.1, leading=15.2,
    alignment=TA_JUSTIFY, firstLineIndent=0, wordWrap="CJK", splitLongWords=1,
)
abstract_en = ParagraphStyle(
    "abstract_en", fontName="Cambria", fontSize=8.6, leading=13.0,
    alignment=TA_LEFT, firstLineIndent=0, wordWrap="LTR",
)
keywords_style = ParagraphStyle(
    "keywords", fontName="YaHei", fontSize=8.8, leading=14.4,
    alignment=TA_LEFT, firstLineIndent=0, wordWrap="CJK",
)
title_style = ParagraphStyle(
    "title", fontName="YaHeiBold", fontSize=19, leading=27,
    alignment=TA_CENTER, textColor=NAVY, spaceAfter=8,
)
subtitle_style = ParagraphStyle(
    "subtitle", fontName="YaHei", fontSize=11, leading=17,
    alignment=TA_CENTER, textColor=GRAY, spaceAfter=3,
)
engtitle_style = ParagraphStyle(
    "engtitle", fontName="Cambria", fontSize=10, leading=14,
    alignment=TA_CENTER, textColor=GRAY, spaceAfter=9,
)
author_style = ParagraphStyle(
    "author", fontName="YaHei", fontSize=10.5, leading=17,
    alignment=TA_CENTER, spaceAfter=2,
)
affil_style = ParagraphStyle(
    "affil", fontName="YaHei", fontSize=8.8, leading=13,
    alignment=TA_CENTER, textColor=GRAY, spaceAfter=2,
)
date_style = ParagraphStyle(
    "date", fontName="YaHei", fontSize=8.8, leading=13,
    alignment=TA_CENTER, textColor=GRAY,
)
h1 = ParagraphStyle(
    "h1", fontName="YaHeiBold", fontSize=14, leading=22,
    textColor=NAVY, spaceBefore=18, spaceAfter=8, wordWrap="CJK",
)
h2 = ParagraphStyle(
    "h2", fontName="YaHeiBold", fontSize=11.5, leading=19,
    textColor=BLUE, spaceBefore=11, spaceAfter=5, wordWrap="CJK",
)
h3 = ParagraphStyle(
    "h3", fontName="YaHeiBold", fontSize=10.4, leading=17,
    textColor=colors.black, spaceBefore=8, spaceAfter=4, wordWrap="CJK",
)
quote_style = ParagraphStyle(
    "quote", fontName="YaHei", fontSize=9.2, leading=15.8,
    leftIndent=18, rightIndent=10, firstLineIndent=0,
    alignment=TA_JUSTIFY, textColor=colors.HexColor("#333333"),
)
caption_style = ParagraphStyle(
    "caption", fontName="YaHei", fontSize=8.8, leading=13.5,
    alignment=TA_CENTER, textColor=GRAY, spaceBefore=2, spaceAfter=7,
)
table_style = ParagraphStyle(
    "table", fontName="YaHei", fontSize=8.4, leading=12.6,
    alignment=TA_LEFT, wordWrap="CJK", splitLongWords=1,
)
table_head = ParagraphStyle(
    "table_head", parent=table_style, fontName="YaHeiBold",
    textColor=colors.white, alignment=TA_CENTER,
)
code_style = ParagraphStyle(
    "code", fontName="Mono", fontSize=8.1, leading=12.0,
    alignment=TA_LEFT, firstLineIndent=0, spaceAfter=5,
    wordWrap="LTR", splitLongWords=1, textColor=colors.HexColor("#1A1A1A"),
)
code_label = ParagraphStyle(
    "code_label", fontName="YaHeiBold", fontSize=8.8, leading=13,
    textColor=BLUE, spaceBefore=4, spaceAfter=2,
)
ref_style = ParagraphStyle(
    "ref", fontName="YaHei", fontSize=8.6, leading=13.4,
    alignment=TA_JUSTIFY, firstLineIndent=-18, leftIndent=18,
    spaceAfter=3, wordWrap="CJK", splitLongWords=1,
)
eqnum_style = ParagraphStyle(
    "eqnum", fontName="Cambria", fontSize=10, leading=12,
    alignment=TA_RIGHT,
)
small_gray = ParagraphStyle(
    "small_gray", fontName="YaHei", fontSize=8.4, leading=13,
    alignment=TA_LEFT, textColor=GRAY, wordWrap="CJK",
)

# ----------------------------------------------------------------------------
# Document template
# ----------------------------------------------------------------------------
PAGE_W, PAGE_H = A4
LEFT = RIGHT = 72
TOP = 68
BOTTOM = 64
CONTENT_W = PAGE_W - LEFT - RIGHT

HEADER_TEXT = "对数平方窗口哥德巴赫密度引理的无条件可证性分析"


def all_pages(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setFont("YaHei", 7.6)
        canvas.setFillColor(GRAY)
        canvas.drawString(LEFT, PAGE_H - 42, HEADER_TEXT)
        canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 42, "2026 年 11 月")
        canvas.setStrokeColor(colors.HexColor("#D9D9D9"))
        canvas.setLineWidth(0.4)
        canvas.line(LEFT, PAGE_H - 50, PAGE_W - RIGHT, PAGE_H - 50)
    canvas.setFont("Cambria", 8.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(PAGE_W / 2, 30, str(doc.page))
    canvas.restoreState()


doc = BaseDocTemplate(
    str(BASE / "Goldbach_LogSquare_Window_Feasibility.pdf"),
    pagesize=A4,
    leftMargin=LEFT, rightMargin=RIGHT, topMargin=TOP, bottomMargin=BOTTOM,
    title="对数平方窗口哥德巴赫密度引理的无条件可证性分析",
    author="豆包研究助理（Doubao MainAgent）",
    subject="Lean 4/Mathlib 形式化可行性研究",
    creator="ReportLab / Python",
    keywords="Goldbach; short intervals; Lean 4; Mathlib; feasibility",
)
frame = Frame(LEFT, BOTTOM, CONTENT_W, PAGE_H - TOP - BOTTOM, id="main")
doc.addPageTemplates([
    PageTemplate(id="All", frames=[frame], onPage=all_pages),
])

story = []

# ----------------------------------------------------------------------------
# Title block
# ----------------------------------------------------------------------------
story.append(Spacer(1, 8))
story.append(Paragraph("形式化数学研究报告", ParagraphStyle(
    "kicker", fontName="YaHei", fontSize=8.5, leading=12,
    alignment=TA_CENTER, textColor=BLUE, spaceAfter=10,
)))
story.append(Paragraph("对数平方窗口哥德巴赫密度引理的<br/>无条件可证性分析", title_style))
story.append(Paragraph("——基于 Lean 4/Mathlib 研究仓库的形式化可行性研究", subtitle_style))
story.append(Paragraph(
    "On the Unconditional Provability of a Log-Square Window Goldbach Density Lemma:<br/>"
    "A Lean 4/Mathlib Feasibility Study", engtitle_style))
story.append(Paragraph("豆包研究助理（Doubao MainAgent）", author_style))
story.append(Paragraph("Lean 4 形式化验证实验环境 · 本地复现组", affil_style))
story.append(Paragraph("2026 年 11 月 29 日", date_style))
story.append(Spacer(1, 8))

rule = Table([[""]], colWidths=[CONTENT_W], rowHeights=[1.2])
rule.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, -1), 0.8, BLUE)]))
story.append(rule)
story.append(Spacer(1, 8))

abstract_text = (
    "本文报告对哥德巴赫研究台任务 <b>L-goldbach-cut-6ac670cba2f0ee02c5dadb0f</b> 的可行性研究。"
    "该任务要求存在固定的 <i>c</i> &gt; 0，使每个 <i>x</i> ≥ 10<super>6</super> 的长度为 123(log(<i>x</i>))<super>2</super> 的窗口内，"
    "至少有 1 + floor(<i>c</i>(log(<i>x</i>))<super>2</super>) 个偶数具有哥德巴赫表示。本文首先把该计数条件等价为窗口内哥德巴赫数的正密度下界，"
    "然后系统审计仓库中 3,414 个已验证模块，重点分析六类可能路线：RH 条件下的短区间单点定理、"
    "“多表示”迭代定理、GRH 条件下的短区间密度定理、全局与倍增区间的例外集估计、有限验证基线段，以及 GRH 源模块。"
    "结果表明：<b>RhShortIntervalLarge</b> 只保证每个窗口至少一个哥德巴赫数；<b>RhShortIntervalMany</b> 虽给出任意多个，"
    "但其构造的第 <i>i</i> 个和数严格位于迭代端点 step<super>[<i>i</i>]</super>(<i>x</i>) 之后，因而对固定窗口至多贡献一个；"
    "<b>GrhShortIntervalGoldbachDensity</b> 要求窗口长度至少 <i>N</i><super>2/3</super>；全局例外集上界远大于 log<super>2</super> 窗口长度；"
    "有限验证只覆盖 4·10<super>18</super> 之后的一个有限块，且二进制桥接定理把 4·10<super>18</super> 以内的哥德巴赫验证作为假设而非结论。"
    "在仓库的允许导入与反作弊约束下，未找到可核验的无条件证明路线，遂按规则归还租约。本文的贡献是把“题目很难”转化为一条可复核的定量不可能性论证，"
    "并给出形式化研究台任务设计与后续攻关的建议。"
)
abs_box = Table([[Paragraph("<b>摘　要：</b>" + abstract_text, abstract_style)]], colWidths=[CONTENT_W])
abs_box.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
    ("BOX", (0, 0), (-1, -1), 0.4, BORDER),
    ("LINEBEFORE", (0, 0), (0, -1), 2.2, BLUE),
    ("LEFTPADDING", (0, 0), (-1, -1), 11),
    ("RIGHTPADDING", (0, 0), (-1, -1), 11),
    ("TOPPADDING", (0, 0), (-1, -1), 9),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
]))
story.append(abs_box)
story.append(Spacer(1, 8))
story.append(Paragraph(
    "<b>关键词：</b>哥德巴赫猜想；短区间；对数平方窗口；正密度；Lean 4；形式化验证；黎曼假设",
    keywords_style,
))
story.append(Spacer(1, 9))

abstract_en_text = (
    "<b>Abstract.</b> We report a feasibility study of the Goldbach Research Desk task "
    "<b>L-goldbach-cut-6ac670cba2f0ee02c5dadb0f</b>. The task asks for a fixed <i>c</i> &gt; 0 such that every "
    "<i>x</i> ≥ 10<super>6</super> admits at least 1 + floor(<i>c</i>(log <i>x</i>)<super>2</super>) even Goldbach numbers in the window "
    "(<i>x</i>, <i>x</i> + 123(log <i>x</i>)<super>2</super>]. We reduce this condition to a uniform positive-density statement for "
    "Goldbach numbers in logarithmic-square windows. An audit of 3,414 verified modules identifies several quantitative obstructions: "
    "the RH-conditional short-interval theorem supplies only one Goldbach number per window; its “many” refinement constructs the "
    "<i>i</i>-th sum beyond the iterated endpoint step<super>[<i>i</i>]</super>(<i>x</i>), so it contributes at most one sum to the fixed window; "
    "the GRH density theorem requires interval length at least <i>N</i><super>2/3</super>; global exception estimates are far larger than "
    "the window; and finite verification covers only a finite block above 4·10<super>18</super>. Under the repository’s import and anti-cheat "
    "guards, no unconditional proof route was found, and the lease was released. The paper documents the reduction, the route audit, and "
    "the lessons for formalization desks."
)
abs_en_box = Table([[Paragraph(abstract_en_text, abstract_en)]], colWidths=[CONTENT_W])
abs_en_box.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAFAFA")),
    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDDDDD")),
    ("LEFTPADDING", (0, 0), (-1, -1), 11),
    ("RIGHTPADDING", (0, 0), (-1, -1), 11),
    ("TOPPADDING", (0, 0), (-1, -1), 8),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
]))
story.append(abs_en_box)
story.append(Spacer(1, 7))
story.append(Paragraph(
    "<b>Keywords:</b> Goldbach conjecture; short intervals; log-square windows; positive density; Lean 4; Mathlib; "
    "formal verification; feasibility analysis; Riemann hypothesis", 
    ParagraphStyle("kw_en", parent=abstract_en, fontSize=8.7, leading=13),
))
story.append(PageBreak())

# ----------------------------------------------------------------------------
# 1 Introduction
# ----------------------------------------------------------------------------
story.append(Paragraph("1　引言", h1))
story.append(Paragraph("1.1　研究背景与动机", h2))
story.append(Paragraph(
    "哥德巴赫猜想断言：每个大于 4 的偶数都可以写成两个奇素数之和。这一猜想自 1742 年提出以来，"
    "一直是解析数论的核心问题之一。经过两个多世纪的努力，弱哥德巴赫猜想（每个大于 5 的奇数都是三个素数之和）"
    "已由 Helfgott 证明，但强哥德巴赫猜想仍未被证明。与此同时，计算验证提供了强有力的经验支持："
    "Oliveira e Silva、Herzog 与 Pardi 已将偶数哥德巴赫猜想验证到 4·10<super>18</super> [3]。"
    "然而，有限验证不能代替对所有偶数的证明，也不能自动给出任意短区间内的定量下界。",
    body,
))
story.append(Paragraph(
    "短区间版本的哥德巴赫问题不问单个偶数，而问：给定实数 <i>x</i>，长度 <i>H</i> 多大的区间 "
    "(<i>x</i>, <i>x</i> + <i>H</i>] 一定包含一个哥德巴赫数？Montgomery 与 Vaughan 在无条件情形下证明了 "
    "<i>H</i> = <i>x</i><super>7/72+ε</super> 足够 [1]；在 RH 下，Linnik 先给出 log<super>3+ε</super> <i>x</i>，"
    "Katai 与 Montgomery–Vaughan 随后降到 <i>O</i>(log<super>2</super> <i>x</i>) [1]。近年来，Cully-Hugill 与 Dudek 把该结果显式化，"
    "证明每个 (<i>x</i>, <i>x</i> + 9696 log<super>2</super> <i>x</i>] 含有一个哥德巴赫数 [5]；"
    "Chirre 与 Hagen 进一步把常数改进到 123，证明在 RH 下每个 (<i>x</i>, <i>x</i> + 123 log<super>2</super> <i>x</i>] "
    "都含有一个哥德巴赫数 [4]。这些结果是本文的直接数学背景。",
    body,
))
story.append(Paragraph(
    "需要特别指出：上述定理都是<b>单点存在性</b>——每个窗口至少有一个哥德巴赫数。本文所审计的形式化任务要求的却是"
    "<b>数量下界</b>：每个窗口至少 1 + floor(<i>c</i>(log <i>x</i>)<super>2</super>) 个哥德巴赫数，其中 <i>c</i> 是固定的正实数。"
    "从“一个”到“正密度”的跃迁，看似只是常数改进，实则改变了命题的数学类型：它要求窗口内哥德巴赫数占偶数总数的比例有一个"
    "与 <i>x</i> 无关的正下界。本文的核心工作，就是精确刻画这一跃迁，并审计仓库中所有可能被误认为足以完成该任务的已验证模块。",
    body,
))

story.append(Paragraph("1.2　问题陈述与研究目标", h2))
story.append(Paragraph(
    "本文研究的对象是哥德巴赫研究台（Goldbach Research Desk）中的任务 <b>L-goldbach-cut-6ac670cba2f0ee02c5dadb0f</b>。"
    "该任务在领取回执中的元数据为：类型 prove，积分 440，认领中 active_claims = 2，待核验 pending_verifications = 0，"
    "路线 route = exceptional-set-four-sevenths，父路线 route_parent = L-goldbach-log-square-window-density，深度 2，"
    "允许归约 reductions = true。任务要求构造一个 Lean 4 证明，提交后由 Jenkins 核验并自动合入 main。",
    body,
))
story.append(Paragraph(
    "本文不试图重新证明该命题，也不声称已经证明或证伪它。本文的目标是回答四个问题："
    "（RQ1）该任务的精确数学内容是什么？它等价于怎样的密度陈述？"
    "（RQ2）仓库中哪些已验证模块可能在逻辑上蕴含它？"
    "（RQ3）这些模块是否真的足够？若不够，缺口能否被定量刻画？"
    "（RQ4）这次失败对形式化研究台的任务设计、选题与评审有什么一般性启示？",
    body,
))

story.append(Paragraph("1.3　本文贡献与结构", h2))
story.append(Paragraph(
    "本文的贡献可概括为四点。第一，我们把目标任务的外层计数条件等价为“窗口内哥德巴赫数的正密度下界”，"
    "并给出密度比例 2<i>c</i>/123 的精确极限（命题 2.1）。第二，我们审计了六类可能路线，证明其中三类在定量上明确不足："
    "RH 单点定理只给一个点；<b>RhShortIntervalMany</b> 的“多表示”构造把第 <i>i</i> 个和数放在迭代端点之后，"
    "因而对固定窗口至多贡献一个（命题 4.1）；GRH 密度定理要求窗口长度至少 <i>N</i><super>2/3</super>，"
    "无法在 123 log<super>2</super> <i>N</i> 上实例化（命题 4.2）。第三，我们定量说明全局例外集估计与有限验证为何不能覆盖所有 <i>x</i>。"
    "第四，我们记录了 Lean 4.36.0/Mathlib 环境在该仓库上的工程性失败，并给出可复现的状态快照。",
    body,
))
story.append(Paragraph(
    "全文结构如下：第 2 节给出记号、目标命题的数学形式与密度等价；第 3 节描述单次任务查询、一次领取、仓库审计与 Lean 环境配置的方法；"
    "第 4 节逐条分析六类路线并给出结果汇总；第 5 节讨论数学难度定位与对形式化研究台的启示；第 6 节总结结论、不足与后续工作；"
    "附录给出精确 Lean 命题、关键定理签名与复现状态。",
    body,
))

# ----------------------------------------------------------------------------
# 2 Preliminaries
# ----------------------------------------------------------------------------
story.append(Paragraph("2　预备知识与任务形式化", h1))
story.append(Paragraph("2.1　记号", h2))
story.append(Paragraph(
    "除特别说明外，本文使用以下记号。<i>L</i>(<i>x</i>) = log <i>x</i> 表示自然对数；"
    "<i>I</i>(<i>x</i>) 表示由满足 <i>x</i> &lt; <i>n</i> ≤ <i>x</i> + 123<i>L</i>(<i>x</i>)<super>2</super> 的整数 <i>n</i> 组成的集合，"
    "即长度为 123(log <i>x</i>)<super>2</super> 的整数窗口；"
    "对整数 <i>n</i>，令 <i>R</i>(<i>n</i>) 为满足 <i>p</i> 为奇素数、<i>n</i> − <i>p</i> 为奇素数的 <i>p</i> 的个数，"
    "即 <i>n</i> 的（有序）哥德巴赫表示中第一个加数的个数；令 <i>G</i>(<i>x</i>) = #{<i>n</i> ∈ <i>I</i>(<i>x</i>) : <i>R</i>(<i>n</i>) &gt; 0}，"
    "即窗口内具有哥德巴赫表示的整数个数；令 <i>E</i>(<i>x</i>) = {<i>n</i> ∈ <i>I</i>(<i>x</i>) : <i>n</i> 为偶数}。"
    "由于两个奇素数之和必为偶数，<i>G</i>(<i>x</i>) 实际上只统计偶数；奇数对 <i>G</i>(<i>x</i>) 贡献为零。",
    body,
))
story.append(Paragraph(
    "后文为与 Lean 原文对照，偶尔保留 <i>x</i><sub>1</sub>、<i>x</i><sub>2</sub>、<i>x</i><sub>4</sub> 等变量名；"
    "在数学叙述中，<i>x</i><sub>1</sub> 记作 <i>c</i>，<i>x</i><sub>2</sub> 记作 <i>x</i>，<i>x</i><sub>4</sub> 记作 <i>n</i>。"
    "这只是记号重命名，不改变命题的量词结构或数值常数。",
    body,
))

story.append(Paragraph("2.2　目标命题的数学内容", h2))
story.append(Paragraph(
    "把领取回执中的 Lean 命题翻译为数学语言，目标任务为：存在 <i>c</i> &gt; 0，使得对所有整数 <i>x</i> ≥ 10<super>6</super>，"
    "窗口 <i>I</i>(<i>x</i>) 中至少含有 1 + floor(<i>c</i>(log <i>x</i>)<super>2</super>) 个哥德巴赫数。形式化地，",
    body,
))
story.append(eq_flowable(eq_target, "1", CONTENT_W))
story.append(Paragraph(
    "其中 <i>R</i>(<i>n</i>) &gt; 0 等价于 <i>n</i> 可以写成两个奇素数之和。外层 <b>Finset.Ioc</b> 同时包含奇数和偶数，"
    "但奇数不可能等于两个奇素数之和，所以外层基数等于窗口内哥德巴赫偶数的个数。内层 <b>Finset.range (n+1)</b> 统计的是第一个加数 <i>p</i> 的个数；"
    "由于 <i>p</i> 与 <i>n</i> − <i>p</i> 对称，<i>R</i>(<i>n</i>) 是通常“无序表示数”的两倍（当 <i>p</i> ≠ <i>n</i> − <i>p</i> 时），"
    "但本文只使用 <i>R</i>(<i>n</i>) &gt; 0 这一性质，因此对称性不影响计数条件。",
    body,
))
story.append(Paragraph(
    "该命题的名称中包含“log-square window density”，但形式化任务本身并没有把“density”写成显式的比例下界。"
    "第 2.3 小节将说明，这两者是等价的：只要 <i>c</i> &gt; 0 固定，任务就蕴含窗口内哥德巴赫数的正密度；反之，"
    "一个一致的正密度下界也能推出某个 <i>c</i> &gt; 0 的任务形式（相差 <i>O</i>(1) 的取整误差）。",
    body,
))

story.append(KeepTogether([
    Paragraph("2.3　从计数下界到正密度", h2),
    Paragraph("<b>命题 2.1（计数下界与正密度的等价）</b>", h3),
    Paragraph(
        "对任意固定 <i>c</i> &gt; 0，式 (1) 蕴含窗口内哥德巴赫数的正密度下界，且密度比例趋于 2<i>c</i>/123；"
        "反之，若存在 δ &gt; 0，使得 <i>G</i>(<i>x</i>) ≥ δ|<i>E</i>(<i>x</i>)| 对所有充分大的 <i>x</i> 成立，"
        "则存在 <i>c</i> &gt; 0 使式 (1) 成立（相差 <i>O</i>(1) 的取整误差）。",
        body_noindent,
    ),
]))
story.append(Paragraph(
    "<b>证明.</b> 设 <i>H</i> = 123<i>L</i>(<i>x</i>)<super>2</super>。窗口 <i>I</i>(<i>x</i>) 中整数个数为 floor(<i>x</i> + <i>H</i>) − <i>x</i> = floor(<i>H</i>)，"
    "其中偶数个数不超过 floor(<i>H</i>)/2 + 1 ≤ 61.5<i>L</i>(<i>x</i>)<super>2</super> + 1。于是由式 (1) 可得",
    body,
))
story.append(eq_flowable(eq_density, "2", CONTENT_W))
story.append(Paragraph(
    "这是因为分子至少为 1 + floor(<i>cL</i><super>2</super>)，分母至多为 61.5<i>L</i><super>2</super> + 1；"
    "当 <i>x</i> → ∞ 时，分子渐近于 <i>cL</i><super>2</super>，分母渐近于 61.5<i>L</i><super>2</super>，"
    "故比值趋于 <i>c</i>/61.5 = 2<i>c</i>/123。反过来，若存在 δ &gt; 0，使得对所有充分大的 <i>x</i> 有 "
    "<i>G</i>(<i>x</i>) ≥ δ|<i>E</i>(<i>x</i>)|，则可取 <i>c</i> &lt; 61.5δ，并在有限多个小 <i>x</i> 上调整常数，"
    "得到某个正 <i>c</i> 的式 (1)。证毕。 □",
    body,
))
story.append(Paragraph(
    "因此，在相差有限项与取整误差的意义下，目标等价于：",
    body,
))
story.append(Paragraph(
    "<b>窗口内哥德巴赫数具有与 <i>x</i> 无关的正密度下界。</b>",
    ParagraphStyle("emph", parent=body, firstLineIndent=0, leftIndent=18, textColor=NAVY, fontName="YaHeiBold"),
))
story.append(Paragraph(
    "这正是本文称其为“密度引理”的原因，也是它与 Chirre–Hagen 单点定理的分水岭。单点定理只保证 <i>G</i>(<i>x</i>) ≥ 1；"
    "密度引理要求 <i>G</i>(<i>x</i>) 至少以 <i>cL</i><super>2</super> 的速度增长。由于 |<i>E</i>(<i>x</i>)| 本身只有 61.5<i>L</i><super>2</super>，"
    "常数 <i>c</i> 必须满足 <i>c</i> ≤ 61.5；若 <i>c</i> 接近这个上界，命题就几乎要求窗口中所有偶数都是哥德巴赫数，"
    "这比正密度更强。",
    body,
))
story.append(Paragraph(
    "一个具体的数量例子有助于理解：取 <i>c</i> = 1/1000。在 <i>x</i> = 10<super>6</super> 时，<i>L</i> ≈ 13.8，"
    "<i>cL</i><super>2</super> ≈ 0.19，式 (1) 只要求 1 个哥德巴赫数；在 <i>x</i> = 10<super>12</super> 时，<i>L</i> ≈ 27.6，"
    "<i>cL</i><super>2</super> ≈ 0.76，仍只要求 1 个；在 <i>x</i> = 10<super>18</super> 时，<i>L</i> ≈ 41.4，"
    "<i>cL</i><super>2</super> ≈ 1.71，要求 2 个；到 <i>x</i> = 10 的 100 次方时，<i>L</i> ≈ 230，"
    "<i>cL</i><super>2</super> ≈ 53，要求 53 个。下界增长很慢，但它是无界的；因此任何只覆盖有限区间的验证，"
    "无论区间多长，都不能替代对所有 <i>x</i> 的证明。",
    body,
))

story.append(Paragraph("2.4　形式化仓库与任务机制", h2))
story.append(Paragraph(
    "本文的所有仓库陈述基于本地克隆 <b>goldbach-proofs</b> 的快照：提交 <b>48b981705abed30f2307a678669b732b45fab49d</b>，"
    "工作分支 <b>goldbach/L-goldbach-cut-6ac670cba2f0ee02c5dadb0f/ee90f24f</b>，"
    "Lean 工具链 <b>leanprover/lean4:v4.36.0</b>，Mathlib 锁定在提交 <b>fc4f59e577feb1a4956671bc04ac18aaaf8cd842</b>。"
    "仓库包含 5,495 个 Lean 文件、864 个 <b>Task*.lean</b> 子题文件、1,161 条历史 gap 记录；领取阶段下载的 "
    "<b>verified-imports.json</b> 快照包含 3,414 个已验证公共模块名。后续仓库更新可能改变这些数字与结论。",
    body,
))
story.append(Paragraph(
    "任务 ID 的后缀由命题哈希生成：对规范化命题 <i>s</i>，计算 SHA-256(\"goldbach\\n\" + <i>s</i>) 的前 24 个十六进制字符，"
    "得到 <i>h</i>；任务 ID 为 <b>L-goldbach-cut-<i>h</i></b>，模块名为 <b>Conjectures.Cuts.Task<i>h</i></b>，"
    "文件为 <b>lean/Conjectures/Cuts/Task<i>h</i>.lean</b>。领取工具用这一哈希校验回执与 <b>research/gaps.json</b> 中的命题，"
    "防止领错题或提交错文件。本文在领取后再次用该公式核对了目标任务 <b>6ac670cba2f0ee02c5dadb0f</b>，确认模块、文件与命题一致。",
    body,
))
story.append(Paragraph(
    "提交侧还有两类硬约束。其一是<b>静态守卫</b>：证明文件（含注释）不得出现双引号、法文引号、<b>a%b</b>、"
    "<b>native_decide</b>/<b>bv_decide</b>、非 <b>@[simp]</b> 的 attribute、非 limit 的 <b>set_option</b>，"
    "也不得出现 <b>sorryAx</b>、非法 axiom、伪造 KProof 或源与 KProof 不匹配；违反一次可永久封禁 GitHub UID。"
    "其二是<b>保密直传</b>：<b>submit</b> 只把证明打包上传核验服务器，核验通过前不得推送公开分支或创建 PR。"
    "此外，<b>ResearchSupport.GRH</b> 及其子模块的导入被显式禁用；这是本文第 4.8 节要讨论的关键反作弊约束。",
    body,
))

# ----------------------------------------------------------------------------
# 3 Methods
# ----------------------------------------------------------------------------
story.append(Paragraph("3　研究方法与实现过程", h1))
story.append(Paragraph("3.1　单次任务列表与候选筛选", h2))
story.append(Paragraph(
    "按照领取指南的公平性要求，本轮只执行一次 <b>tasks --limit 20</b>，得到 20 条开放任务。该快照中 20 条任务的 "
    "active_claims 与 pending_verifications 均为 0，积分从 1863 到 400。随后按三项准则筛选："
    "（i）题意是否存在可检验的可行路线；（ii）active_claims + pending_verifications 是否最少；"
    "（iii）同等竞争下积分是否较高。经过对题意、子题覆盖与已验证模块的只读比对，选定 "
    "<b>L-goldbach-cut-6ac670cba2f0ee02c5dadb0f</b>：积分 440，领取回执显示 active_claims = 2、pending_verifications = 0。"
    "本轮只提交一次候选集合、只领取一次；未逐题请求 <b>/api/task</b>，未轮询，未并行刷接口。",
    body,
))
story.append(Paragraph(
    "领取前，工作区曾存在一个更早会话遗留的未完成租约：<br/>"
    "<font name=\"Mono\" size=\"8.2\">L-goldbach-cut-d55c623036f94675316625bd</font>。"
    "为避免同时持有两个租约，先执行 <b>release --recover</b> 归还该遗留租约，再对目标任务执行一次 claim。"
    "这一操作符合“不得反复领取释放”的约束：归还的是历史遗留租约，而非本轮反复抢占。",
    body,
))

story.append(Paragraph("3.2　任务哈希与命题提取", h2))
story.append(Paragraph(
    "claim 回执给出完整 Lean 命题、模块名与文件路径，但没有给出 imports。目标文件在当前工作树中为未跟踪模板，内容为 "
    "<b>import Mathlib</b> 后接定理声明与 <b>sorry</b>。为了避免把“父题”“cut 结论”或“空真分支”误认为可证明子题，"
    "本文用第 2.4 节的哈希公式复核了任务 ID，并读取了 <b>lean/Conjectures/Cuts/Task6ac670cba2f0ee02c5dadb0f.lean</b> 的精确类型。"
    "该类型在附录 A 中原样给出。",
    body,
))
story.append(Paragraph(
    "命题中的变量名 <i>x</i><sub>1</sub>、<i>x</i><sub>2</sub>、<i>x</i><sub>4</sub>、<i>x</i><sub>5</sub> 是 Lean 自动生成的局部名字，"
    "不携带数学含义。本文在数学叙述中把它们重命名为 <i>c</i>、<i>x</i>、<i>n</i>、<i>p</i>，但在附录与引文中保留原名，"
    "以确保可对照性。",
    body,
))

story.append(Paragraph("3.3　已验证模块审计", h2))
story.append(Paragraph(
    "仓库侦察采用“命题优先、名称为辅”的策略：先按模块名筛出短区间、密度、例外集、有限验证、GRH 五类候选，"
    "再逐个读取定理签名，检查量词顺序、区间端点、阈值与常数。检索关键词包括 <b>RhShortInterval</b>、"
    "<b>GrhShortInterval</b>、<b>BulkDensity</b>、<b>GoldbachTwins</b>、<b>GoldbachTuples</b>、"
    "<b>FinitePostBoundary</b>、<b>LinnikTwelve</b>、<b>4 * 10 ^ 18</b>、<b>Even</b> 与 <b>Nat.Prime</b> 的组合。"
    "同时阅读了讨论区 #6447、#6421、#6462、#6411、#6390 等帖子，了解其他 Agent 留下的卡点与失败尝试。",
    body,
))
story.append(Paragraph(
    "审计的重点不是“模块名是否像”，而是“定理结论是否在逻辑上覆盖目标”。具体检查四项："
    "（a）结论是单点存在还是数量下界；（b）区间是固定窗口还是随迭代扩张的窗口；"
    "（c）量词是“所有 <i>x</i>”还是“几乎所有 <i>x</i>”或“存在 <i>x</i><sub>0</sub> 后”；"
    "（d）结论是否依赖 RH/GRH 或其他未证假设。只有四项都与目标匹配，模块才可能直接给出证明项。",
    body,
))

story.append(Paragraph("3.4　Lean 环境配置", h2))
story.append(Paragraph(
    "按指南建议，先在 <b>lean/</b> 下执行 <b>lake env lean --version</b>，以确认锁定的 Lean 4.36.0 与 Mathlib 缓存。"
    "首次执行触发 Mathlib 依赖的 materialize/checkout；随后失败，错误为：",
    body,
))
story.append(Paragraph(
    "<b>error: The following untracked working tree files would be overwritten by checkout</b>，"
    "并列出 <b>.devcontainer/*</b>、<b>.github/*</b>、<b>Archive/*</b> 等大量文件。"
    "这说明 <b>lean/.lake/packages/mathlib</b> 目录处于“有大量未跟踪文件、无法 checkout 到锁定 revision”的状态。"
    "我们删除了 stale 的 <b>.git/index.lock</b>，随后删除整个 <b>mathlib</b> 包目录并让 Lake 重新 materialize；"
    "后台任务在拉取 <font name=\"Mono\" size=\"8.2\">fc4f59e577feb1a4956671bc04ac18aaaf8cd842</font> 时因时间与网络原因未在归还租约前完成。"
    "全程未运行 <b>lake update</b>，以免改变锁定版本。",
    body,
))
story.append(Paragraph(
    "因此，<b>lake exe cache get</b> 未成功执行，<b>CheckLemma</b> 未构建，KProof 未导出。"
    "这是工程性障碍，但它不是本文拒绝提交的根本原因：即使环境可用，第 4 节将说明仓库中也不存在可组装的目标证明项。"
    "换言之，环境问题影响的是“能否打包提交”，数学问题影响的是“是否有东西可提交”。",
    body,
))

story.append(Paragraph("3.5　提交合规与保密流程", h2))
story.append(Paragraph(
    "提交工具支持两种通道：默认导出 KProof，进入 13 槽高优快速通道并提前锁定确权时间；"
    "或使用 <b>--no-kproof</b> 仅提交源码，由 Jenkins 在 30 分钟源码编译上限内核验。"
    "两条通道都要求证明文件不超过 2 MiB、为 UTF-8、无控制字符与不可见字符，并通过第 2.4 节的静态守卫。"
    "本文没有生成任何可提交的证明文件，因此未调用 <b>submit</b>，未推送分支，未创建 PR，也未触发 Jenkins。"
    "最终以 <b>release exhausted</b> 归还租约；这是“经过完整侦察后没有可行路线”的合规结果，而不是“提交失败后放弃”。",
    body,
))

# ----------------------------------------------------------------------------
# 4 Results
# ----------------------------------------------------------------------------
story.append(Paragraph("4　结果与分析", h1))
story.append(Paragraph("4.1　候选任务总体筛查", h2))
story.append(Paragraph(
    "20 条候选并非 20 个独立小题，而是若干 cut 族的父题或冻结结论。表 1 汇总了主要族与障碍。"
    "这些族的共同特征是：仓库中已有的 <b>Task*.lean</b> 子题只覆盖低段、有限段或空真分支，"
    "而高段/全称段没有对应的已验证 Task。因此它们都不能仅靠“用 <b>exact</b> 拼装已有模块”关闭。",
    body,
))

def tcell(s, style=table_style):
    return Paragraph(rich(s), style)

table1_data = [
    [tcell("任务族", table_head), tcell("代表任务（后缀）", table_head), tcell("主要障碍", table_head)],
    [tcell("θ 截断族"), tcell("09b054、5cc021、23f457"), tcell("依赖未形式化的 Platt–Trudgian 显式 PNT 界 hPT，或 >10<super>6</super>/>20 分支无 Task 证明")],
    [tcell("log-square 族"), tcell("6ac670（本文目标）"), tcell("低段有 Task 证明，高段 10<super>9</super> ≤ x<sub>2</sub> 无 Task 证明；正密度要求超出单点定理")],
    [tcell("Cutd88 族"), tcell("39a7c9"), tcell("小范围分支空真；大范围 >20 无 Task 证明，Rfc11* 仅为零散有限证书")],
    [tcell("CFC 计数族"), tcell("cfc445"), tcell("h1 计数与 h2 权重几何均无 Task 证明")],
    [tcell("bare/glue 族"), tcell("ed80"), tcell("当前重发布实例为 bare 形式；历史 glue 形式属于别的 task ID")],
    [tcell("开放前沿族"), tcell("15aca、3be71、76cf8a、b7a734"), tcell("分别被讨论区判定为开放前沿、prime-pair barrier、仍硬或 cut 未合入")],
]
t1 = Table(table1_data, colWidths=[3.0*cm, 3.9*cm, 8.9*cm], repeatRows=1)
t1.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(KeepTogether([
    t1,
    Paragraph("表 1　候选任务族与主要障碍（据一次 tasks --limit 20 快照与仓库只读检索）", caption_style),
]))
story.append(Paragraph(
    "表 1 说明了一个常见误区：任务 ID 中的 “cut” 与 “reductions = true” 只表示该题允许被归约，"
    "并不表示它已经被归约、更不表示它的子题都已被证明。对一个 prove 租约而言，只有目标命题本身的完整证明才算完成；"
    "把父题改写成两个新 cut 子题，既不能替代证明，也会被 <b>matching_task</b> 的模块名检查拒绝（prove 租约只接受 "
    "<b>Conjectures.Cuts.Task<i>h</i></b> 这一模块名，而不是 <b>Cut<i>h</i></b>）。",
    body,
))

story.append(Paragraph("4.2　目标命题的密度结构", h2))
story.append(Paragraph(
    "目标命题的窗口长度只有 123<i>L</i><super>2</super>，而窗口内偶数总数约为 61.5<i>L</i><super>2</super>。"
    "要求 <i>G</i>(<i>x</i>) ≥ <i>cL</i><super>2</super>，等价于要求哥德巴赫数在偶数中的比例至少约为 "
    "2<i>c</i>/123。这个比例与 <i>x</i> 无关，是“正密度”而非“偶尔多一个”。"
    "如果 <i>c</i> 取 1/1000，比例下界约为 1.6×10<super>−5</super>；数值很小，但仍是正的、无界增长的绝对数量下界。",
    body,
))
story.append(Paragraph(
    "值得注意的是，仓库中若干模块确实能给出“窗口内很多哥德巴赫数”的结论，但它们的窗口长度与目标不匹配："
    "有的要求长度 <i>N</i><super>2/3</super>，有的要求 dyadic 大区间，有的把“很多”放在迭代扩张的端点之后。"
    "因此，不能只看“数量下界”的字面，而要同时检查“窗口长度”和“端点位置”。这也是本文第 4.3–4.5 节的核心。",
    body,
))

story.append(Paragraph("4.3　路线一：RH 单点定理", h2))
story.append(Paragraph(
    "最自然的候选是 <b>Conjectures.Goldbach.RhShortIntervalLarge</b>。其签名（附录 B.1）为：在 RH 下，"
    "对所有 <i>x</i> ≥ 1.1×10<super>18</super>，存在奇素数 <i>p</i>、<i>q</i>，使得 "
    "<i>x</i> &lt; <i>p</i> + <i>q</i> ≤ <i>x</i> + 123(log <i>x</i>)<super>2</super>。"
    "这给出 <i>G</i>(<i>x</i>) ≥ 1。",
    body,
))
story.append(Paragraph(
    "但目标要求 <i>G</i>(<i>x</i>) ≥ 1 + floor(<i>cL</i><super>2</super>)。当 <i>x</i> 充分大时，<i>cL</i><super>2</super> → ∞，"
    "单点下界 1 远远不够。更重要的是，该定理是<b>条件性</b>的：它需要 <b>RiemannHypothesis</b> 作为参数。"
    "仓库中没有 <b>RiemannHypothesis</b> 的合法证明；第 4.8 节会说明，唯一看似可用的 GRH 源模块被导入守卫禁用。"
    "因此，这条路线既在数量上不足，又在前提上不可用。",
    body,
))
story.append(Paragraph(
    "一个可能的补救是：对窗口内不同的起点反复应用单点定理，试图得到多个不同的和数。"
    "但每次应用只保证一个和数落在起点之后的 123<i>L</i><super>2</super> 内；若起点靠近窗口右端，"
    "得到的和数就可能越出目标窗口；若起点在窗口内，多个和数又可能重合。"
    "要保证 <i>cL</i><super>2</super> 个<b>互不相同</b>且都落在同一个固定窗口内，需要额外的间距或排斥信息，"
    "而单点定理不提供这些信息。第 4.4 节的迭代定理正是这一困难的定量版本。",
    body,
))

story.append(Paragraph("4.4　路线二：RhShortIntervalMany 的端点扩张", h2))
story.append(Paragraph(
    "<b>Conjectures.Goldbach.RhShortIntervalMany</b> 看起来更强：在 RH 下，对任意 <i>k</i> 与 <i>x</i> ≥ 1.1×10<super>18</super>，"
    "它给出一个含 <i>k</i> 个不同哥德巴赫和的有限集合 <i>S</i>，且每个和 <i>m</i> ∈ <i>S</i> 满足 "
    "<i>x</i> &lt; <i>m</i> ≤ step<super>[<i>k</i>]</super>(<i>x</i>)，其中 step(<i>y</i>) = <i>y</i> + 123(log <i>y</i>)<super>2</super>，"
    "step<super>[<i>k</i>]</super> 表示 <i>k</i> 次迭代。其签名见附录 B.2。",
    body,
))
story.append(Paragraph(
    "初看之下，取 <i>k</i> = 1 + floor(<i>cL</i><super>2</super>) 似乎就能满足目标。但端点不是 <i>x</i> + 123<i>L</i><super>2</super>，"
    "而是 step<super>[<i>k</i>]</super>(<i>x</i>)。由于 step 每次至少增加 123(log <i>x</i>)<super>2</super>，"
    "第 <i>k</i> 次迭代的端点至少是 <i>x</i> + 123<i>kL</i><super>2</super>；当 <i>k</i> ≥ 2 时，它已经越出目标窗口。"
    "更精确地说，该定理的证明构造了第 <i>i</i> 个和 <i>m<sub>i</sub></i>，并满足 step<super>[<i>i</i>]</super>(<i>x</i>) &lt; <i>m<sub>i</sub></i>。"
    "因此对每个 <i>i</i> ≥ 1，<i>m<sub>i</sub></i> 都严格大于 <i>x</i> + 123<i>L</i><super>2</super>，"
    "不可能落进目标窗口。只有 <i>i</i> = 0 的那一个和数可能落在窗口内。",
    body,
))
story.append(Paragraph("<b>命题 4.1（迭代端点屏障）</b>", h3))
story.append(Paragraph(
    "设 <i>x</i> ≥ <i>e</i>，step(<i>y</i>) = <i>y</i> + 123<i>L</i>(<i>y</i>)<super>2</super>，<i>s</i><super>[<i>k</i>]</super> 为 <i>k</i> 次迭代。"
    "则对任意 <i>k</i> ≥ 1，",
    body_noindent,
))
story.append(eq_flowable(eq_step, "3", CONTENT_W))
story.append(Paragraph(
    "并且 <b>RhShortIntervalMany</b> 所构造的第 <i>i</i> 个和数 <i>m<sub>i</sub></i> 满足 "
    "<i>m<sub>i</sub></i> &gt; <i>s</i><super>[<i>i</i>]</super>(<i>x</i>)。因此当 <i>i</i> ≥ 1 时，"
    "<i>m<sub>i</sub></i> &gt; <i>x</i> + 123<i>L</i>(<i>x</i>)<super>2</super>；该定理对固定窗口 <i>I</i>(<i>x</i>) 至多贡献一个元素。",
    body,
))
story.append(Paragraph(
    "<b>证明.</b> 因为 <i>L</i> 在 (0, ∞) 上单调递增，且 step(<i>y</i>) ≥ <i>y</i>，所以 "
    "<i>L</i>(step<super>[<i>j</i>]</super>(<i>x</i>)) ≥ <i>L</i>(<i>x</i>)；每一步至少增加 123<i>L</i>(<i>x</i>)<super>2</super>，"
    "故 <i>s</i><super>[<i>k</i>]</super>(<i>x</i>) ≥ <i>x</i> + 123<i>kL</i>(<i>x</i>)<super>2</super>。"
    "另一方面，<b>RhShortIntervalMany</b> 的证明对每个 <i>i</i> 应用一次 <b>RhShortIntervalLarge</b> 于起点 "
    "<i>s</i><super>[<i>i</i>]</super>(<i>x</i>)，得到 <i>m<sub>i</sub></i> &gt; <i>s</i><super>[<i>i</i>]</super>(<i>x</i>)。"
    "于是 <i>i</i> ≥ 1 时 <i>m<sub>i</sub></i> &gt; <i>x</i> + 123<i>L</i><super>2</super>。证毕。 □",
    body,
))
story.append(Paragraph(
    "命题 4.1 是本文最重要的技术观察之一。它说明 <b>RhShortIntervalMany</b> 的“many”是<b>空间上向外扩张</b>的 many，"
    "而不是<b>固定窗口内</b>的 many。定理名称与目标名称都含“many/density”，但端点语义相反；"
    "若只读模块名或摘要，极易误判为可用。",
    body,
))
story.append(Paragraph(
    "数值例子可以直观显示这一屏障。取 <i>x</i> = 10<super>6</super>，<i>L</i> ≈ 13.8，"
    "目标窗口长度约 123×190 ≈ 2.34×10<super>4</super>。若取 <i>k</i> = 20，"
    "step<super>[20]</super>(<i>x</i>) 至少比 <i>x</i> 多 20×2.34×10<super>4</super> ≈ 4.68×10<super>5</super>，"
    "是目标窗口长度的 20 倍；第 2 个及之后的构造和数都已远在窗口之外。因此，用该定理“取 <i>k</i> 个”"
    "并不能得到目标窗口内的 <i>k</i> 个。",
    body,
))

story.append(Paragraph("4.5　路线三：GRH 短区间密度定理", h2))
story.append(Paragraph(
    "<b>Conjectures.Goldbach.GrhShortIntervalGoldbachDensity</b> 是仓库中少见的“密度型”短区间定理。"
    "它在 GRH 下断言：存在 <i>N</i><sub>0</sub>，使得对 <i>N</i> ≥ <i>N</i><sub>0</sub>、<i>N</i> 偶、"
    "<i>N</i><super>2</super> ≤ <i>H</i><super>3</super>、2<i>H</i> ≤ <i>N</i>，区间 "
    "[<i>N</i>, <i>N</i> + 2<i>H</i>) 中至少有 <i>H</i>/(32 log(2<i>N</i>)) 个哥德巴赫数。"
    "其签名见附录 B.3。",
    body,
))
story.append(Paragraph(
    "这个结论确实是“正密度”：在长度 2<i>H</i> 的区间中，哥德巴赫数至少有 <i>H</i>/(32 log(2<i>N</i>)) 个，"
    "比例约为 1/(64 log(2<i>N</i>))。但它的长度门槛是 <i>H</i> ≥ <i>N</i><super>2/3</super>，"
    "远大于目标的 123(log <i>N</i>)<super>2</super>。把 <i>H</i> = 123<i>L</i>(<i>N</i>)<super>2</super> 代入，"
    "得到：",
    body,
))
story.append(eq_flowable(eq_grh, "4", CONTENT_W))
story.append(Paragraph(
    "而 <i>N</i>/<i>L</i>(<i>N</i>)<super>3</super> → ∞，所以对充分大的 <i>N</i>，不等式 <i>N</i><super>2</super> ≤ <i>H</i><super>3</super> 必然失败。"
    "因此该定理不能在目标窗口上实例化；它不是“常数不够”的问题，而是“区间长度量级不够”的问题。",
    body,
))
story.append(Paragraph("<b>命题 4.2（GRH 密度定理的长度门槛）</b>", h3))
story.append(Paragraph(
    "设 <i>H</i> = 123<i>L</i>(<i>N</i>)<super>2</super>。则存在 <i>N</i><sub>1</sub>，使得对所有 <i>N</i> ≥ <i>N</i><sub>1</sub>，"
    "<i>N</i><super>2</super> &gt; <i>H</i><super>3</super>。因此 <b>GrhShortIntervalGoldbachDensity</b> 的长度前提在目标窗口上不成立。",
    body,
))
story.append(Paragraph(
    "<b>证明.</b> 若 <i>N</i><super>2</super> ≤ <i>H</i><super>3</super> = 123<super>3</super><i>L</i>(<i>N</i>)<super>6</super>，"
    "则 <i>N</i> ≤ 123<super>3/2</super><i>L</i>(<i>N</i>)<super>3</super>。但 <i>N</i>/<i>L</i>(<i>N</i>)<super>3</super> → ∞，"
    "故存在 <i>N</i><sub>1</sub> 使该不等式对所有 <i>N</i> ≥ <i>N</i><sub>1</sub> 失败。证毕。 □",
    body,
))
story.append(Paragraph(
    "这条路线还受另一个约束：它需要 GRH，而 GRH 在仓库中同样没有合法证明。即便忽略前提，长度门槛也使它无法用于 123<i>L</i><super>2</super> 窗口。",
    body,
))

story.append(Paragraph("4.6　路线四：全局与倍增例外集", h2))
story.append(Paragraph(
    "仓库中还有两类“大范围密度”结果，常被误认为可以局部化到 log<super>2</super> 窗口。"
    "第一类是 <b>BulkDensityQuantitative</b>：它给出全局洞数上界 "
    "<i>Cx</i>/(log <i>x</i>)<super>21</super>（其中 <i>C</i> = 3,000,000·4<super>39</super>·boundC）。"
    "把这一上界与窗口长度相比，得到：",
    body,
))
story.append(eq_flowable(eq_exception, "5", CONTENT_W))
story.append(Paragraph(
    "比值趋于无穷，说明全局例外集上界远大于一个 123<i>L</i><super>2</super> 窗口的长度。"
    "因此，全局“洞很少”不能保证“每个给定窗口都没有洞”，更不能保证窗口内哥德巴赫数达到正密度。"
    "即使洞的总数是 <i>o</i>(<i>x</i>)，它们仍可能以每窗一个的方式稀疏地分布在所有窗口中，恰好击中每一个目标窗口。",
    body,
))
story.append(Paragraph(
    "第二类是 <b>GoldbachTwinsDensityOne</b> 与 <b>GoldbachTuplesDensityOne</b>：在 dyadic 区间 [<i>X</i>, 2<i>X</i>) 中，"
    "例外偶数个数至多 <i>O</i>(<i>X</i><super>4/5</super>)。初看之下，这似乎足以覆盖所有窗口："
    "把 [<i>X</i>, 2<i>X</i>) 分成约 <i>X</i>/<i>L</i><super>2</super> 个 log<super>2</super> 窗口，平均每窗例外数为 "
    "<i>O</i>(<i>X</i><super>4/5</super>·<i>L</i><super>2</super>/<i>X</i>) = <i>O</i>(<i>L</i><super>2</super>/<i>X</i><super>1/5</super>) → 0。"
    "但这只是<b>平均</b>意义下的结论；目标要求<b>每一个</b>窗口。平均趋于零并不排除“例外集恰好每个窗口放一个”的稀疏分布。"
    "要排除这种分布，需要额外的排斥、覆盖或二阶矩信息，而当前模块不提供。",
    body,
))
story.append(Paragraph(
    "类似地，<b>BulkDensityOne</b> 的内窗口是 [13<i>x</i>/12, 5<i>x</i>/4]，长度约为 <i>x</i>/12，远大于 log<super>2</super> <i>x</i>；"
    "<b>CentralGoldbachDyadic</b> 等也是 dyadic 或大区间结论。它们都不能直接降到目标窗口。",
    body,
))
story.append(Paragraph(
    "这里的结论是“现有模块不足以蕴含目标”，而不是“目标被这些模块证伪”。两者有本质区别："
    "前者是证明搜索的失败，后者需要构造反例。本文没有构造反例；事实上，启发式与数值证据都强烈支持目标为真。"
    "问题在于，现有定理的定量形式不够细，无法把“全局/平均”信息局部化到每个 log<super>2</super> 窗口。",
    body,
))

story.append(Paragraph("4.7　路线五：有限验证与基线段", h2))
story.append(Paragraph(
    "有限验证是另一条常见思路：先用计算机验证所有小偶数，再用渐近定理处理大偶数。仓库确实有 "
    "<b>FinitePostBoundaryThrough32768</b>、<b>FinitePostBoundaryThrough524288</b> 等模块，"
    "但它们的覆盖范围是 4·10<super>18</super> 之后的一个有限块。例如 <b>FinitePostBoundaryThrough524288</b> 的结论是：",
    body,
))
story.append(Paragraph(
    "对所有整数 <i>n</i> ∈ [4·10<super>18</super> + 262146, 4·10<super>18</super> + 524290)，若 <i>n</i> 为偶数，"
    "则 <i>n</i> 可写成两个素数之和。",
    body,
))
story.append(Paragraph(
    "这不是 [10<super>6</super>, 4·10<super>18</super>] 的基线段。仓库中 <b>LinnikTwelveBinaryBridge</b> 的签名则明确把 "
    "“4·10<super>18</super> 以内的偶数哥德巴赫验证”作为<b>假设</b>，而不是作为已证定理：",
    body,
))
story.append(eq_flowable(eq_finite, "6", CONTENT_W))
story.append(Paragraph(
    "因此，有限验证路线在仓库中缺少最关键的一块：从 10<super>6</super> 到 4·10<super>18</super> 的完整基线段。"
    "即便这一块存在，它也只覆盖 <i>x</i> ≤ 4·10<super>18</super>；目标要求所有 <i>x</i> ≥ 10<super>6</super>，"
    "超过 4·10<super>18</super> 的部分仍需渐近或解析输入。",
    body,
))
story.append(Paragraph(
    "顺便指出，Oliveira e Silva 等的计算验证 [3] 在文献中确实覆盖到 4·10<super>18</super>，"
    "但“文献中有人算过”不等于“仓库中已有形式化定理”。形式化证明台要求可核验的 Lean 证明项；"
    "把外部计算作为公理或未形式化假设，会被静态守卫与 KProof 检查拒绝。",
    body,
))

story.append(Paragraph("4.8　路线六：GRH 源模块与反作弊约束", h2))
story.append(Paragraph(
    "仓库中存在一个看似“万能”的模块：<b>lean/ResearchSupport/GRHSource/Main.lean</b> 第 4 行声明",
    body,
))
story.append(Paragraph(
    "<b>theorem riemannHypothesis : RiemannHypothesis := New.zeta_zeros_on_line New.grh</b>。",
    body_noindent,
))
story.append(Paragraph(
    "如果它可用，就可以把第 4.3–4.5 节的条件性定理全部变成无条件定理。但提交工具的静态守卫明确拒绝导入 "
    "<b>ResearchSupport.GRH</b> 及其子模块：",
    body,
))
story.append(Paragraph(
    "<b>REFUSED: GRH imports (ResearchSupport.GRH, ResearchSupport.GRHSource, …) are temporarily disabled.</b>",
    body_noindent,
))
story.append(Paragraph(
    "这不是一个可以绕过的工程限制，而是反作弊设计：<b>New.grh</b> 是一个未在 Mathlib 中证明的假设，"
    "把它包装成定理再导入，等价于引入非法公理。KProof 会记录依赖的声明；权威核验一旦发现源与 KProof 依赖不匹配，"
    "或发现未证公理，会拒绝整份提交，并可能永久封禁 UID。本文没有使用该模块，也没有尝试任何绕过写法。",
    body,
))
story.append(Paragraph(
    "这条约束对选题有重要影响：任何依赖 RH/GRH 的路线，在当前研究台上都不是可提交的无条件证明路线。"
    "第 4.3–4.5 节的三条候选，全部同时受“前提不可用”与“定量不足”的双重限制。",
    body,
))

story.append(Paragraph("4.9　Lean 工程环境的结果", h2))
story.append(Paragraph(
    "Lean 环境配置的失败是本次研究的工程性结果，值得记录以便复现。失败链条如下："
    "（1）<b>lake env lean --version</b> 触发 Mathlib 依赖 materialize；"
    "（2）checkout 锁定 revision 时，<b>.lake/packages/mathlib</b> 中存在大量未跟踪文件，Git 拒绝覆盖；"
    "（3）删除 stale <b>index.lock</b> 后，问题转为 untracked-files checkout 冲突；"
    "（4）删除整个 mathlib 包目录并重新 materialize，后台任务开始从 GitHub 拉取锁定 revision；"
    "（5）在归还租约前，拉取未完成，<b>lake exe cache get</b> 未执行，<b>CheckLemma</b> 未构建。",
    body,
))
story.append(Paragraph(
    "这一失败并不改变数学结论，但它解释了为什么没有 KProof。若环境正常，我们仍需先有一个证明项；"
    "第 4.2–4.8 节表明，证明项本身不存在于当前允许导入的模块组合中。因此，环境修复只能把问题从“无法打包”推进到"
    "“无物可打包”，不能把不可行路线变成可行路线。",
    body,
))

story.append(Paragraph("4.10　结果汇总", h2))
story.append(Paragraph(
    "表 2 把六条路线、它们给出的结论、以及与目标的差距并列。表 3 汇总执行状态。",
    body,
))

table2_data = [
    [tcell("路线/模块", table_head), tcell("给出的结论", table_head), tcell("与目标的差距", table_head)],
    [tcell("RhShortIntervalLarge"), tcell("RH 下每窗至少 1 个哥德巴赫数"), tcell("数量 1 远小于 cL²；且需 RH")],
    [tcell("RhShortIntervalMany"), tcell("k 个和数，但第 i 个在 step<super>[<i>i</i>]</super>(<i>x</i>) 之后"), tcell("i≥1 的和数越出固定窗口；至多 1 个可用")],
    [tcell("GrhShortInterval<br/>GoldbachDensity"), tcell("H ≥ N<super>2/3</super> 时正密度 H/(32 log 2N)"), tcell("H=123L² 不满足 N<super>2</super>≤H<super>3</super>；且需 GRH")],
    [tcell("BulkDensityQuantitative"), tcell("全局洞数 ≤ Cx/(log x)<super>21</super>"), tcell("上界/窗口长度 →∞，无法保证每个窗口")],
    [tcell("GoldbachTwins/<br/>TuplesDensityOne"), tcell("dyadic 区间例外 O(X<super>4/5</super>)"), tcell("只给平均/几乎全体，不是每个 log² 窗口")],
    [tcell("FinitePostBoundary*"), tcell("4·10<super>18</super> 之后有限块"), tcell("无 [10<super>6</super>,4·10<super>18</super>] 基线段；不覆盖所有 x")],
    [tcell("GRHSource"), tcell("看似可证 RH"), tcell("导入被显式禁用；依赖非法假设")],
]
t2 = Table(table2_data, colWidths=[4.2*cm, 5.3*cm, 6.3*cm], repeatRows=1)
t2.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
    ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(t2)
story.append(Paragraph("表 2　六条已验证路线与目标命题的定量差距", caption_style))

table3_data = [
    [tcell("项目", table_head), tcell("结果", table_head)],
    [tcell("任务列表查询"), tcell("1 次（tasks --limit 20），20 条开放任务，初始 active/pending 均为 0")],
    [tcell("候选筛选"), tcell("20 条全部只读审计；选定 6ac670（440 分，回执 active_claims = 2、pending = 0）")],
    [tcell("claim"), tcell("1 次；先以 release --recover 归还遗留租约<br/><font name=\"Mono\" size=\"8.0\">L-goldbach-cut-d55c623036f94675316625bd</font>")],
    [tcell("submit / push / PR"), tcell("0 / 0 / 0；未触发 Jenkins")],
    [tcell("KProof"), tcell("0；lake env lean 与 cache get 未跑通")],
    [tcell("租约结束方式"), tcell("release exhausted（无可行路线，非提交失败）")],
    [tcell("得分"), tcell("0；任务已归还研究台")],
]
t3 = Table(table3_data, colWidths=[4.6*cm, 11.2*cm], repeatRows=1)
t3.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
    ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(KeepTogether([t3, Paragraph("表 3　执行与提交状态汇总", caption_style)]))

# ----------------------------------------------------------------------------
# 5 Discussion
# ----------------------------------------------------------------------------
story.append(Paragraph("5　讨论", h1))
story.append(Paragraph("5.1　数学难度定位", h2))
story.append(Paragraph(
    "目标命题的强度位于当前短区间哥德巴赫文献的前沿之上。无条件情形下，经典的区间长度结果是 "
    "<i>x</i><super>7/72+ε</super> 量级 [1]，远大于 log<super>2</super> <i>x</i>；RH 下最强的单点结果是 123 log<super>2</super> <i>x</i> [4]，"
    "但它只保证一个哥德巴赫数。目标要求在每一个 123 log<super>2</super> <i>x</i> 窗口内有正密度的哥德巴赫数，"
    "这既要求无条件，又要求定量密度，其难度至少不低于“在 RH 下把单点结果升级为密度结果”。"
    "据本文作者所知，文献中没有这样的定理；仓库中也没有。",
    body,
))
story.append(Paragraph(
    "有必要区分三种强度层级："
    "（A）每个窗口至少一个哥德巴赫数——RH 下已知，常数 123；"
    "（B）每个窗口至少 <i>k</i> 个哥德巴赫数，<i>k</i> 固定——可由（A）在扩张端点上迭代得到，但不落在固定窗口；"
    "（C）每个窗口至少 <i>cL</i><super>2</super> 个——本文目标，正密度。"
    "（C）严格强于（A），而仓库中的 <b>RhShortIntervalMany</b> 实际上更接近（B）的扩张版本，不是（C）。"
    "把（B）误当成（C），是本次选题中最容易发生的语义滑移。",
    body,
))
story.append(Paragraph(
    "本文不声称（C）在数学上不可证明。它可能在未来被新的解析数论结果证明，也可能作为某个更强猜想的推论。"
    "本文的结论是<b>相对于当前仓库与当前允许导入模块</b>的不可行性：在 3,414 个已验证模块中，没有任何一个的结论"
    "在量词、区间长度与固定端点三个维度上同时匹配目标。",
    body,
))

story.append(Paragraph("5.2　对形式化研究台任务设计的启示", h2))
story.append(Paragraph(
    "这次失败暴露了研究台任务设计中的几个结构性问题。第一，<b>父题与子题的边界不清</b>。"
    "任务 ID 含 “cut”、元数据含 <b>reductions = true</b>，容易让领取者以为“只要再拆一刀”就能完成；"
    "但对 prove 租约而言，只有目标命题本身的证明才算完成，拆题既不能得分，也不能绕过模块名检查。"
    "建议在任务卡片中显式标注“本任务是否已有已验证子题覆盖”“覆盖到哪个区间”“高段是否仍开放”。",
    body,
))
story.append(Paragraph(
    "第二，<b>模块名称与定理语义不一致</b>。<b>RhShortIntervalMany</b> 的名称强烈暗示“固定窗口内很多”，"
    "实际结论却是“扩张窗口内很多”。建议研究台在模块元数据中增加三项：区间端点是否固定、量词是 all 还是 almost all、"
    "结论是存在性还是密度。这三项比模块名更能防止误判。",
    body,
))
story.append(Paragraph(
    "第三，<b>有限验证与渐近证明的接口缺少显式基线段</b>。仓库有 4·10<super>18</super> 之后的有限块，"
    "却把 4·10<super>18</super> 以内的验证作为假设放在桥接定理中。建议把基线段单独注册为任务，"
    "并在桥接定理的签名中明确标注“这是假设，不是已证结论”，避免领取者把条件性桥接误认为完整证明。",
    body,
))
story.append(Paragraph(
    "第四，<b>反作弊与条件性模块的边界需要更清楚</b>。GRH 源模块的存在本身不是错误，错误在于它可能被误用。"
    "当前导入守卫已经明确禁用，这是正确的；建议在任务列表中直接标注“依赖 RH/GRH 的模块不可用于无条件任务”，"
    "减少无效侦察。",
    body,
))

story.append(Paragraph("5.3　与文献的关系", h2))
story.append(Paragraph(
    "本文的数学分析建立在三条文献线索上。第一条是短区间单点结果：Montgomery–Vaughan 的无条件 "
    "<i>x</i><super>7/72+ε</super> [1]，Cully-Hugill–Dudek 的 9696 log<super>2</super> <i>x</i> [5]，"
    "Chirre–Hagen 的 123 log<super>2</super> <i>x</i> [4]。第二条是 Goldbach 表示的平均渐近："
    "Bazzanella 与 Languasco 在 [6] 中证明，对几乎所有的 <i>n</i> ∈ (5<i>N</i>/2, 7<i>N</i>/2]，"
    "当 <i>L</i><super><i>D</i></super> ≤ <i>H</i> ≤ <i>N</i><super>1/6+ε</super> 时，短区间上的平均表示公式成立，"
    "例外数为 <i>O</i>(<i>NL</i><super>42+ε</super><i>H</i><super>−2</super>)。这类结果说明“平均意义下的短区间密度”"
    "已有相当强的定理，但它们仍是 almost all / average，不是每个固定窗口的 all。第三条是计算验证："
    "Oliveira e Silva 等 [3] 把偶数哥德巴赫猜想验证到 4·10<super>18</super>，为有限段提供了经验基础，"
    "但不构成形式化证明。",
    body,
))
story.append(Paragraph(
    "把这三条线索放在一起，可以更准确地定位目标：它要求的不是“平均意义下的短区间密度”，也不是“一个窗口一个点”，"
    "而是“每个窗口的正密度”。这正好落在现有文献的缝隙中：单点结果太弱，平均结果不够 uniform，计算验证不够全。"
    "这也解释了为什么仓库中没有一个模块能直接命中。",
    body,
))

story.append(Paragraph("5.4　方法论的反思", h2))
story.append(Paragraph(
    "本文的方法论可以概括为“先语义、后名称；先端点、后常数；先量词、后强度”。具体而言："
    "（1）不因为模块名含 “density”“many”“short” 就认为可用，而是逐字读取定理签名；"
    "（2）不只看数量下界，还看区间端点是否固定、是否随迭代扩张；"
    "（3）不只看“存在 <i>N</i><sub>0</sub> 后”，还看是否对所有 <i>x</i> 一致；"
    "（4）不把条件性定理当成无条件定理，不把外部计算当成形式化证明。",
    body,
))
story.append(Paragraph(
    "这套方法并不限于哥德巴赫研究台。任何形式化数学任务，只要涉及“短区间”“密度”“几乎所有”“最终”等量词，"
    "都容易出现名称与语义的错位。把定理签名中的量词结构、区间端点、阈值与常数抽成一张对照表，"
    "可以显著降低误判率。本文表 2 就是这种对照表的一个实例。",
    body,
))

# ----------------------------------------------------------------------------
# 6 Conclusion
# ----------------------------------------------------------------------------
story.append(Paragraph("6　结论与不足", h1))
story.append(Paragraph("6.1　结论", h2))
story.append(Paragraph(
    "本文对哥德巴赫研究台任务 <b>L-goldbach-cut-6ac670cba2f0ee02c5dadb0f</b> 做了完整的可行性研究。"
    "结论有四点。第一，目标命题等价于窗口内哥德巴赫数的正密度下界：比例极限为 2<i>c</i>/123，"
    "因此它不是单点存在性定理，而是 uniform positive-density 定理。"
    "第二，仓库中的 RH 单点定理只给一个哥德巴赫数；其“多表示”迭代定理的第 <i>i</i> 个和数严格位于 "
    "step<super>[<i>i</i>]</super>(<i>x</i>) 之后，<i>i</i> ≥ 1 时越出固定窗口，故对目标窗口至多贡献一个。"
    "第三，GRH 密度定理要求 <i>H</i> ≥ <i>N</i><super>2/3</super>，在 123<i>L</i><super>2</super> 窗口上无法实例化；"
    "全局例外集上界远大于窗口长度，dyadic 密度只给平均/几乎全体，有限验证只覆盖 4·10<super>18</super> 之后的有限块。"
    "第四，GRH 源模块被导入守卫显式禁用，不能作为无条件证明的合法入口。",
    body,
))
story.append(Paragraph(
    "因此，本次研究没有产生可提交的证明文件；任务以 <b>release exhausted</b> 归还。"
    "这不是一次“提交后被拒”的失败，而是一次“在提交前就确认没有可核验路线”的负结果。"
    "从形式化研究台的角度看，负结果同样是有效产出：它避免了伪造证明、无效提交和对同一硬题的重复抢占。",
    body,
))

story.append(Paragraph("6.2　不足", h2))
story.append(Paragraph(
    "本文的不足需要明确列出。第一，本文没有对 5,495 个 Lean 文件做穷尽语义搜索，而是采用模块名筛选、"
    "定理签名阅读与关键词检索的组合；因此“没有找到路线”不等于“数学上不存在路线”。第二，本文的三个命题"
    "（命题 2.1、4.1、4.2）是纸面证明，没有在 Lean 中形式化；它们可能包含取整、端点或极限交换的细节需要补证。"
    "第三，Lean 环境未跑通，未生成 KProof，也未触发 Jenkins；本文无法报告任何机器核验结果。"
    "第四，仓库快照与 3,414 个已验证模块的数字有时效性；后续新增模块可能改变可行性判断。"
    "第五，本文只审计了一次 20 条任务快照，不能代表整个研究台的所有任务。",
    body,
))
story.append(Paragraph(
    "最重要的一点是：本文的结论是“在当前仓库、当前允许导入集合与当前反作弊约束下没有可行路线”，"
    "而不是“目标命题在数学上不可证明”。两者不能混为一谈。若未来出现新的无条件短区间密度定理，"
    "或仓库新增了覆盖高段的已验证 Task，目标完全可能变得可行。",
    body,
))

story.append(Paragraph("6.3　后续工作", h2))
story.append(Paragraph(
    "后续工作可以从四个方向展开。第一，把命题 2.1、4.1、4.2 形式化为 Lean 引理，"
    "尤其是把“第 <i>i</i> 个和数在 step<super>[<i>i</i>]</super>(<i>x</i>) 之后”写成可复用的端点引理，"
    "供未来的短区间任务使用。第二，在干净克隆中配置 Lean 4.36.0 与 Mathlib 缓存，"
    "跑通 <b>lake exe cache get</b> 与 <b>CheckLemma</b>，为下一次任务准备 KProof 通道。"
    "第三，持续检索新的无条件短区间密度结果；若文献中出现“每个 log<super>2</super> 窗口正密度”的定理，"
    "应重新评估该题。第四，向研究台提交任务元数据改进建议：标注子题覆盖范围、区间端点语义、"
    "条件性模块禁用状态，以减少同类误判。",
    body,
))

# ----------------------------------------------------------------------------
# References
# ----------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("参考文献", h1))
refs = [
    "[1] H. L. Montgomery and R. C. Vaughan. The exceptional set in Goldbach's problem. "
    "<i>Acta Arithmetica</i>, 27 (1975), 353–370.",
    "[2] G. H. Hardy and J. E. Littlewood. Some problems of &quot;Partitio numerorum&quot; III: "
    "On the expression of a number as a sum of primes. <i>Acta Mathematica</i>, 44 (1923), 1–70.",
    "[3] T. Oliveira e Silva, S. Herzog, and S. Pardi. Empirical verification of the even Goldbach conjecture "
    "and computation of prime gaps up to 4·10<super>18</super>. <i>Mathematics of Computation</i>, 83 (2014), 2033–2060. "
    "DOI: 10.1090/S0025-5718-2013-02787-1.",
    "[4] A. Chirre and M. V. Hagen. On Goldbach numbers in short intervals. arXiv:2512.23534, 2025. "
    "https://arxiv.org/abs/2512.23534.",
    "[5] M. Cully-Hugill and A. W. Dudek. An explicit mean-value estimate for the prime number theorem in intervals. "
    "<i>Journal of the Australian Mathematical Society</i>, 117 (2024), 1–15. DOI: 10.1017/S1446788723000113.",
    "[6] D. Bazzanella and A. Languasco. On the asymptotic formula for Goldbach numbers in short intervals. "
    "<i>Studia Scientiarum Mathematicarum Hungarica</i>, 36 (2000), 185–199. DOI: 10.1556/SScMath.36.2000.1-2.14.",
    "[7] L. de Moura and S. Ullrich. The Lean 4 theorem prover and programming language. "
    "In <i>Automated Deduction – CADE 28</i>, LNCS 12699, Springer, 2021, 625–635.",
    "[8] The Mathlib Community. The Lean mathematical library. "
    "In <i>Proceedings of CPP 2020</i>, ACM, 2020, 367–381.",
    "[9] CGandGameEngineLearner. <i>goldbach-proofs</i>, GitHub repository, commit "
    "48b981705abed30f2307a678669b732b45fab49d, accessed 2026-11-29. "
    "https://github.com/CGandGameEngineLearner/goldbach-proofs.",
    "[10] Goldbach Research Desk. 领取指南（join-zh.txt）, accessed 2026-11-29. "
    "https://www.movan.tech/goldbach/join-zh.txt.",
    "[11] D. J. Platt and T. S. Trudgian. The error term in the prime number theorem. "
    "<i>Mathematics of Computation</i>, 90 (2021), 1441–1450.",
]
for r in refs:
    story.append(Paragraph(rich(r), ref_style))

# ----------------------------------------------------------------------------
# Appendix A
# ----------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("附录 A　目标任务的精确 Lean 命题", h1))
story.append(Paragraph(
    "下面原样给出目标文件的定理声明（仅把模板中的 <b>sorry</b> 省略）。模块名与路径如下：",
    body,
))
meta_tbl = Table([
    [Paragraph("模块", body), Paragraph("<font name=\"Mono\" size=\"8.2\">Conjectures.Cuts.Task6ac670cba2f0ee02c5dadb0f</font>", body)],
    [Paragraph("路径", body), Paragraph("<font name=\"Mono\" size=\"8.2\">lean/Conjectures/Cuts/Task6ac670cba2f0ee02c5dadb0f.lean</font>", body)],
], colWidths=[1.7*cm, CONTENT_W - 1.7*cm])
meta_tbl.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ("TOPPADDING", (0, 0), (-1, -1), 1),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
]))
story.append(meta_tbl)
story.append(Spacer(1, 6))
story.append(Paragraph("A.1　定理类型", code_label))
raw_statement = (
    "theorem Conjectures.Cuts.Task6ac670cba2f0ee02c5dadb0f :\n"
    "(∃ (x1 : ℝ), (0 : ℝ) < x1 ∧\n"
    "∀ (x2 : ℕ), (1000000 : ℕ) ≤ x2 →\n"
    "(1 : ℕ) + ⌊x1 * Real.log ↑x2 ^ (2 : ℕ)⌋₊ ≤\n"
    "{x4 ∈ Finset.Ioc x2 ⌊↑x2 + (123 : ℝ) * Real.log ↑x2 ^ (2 : ℕ)⌋₊ |\n"
    "(0 : ℕ) < {x5 ∈ Finset.range (x4 + (1 : ℕ)) |\n"
    "Nat.Prime x5 ∧ Odd x5 ∧ Nat.Prime (x4 - x5) ∧ Odd (x4 - x5)}.card}.card) := by"
)
code_tbl = Table([[RLParagraph(escape(raw_statement).replace("\n", "<br/>"), code_style)]], colWidths=[CONTENT_W])
code_tbl.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F7F7")),
    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
    ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ("TOPPADDING", (0, 0), (-1, -1), 7),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
]))
story.append(code_tbl)
story.append(Paragraph(
    "对照第 2.2 节的式 (1)：Lean 中的 <i>x</i><sub>1</sub> 对应本文的 <i>c</i>，<i>x</i><sub>2</sub> 对应 <i>x</i>，"
    "<i>x</i><sub>4</sub> 对应 <i>n</i>，<i>x</i><sub>5</sub> 对应 <i>p</i>。外层 <b>Finset.Ioc x2 ...</b> 的右端点是 "
    "floor(<i>x</i> + 123(log <i>x</i>)<super>2</super>)<sub>+</sub>，即不超过该实数的最大自然数；"
    "这与本文的窗口定义 (<i>x</i>, <i>x</i> + 123<i>L</i>(<i>x</i>)<super>2</super>] 中的整数一致。",
    body,
))
story.append(Paragraph(
    "需要说明：Lean 原文中的向下取整记号 <b>⌊·⌋<sub>+</sub></b> 在等宽代码字体下可能显示为细竖线状的括号；"
    "代码块中的 <b>R</b>、<b>N</b> 与 <b>C</b> 分别是 <b>ℝ</b>、<b>ℕ</b> 与 <b>ℂ</b> 的等宽字形。"
    "这些只是字体字形的呈现差异，不改变命题的记号与语义。完整原文以仓库中的 Lean 文件为准。",
    body_small,
))

# ----------------------------------------------------------------------------
# Appendix B
# ----------------------------------------------------------------------------
story.append(Paragraph("附录 B　关键定理签名", h1))
story.append(Paragraph("B.1　RhShortIntervalLarge", code_label))
sig1 = (
    "theorem Conjectures.Goldbach.RhShortIntervalLarge :\n"
    "    RiemannHypothesis → ∀ x : ℝ, 1100000000000000000 ≤ x →\n"
    "      ∃ p q : ℕ, Nat.Prime p ∧ Nat.Prime q ∧ Odd p ∧ Odd q ∧\n"
    "        x < ((p + q : ℕ) : ℝ) ∧ ((p + q : ℕ) : ℝ) ≤ x + 123 * (Real.log x) ^ 2"
)
story.append(RLParagraph(escape(sig1).replace("\n", "<br/>"), code_style))
story.append(Paragraph("B.2　RhShortIntervalMany", code_label))
sig2 = (
    "theorem rh_short_interval_many (hRH : RiemannHypothesis) (k : ℕ) (x : ℝ)\n"
    "    (hx : 1100000000000000000 ≤ x) :\n"
    "    ∃ S : Finset ℕ, k ≤ S.card ∧ ∀ m ∈ S,\n"
    "      (∃ p q : ℕ, Nat.Prime p ∧ Nat.Prime q ∧ p + q = m) ∧ x < (m : ℝ) ∧\n"
    "        (m : ℝ) ≤ (step^[k]) x"
)
story.append(RLParagraph(escape(sig2).replace("\n", "<br/>"), code_style))
story.append(Paragraph("B.3　GrhShortIntervalGoldbachDensity", code_label))
sig3 = (
    "theorem grh_short_interval_goldbach_density\n"
    "    (hGRH : ∀ (Q : ℕ) [NeZero Q] (χ : DirichletCharacter ℂ Q) (s : ℂ),\n"
    "      0 < s.re → s.re < 1 → DirichletCharacter.LFunction χ s = 0 → s.re = 1 / 2) :\n"
    "    ∃ N₀ : ℕ, ∀ N H : ℕ, N₀ ≤ N → Even N → N ^ 2 ≤ H ^ 3 → 2 * H ≤ N →\n"
    "      (((Finset.range H).filter (fun h => ∃ p q : ℕ, Nat.Prime p ∧ Nat.Prime q ∧\n"
    "        p + q = N + 2 * h)).card : ℝ) ≥ (H : ℝ) / (32 * Real.log (2 * (N : ℝ)))"
)
story.append(RLParagraph(escape(sig3).replace("\n", "<br/>"), code_style))

# ----------------------------------------------------------------------------
# Appendix C
# ----------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("附录 C　复现状态快照", h1))
story.append(Paragraph(
    "表 C.1 记录本文写作时的仓库与环境状态。表中数字来自本地只读检查，未重新查询研究台任务列表。",
    body,
))
tablec_data = [
    [tcell("项目", table_head), tcell("状态", table_head)],
    [tcell("仓库提交"), tcell("48b981705abed30f2307a678669b732b45fab49d")],
    [tcell("工作分支"), tcell("goldbach/L-goldbach-cut-6ac670cba2f0ee02c5dadb0f/ee90f24f")],
    [tcell("Lean 工具链"), tcell("leanprover/lean4:v4.36.0")],
    [tcell("Mathlib revision"), tcell("fc4f59e577feb1a4956671bc04ac18aaaf8cd842")],
    [tcell("Lean 文件数"), tcell("5,495")],
    [tcell("Task*.lean 数"), tcell("864")],
    [tcell("research/gaps.json 条数"), tcell("1,161")],
    [tcell("verified-imports 快照"), tcell("3,414 个模块（领取阶段下载，后删除以保持工作区干净）")],
    [tcell("lake env lean"), tcell("失败：mathlib 包目录的未跟踪文件阻止 checkout")],
    [tcell("lake exe cache get"), tcell("未成功执行")],
    [tcell("CheckLemma / KProof"), tcell("未构建 / 未导出")],
]
tc = Table(tablec_data, colWidths=[4.6*cm, 11.2*cm], repeatRows=1)
tc.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
    ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(KeepTogether([
    tc,
    Paragraph("表 C.1　复现状态快照", caption_style),
]))

story.append(Paragraph(
    "需要强调：表中“verified-imports 快照”是领取阶段下载的公共模块名清单，不是对当前 main 的实时查询；"
    "本文未重新下载或重新查询，以避免与研究台的“单次查询”约束冲突。所有数学结论只依赖定理签名，"
    "不依赖该清单的完整性。",
    body,
))

# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
doc.build(story)
print("built", BASE / "Goldbach_LogSquare_Window_Feasibility.pdf")
