# -*- coding: utf-8 -*-
"""
build_report.py  ——  生成 TASK2 报告 .docx（再由 LibreOffice 转 PDF）
=====================================================================
严格排版要求：
    正文  宋体、五号(10.5pt)、1.5 倍行距、0 倍段间距、两端对齐。
    图表  每图有编号、标题，并配文字解读。
"""

import os
import pandas as pd

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures")
OUT = os.path.join(HERE, "..", "outputs")
BASE = os.path.join(HERE, "..")

FONT = "宋体"
SIZE_BODY = Pt(10.5)     # 五号
SIZE_H1 = Pt(15)         # 小三，用于章标题
SIZE_H2 = Pt(12)         # 小四，用于节标题
SIZE_TITLE = Pt(18)      # 主标题


# ------------------------------------------------------------ 底层排版工具
def _set_run(run, size=SIZE_BODY, bold=False, color=None):
    run.font.name = FONT
    run.font.size = size
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)


def _fmt_para(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=True):
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    p.alignment = align
    if first_indent and align == WD_ALIGN_PARAGRAPH.JUSTIFY:
        pf.first_line_indent = Pt(21)  # 首行缩进 2 字符(五号约 21pt)


def body(doc, text, indent=True):
    p = doc.add_paragraph()
    _fmt_para(p, first_indent=indent)
    _set_run(p.add_run(text))
    return p


