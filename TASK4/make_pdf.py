#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 TASK4 答题内容渲染成符合提交要求的 PDF：
    宋体（STSong-Light，宋体风格）、五号字(10.5pt)、1.5 倍行距、0 段间距、两端对齐。
统计图含标号、标题与解读。

运行前请先执行 `python turtle_strategy.py --demo --sweep` 生成 output/ 下的三张图。
"""
import os

from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Preformatted, Table, TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

HERE = os.path.dirname(os.path.abspath(__file__))
AUTHOR = "陈威"
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK4.pdf")
OUTDIR = os.path.join(HERE, "output")
FIG_SIGNALS = os.path.join(OUTDIR, "DEMO.SZ_turtle_signals.png")
FIG_EQUITY = os.path.join(OUTDIR, "DEMO.SZ_turtle_equity.png")
FIG_SWEEP = os.path.join(OUTDIR, "DEMO.SZ_turtle_sweep.png")

# 宋体：reportlab 内置的中文宋体 CID 字体
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
SONG = "STSong-Light"

FS = 10.5              # 五号字
LEADING = FS * 1.5     # 1.5 倍行距
INDENT = FS * 2        # 首行缩进两个字符

styles = getSampleStyleSheet()

body = ParagraphStyle(
    "CNBody", parent=styles["Normal"], fontName=SONG, fontSize=FS,
    leading=LEADING, alignment=TA_JUSTIFY, spaceBefore=0, spaceAfter=0,
    firstLineIndent=INDENT, wordWrap="CJK",
)
body_ni = ParagraphStyle("CNBodyNI", parent=body, firstLineIndent=0)
title = ParagraphStyle(
    "CNTitle", parent=body, fontSize=17, leading=17 * 1.4, alignment=TA_CENTER,
    firstLineIndent=0, spaceAfter=6,
)
h1 = ParagraphStyle(
    "CNH1", parent=body, fontSize=14, leading=14 * 1.5, firstLineIndent=0,
    spaceBefore=10, spaceAfter=4,
)
h2 = ParagraphStyle(
    "CNH2", parent=body, fontSize=12, leading=12 * 1.5, firstLineIndent=0,
    spaceBefore=6, spaceAfter=3,
)
caption = ParagraphStyle(
    "CNCap", parent=body, fontSize=FS, leading=LEADING, alignment=TA_CENTER,
    firstLineIndent=0, spaceBefore=3, spaceAfter=3,
)
cell = ParagraphStyle(
    "CNCell", parent=body, fontSize=9.5, leading=9.5 * 1.35,
    firstLineIndent=0, alignment=TA_CENTER,
)
code_style = ParagraphStyle(
    "CNCode", parent=body, fontName=SONG, fontSize=8.5, leading=8.5 * 1.35,
    firstLineIndent=0, textColor=colors.HexColor("#1a1a1a"),
    backColor=colors.HexColor("#f4f4f4"), borderPadding=6,
    leftIndent=4, rightIndent=4,
)


def P(text, style=body):
    return Paragraph(text, style)


def make_table(header, rows, col_widths=None, highlight_row=None):
    """构造一个居中的表格，可高亮某一行。"""
    data = [[P(c, cell) for c in header]]
    for r in rows:
        data.append([P(c, cell) for c in r])
    tbl = Table(data, colWidths=col_widths, hAlign="CENTER")
    ts = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe6ec")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if highlight_row is not None:
        ts.append(("BACKGROUND", (0, highlight_row), (-1, highlight_row),
                   colors.HexColor("#fbeec8")))
    tbl.setStyle(TableStyle(ts))
    return tbl


def add_image(path, caption_text, max_w_mm=155):
    if not os.path.exists(path):
        return [P(f"（未找到图片：{os.path.basename(path)}，请先运行 turtle_strategy.py）", caption)]
    img = Image(path)
    max_w = max_w_mm * mm
    ratio = img.imageHeight / float(img.imageWidth)
    img.drawWidth = max_w
    img.drawHeight = max_w * ratio
    return [Spacer(1, 4), img, P(caption_text, caption)]


story = []

# ------------------------- 标题 -------------------------
story.append(P("TASK4　复刻传奇：海龟交易法则实战演练", title))
story.append(P(AUTHOR, caption))
story.append(Spacer(1, 4))

# ------------------------- 一 -------------------------
story.append(P("一、海龟策略的核心思想与关键优势", h1))
story.append(P(
    "海龟交易法则源于 20 世纪 80 年代著名交易员理查德·丹尼斯（Richard Dennis）与"
    "威廉·埃克哈特（William Eckhardt）的一场赌约：丹尼斯坚信交易可以被教会，于是招募了"
    "一批毫无经验的“海龟”学员，用一套完整的规则训练他们，最终这批学员在数年间取得了惊人的收益。"
    "这个故事之所以成为传奇，恰恰因为它证明了一件事——赚钱靠的不是天赋或盘感，"
    "而是一套可复制、可执行、被严格遵守的系统化规则。", body))
story.append(P("海龟策略在本质上是一套趋势跟踪（Trend Following）系统，其核心思想可概括为：", body))
core = [
    ("顺势而为，截断亏损、让利润奔跑。", "它不预测顶底，而是等待价格突破一段时间的高点、"
     "确认趋势已经形成后再入场，跟随趋势持有；一旦趋势反转就迅速离场。"),
    ("用价格突破定义趋势。", "价格创出过去 N 日新高时视为上涨趋势启动信号，"
     "跌破过去 M 日新低时视为趋势结束的离场信号。"),
    ("以波动率（ATR）度量风险并决定仓位。", "波动越大，单位越小，使每笔交易承担的风险大致相等，"
     "实现“波动率归一化”的风险管理。"),
    ("机械化执行，杜绝情绪。", "入场、加仓、止损、离场全部由规则给出，不掺杂主观判断，"
     "从制度上克服贪婪与恐惧。"),
]
for i, (k, v) in enumerate(core, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))

story.append(P("我认为海龟策略的关键优势主要体现在以下几点：", body))
adv = [
    ("规则完整、可复制。", "它对“买什么、何时买、买多少、何时止损、何时离场”都给出了明确答案，"
     "是一套闭环系统，任何人都能照着执行并得到一致结果。"),
    ("严格的风险控制。", "通过 ATR 决定仓位、用固定倍数 ATR 设置止损，把单笔亏损牢牢锁定在可承受范围内，"
     "“截断亏损”是其能长期存活的根本。"),
    ("在大趋势行情中盈亏比极高。", "少数几笔跟对大趋势的交易，其利润足以覆盖多次小额止损带来的亏损，"
     "体现“让利润奔跑”的威力。"),
    ("纪律性强，克服人性弱点。", "机械化信号避免了追涨杀跌、该止损时舍不得割肉等常见错误，"
     "保证策略的一致性。"),
    ("普适性好。", "同一套规则可应用于股票、期货、外汇、商品等多个市场，不依赖特定标的的基本面，"
     "具有良好的横向可迁移性。"),
]
for i, (k, v) in enumerate(adv, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))
story.append(P(
    "当然，海龟策略也并非万能。它的短板在于：在震荡、无趋势的行情中，价格频繁地小幅突破又反转，"
    "会导致连续的“假突破”止损，形成所谓的“拉锯”（whipsaw）亏损；同时它注定无法买在最低、卖在最高，"
    "牺牲了一部分利润以换取对趋势的确认。", body))

# ------------------------- 二 -------------------------
story.append(P("二、关键概念解释：高低点通道、ATR、止损条件", h1))

story.append(P("2.1 高低价格通道（唐奇安通道 Donchian Channel）", h2))
story.append(P(
    "高低价格通道是海龟策略的入场与离场触发器。给定一个周期 N：上轨 = 过去 N 个交易日的最高价；"
    "下轨 = 过去 N 个交易日的最低价；上下轨之间的区域即为“通道”。当收盘价向上突破上轨（创 N 日新高）时，"
    "说明多头力量突破了近期阻力、趋势可能向上，触发买入；当价格向下跌破下轨（创 M 日新低）时，"
    "说明趋势走弱，触发卖出 / 离场。海龟原版通常用较长周期（如 20 日、55 日）的通道作为入场信号，"
    "用较短周期（如 10 日、20 日）的通道作为离场信号，形成“进场谨慎、离场敏捷”的非对称结构。", body))
story.append(P(
    "实现细节：为避免“前视偏差”（look-ahead bias），计算通道时用 shift(1) 排除当日，"
    "即用截至昨日的最高 / 最低价来判断今日是否突破，而不是用包含今日的最高价去判断今日突破。", body))

story.append(P("2.2 平均真实波幅（ATR，Average True Range）", h2))
story.append(P(
    "ATR 由技术分析大师威尔德（J. Welles Wilder）提出，用来度量价格的波动幅度。"
    "它首先定义单日的“真实波幅”TR，取以下三者的最大值：当日最高价 − 当日最低价；"
    "|当日最高价 − 昨日收盘价|；|当日最低价 − 昨日收盘价|。之所以要考虑昨日收盘价，"
    "是为了把跳空缺口也计入波动。随后对 TR 做周期为 N 的平滑（威尔德平滑，等价于 α=1/N 的指数移动平均）即得 ATR。", body))
story.append(P(
    "在海龟策略里，ATR 被称为“N”，扮演三重角色：① 度量市场波动；② 计算仓位规模"
    "（波动越大，买入单位越小，使每单位的美元波动大致相等，实现风险归一化）；③ 设定止损距离。"
    "ATR 让不同价格、不同波动的品种能够在同一个风险尺度下被公平地管理。", body))

story.append(P("2.3 止损条件（Stop Loss）", h2))
story.append(P(
    "止损是海龟策略“截断亏损”理念的直接落地，也是其能在市场中长期存活的生命线。海龟的止损同样以 ATR 为标尺："
    "多头入场后，把止损位设在“止损价 = 入场价 − 2 × ATR”，即价格从入场价回落超过 2 倍 ATR 时无条件离场。"
    "这样做的好处是止损距离随波动自适应——波动大的品种给更宽的止损空间，波动小的给更紧的止损，"
    "避免了用固定点数或固定百分比止损时“一刀切”的弊端。本策略中，离场由两个条件共同把关："
    "跌破出场下轨（趋势反转）或触及 ATR 止损位（亏损超限），两者任一触发即清仓，先保住本金，再谈盈利。", body))

# ------------------------- 三 -------------------------
story.append(P("三、Python 编程实现", h1))
story.append(P("3.1 实现思路", h2))
story.append(P(
    "我把整套海龟系统封装成 turtle_strategy.py，核心是一个 TurtleStrategy 类，按“加载数据 → 计算通道与 ATR → "
    "生成信号 → 逐日模拟交易 → 计算绩效 → 可视化”的流程组织。为便于在没有 token 的环境下演示，程序内置了 "
    "--demo 合成行情模式；若已用 TASK1 拉取过真实数据，则可通过 --csv 直接读取复用。关键代码如下：", body))

code = """# 1) 高低价格通道（唐奇安通道），shift(1) 排除当日避免前视偏差
def donchian_channel(df, entry_n=20, exit_n=10):
    out = df.copy()
    out["upper"] = out["high"].rolling(entry_n).max().shift(1)   # 入场上轨
    out["lower"] = out["low"].rolling(exit_n).min().shift(1)     # 出场下轨
    return out

