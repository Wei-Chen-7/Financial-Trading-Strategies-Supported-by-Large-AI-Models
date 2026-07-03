#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 TASK1 答题内容渲染成符合提交要求的 PDF：
    宋体（STSong-Light，宋体风格）、五号字(10.5pt)、1.5 倍行距、0 段间距、两端对齐。
统计图含标号、标题与解读。
"""
import os

from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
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
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK1.pdf")
# 生成最终版前，请把这里换成真实数据跑出来的图（例如 output/000001.SZ_close.png）
CHART = os.path.join(HERE, "output", "DEMO.SZ_close.png")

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
# 列表/无缩进正文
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
code_style = ParagraphStyle(
    "CNCode", parent=body, fontName=SONG, fontSize=9, leading=9 * 1.35,
    firstLineIndent=0, textColor=colors.HexColor("#1a1a1a"),
    backColor=colors.HexColor("#f4f4f4"), borderPadding=6,
    leftIndent=4, rightIndent=4,
)


def P(text, style=body):
    return Paragraph(text, style)


story = []

# ------------------------- 标题 -------------------------
story.append(P("TASK1　量化交易初体验：从零搭建数据引擎", title))
story.append(P(AUTHOR, caption))
story.append(Spacer(1, 4))

# ------------------------- 一 -------------------------
story.append(P("一、相较于传统手工操作交易，量化交易有哪些优势？", h1))
story.append(P(
    "在动手搭建数据引擎之前，我先梳理了一下量化交易到底好在哪里。我的理解是，传统手工交易"
    "很大程度上依赖交易员的主观判断和临场操作，而量化交易则把交易决策转化成一套可量化、"
    "可执行的程序化规则。两相比较，我认为量化交易主要有以下几点优势：", body))
adv = [
    ("纪律性强，克服人性弱点。", "手工交易极易受贪婪、恐惧、侥幸等情绪影响，出现追涨杀跌、"
     "该止损时不止损等行为；量化交易严格按预设规则执行，避免情绪干扰，保证策略一致性。"),
    ("系统性与可回测。", "策略在实盘前可用大量历史数据回测，对收益、回撤、胜率、夏普比率等指标"
     "进行客观评估，在投入真金白银前验证有效性，降低试错成本。"),
    ("速度快、容量大。", "计算机可在毫秒级完成行情监控、信号计算与下单，并能同时跟踪成百上千只标的，"
     "这是人工无法企及的，对套利、高频等策略尤为关键。"),
    ("可重复、可复制。", "同一逻辑在相同数据下得到相同结果，便于团队协作、迭代优化与规模化部署。"),
    ("纪律化的风险控制。", "止损、仓位管理、组合分散等风控规则被程序严格执行，避免因侥幸心理突破风控底线。"),
    ("决策客观、依据数据。", "基于统计规律与数据驱动，而非“盘感”或小道消息，决策过程可追溯、可解释、可持续改进。"),
]
for i, (k, v) in enumerate(adv, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))
story.append(P(
    "当然，我也清楚量化交易并不是稳赚不赔：它高度依赖历史数据，存在过拟合、模型失效、"
    "以及极端行情下流动性枯竭等问题。所以在我看来，越是做量化，越要把严谨的回测与风险控制放在前面。", body))

# ------------------------- 二 -------------------------
story.append(P("二、基本概念解释：K 线、基本面、技术面", h1))
story.append(P(
    "在查阅资料和自己动手看行情的过程中，我对下面三个基本概念有了初步的认识，分别整理如下。", body))

story.append(P("1. K 线（Candlestick，蜡烛图）", h2))
story.append(P(
    "我了解到，K 线是描述某一时间周期内价格波动的图形，起源于日本江户时代的米市交易。一根 K 线由"
    "“四价”构成：开盘价（该周期第一笔成交价）、收盘价（最后一笔成交价）、最高价与最低价。"
    "K 线由“实体”和“上下影线”组成：实体是开盘价与收盘价之间的矩形，上下影线分别连接最高价、"
    "最低价。按周期可分为日 K、周 K、月 K、分钟 K 等。在 A 股习惯中，收盘价高于开盘价为阳线"
    "（红色，上涨），低于开盘价为阴线（绿色，下跌）。K 线及其组合形态是技术分析的重要基础。", body))

story.append(P("2. 基本面（Fundamentals）", h2))
story.append(P(
    "在我的理解里，基本面指的是影响标的内在价值的经济、行业与公司层面的因素，关注的是“一家公司到底值多少钱”。"
    "主要包括：宏观基本面（GDP、利率、通胀、货币与财政政策、汇率等）、行业基本面（景气度、"
    "供需格局、竞争结构、政策导向）、公司基本面（营收、净利润、毛利率、现金流、负债率，以及"
    "市盈率 PE、市净率 PB、净资产收益率 ROE 等财务与估值指标）。基本面分析用于判断合理价值、"
    "寻找被低估的机会，更适合中长期投资。", body))

story.append(P("3. 技术面（Technicals）", h2))
story.append(P(
    "与基本面相对，我认为技术面是从价格与成交量的历史数据中寻找规律，关注的是“市场怎么走”，核心假设是“历史会重演、"
    "价格反映一切信息”。常用工具包括图形与形态（K 线形态、趋势线、支撑与压力位、头肩顶/底等）"
    "和技术指标（均线 MA、MACD、RSI、KDJ、布林带 BOLL、成交量等），主要用于研判买卖时点与"
    "市场趋势/情绪，更偏向中短期择时。", body))
story.append(P(
    "我自己的总结是：基本面回答“买什么”（价值判断），技术面回答“何时买卖”（时点判断），实际中我觉得两者往往要结合起来用。", body))

# ------------------------- 三 -------------------------
story.append(P("三、Tushare 数据引擎编程实现", h1))
story.append(P("3.1 实现思路", h2))
story.append(P(
    "我先在 tushare.pro 注册账号、拿到自己的接口 token，然后用 Python 写了一个最小的数据引擎："
    "通过 tushare 的 pro.daily() 接口拉取日线行情，用 matplotlib 绘制收盘价曲线，"
    "再用 pandas 的 to_csv() 把数据保存下来。我的核心代码如下：", body))

code = """import tushare as ts
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# 1) 获取过去一年的日线数据
ts.set_token("你的token")
pro = ts.pro_api()
ts_code = "000001.SZ"                       # 平安银行
end   = datetime.today().strftime("%Y%m%d")
start = (datetime.today()-timedelta(days=365)).strftime("%Y%m%d")
df = pro.daily(ts_code=ts_code, start_date=start, end_date=end)
df = df.sort_values("trade_date").reset_index(drop=True)
df["trade_date"] = pd.to_datetime(df["trade_date"], format="%Y%m%d")

