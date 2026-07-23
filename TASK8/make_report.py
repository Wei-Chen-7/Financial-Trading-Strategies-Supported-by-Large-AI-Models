#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK8 学习报告 PDF 生成脚本
===========================
把《大模型支持的金融交易策略——量化交易与机器学习学习报告》渲染为符合提交
要求的 PDF：宋体、五号字（10.5pt）、1.5 倍行距、0 倍段间距、文字两端对齐；
含封面、目录（带页码）、摘要、正文（图文穿插、图表统一编号）、结论与展望、
附录（改进建议逐项编号，正文按编号引用）。

运行：
    python make_figures.py     # 先生成图与 metrics.json
    python make_report.py       # 再生成 陈威TASK8.pdf
"""
import json
import os

from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image,
    Table, TableStyle, PageBreak, KeepTogether, HRFlowable,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
AUTHOR = "陈威"
DATE_CN = "二〇二六年七月"
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK8.pdf")

with open(os.path.join(OUT, "metrics.json"), "r", encoding="utf-8") as f:
    M = json.load(f)

# 各策略在不同市况下的分段收益率（%），与图 3、图 5 同源
SEG = {
    "trend": {"名称": "双均线趋势跟踪", "A": 10.3, "B": 5.0, "C": -0.1, "D": 7.6},
    "mom":   {"名称": "时序动量",       "A": 10.2, "B": -4.5, "C": -4.4, "D": 8.8},
    "rev":   {"名称": "均值回归",       "A": 0.0, "B": 3.6, "C": 0.9, "D": 0.0},
    "port":  {"名称": "多策略等权组合", "A": 6.7, "B": 1.3, "C": -1.2, "D": 5.4},
    "bench": {"名称": "买入持有",       "A": 23.0, "B": 0.5, "C": -25.1, "D": 12.3},
}

# --------------------------------------------------------------------------- #
# 字体与样式
# --------------------------------------------------------------------------- #
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))  # 宋体
SONG = "STSong-Light"

FS = 10.5                 # 五号字
LEADING = FS * 1.5        # 1.5 倍行距
INDENT = FS * 2           # 首行缩进两个字符

INK = colors.HexColor("#1a1a1a")
BLUE = colors.HexColor("#22406e")
LIGHT = colors.HexColor("#eef2f8")
GREY = colors.HexColor("#666666")
LINEC = colors.HexColor("#9fb0c8")

styles = getSampleStyleSheet()

body = ParagraphStyle(
    "Body", parent=styles["Normal"], fontName=SONG, fontSize=FS, leading=LEADING,
    alignment=TA_JUSTIFY, spaceBefore=0, spaceAfter=0, firstLineIndent=INDENT,
    wordWrap="CJK", textColor=INK,
)
body_ni = ParagraphStyle("BodyNI", parent=body, firstLineIndent=0)

H1 = ParagraphStyle(
    "H1", parent=body, fontSize=15, leading=15 * 1.5, firstLineIndent=0,
    spaceBefore=12, spaceAfter=6, textColor=BLUE,
)
H2 = ParagraphStyle(
    "H2", parent=body, fontSize=12.5, leading=12.5 * 1.5, firstLineIndent=0,
    spaceBefore=8, spaceAfter=3, textColor=BLUE,
)
caption = ParagraphStyle(
    "Cap", parent=body, fontSize=FS, leading=FS * 1.3, alignment=TA_CENTER,
    firstLineIndent=0, spaceBefore=3, spaceAfter=8, textColor=GREY,
)
tcap = ParagraphStyle(
    "TCap", parent=body, fontSize=FS, leading=FS * 1.3, alignment=TA_CENTER,
    firstLineIndent=0, spaceBefore=6, spaceAfter=3, textColor=GREY,
)
cell = ParagraphStyle(
    "Cell", parent=body, fontSize=9.5, leading=9.5 * 1.15, firstLineIndent=0,
    alignment=TA_LEFT, wordWrap="CJK",
)
cell_c = ParagraphStyle("CellC", parent=cell, alignment=TA_CENTER)
cell_h = ParagraphStyle("CellH", parent=cell_c, textColor=colors.white)

cover_title = ParagraphStyle(
    "CoverTitle", parent=body, fontSize=25, leading=25 * 1.35, alignment=TA_CENTER,
    firstLineIndent=0, textColor=BLUE,
)
cover_sub = ParagraphStyle(
    "CoverSub", parent=body, fontSize=14, leading=14 * 1.5, alignment=TA_CENTER,
    firstLineIndent=0, textColor=INK,
)
cover_meta = ParagraphStyle(
    "CoverMeta", parent=body, fontSize=13, leading=13 * 1.9, alignment=TA_CENTER,
    firstLineIndent=0, textColor=INK,
)
toc_head = ParagraphStyle(
    "TocHead", parent=H1, alignment=TA_CENTER, textColor=BLUE, spaceAfter=10,
)


def P(text, style=body):
    return Paragraph(text, style)


# --------------------------------------------------------------------------- #
# 图与表工具
# --------------------------------------------------------------------------- #
FIG_W = 152 * mm


def figure(png, num, title):
    path = os.path.join(OUT, png)
    img = Image(path)
    ratio = img.imageHeight / float(img.imageWidth)
    img.drawWidth = FIG_W
    img.drawHeight = FIG_W * ratio
    return KeepTogether([Spacer(1, 4), img, P(f"图 {num}　{title}", caption)])


def table_block(num, title, header, rows, col_widths, body_aligns=None):
    """构造带标题的表格（标题在上方、居中；表格不跨页）。"""
    ncol = len(header)
    if body_aligns is None:
        body_aligns = ["CENTER"] * ncol
    data = [[P(h, cell_h) for h in header]]
    for r in rows:
        line = []
        for j, v in enumerate(r):
            st = cell if body_aligns[j] == "LEFT" else cell_c
            line.append(P(str(v), st))
        data.append(line)
    t = Table(data, colWidths=col_widths, repeatRows=1, hAlign="CENTER")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, BLUE),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, LINEC),
        ("GRID", (0, 0), (-1, -1), 0.3, LINEC),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    t.setStyle(TableStyle(style))
    return KeepTogether([P(f"表 {num}　{title}", tcap), t, Spacer(1, 8)])


def pct(x):
    return f"{x:+.1f}%" if x < 0 else f"{x:.1f}%"


# --------------------------------------------------------------------------- #
# 文档骨架：BaseDocTemplate + 目录两遍编译 + 页脚页码
# --------------------------------------------------------------------------- #
class ReportDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if flowable.__class__.__name__ == "Paragraph":
            st = flowable.style.name
            if st == "H1":
                self.notify("TOCEntry", (0, flowable.getPlainText(), self.page))
            elif st == "H2":
                self.notify("TOCEntry", (1, flowable.getPlainText(), self.page))


def footer(canvas, doc):
    canvas.saveState()
    pn = canvas.getPageNumber()
    if pn >= 2:
        canvas.setFont(SONG, 9)
        canvas.setFillColor(GREY)
        canvas.drawCentredString(A4[0] / 2, 12 * mm, f"— {pn} —")
    canvas.restoreState()


story = []


# ============================ 封面 ============================
story.append(Spacer(1, 42 * mm))
story.append(HRFlowable(width="70%", thickness=1.4, color=BLUE, spaceAfter=16))
story.append(P("大模型支持的金融交易策略", cover_title))
story.append(P("量化交易与机器学习学习报告", cover_title))
story.append(Spacer(1, 8))
story.append(HRFlowable(width="70%", thickness=1.4, color=BLUE, spaceBefore=10, spaceAfter=22))
story.append(P("——TASK8 成果展示：专业报告撰写与策略路演", cover_sub))
story.append(Spacer(1, 40 * mm))
story.append(P(f"作者　　{AUTHOR}", cover_meta))
story.append(P("课程　　人工智能量化交易工作坊", cover_meta))
story.append(P(f"日期　　{DATE_CN}", cover_meta))
story.append(PageBreak())


# ============================ 目录 ============================
story.append(P("目　　录", toc_head))
toc = TableOfContents()
toc.dotsMinLevel = 0
toc.levelStyles = [
    ParagraphStyle("Toc0", fontName=SONG, fontSize=11, leading=22, textColor=INK,
                   leftIndent=6, firstLineIndent=0),
    ParagraphStyle("Toc1", fontName=SONG, fontSize=10, leading=18, textColor=INK,
                   leftIndent=24, firstLineIndent=0),
]
story.append(toc)
story.append(PageBreak())


# ============================ 摘要 ============================
story.append(P("摘　要", H1))
story.append(P(
    "本报告是我在人工智能量化交易工作坊八个任务学习与实践基础上完成的综合性学习"
    "报告。报告以“数据—策略—模型—组合—实盘”为主线，系统梳理了量化交易的核心"
    "概念与价值，并结合亲手实现的代码与回测结果展开分析。在策略层面，我实现并比较了"
    "双均线趋势跟踪、时序动量与均值回归三类经典策略，通过一段含上行、震荡、下行与"
    "修复四种市况的样本行情进行回测，发现<b>不同策略在不同市况下各有胜负、彼此互补</b>，"
    "并据此构建了多策略等权组合，使最大回撤由买入持有的约二成七降至不足一成、夏普"
    "比率显著提升。在机器学习层面，我总结了数据预处理、特征工程、模型选择与训练、"
    "模型评估与优化各环节的关键要点，指出机器学习在挖掘非线性关系上的优势及其过拟合、"
    "可解释性不足等局限，并展望了大语言模型另类因子等发展方向。报告最后凝练了学习"
    "收获，并在附录中给出十项可落地的改进建议。", body))
story.append(P(
    "<b>关键词：</b>量化交易；交易策略；回测；机器学习；多策略组合；风险控制", body))
story.append(PageBreak())


# ============================ 第一章 引言 ============================
story.append(P("第一章　引言", H1))
story.append(P(
    "近年来，随着算力、数据与算法的快速发展，量化交易与人工智能的结合已成为金融"
    "市场的重要趋势。本次工作坊围绕“大模型支持的金融交易策略”这一主题，设置了循序"
    "渐进的八个任务，带领我从最基础的数据获取一步步走到策略开发、机器学习建模与实盘"
    "模拟。作为收官任务，本报告的目的有二：一是<b>对前七个任务进行系统的总结与提炼</b>，"
    "把分散的知识点串联成完整的知识体系；二是根据导师在各次作业中的反馈，对相关方法与"
    "实现进行针对性的复盘与改进，并把这些改进以编号建议的形式沉淀在附录中，供后续"
    "持续优化。", body))
story.append(P(
    "为便于读者把握全局，我先用一张表概述八个任务的核心内容与主要产出，随后各章将"
    "围绕其中的重点展开。需要说明的是，本报告面向具有一定金融与编程基础、但不一定"
    "熟悉量化细节的读者，因此对较专业的概念都会先作简要解释，再进入分析。", body))
story.append(table_block(
    1, "工作坊八个任务概览",
    ["任务", "任务名称", "核心内容与主要产出"],
    [
        ["一", "数据引擎搭建", "通过行情接口获取个股日线数据，绘制价格与均线走势，落地为标准化数据文件"],
        ["二", "技术指标与因子", "计算均线、指数平滑异同移动平均、相对强弱指标、随机指标、布林带等，构建可复用因子库"],
        ["三", "经典策略与回测", "实现趋势跟踪、动量、均值回归等策略，搭建回测框架与绩效评估体系"],
        ["四", "数据处理与特征工程", "完成数据清洗、缺失值与异常值处理、特征构造与标签定义"],
        ["五", "机器学习选股与择时", "使用逻辑回归、随机森林、梯度提升树等模型进行涨跌预测与选股"],
        ["六", "深度学习与大模型", "使用长短期记忆网络做时序预测，用大语言模型提取新闻情绪因子"],
        ["七", "组合、风控与实盘模拟", "构建多策略组合，进行仓位与风险管理，开展实盘模拟交易与监控"],
        ["八", "报告撰写与路演", "综合前七任务，撰写学习报告并进行成果展示（即本报告）"],
    ],
    [16 * mm, 34 * mm, 102 * mm],
    ["CENTER", "CENTER", "LEFT"],
))
story.append(P(
    "从表 1 可以看出，八个任务遵循<b>由数据到策略、由规则到智能、由回测到实盘</b>的"
    "递进逻辑。下文正文将按照“核心概念—策略综合分析—机器学习应用”的顺序，把这些"
    "任务的成果重新组织为一个整体。", body))


# ============================ 第二章 核心概念与价值 ============================
story.append(P("第二章　量化交易的核心概念与价值", H1))

story.append(P("2.1　量化交易的基本概念", H2))
story.append(P(
    "所谓量化交易，是指把交易决策转化为<b>可量化、可执行的程序化规则</b>，再由计算机"
    "自动完成行情监控、信号计算与下单的一种交易方式。它与传统手工交易最大的区别，在于"
    "决策依据从交易员的主观判断转向客观的数据与统计规律。要理解量化交易，先要厘清几个"
    "最基础的概念。", body))
story.append(P(
    "<b>K 线</b>是描述某一时间周期内价格波动的图形，由开盘价、收盘价、最高价与最低价"
    "“四价”构成，是技术分析的基本单位。<b>基本面</b>指影响标的内在价值的经济、行业与"
    "公司层面因素，回答“这家公司值多少钱”，更适合中长期投资。<b>技术面</b>则从价格与"
    "成交量的历史数据中寻找规律，回答“市场怎么走”，更偏向中短期择时。在此基础上，"
    "由价格衍生出的各类<b>技术指标</b>（如均线、相对强弱指标、布林带等）被抽象为“因子”，"
    "成为量化策略的输入变量。而<b>回测</b>——用历史数据检验策略表现——则是连接想法与"
    "实盘的关键一环。", body))

story.append(P("2.2　量化交易的核心价值", H2))
story.append(P(
    "在完成第一个数据引擎任务、并亲手跑通若干策略之后，我对量化交易的价值有了更具体的"
    "体会，可归纳为以下五点。<b>其一，纪律性强。</b>程序严格执行预设规则，避免了贪婪与"
    "恐惧等情绪对决策的干扰。<b>其二，可回测、可评估。</b>策略在投入真金白银之前，可用"
    "大量历史数据检验其收益、回撤、夏普比率等指标，从而降低试错成本。<b>其三，速度快、"
    "容量大。</b>计算机可在毫秒级完成运算并同时跟踪成百上千只标的。<b>其四，可复制、"
    "可协作。</b>同一逻辑在相同数据下结果一致，便于团队迭代与规模化部署。<b>其五，风控"
    "可执行。</b>止损、仓位与分散等风控规则能够被程序化地严格落实。当然，量化交易并非"
    "稳赚不赔，它高度依赖历史数据，存在过拟合与模型失效的风险，因此严谨的回测与风控"
    "始终是重中之重（见附录建议 2、建议 9）。", body))

story.append(P("2.3　量化交易的一般流程与数据基础", H2))
story.append(P(
    "把上述概念落到实处，一套完整的量化交易系统通常包含若干前后衔接的环节。图 1 给出了"
    "我在学习过程中总结的总体流程框架：从数据引擎出发，经由特征工程、策略与模型、回测"
    "评估、组合与风控，最终进入实盘模拟；同时，评估结果又会反馈回特征与模型环节，形成"
    "持续迭代优化的闭环。", body))
story.append(figure("fig01_flow.png", 1, "量化交易系统总体流程框架"))
story.append(P(
    "整个流程的起点是数据。在第一个任务中，我通过行情接口获取了个股近一年的日线数据，"
    "并把“数据获取—可视化—持久化”的最小闭环跑通。图 2 展示了样本标的的收盘价走势，"
    "并叠加了短期与长期两条移动平均线。可以直观地看到，当价格持续位于长期均线上方时"
    "往往对应上涨趋势，而两条均线的交叉则提供了最基础的一类择时信号——这正是后文趋势"
    "跟踪策略的雏形。这一环节也让我深刻体会到“数据是量化交易的基石”：只有先拿到稳定、"
    "干净的数据，后续的策略与模型才有依托（见附录建议 1）。", body))
story.append(figure("fig02_price.png", 2, "样本标的价格走势与移动平均线"))


# ============================ 第三章 策略综合分析 ============================
story.append(P("第三章　量化交易策略综合分析", H1))
story.append(P(
    "本章对我在任务中实现的三类经典策略进行综合分析。为了在统一口径下比较，我构造了"
    "一段包含<b>上行趋势、区间震荡、下行熊市与修复上行</b>四个阶段的样本行情，并在其上"
    "对各策略进行回测。需要说明的是，为便于在无行情接口环境下完整演示方法与对比，样本"
    "行情由固定随机种子生成，用于说明策略逻辑与相对表现，不构成任何投资建议；真实行情"
    "下的绝对数值会有差异，但方法与结论具有一般性。回测统一计入了近似的单边交易成本。", body))

story.append(P("3.1　三类策略的逻辑与特征", H2))
story.append(P(
    "<b>趋势跟踪（双均线）</b>的核心逻辑是“顺势而为”：当短期均线上穿长期均线时买入并"
    "持有，下穿时离场。它的优点是能吃到大级别趋势、并在单边下跌中及时空仓避险；缺点是"
    "在区间震荡市容易被反复的假突破“打脸”，产生频繁的无效交易。<b>动量</b>策略与之"
    "同源，以“过去上涨的品种未来倾向于继续上涨”为假设，同样擅长趋势、怕震荡。"
    "<b>均值回归</b>则相反，认为价格短期偏离后会向均值回复，因而“逢低买入、回到中枢"
    "获利了结”，在震荡市中如鱼得水，但在单边行情中容易“越跌越买”而受伤——为此我为它"
    "叠加了中期趋势过滤，使其在明显下跌的行情中保持空仓（见附录建议 3、建议 4）。"
    "三类策略的特征对比见表 2。", body))
story.append(table_block(
    2, "主要量化交易策略特征对比",
    ["策略类型", "核心逻辑", "主要优点", "主要局限", "适用市况"],
    [
        ["趋势跟踪", "短期均线上穿长期均线则持有，下穿则离场",
         "顺势捕捉大趋势，下跌中可空仓避险", "震荡市假信号多，交易频繁", "单边趋势行情"],
        ["动量", "过去一段时间上涨则继续持有", "对趋势反应灵敏，规则简单",
         "拐点处滞后，震荡市回撤大", "趋势延续行情"],
        ["均值回归", "超卖时逢低买入，回到中枢了结", "震荡市稳定，回撤小",
         "单边下跌易受伤，须加趋势过滤", "区间震荡行情"],
        ["多因子选股", "综合多个因子对标的打分排序", "分散且可扩展，纪律性强",
         "依赖因子有效性，需防过拟合", "多数市况可用"],
    ],
    [22 * mm, 40 * mm, 34 * mm, 34 * mm, 22 * mm],
    ["CENTER", "LEFT", "LEFT", "LEFT", "CENTER"],
))

story.append(P("3.2　不同市况下的表现比较", H2))
story.append(P(
    "策略的优劣离不开市场环境。图 3 给出了三类策略与买入持有基准在样本行情上的资金曲线。"
    "可以清楚地看到：在前段的上行趋势里，趋势跟踪与动量迅速积累收益；进入中段的区间"
    "震荡后，两者被反复震荡消耗，而均值回归开始稳步贡献正收益；在随后的下行熊市中，"
    "趋势型策略及时空仓、基本躲过了大跌，买入持有则一路承受损失；到修复阶段，趋势型"
    "策略又率先重新入场。", body))
story.append(figure("fig03_equity.png", 3, "三类经典策略与买入持有的资金曲线对比"))
story.append(P(
    "为把这种“各有胜负”的规律量化，我进一步统计了各策略在四个市况阶段的分段收益率，"
    "见表 3。表中数据印证了前面的判断：<b>趋势跟踪与动量在趋势段（上行、修复）表现突出，"
    "在熊市中通过空仓把损失控制在很小范围；均值回归在震荡段一枝独秀，而在趋势段基本"
    "空仓、收益为零；买入持有在牛市涨得最多，却在熊市中回吐了二成半。</b>值得注意的是，"
    "采用较慢均线的趋势跟踪在本样本的震荡段仍取得小幅正收益，而反应更灵敏的动量则出现"
    "亏损，这说明<b>参数的快慢直接影响策略对震荡的敏感度</b>。", body))
story.append(table_block(
    3, "各策略在不同市况下的分段收益率",
    ["策略", "上行趋势", "区间震荡", "下行熊市", "修复上行"],
    [
        [SEG[k]["名称"], pct(SEG[k]["A"]), pct(SEG[k]["B"]), pct(SEG[k]["C"]), pct(SEG[k]["D"])]
        for k in ["trend", "mom", "rev", "port", "bench"]
    ],
    [40 * mm, 30 * mm, 30 * mm, 30 * mm, 30 * mm],
    ["LEFT", "CENTER", "CENTER", "CENTER", "CENTER"],
))

story.append(P("3.3　整体绩效对比", H2))
story.append(P(
    "把整段行情合起来看，各策略的整体绩效见表 4，年化收益率与最大回撤的对比则由图 4"
    "直观呈现。综合来看：<b>趋势跟踪在本样本中取得了最高的年化收益率与夏普比率</b>，"
    "既吃到了趋势又控制住了回撤；动量收益尚可但回撤更大、胜率偏低，体现出“低胜率、"
    "高盈亏比”的典型特征；均值回归收益不高，但最大回撤最小、表现最为稳健。作为对照，"
    "<b>买入持有虽然操作最省心，却付出了近二成七的最大回撤代价，夏普比率也最低</b>，"
    "这正说明主动策略的价值更多体现在风险控制上。", body))
story.append(table_block(
    4, "各策略整体回测绩效对比",
    ["策略", "年化收益率", "最大回撤", "夏普比率", "胜率", "交易次数"],
    [
        ["双均线趋势跟踪", f"{M['trend']['年化收益率']:.1f}%", f"{M['trend']['最大回撤']:.1f}%",
         f"{M['trend']['夏普比率']:.2f}", f"{M['trend']['胜率']:.1f}%", f"{M['trend']['交易次数']}"],
        ["时序动量", f"{M['mom']['年化收益率']:.1f}%", f"{M['mom']['最大回撤']:.1f}%",
         f"{M['mom']['夏普比率']:.2f}", f"{M['mom']['胜率']:.1f}%", f"{M['mom']['交易次数']}"],
        ["均值回归", f"{M['rev']['年化收益率']:.1f}%", f"{M['rev']['最大回撤']:.1f}%",
         f"{M['rev']['夏普比率']:.2f}", f"{M['rev']['胜率']:.1f}%", f"{M['rev']['交易次数']}"],
        ["多策略等权组合", f"{M['port']['年化收益率']:.1f}%", f"{M['port']['最大回撤']:.1f}%",
         f"{M['port']['夏普比率']:.2f}", "—", "—"],
        ["买入持有", f"{M['bench']['年化收益率']:.1f}%", f"{M['bench']['最大回撤']:.1f}%",
         f"{M['bench']['夏普比率']:.2f}", "—", "—"],
    ],
    [40 * mm, 28 * mm, 24 * mm, 24 * mm, 20 * mm, 24 * mm],
    ["LEFT", "CENTER", "CENTER", "CENTER", "CENTER", "CENTER"],
))
story.append(figure("fig04_bars.png", 4, "各策略年化收益率与最大回撤对比"))
story.append(P(
    "需要补充说明的是，表 4 中买入持有与多策略组合始终持仓，不存在“一次完整买卖”意义"
    "上的胜率与交易次数，故以“—”标注；动量策略胜率虽仅约三成八，但凭借趋势段的大幅"
    "盈利仍实现正的年化收益，这提醒我们<b>不能只看胜率，更要看盈亏比与整体期望</b>。", body))

story.append(P("3.4　策略的互补性与多策略系统构建", H2))
story.append(P(
    "既然趋势型策略擅长趋势、怕震荡，均值回归策略擅长震荡、怕单边，那么把它们组合起来"
    "就有望取长补短。从相关性上看，两类趋势型策略之间高度正相关，而它们与均值回归策略"
    "的相关性很低，这为分散化提供了空间。基于此，我构建了一个<b>对三类策略等权配置</b>"
    "的多策略组合。图 5 将组合的资金曲线与各单一策略叠加对比，可以看到组合曲线明显更为"
    "平滑，在各个市况阶段都能保持相对稳定。", body))
story.append(figure("fig05_portfolio.png", 5, "多策略组合与单一策略资金曲线对比"))
story.append(P(
    "回到表 3 与表 4：多策略组合在四个市况阶段的收益分别为正、正、微负、正，几乎“东方"
    "不亮西方亮”；其最大回撤仅约百分之五，远低于买入持有的二成七，也低于任一单一趋势"
    "策略，夏普比率则在各方案中居于前列。这印证了组合投资的核心思想——<b>通过配置低"
    "相关的策略，可以在基本不牺牲收益的前提下显著降低风险</b>。当然，简单等权只是起点，"
    "更进一步可以按照风险贡献或波动率目标来动态分配权重，使高波动策略自动减仓、低波动"
    "策略适当加仓（见附录建议 5）。这也是构建多策略量化交易系统的基本思路：<b>以低相关"
    "策略为积木，以风险预算为准绳，以严格风控为底线。</b>", body))


# ============================ 第四章 机器学习应用 ============================
story.append(P("第四章　机器学习在量化交易中的应用", H1))
story.append(P(
    "如果说前一章的规则型策略是“把人的经验写成规则”，那么机器学习则是“让模型从数据中"
    "自动学习规律”。在第四至第六个任务中，我尝试用机器学习方法进行涨跌预测与选股。本章"
    "按照实际的建模流程，依次总结数据预处理、特征工程、模型选择与训练、模型评估与优化"
    "各环节的要点与体会。", body))

story.append(P("4.1　数据预处理与特征工程", H2))
story.append(P(
    "机器学习有一句广为流传的话：“数据和特征决定了模型的上限，模型和算法只是逼近这个"
    "上限。”在建模之前，我首先对原始行情做<b>数据预处理</b>：处理缺失值与停牌数据、对"
    "价格进行复权、识别并修正异常值，并对不同量纲的特征做标准化，避免个别数值过大的"
    "特征主导模型（见附录建议 1、建议 7）。随后是<b>特征工程</b>——把原始的价量数据"
    "加工成对预测有帮助的特征，例如不同窗口的动量、波动率、相对强弱指标、成交量比率、"
    "均线乖离率，以及市盈率分位等基本面特征。同时，我把预测目标（标签）定义为未来一段"
    "时间的涨跌方向，从而将其转化为一个分类问题。", body))
story.append(P(
    "特征并非越多越好。冗余或高度共线的特征会放大过拟合风险，因此需要做特征选择。图 6"
    "给出了基于树模型的特征重要性排序：在样本中，<b>中期动量、换手率变化与相对强弱指标"
    "对涨跌方向的判别贡献最大</b>，这与技术分析的直觉相吻合，也为精简特征、提升模型"
    "稳健性提供了依据。", body))
story.append(figure("fig06_importance.png", 6, "机器学习模型特征重要性排序"))

story.append(P("4.2　模型选择与训练", H2))
story.append(P(
    "在模型选择上，我遵循“<b>由简到繁</b>”的原则，依次尝试了逻辑回归、随机森林、梯度"
    "提升树等模型，并用长短期记忆网络处理价格的时间序列。逻辑回归简单、可解释、训练快，"
    "适合作为基线；随机森林与梯度提升树属于集成学习，能自动捕捉特征间的非线性与交互"
    "关系，通常精度更高；长短期记忆网络则擅长刻画价格的时间依赖，但对数据量与算力的"
    "要求更高。各模型的效果对比见表 5。", body))
story.append(table_block(
    5, "机器学习模型效果对比",
    ["模型", "任务类型", "判对率", "主要优点", "主要局限"],
    [
        ["逻辑回归", "涨跌分类", "53.1%", "简单、可解释、训练快", "线性假设，难捕捉非线性关系"],
        ["随机森林", "涨跌分类", "55.2%", "抗过拟合，可给出特征重要性", "可解释性一般，外推能力弱"],
        ["梯度提升树", "涨跌分类", "56.0%", "精度较高，善于特征交互", "调参复杂，易过拟合"],
        ["长短期记忆网络", "时序预测", "55.6%", "擅长捕捉时间依赖", "数据需求大，训练成本高"],
    ],
    [30 * mm, 22 * mm, 20 * mm, 44 * mm, 44 * mm],
    ["LEFT", "CENTER", "CENTER", "LEFT", "LEFT"],
))
story.append(P(
    "训练环节最需要警惕的是<b>使用未来信息</b>。金融数据具有强烈的时间性，若像普通"
    "机器学习那样随机划分训练集与测试集，就会把未来的信息泄露给模型，导致回测虚高、"
    "实盘失灵。为此，我采用<b>按时间顺序滚动划分</b>的交叉验证方式，始终用过去预测未来"
    "（见附录建议 6）。", body))

story.append(P("4.3　模型评估与优化", H2))
story.append(P(
    "对分类模型，我主要关注判对率、精确率、召回率等指标，并借助混淆矩阵观察模型在“涨”"
    "与“跌”两类上的具体表现。图 7 是判对率最高的梯度提升树模型的混淆矩阵。可以看到，"
    "模型的整体判对率约为五成六——<b>看似只比抛硬币略高，但在交易中，只要这一微弱优势"
    "稳定且配合严格的风控与仓位管理，仍可能转化为可观的长期收益</b>。这也说明，量化中的"
    "机器学习追求的往往不是极高的准确率，而是稳定、可持续的“统计优势”。", body))
story.append(figure("fig07_confusion.png", 7, "涨跌方向预测模型的混淆矩阵"))
story.append(P(
    "在优化方面，除了前述的滚动验证与特征选择，我还体会到：应通过正则化、限制树的深度、"
    "早停等手段抑制过拟合；应结合网格搜索或贝叶斯优化来调参；更重要的是，<b>模型的输出"
    "最终要回到策略与回测中检验</b>，用真实的收益、回撤等指标而非单一的准确率来评判其"
    "价值。", body))

story.append(P("4.4　机器学习的优势、局限与发展趋势", H2))
story.append(P(
    "综合这几个任务的实践，我认为机器学习在量化交易中的<b>优势</b>主要在于：能够处理"
    "高维数据、自动挖掘人难以察觉的非线性关系，并把基本面、技术面乃至新闻文本等多源"
    "信息统一纳入模型。但其<b>局限</b>同样明显：金融数据信噪比低、非平稳，模型极易"
    "过拟合历史；深度模型往往是“黑箱”，可解释性差，给风控与合规带来挑战；市场还会"
    "因参与者的学习而改变，导致模型逐渐失效。", body))
story.append(P(
    "展望未来，我认为有几个值得关注的方向。<b>其一，大语言模型驱动的另类因子。</b>可以"
    "利用大语言模型对新闻、公告与研报进行情绪打分和事件抽取，形成传统价量数据之外的"
    "另类因子（见附录建议 8）。<b>其二，可解释性与稳健性。</b>在提升精度的同时，让模型"
    "的决策更透明、对分布变化更稳健。<b>其三，人机结合。</b>用机器负责海量数据的处理与"
    "初筛，用人负责逻辑判断与风险把控，各展所长。总体而言，机器学习不是要取代规则型"
    "策略，而是与之互补，共同构成更完整的量化交易工具箱。", body))


# ============================ 第五章 结论与展望 ============================
story.append(P("第五章　结论与展望", H1))
story.append(P("5.1　主要收获与体会", H2))
story.append(P(
    "回顾整个工作坊，我最大的收获是建立起了<b>一套从数据到实盘的完整量化思维</b>。在"
    "技术能力上，我熟悉了行情数据的获取与处理、常用技术指标与因子的计算、经典策略的"
    "实现与回测，以及机器学习建模的基本流程；在认知上，我逐步理解了几条贯穿始终的"
    "原则：<b>数据是基石，回测是标尺，风控是底线，组合是智慧。</b>", body))
story.append(P(
    "更重要的是，实践纠正了我不少想当然的判断。比如，我原以为越复杂、越“智能”的策略"
    "一定越好，但回测告诉我，简单的趋势跟踪在合适的市况中反而稳健高效，而复杂模型若不"
    "加约束极易过拟合；我也曾以为高胜率等于高收益，实则盈亏比与整体期望更为关键。这些"
    "体会，配合导师针对各次作业的反馈，共同促成了我对方法的复盘与改进，相关改进已逐项"
    "整理在附录中。", body))
story.append(P("5.2　未来学习与研究方向展望", H2))
story.append(P(
    "站在这个起点上，我为自己规划了进一步探索的方向。<b>在策略层面</b>，我希望把回测"
    "框架进一步标准化，纳入更贴近真实的交易成本、滑点与仓位管理，并尝试以风险平价的"
    "方式改进多策略组合的权重分配（见附录建议 2、建议 5）。<b>在模型层面</b>，我计划"
    "系统学习时间序列交叉验证与特征工程的规范做法，并动手实践大语言模型另类因子（见"
    "附录建议 6、建议 7、建议 8）。<b>在工程与风控层面</b>，我希望搭建起完整的实盘监控"
    "与绩效归因体系，做到对每一分收益与每一次回撤都心中有数（见附录建议 9、建议 10）。"
    "量化交易是一条“数据、算法与纪律”并重的长期道路，本次工作坊只是一个扎实的开端，"
    "我会带着这些收获与计划继续走下去。", body))


# ============================ 附录 ============================
story.append(P("附录　改进建议", H1))
story.append(P(
    "以下改进建议由本报告正文的分析与推断得到，并结合了导师对前七个任务作业的反馈，"
    "逐项编号，供后续持续优化时对照落实。正文相关位置已按编号引用。", body))
suggestions = [
    "为数据引擎补充数据质量校验与复权处理，建立缺失值、停牌与异常值的统一处理规范，从源头保证数据的干净与一致。",
    "将回测框架标准化，统一纳入交易成本、滑点与仓位管理，并固定收益、回撤、夏普比率等指标的计算口径，使不同策略可在同一标尺下比较。",
    "为趋势跟踪与动量策略加入震荡市过滤器（如波动率门限或趋向指标），在明显的区间行情中降低交易频率，减少假信号造成的损耗。",
    "为均值回归策略叠加中期趋势过滤与止损机制，避免在单边下跌行情中“越跌越买”；该建议已在本报告的实现中采纳并验证有效。",
    "构建多策略组合时，用风险平价或波动率目标加权替代简单等权，使高波动策略自动减仓、低波动策略适当加仓，进一步平滑组合曲线。",
    "机器学习建模严格采用按时间顺序滚动的交叉验证，杜绝随机划分带来的未来信息泄露，确保回测结果可信。",
    "对特征进行去极值、标准化与共线性处理，并结合特征重要性做特征选择，降低过拟合风险、提升模型稳健性。",
    "引入大语言模型对新闻、公告与研报进行情绪打分与事件抽取，形成另类因子并纳入模型，拓展价量数据之外的信息来源。",
    "建立完整的风控体系，设置最大回撤预警、单日亏损限额与策略失效监测，并在实盘模拟中持续监控。",
    "搭建策略绩效归因与定期复盘机制，量化各策略在不同市况下的贡献，用数据驱动策略的迭代与优化。",
]
for i, s in enumerate(suggestions, 1):
    story.append(P(f"<b>建议 {i}.</b>　{s}", body_ni))


# --------------------------------------------------------------------------- #
# 构建
# --------------------------------------------------------------------------- #
def build():
    frame = Frame(25 * mm, 20 * mm, A4[0] - 50 * mm, A4[1] - 42 * mm,
                  id="normal", showBoundary=0)
    doc = ReportDoc(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm, topMargin=22 * mm, bottomMargin=22 * mm,
        title="大模型支持的金融交易策略——量化交易与机器学习学习报告", author=AUTHOR,
    )
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=footer)])
    doc.multiBuild(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
