#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 TASK3 答题内容渲染成符合提交要求的 PDF：
    宋体（STSong-Light）、五号字(10.5pt)、1.5 倍行距、0 段间距、两端对齐。
文中的量化指标、统计图均来自 dual_ma_strategy.py 的真实回测输出
（先运行 make_outputs.py 生成 output/ 下的图与 metrics_summary.json）。
"""
import json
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
OUT = os.path.join(HERE, "output")
AUTHOR = "陈威"
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK3.pdf")

with open(os.path.join(OUT, "metrics_summary.json"), encoding="utf-8") as f:
    M = json.load(f)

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
code_style = ParagraphStyle(
    "CNCode", parent=body, fontName=SONG, fontSize=8.5, leading=8.5 * 1.35,
    firstLineIndent=0, textColor=colors.HexColor("#1a1a1a"),
    backColor=colors.HexColor("#f4f4f4"), borderPadding=6,
    leftIndent=4, rightIndent=4,
)


def P(text, style=body):
    return Paragraph(text, style)


def pct(x):
    return f"{x * 100:.2f}%"


def add_image(path, cap, width_mm=150):
    if not os.path.exists(path):
        return
    img = Image(path)
    max_w = width_mm * mm
    ratio = img.imageHeight / float(img.imageWidth)
    img.drawWidth = max_w
    img.drawHeight = max_w * ratio
    story.append(Spacer(1, 4))
    story.append(img)
    story.append(P(cap, caption))


story = []

# ------------------------- 标题 -------------------------
story.append(P("TASK3　策略首秀：用均线交叉反应市场趋势变化", title))
story.append(P(AUTHOR, caption))
story.append(Spacer(1, 4))
story.append(P(
    "延续 TASK1 搭建的数据引擎与 TASK2 的数据诊断，本次我第一次动手写出一个完整的量化交易"
    "策略——双均线策略，并对它做了信号可视化、模拟交易与回测。下面我先解释相关概念，再展示"
    "编程实现与实验结果，最后总结自己的应用心得。", body))

# ------------------------- 一 -------------------------
story.append(P("一、双均线策略与金叉、死叉", h1))
story.append(P(
    "双均线策略（Dual Moving Average Crossover）是最经典、也是最易上手的趋势跟踪策略之一。"
    "它的核心是同时计算两条不同周期的移动平均线：一条周期较短（如 5 日均线，对价格变化更敏感），"
    "一条周期较长（如 15 日均线，更平滑、更能代表中期趋势）。当短均线与长均线发生交叉时，"
    "就认为市场趋势可能发生了变化，从而给出买卖信号。", body))
story.append(P(
    "移动平均线（MA）本身就是对最近 N 个交易日收盘价取算术平均，作用是过滤掉日线的随机噪声、"
    "把趋势方向显现出来。周期越短的均线越贴近价格、转向越快；周期越长的均线越滞后、越稳。"
    "双均线策略正是利用这一“快慢差”来捕捉趋势的启动与结束。", body))

story.append(P("1. 金叉（Golden Cross）", h2))
story.append(P(
    "当短均线由下向上穿越长均线时，形成“金叉”。它说明近期价格上涨的动能开始强于中期均值，"
    "市场大概率进入上升趋势，是一个<b>买入（做多）信号</b>。在我的策略里，出现金叉的次日"
    "即以收盘价满仓买入并持有。", body))
story.append(P("2. 死叉（Death Cross）", h2))
story.append(P(
    "与金叉相反，当短均线由上向下穿越长均线时，形成“死叉”。它说明近期价格走弱、跌破了中期均值，"
    "上升趋势可能结束、下跌趋势可能开启，是一个<b>卖出（离场）信号</b>。策略在死叉次日以收盘价"
    "清仓、转为空仓观望，从而回避后续下跌。", body))
story.append(P(
    "需要强调的是，为了避免“未来函数”（用当天还没发生的信息去交易），我在代码里把信号统一"
    "延后一天执行：今天收盘后确认金叉/死叉，次日才按收盘价成交。这样回测结果才不会虚高。", body))

# ------------------------- 二 -------------------------
story.append(P("二、量化策略效果的基础评估指标", h1))
story.append(P(
    "光有信号还不够，还必须客观衡量策略到底好不好。我这次重点理解并计算了以下三个指标。", body))

story.append(P("1. 累计回报（Cumulative Return）", h2))
story.append(P(
    "累计回报衡量的是整个回测区间内，初始资金最终增长（或亏损）了多少。它由每日策略收益率连乘"
    "得到净值曲线，再减去 1：累计回报 = ∏(1 + 日收益率) − 1。例如净值从 1.0 涨到 1.26，"
    "累计回报就是 +26%。它最直观，但只看它容易忽略中途承担的风险，所以要和回撤、夏普一起看。", body))

story.append(P("2. 最大回撤（Maximum Drawdown, MDD）", h2))
story.append(P(
    "最大回撤衡量净值从某个历史最高点回落到之后最低点的最大跌幅，是刻画“最坏情况下要亏多少、"
    "要承受多大心理压力”的风险指标。计算方式是：先求净值的历史滚动最高点，再算每一天相对该高点"
    "的回撤幅度，取其中最小值（最深的那一次）。MDD 越小（越接近 0）说明策略越稳健。比如 −7.65%"
    "表示最惨时账户从高点缩水了 7.65%。", body))

story.append(P("3. 夏普比率（Sharpe Ratio）", h2))
story.append(P(
    "夏普比率衡量“每承担一单位风险，能换来多少超额收益”，是风险调整后收益的核心指标。"
    "它等于（策略平均收益 − 无风险收益）除以收益的波动率（标准差），再按交易日数年化"
    "（乘以 √252）。夏普越高，说明单位波动换来的回报越高、策略性价比越好。一般经验上，"
    "夏普大于 1 已属不错，大于 2 相当优秀。它的意义在于：两个策略即便收益相同，波动更小的那个"
    "更值得信赖。", body))

# ------------------------- 三 -------------------------
story.append(P("三、Python 编程实现", h1))
story.append(P("3.1 实现思路", h2))
story.append(P(
    "我把整套逻辑封装进 dual_ma_strategy.py 里的 DualMAStrategy 类，流程依次是："
    "① 加载 TASK1 存好的股价 CSV（含收盘价 close）；② 设定短/长均线周期（默认 5 和 15），"
    "用 pandas 的 rolling().mean() 计算两条均线；③ 比较两线相对位置得到目标仓位，并用 diff() "
    "找出金叉、死叉的交叉点；④ 把信号 shift(1) 后作为次日仓位，与标的日收益相乘得到策略收益，"
    "连乘得到净值；⑤ 计算累计回报、最大回撤、夏普比率等指标并作图。核心代码如下：", body))

code = """import pandas as pd, numpy as np