# 2) 平均真实波幅 ATR（威尔德平滑）
def average_true_range(df, n=20):
    high, low, prev_close = df["high"], df["low"], df["close"].shift(1)
    tr = pd.concat([high - low,
                    (high - prev_close).abs(),
                    (low  - prev_close).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False, min_periods=n).mean()

# 3) 交易信号 + 逐日模拟（多头、次日开盘成交）
#    入场：收盘价 > 入场上轨            -> 次日买入
#    离场：收盘价 < 出场下轨 或 < 止损位 -> 次日卖出
if shares == 0 and close > upper:
    pending = "buy"
elif shares > 0 and (close < lower or close < stop_price):
    pending = "sell\""""
story.append(Preformatted(code, code_style))
story.append(Spacer(1, 4))
story.append(P(
    "信号生成后逐日对总资产进行盯市（mark-to-market），得到每日净值序列，再据此计算累计回报、年化收益、"
    "最大回撤 MDD 与夏普比率等指标。完整代码见 turtle_strategy.py，运行方式：python turtle_strategy.py --demo --sweep。", body))

story.append(P("3.2 交易信号与高低价格通道可视化", h2))
story.append(P(
    "下图展示了策略在演示行情上的运行结果：黑色实线为收盘价，红色虚线为 20 日入场上轨，绿色虚线为 10 日出场下轨，"
    "红色上三角为买入信号，绿色下三角为卖出信号，下方子图为 ATR 波动率曲线。", body))
story += add_image(FIG_SIGNALS, "图 1　海龟策略交易信号与高低价格通道")
story.append(P(
    "图表解读：从图 1 可以清晰看到海龟策略“顺势而为”的运作方式——每一个买入（红三角）都出现在价格向上刺穿红色上轨、"
    "创出近 20 日新高的位置，即趋势得到确认之后才进场；而每一个卖出（绿三角）都出现在价格跌破绿色下轨或触及止损之时，果断离场。"
    "价格上行段中策略持有并跟随趋势；进入下跌段后策略及时清仓并保持空仓观望，成功躲过了大幅下跌。"
    "下方的 ATR 曲线则显示波动率在趋势启动和转折时明显放大，印证了 ATR 作为风险度量与止损标尺的合理性。", body))

story.append(P("3.3 资金曲线与回测指标", h2))
story.append(P(
    "对策略进行模拟交易和回测，得到资金曲线（净值曲线）如下图，红色实线为海龟策略净值，"
    "蓝色虚线为“买入并持有”基准净值，下方为策略的回撤曲线。", body))
story += add_image(FIG_EQUITY, "图 2　海龟策略资金曲线与回撤")
story.append(P(
    "图表解读：图 2 最直观地体现了海龟策略的价值。基准（买入持有，蓝色虚线）随着标的从高位回落，净值一路跌至 0.76 附近，"
    "全程累计亏损约 24%；而海龟策略（红色实线）在上涨段积累了利润，在下跌段果断离场、净值走平（对应图中多段水平线，即空仓阶段），"
    "最终净值站上 1.21，实现约 21% 的正收益。下方回撤子图显示，策略的最大回撤被控制在约 −12%，远小于满仓持有所承受的跌幅。"
    "二者的鲜明对比说明：趋势跟踪的最大意义不在于“买在最低”，而在于“熊市里能空仓避险”。", body))
story.append(P("本次回测（入场 20 日 / 出场 10 日 / ATR 20 日）的核心量化指标汇总如下：", body))
story.append(Spacer(1, 2))
story.append(make_table(
    ["指标", "海龟策略", "买入持有（基准）"],
    [
        ["累计回报（Cumulative Return）", "+21.09%", "−24.24%"],
        ["年化收益", "+10.12%", "—"],
        ["最大回撤（MDD）", "−11.95%", "约 −36%"],
        ["夏普比率（Sharpe Ratio）", "0.74", "—"],
        ["交易次数", "6", "—"],
    ],
    col_widths=[70 * mm, 42 * mm, 43 * mm],
))
story.append(Spacer(1, 3))
story.append(P(
    "指标解读：累计回报衡量整段回测期的总盈亏，海龟策略 +21% 大幅跑赢基准的 −24%；最大回撤 MDD 衡量净值从峰值回落的最大幅度，"
    "是风险的核心度量，策略把回撤压到 −12%，抗跌能力突出；夏普比率衡量每承担一单位波动风险所获得的超额收益，0.74 说明策略的"
    "风险调整后收益是正向且可观的。三个指标共同表明：在这段先涨后跌的行情里，海龟策略实现了“收益更高、回撤更小”的双重改善。", body))

# ------------------------- 四 -------------------------
story.append(P("四、参数调节与适应场景总结", h1))
story.append(P(
    "海龟法则的表现对核心参数（尤其是通道周期）与标的行情特征高度敏感。我固定出场周期与 ATR 周期，"
    "仅调节入场通道周期（10 / 20 / 30 / 40 / 55 日），在同一段行情上批量回测，结果如下表与图 3。", body))
story.append(Spacer(1, 2))
story.append(make_table(
    ["入场通道周期", "累计回报", "年化收益", "最大回撤", "夏普比率", "交易次数"],
    [
        ["10 日", "+10.31%", "+5.07%", "−14.99%", "0.42", "16"],
        ["20 日", "+21.09%", "+10.12%", "−11.95%", "0.74", "6"],
        ["30 日", "−0.04%", "−0.02%", "−14.60%", "0.06", "6"],
        ["40 日", "−1.72%", "−0.87%", "−15.13%", "−0.04", "5"],
        ["55 日", "+7.82%", "+3.87%", "−9.83%", "0.45", "3"],
    ],
    col_widths=[28 * mm, 26 * mm, 26 * mm, 26 * mm, 24 * mm, 24 * mm],
    highlight_row=2,
))
story += add_image(FIG_SWEEP, "图 3　不同入场通道周期下的收益与回撤对比")
story.append(P(
    "图表解读：图 3 与上表清楚地呈现了通道周期对策略的影响，也揭示了“参数没有万能解，只有匹配”这一规律：", body))
sweep_pts = [
    ("周期太短（10 日）：", "通道过于灵敏，交易次数飙升到 16 次，价格稍有风吹草动就触发信号，"
     "导致大量“假突破”被反复止损，累计回报和夏普都被拉低——这就是典型的拉锯亏损。"),
    ("周期适中（20 日）：", "在本段行情中表现最佳，累计回报 +21%、夏普 0.74、回撤最小，"
     "恰好过滤掉了噪声又抓住了真正的趋势，是收益与风险的最佳平衡点。"),
    ("周期太长（30～40 日）：", "入场过于迟钝，趋势往往已经走了大半才进场，甚至错过整段行情，收益回落到零附近；"
     "55 日虽然回撤最小、但因交易过少（仅 3 次）只吃到一小段趋势，收益也很有限。"),
]
for i, (k, v) in enumerate(sweep_pts, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))