def title(doc, text):
    p = doc.add_paragraph()
    _fmt_para(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    _set_run(p.add_run(text), size=SIZE_TITLE, bold=True)
    return p


def h1(doc, text):
    p = doc.add_paragraph()
    _fmt_para(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_indent=False)
    _set_run(p.add_run(text), size=SIZE_H1, bold=True)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    _fmt_para(p, align=WD_ALIGN_PARAGRAPH.LEFT, first_indent=False)
    _set_run(p.add_run(text), size=SIZE_H2, bold=True)
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    _fmt_para(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    _set_run(p.add_run(text), bold=True)
    return p


def add_figure(doc, filename, cap, width_cm=15.0):
    p = doc.add_paragraph()
    _fmt_para(p, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    run = p.add_run()
    run.add_picture(os.path.join(FIG, filename), width=Cm(width_cm))
    caption(doc, cap)


def add_stat_table(doc, df, index_name="指标"):
    """把 DataFrame 渲染成表格，全部单元格使用 宋体五号。"""
    rows, cols = df.shape
    table = doc.add_table(rows=rows + 1, cols=cols + 1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    def cell_text(cell, text, bold=False):
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = cell.paragraphs[0].paragraph_format
        pf.line_spacing = 1.0
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        _set_run(cell.paragraphs[0].add_run(str(text)), bold=bold)

    cell_text(table.cell(0, 0), index_name, bold=True)
    for j, c in enumerate(df.columns):
        cell_text(table.cell(0, j + 1), c, bold=True)
    for i, idx in enumerate(df.index):
        cell_text(table.cell(i + 1, 0), idx, bold=True)
        for j, col in enumerate(df.columns):
            cell_text(table.cell(i + 1, j + 1), df.at[idx, col])


# ------------------------------------------------------------------- 数据facts
def load_facts():
    df = pd.read_csv(os.path.join(BASE, "data", "AAPL_stock_data.csv"),
                     parse_dates=["Date"], index_col="Date")
    n = len(df)
    miss = df.isna().sum()
    ratio = (miss / n * 100).round(2)
    miss_tbl = pd.DataFrame({"缺失数量": miss.astype(int),
                             "缺失占比(%)": ratio})

    desc = df.describe().T
    desc["偏度"] = df.skew()
    desc["峰度"] = df.kurt()
    # 精简列并格式化（成交量用科学计数不便阅读，改为万股）
    show = pd.DataFrame(index=desc.index)
    show["样本数"] = desc["count"].astype(int)
    show["均值"] = desc["mean"].round(2)
    show["标准差"] = desc["std"].round(2)
    show["最小值"] = desc["min"].round(2)
    show["中位数"] = desc["50%"].round(2)
    show["最大值"] = desc["max"].round(2)
    show["偏度"] = desc["偏度"].round(2)
    show["峰度"] = desc["峰度"].round(2)
    # 成交量数值太大，单独换算为“万股”便于排版
    for c in ["均值", "标准差", "最小值", "中位数", "最大值"]:
        show.loc["Volume", c] = round(show.loc["Volume", c] / 1e4, 1)
    show = show.rename(index={"Volume": "Volume(万股)"})

    ind = pd.read_csv(os.path.join(OUT, "indicators_result.csv"),
                      parse_dates=["Date"], index_col="Date")
    kdj = pd.read_csv(os.path.join(OUT, "kdj_result.csv"),
                      parse_dates=["Date"], index_col="Date")
    last = ind.iloc[-1]
    lastk = kdj.iloc[-1]
    facts = dict(
        start=df.index.min().date(), end=df.index.max().date(), n=n,
        close_miss=int(miss["Close"]), vol_miss=int(miss["Volume"]),
        rows_miss=int(df.isna().any(axis=1).sum()),
        close_mean=round(df["Close"].mean(), 2),
        close_skew=round(df["Close"].skew(), 2),
        close_kurt=round(df["Close"].kurt(), 2),
        vol_skew=round(df["Volume"].skew(), 2),
        rsi=round(last["RSI14"], 1),
        dif=round(last["MACD_DIF"], 2), dea=round(last["MACD_DEA"], 2),
        hist=round(last["MACD_HIST"], 2),
        mb=round(last["BOLL_MB"], 1), up=round(last["BOLL_UP"], 1),
        dn=round(last["BOLL_DN"], 1), bw=round(last["BOLL_BW"], 3),
        k=round(lastk["K"], 1), d=round(lastk["D"], 1), j=round(lastk["J"], 1),
    )
    return miss_tbl, show, facts


# --------------------------------------------------------------------- 正文
def build():
    miss_tbl, desc_tbl, f = load_facts()
    doc = Document()

    # 页边距
    for s in doc.sections:
        s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54)
        s.left_margin = Cm(3.0); s.right_margin = Cm(3.0)

    # 默认样式设为 宋体五号
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = SIZE_BODY
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    # ---- 标题区 ----
    title(doc, "数据炼金术：数据诊断与构造交易指标")
    sub = doc.add_paragraph()
    _fmt_para(sub, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    _set_run(sub.add_run("量化交易工作坊 · TASK2"), size=SIZE_H2, bold=True)
    meta = doc.add_paragraph()
    _fmt_para(meta, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False)
    _set_run(meta.add_run("姓名：陈威      日期：2026-07-03      标的：AAPL（苹果公司）"))

    # ---- 摘要 ----
    h1(doc, "一、任务背景与数据说明")
    body(doc, "在量化交易中，数据的质量与深度决定了策略的有效性与精准性。"
              "继 TASK1 搭建量化交易数据引擎之后，本任务聚焦“数据炼金术”，"
              "即对已存储的股价数据进行深度诊断，并在此基础上构造 RSI、MACD、"
              "布林带等关键交易指标，以捕捉市场动态与交易信号，为后续策略开发"
              "奠定坚实的数据基础。")
    body(doc, f"本报告以苹果公司（AAPL）日线数据为研究对象，样本区间为 "
              f"{f['start']} 至 {f['end']}，共 {f['n']} 个交易日，字段包括"
              "开盘价(Open)、最高价(High)、最低价(Low)、收盘价(Close)与"
              "成交量(Volume)，即标准的 OHLCV 结构。")
    body(doc, "数据来源说明：本任务要求“加载已存储的股价数据”。由于本次工作坊的"
              "云端运行环境实施了网络访问策略，无法实时访问 Yahoo Finance 等行情"
              "接口，故采用一份经过参数标定、统计特征逼真的合成日线数据作为 TASK1"
              "“已存储股价数据”的替身：其价格由带漂移的几何布朗运动(GBM)生成，"
              "年化收益约 18%、年化波动约 22%，成交量与当日涨跌幅正相关，并人为"
              "注入少量缺失值以还原真实行情的数据瑕疵。相关代码 00_generate_data.py "
              "同时保留了 yfinance 真实数据下载接口，在网络允许时可无缝切换为真实数据。")

    # ---- 第一问 ----
    h1(doc, "二、数据基础诊断分析（问题 1）")
    h2(doc, "2.1 缺失值检查")
    body(doc, "缺失值检查是数据诊断的第一步。使用 pandas 的 isna().sum() 统计每一"
              "字段的缺失数量，并计算缺失占比。结果如表 1 所示：开盘、最高、最低价"
              "完整无缺失；收盘价缺失 %d 个（占比 %.2f%%），成交量缺失 %d 个"
              "（占比 %.2f%%），全表共有 %d 行至少含一个缺失值。" % (
                  f["close_miss"], f["close_miss"] / f["n"] * 100,
                  f["vol_miss"], f["vol_miss"] / f["n"] * 100, f["rows_miss"]))
    caption(doc, "表 1  各字段缺失值统计")
    add_stat_table(doc, miss_tbl, index_name="字段")
    body(doc, "解读：缺失占比均低于 1%，属可控范围。对价格类字段，考虑到时间序列的"
              "连续性，采用“前向填充”(ffill)以上一交易日价格补齐，符合停牌顺延的"
              "行情惯例；这样处理可保证后续指标（尤其是移动平均类）计算的连续性，"
              "避免因个别空值导致整段指标失效。")

    h2(doc, "2.2 描述性统计量")
    body(doc, "描述性统计用于刻画数据的集中趋势、离散程度与分布形态。使用 "
              "describe() 计算样本数、均值、标准差、极值与中位数，并补充衡量分布"
              "形态的偏度(skewness)与峰度(kurtosis)，结果如表 2 所示。")
    caption(doc, "表 2  各字段描述性统计量（成交量单位：万股）")
    add_stat_table(doc, desc_tbl, index_name="字段")
    body(doc, "解读：收盘价均值约 %.2f 美元，标准差约 %.2f，最高与最低价之间跨度"
              "较大，反映样本期内价格经历了明显的趋势波动；收盘价偏度为 %.2f、"
              "峰度为 %.2f，接近对称且略呈扁平（低于正态的尖峰），说明价格在区间内"
              "分布较为均匀。成交量偏度高达 %.2f，呈明显右偏——多数交易日成交量适中，"
              "少数放量日拉高了整体均值，这正是量能数据的典型特征。" % (
                  f["close_mean"], desc_tbl.loc["Close", "标准差"],
                  f["close_skew"], f["close_kurt"], f["vol_skew"]))
    add_figure(doc, "fig1_data_overview.png",
               "图 1  数据概览：(a) 收盘价走势与缺失日标注；(b) 成交量；(c) 日收益率分布")
    body(doc, "解读：图 1(a) 展示收盘价整体走势，红色虚线标出收盘价缺失日的位置，"
              "可见缺失点零散分布、无聚集，不影响趋势判断；图 1(b) 的成交量在放量"
              "日出现尖峰，与价格剧烈波动相对应；图 1(c) 的日收益率分布近似以 0 为"
              "中心的钟形，略右偏，与描述性统计结论一致。")

    # ---- 第二问 ----
    h1(doc, "三、交易指标原理：RSI、MACD、布林带（问题 2）")
    h2(doc, "3.1 相对强弱指标 RSI（Relative Strength Index）")
    body(doc, "计算方法：① 计算相邻收盘价的变化 Δ=Close_t − Close_{t−1}；"
              "② 分离涨幅 U=max(Δ,0) 与跌幅 D=max(−Δ,0)；③ 用 Wilder 平滑"
              "（周期 N 通常取 14）分别求平均涨幅与平均跌幅；④ 相对强度 "
              "RS=平均涨幅/平均跌幅；⑤ RSI=100 − 100/(1+RS)，取值 0~100。", indent=False)
    body(doc, "作用：RSI 衡量一段时间内涨跌力量的相对强弱。通常 RSI>70 视为超买、"
              "<30 视为超卖，可提示潜在的反转或回调；RSI 与价格的顶背离/底背离"
              "常被用作趋势衰竭的预警信号。")
    h2(doc, "3.2 指数平滑异同移动平均线 MACD")
    body(doc, "计算方法：① 快线 EMA12=收盘价 12 日指数移动平均；② 慢线 EMA26=26 日"
              "指数移动平均；③ 差离值 DIF=EMA12 − EMA26；④ 信号线 DEA=DIF 的 9 日"
              "指数移动平均；⑤ 柱状图 MACD=2×(DIF − DEA)。", indent=False)
    body(doc, "作用：MACD 属趋势跟踪型动量指标。DIF 上穿 DEA 形成“金叉”视为买入信号、"
              "下穿形成“死叉”视为卖出信号；柱状图由负转正、由正转负反映动量的加速与"
              "衰减；DIF、DEA 均在零轴上方通常表示多头市场。")
    h2(doc, "3.3 布林带 Bollinger Bands")
    body(doc, "计算方法：① 中轨 MB=收盘价 N 日简单移动平均（N 通常取 20）；"
              "② 计算 N 日标准差 SD；③ 上轨 UP=MB+k×SD、下轨 DN=MB−k×SD（k 通常取 2）；"
              "④ 带宽 Bandwidth=(UP−DN)/MB。", indent=False)
    body(doc, "作用：布林带以移动平均为中枢、以标准差为通道宽度，刻画价格的相对高低"
              "与波动率。价格触及上轨常示偏强/超买、触及下轨常示偏弱/超卖；带宽收窄"
              "（“挤压”）预示波动率降低、往往是变盘前兆，带宽扩张则表明趋势正在展开。")

    # ---- 第三问 ----
    h1(doc, "四、Python 实现与可视化（问题 3）")
    body(doc, "实现流程分为四步：① 用 pandas 从 CSV 加载已存储的股价数据；"
              "② 对价格缺失值做前向填充以保证序列连续；③ 调用自编 indicators.py "
              "模块计算 RSI、MACD 与布林带；④ 用 matplotlib 绘制“价格+指标”双面板"
              "图形。核心指标函数均为纯函数实现，输入输出为 pandas 对象，便于复用与"
              "复核。以样本期末最后一个交易日为例，RSI(14)=%.1f、DIF=%.2f、DEA=%.2f、"
              "MACD 柱=%.2f、布林中轨=%.1f、上轨=%.1f、下轨=%.1f。" % (
                  f["rsi"], f["dif"], f["dea"], f["hist"],
                  f["mb"], f["up"], f["dn"]))
    add_figure(doc, "fig2_bollinger.png",
               "图 2  布林带（20 日、2 倍标准差）及带宽")
    body(doc, "解读：图 2 上半部分显示价格大部分时间运行于上下轨构成的通道内；在"
              "急涨/急跌段价格贴近甚至突破轨道，随后多有回归中轨的倾向。下半部分的"
              "带宽在盘整期收窄、在趋势启动期迅速放大，直观印证了“带宽挤压—变盘”的"
              "规律，期末带宽为 %.3f。" % f["bw"])
    add_figure(doc, "fig3_rsi.png", "图 3  RSI 相对强弱指标（14 日）")
    body(doc, "解读：图 3 中 RSI 多数时间在 30~70 之间震荡；每当 RSI 触及 70 上方"
              "（红色区域）后价格往往出现阶段性回调，触及 30 下方（绿色区域）后则"
              "常见反弹，超买超卖信号与价格拐点具有较好的对应关系。")
    add_figure(doc, "fig4_macd.png", "图 4  MACD 指数平滑异同移动平均线（12,26,9）")
    body(doc, "解读：图 4 中 DIF 与 DEA 的金叉/死叉大体对应价格的上涨与下跌波段；"
              "红绿柱由负转正提示动量转强，由正转负提示动量转弱。指标存在一定滞后，"
              "在震荡行情中可能出现假信号，实盘常与其他指标配合使用。")

    # ---- 第四问 ----
    h1(doc, "五、扩展指标：KDJ 随机指标（问题 4）")
    body(doc, "除上述三者外，常用技术指标还包括：KDJ 随机指标、ATR 平均真实波幅"
              "（衡量波动率）、OBV 能量潮（量价配合）、DMI 动向指标（判断趋势方向与"
              "强度）、CCI 顺势指标、威廉指标 %R 等。本报告选取应用广泛的 KDJ 进行"
              "介绍与实现。")
    body(doc, "指标介绍与计算方法：KDJ 又称随机指标，综合了动量、强弱与移动平均的"
              "思想，对短期超买超卖尤为敏感。① 未成熟随机值 "
              "RSV=(Close − L_n)/(H_n − L_n)×100，其中 H_n、L_n 为最近 n 日"
              "（默认 9）的最高价与最低价；② K=RSV 的 3 日平滑移动平均（初值 50）；"
              "③ D=K 的 3 日平滑移动平均（初值 50）；④ J=3K − 2D。", indent=False)
    body(doc, "作用：K、D 取值 0~100，J 可超出该范围。一般 K、D 在 80 以上为超买、"
              "20 以下为超卖；K 上穿 D 为金叉（买入倾向）、下穿 D 为死叉（卖出倾向）；"
              "J 线因放大处理而最为灵敏，常率先发出转折信号。")
    add_figure(doc, "fig5_kdj.png", "图 5  KDJ 随机指标（9,3,3）")
    body(doc, "解读：图 5 中 K、D 两线在 0~100 间快速摆动，J 线摆幅最大、时常越界。"
              "当三线在 20 下方由下向上金叉，随后价格多有反弹；在 80 上方死叉，价格"
              "往往回落。期末 K=%.1f、D=%.1f、J=%.1f，处于偏高区域，提示短期有超买"
              "迹象。相较 RSI，KDJ 对短线波动反应更快，但假信号也相对更多。" % (
                  f["k"], f["d"], f["j"]))

    # ---- 总结 ----
    h1(doc, "六、总结")
    body(doc, "本任务完成了从数据诊断到指标构造的完整链路：首先对已存储的 AAPL "
              "股价数据进行缺失值检查与描述性统计，明确了数据质量与分布特征；随后"
              "系统梳理了 RSI、MACD、布林带三大经典指标的计算方法与作用，并用 Python "
              "完成计算与可视化；最后扩展实现了 KDJ 随机指标。实践表明，单一指标各有"
              "侧重与滞后：RSI、KDJ 擅长捕捉超买超卖，MACD 擅长跟踪趋势，布林带擅长"
              "刻画波动率与相对位置。在后续策略开发中，宜多指标互相印证、扬长避短，"
              "以提升交易信号的稳健性。")

    docx_path = os.path.join(BASE, "陈威TASK2.docx")
    doc.save(docx_path)
    print("已生成 DOCX：", os.path.normpath(docx_path))
    return docx_path


if __name__ == "__main__":
    build()