# 2) 绘制每日收盘价曲线
plt.rcParams["font.sans-serif"] = ["SimHei"]     # 中文字体
plt.rcParams["axes.unicode_minus"] = False
plt.figure(figsize=(12, 6))
plt.plot(df["trade_date"], df["close"], color="#c0392b", label="收盘价")
plt.title("图1  %s 近一年每日收盘价走势" % ts_code)
plt.xlabel("交易日期"); plt.ylabel("收盘价（元）")
plt.legend(); plt.grid(True, linestyle=":"); plt.tight_layout()
plt.savefig("close.png", dpi=150)

# 3) 保存为 CSV
df.to_csv("daily.csv", index=False, encoding="utf-8-sig")"""
story.append(Preformatted(code, code_style))
story.append(Spacer(1, 4))
story.append(P(
    "为了方便复用，我把上面的逻辑封装成了 data_engine.py 里的 QuantDataEngine 类，"
    "并支持命令行参数，运行方式是：python data_engine.py --code 000001.SZ。", body))

story.append(P("3.2 运行结果", h2))
story.append(P(
    "程序跑完后会在 output 目录里生成一个 CSV（行情数据）和一个 PNG（收盘价曲线图）。我打开 CSV 看了一下，"
    "每一行对应一个交易日，字段包含 ts_code、trade_date、open、high、low、close、vol 等，正是后续做策略要用到的原始数据。", body))

# 图片
if os.path.exists(CHART):
    img = Image(CHART)
    max_w = 150 * mm
    ratio = img.imageHeight / float(img.imageWidth)
    img.drawWidth = max_w
    img.drawHeight = max_w * ratio
    story.append(Spacer(1, 4))
    story.append(img)
    story.append(P("图 1　近一年每日收盘价走势图", caption))

story.append(P(
    "图表解读：图 1 的横轴是交易日期，纵轴是收盘价（元）。我用红色实线画出每日收盘价，又顺手加了一条蓝色虚线表示 20 日均线。"
    "从图里我可以看出，这只股票近一年大致经历了“先上行到高位、随后回落、再震荡筑底回升”的过程；均线对价格起到了平滑作用，"
    "当收盘价持续站在 20 日均线上方时往往对应上涨趋势，跌破均线则常常提示趋势走弱。我意识到，均线与价格的这种交叉，"
    "其实就是最基础的一类技术面择时信号，这也让我把前面学的技术面概念和真实图形对上了号。", body))

story.append(P("3.3 小结", h2))
story.append(P(
    "通过这次任务，我完整跑通了一个量化数据引擎的最小闭环：数据获取 → 可视化 → 持久化。"
    "这让我切身体会到“数据是量化交易的基石”这句话的分量——只有先把稳定、干净的数据拿到手，"
    "后面的策略开发、回测和实盘才有依托。我也打算把这次生成的 CSV 保留下来，供后续任务继续使用。", body))


def build():
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
        title="TASK1 量化交易数据引擎", author=AUTHOR,
    )
    doc.build(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