df = pd.read_csv("../TASK1/output/DEMO.SZ_daily.csv")   # 1) 加载股价
df["trade_date"] = pd.to_datetime(df["trade_date"])
df = df.sort_values("trade_date").reset_index(drop=True)

short, long = 5, 15                                     # 2) 设定均线周期
df["ma_short"] = df["close"].rolling(short).mean()
df["ma_long"]  = df["close"].rolling(long).mean()

# 3) 交易信号：短线在长线上方 -> 目标满仓(1)，否则空仓(0)
df["signal"] = np.where(df["ma_short"] > df["ma_long"], 1, 0)
df.loc[df["ma_long"].isna(), "signal"] = np.nan
change = df["signal"].diff()
df["golden_cross"] = change == 1     # 金叉：买入点
df["death_cross"]  = change == -1    # 死叉：卖出点

# 4) 次日执行，避免未来函数；计算策略日收益与净值
df["position"]  = df["signal"].shift(1).fillna(0)
df["ret"]       = df["close"].pct_change().fillna(0)
df["strat_ret"] = df["position"] * df["ret"]
df["equity"]    = (1 + df["strat_ret"]).cumprod()       # 净值(累计回报)

# 5) 三大回测指标
cum_return = df["equity"].iloc[-1] - 1                   # 累计回报
dd  = df["equity"] / df["equity"].cummax() - 1
mdd = dd.min()                                          # 最大回撤
sharpe = df["strat_ret"].mean() / df["strat_ret"].std() * np.sqrt(252)  # 夏普"""
story.append(Preformatted(code, code_style))
story.append(Spacer(1, 4))
story.append(P(
    "为便于做对比实验，我还支持命令行参数与两类合成行情（趋势型、震荡型），运行方式例如："
    "python dual_ma_strategy.py --demo --kind trend --short 5 --long 15。", body))