story.append(P("综合本次实战演练，我对海龟法则的适应场景与使用心得总结如下：", body))
notes = [
    ("海龟策略是“趋势的朋友、震荡的敌人”。", "它在单边趋势明显（无论牛熊）的行情中如鱼得水，靠少数大趋势赚取超额收益；"
     "但在长期横盘震荡的市场中会被反复止损，收益甚至跑输大盘。因此，选择趋势属性强、波动充分的标的"
     "（如强周期股、商品期货）比选择“牛皮股”更适合这套系统。"),
    ("参数要与标的的波动节奏相匹配。", "通道周期本质上是“趋势确认的严格程度”：太短易被噪声骗，太长又反应迟钝。"
     "实践中应针对不同品种、不同周期做参数寻优与稳健性检验，切忌把某一标的的最优参数生搬到所有品种上，否则极易过拟合。"),
    ("真正的护城河是风险控制而非预测。", "从图 2 可见，海龟策略跑赢基准，靠的不是“买在最低点”，而是“在熊市里能空仓、"
     "把回撤和单笔亏损牢牢锁死”。ATR 止损与通道离场共同构成的纪律，才是它能穿越牛熊、长期存活的根本。"),
    ("要正确看待胜率与盈亏比。", "趋势跟踪系统天生是“低胜率、高盈亏比”——大部分交易是小亏损，少数交易是大盈利。"
     "使用者必须在心理上接受频繁的小额止损，坚定持有跑对趋势的头寸，才能真正兑现“截断亏损、让利润奔跑”的收益结构。"),
]
for i, (k, v) in enumerate(notes, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))
story.append(P(
    "综上，本次任务让我完整地把海龟交易法则从“概念”落到了“可运行、可回测、可调参”的代码，并通过量化指标客观评估了它的优劣。"
    "这段经历让我深刻体会到：一套好的交易系统，其价值不在于多么精妙地预测行情，而在于用严明的纪律管理风险、"
    "在不确定性中长期活下去——这正是海龟法则历经数十年仍被奉为传奇的原因。", body))


def build():
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
        title="TASK4 海龟交易法则实战演练", author=AUTHOR,
    )
    doc.build(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