story.append(P("3.2 信号可视化与回测结果", h2))
story.append(P(
    "我先在一段带明显趋势的行情上运行 5/15 双均线策略，得到图 1。上半部分是收盘价与两条均线，"
    "红色向上三角标记金叉买入点、绿色向下三角标记死叉卖出点；下半部分是策略净值与“买入持有”"
    "基准的对比。", body))

add_image(os.path.join(OUT, "趋势股TREND_signals_5_15.png"),
          "图 1　趋势行情下双均线（5/15）的交易信号与净值曲线")

t = M["trend_5_15"]
story.append(P(
    f"图表解读：图 1 中，短均线（橙）快速跟随价格，长均线（蓝）平滑滞后。每当橙线上穿蓝线便触发"
    f"金叉买入、下穿便触发死叉卖出，全程共出现 {t['n_signals']} 次信号。从下方净值看，策略在上涨段"
    f"稳稳持仓吃到涨幅，在两段回调中及时空仓、净值走平躲过下跌，因此曲线明显跑赢灰色的买入持有基准。"
    f"回测数据是：策略累计回报 {pct(t['cum_return'])}，而买入持有仅 {pct(t['bench_return'])}；"
    f"策略最大回撤 {pct(t['mdd'])}，远小于买入持有的 {pct(t['bench_mdd'])}；策略夏普 {t['sharpe']:.2f}，"
    f"也高于基准的 {t['bench_sharpe']:.2f}。这说明在趋势行情里，双均线策略既提高了收益、又显著降低了风险。", body))

story.append(P(
    "作为对照，我又在一段没有明确方向、来回震荡的行情上运行同样的 5/15 策略，得到图 2。", body))

add_image(os.path.join(OUT, "震荡股RANGE_signals_5_15.png"),
          "图 2　震荡行情下双均线（5/15）的交易信号与净值曲线")

r = M["range_5_15"]
story.append(P(
    f"图表解读：图 2 里价格在一个区间内反复上下，均线频繁交叉，信号次数增加到 {r['n_signals']} 次。"
    f"由于没有持续趋势，很多金叉买在阶段性高点、随后价格回落又死叉卖在低点，出现典型的“反复被打脸”"
    f"（whipsaw）。结果是策略累计回报 {pct(r['cum_return'])}（亏损），反而不如同期买入持有的 "
    f"{pct(r['bench_return'])}；夏普 {r['sharpe']:.2f} 为负，最大回撤 {pct(r['mdd'])}。这清楚地暴露了"
    f"双均线策略的软肋——在震荡市里，交叉信号大多是噪声，频繁交易只会不断磨损本金。", body))

# ------------------------- 四 -------------------------
story.append(P("四、不同参数与股票的对比实验及心得", h1))
story.append(P(
    "为了体会均线周期对收益的影响，我在同一段趋势行情上尝试了四组常见的均线组合，结果汇总在表 1。", body))

# 表 1：参数对比
tbl_data = [["短/长均线", "信号次数", "累计回报", "年化收益", "最大回撤", "夏普比率", "胜率"]]
for c in M["compare"]:
    tbl_data.append([
        f"{c['short']}/{c['long']}",
        str(c["n_signals"]),
        pct(c["cum_return"]),
        pct(c["ann_return"]),
        pct(c["mdd"]),
        f"{c['sharpe']:.2f}",
        pct(c["win_rate"]),
    ])
tbl = Table(tbl_data, hAlign="CENTER", colWidths=[24*mm, 20*mm, 22*mm, 22*mm, 22*mm, 20*mm, 18*mm])
tbl.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, -1), SONG),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe6ee")),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f8fa")]),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]))
story.append(tbl)
story.append(P("表 1　趋势行情下不同均线周期组合的回测对比", caption))

best = max(M["compare"], key=lambda x: x["sharpe"])
worst = min(M["compare"], key=lambda x: x["sharpe"])
story.append(P(
    f"表格解读：可以看到均线周期对结果影响很大。周期偏短的 {best['short']}/{best['long']} 组合"
    f"表现最好，累计回报 {pct(best['cum_return'])}、夏普高达 {best['sharpe']:.2f}，因为它对趋势反应快、"
    f"进出场及时；而周期过长的 {worst['short']}/{worst['long']} 组合信号只有 {worst['n_signals']} 次、"
    f"过于滞后，累计回报只有 {pct(worst['cum_return'])}，明显跑输。总体规律是：周期越短越灵敏但假信号越多、"
    f"交易越频繁；周期越长越稳健但越滞后、容易错过趋势的头尾。为了更直观，我又把更多组合的累计回报画成"
    f"了热力图（图 3）。", body))

add_image(os.path.join(OUT, "趋势股TREND_heatmap.png"),
          "图 3　不同短/长均线周期组合的累计回报热力图", width_mm=135)

story.append(P(
    "图表解读：图 3 的纵轴是短均线周期、横轴是长均线周期，格子颜色越绿代表累计回报越高、越红越低。"
    "可以看出，在这段趋势行情里，中短周期（短线 5～10、长线 15～30）的区域整体偏绿、收益较好；"
    "而当长短周期都过大时收益明显下降。这提醒我：参数不是越大越稳、也不是越小越好，需要结合行情特征"
    "去选，并警惕在历史数据上“挑出最好参数”带来的过拟合。", body))

story.append(P("双均线策略的适用场景与应用心得", h2))
points = [
    ("适合趋势明显的市场，不适合震荡市。", "对比图 1 与图 2 我深切体会到：只要存在一段单边趋势，"
     "双均线就能吃到主升/主跌段并控制回撤；但在无趋势的区间震荡里，交叉信号几乎都是噪声，频繁交易反而亏钱。"),
    ("参数需要匹配交易风格与标的波动。", "短周期适合波动大、节奏快的标的和短线交易，但假信号多；"
     "长周期适合慢牛慢熊、中长线持有，信号更可靠但滞后。实际中要在“灵敏”与“稳健”之间权衡。"),
    ("要重视交易成本与滑点。", "震荡市里信号频繁，若把手续费、滑点算进去，实际亏损会比回测更大，"
     "所以我在代码里预留了 --cost 参数来模拟成本。"),
    ("单一指标会“说谎”，必须多指标一起看。", "只看累计回报容易被高波动迷惑，配合最大回撤和夏普比率，"
     "才能判断收益是不是“提心吊胆换来的”。"),
    ("警惕过拟合，别迷信最优参数。", "热力图上最绿的格子只是这段历史里的最优，换一只股票或一段时间"
     "可能就失效，实盘前应做多标的、多区间的稳健性检验。"),
]
for i, (k, v) in enumerate(points, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))

story.append(P("五、小结", h1))
story.append(P(
    "通过这次任务，我第一次把“数据 → 信号 → 交易 → 回测 → 评估”的完整闭环跑通了。我不仅理解了金叉、"
    "死叉背后的趋势含义，也学会用累计回报、最大回撤、夏普比率去客观地评价一个策略的好坏。最大的收获是"
    "认识到：策略没有绝对好坏，只有是否匹配行情——双均线在趋势市里是利器，在震荡市里却是软肋。这为我"
    "后续开发更复杂、更稳健的策略打下了基础。", body))


def build():
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
        title="TASK3 双均线策略", author=AUTHOR,
    )
    doc.build(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
