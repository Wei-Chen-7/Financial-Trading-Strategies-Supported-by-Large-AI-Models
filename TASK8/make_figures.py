#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK8 报告配图生成脚本
======================
生成《学习报告》正文中引用的全部统计图。图形分两类：
  （一）方法示意图：技术指标、双均线信号、海龟通道等，用于说明前七个任务的
        核心方法，基于固定随机种子的样本行情绘制，仅作方法演示；
  （二）绩效对比图：柱状图，数值全部取自前七个任务作业中记录的真实回测结果
        （见各任务 output/ 与答题文档），用于横向比较。

设计原则（与报告排版要求一致）：全文图形风格统一（统一配色、字号、网格）；
图中不出现英文标题与变量名，坐标轴、图例均为中文；同一指标保留位数一致。
"""
from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)


# --------------------------------------------------------------------------- #
# 统一风格
# --------------------------------------------------------------------------- #
def setup_font() -> None:
    candidates = ["WenQuanYi Zen Hei", "Noto Sans CJK SC", "Source Han Sans SC",
                  "SimHei", "Microsoft YaHei"]
    from matplotlib.font_manager import findSystemFonts, FontProperties
    avail = set()
    for p in findSystemFonts():
        try:
            avail.add(FontProperties(fname=p).get_name())
        except Exception:
            pass
    chosen = [c for c in candidates if c in avail]
    if chosen:
        plt.rcParams["font.sans-serif"] = chosen + plt.rcParams["font.sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False


setup_font()

C_PRICE = "#2c3e50"   # 价格 —— 墨
C_UP = "#c0392b"      # 上涨/买入/收益 —— 红
C_DOWN = "#27ae60"    # 下跌/卖出 —— 绿
C_MA1 = "#e67e22"     # 短均线 —— 橙
C_MA2 = "#2980b9"     # 长均线 —— 蓝
C_BAND = "#8e44ad"    # 通道/布林带 —— 紫
C_BENCH = "#7f8c8d"   # 基准 —— 灰
C_GRID = "#c8d0da"
C_INK = "#2c3e50"

plt.rcParams.update({
    "axes.edgecolor": C_INK, "axes.labelcolor": C_INK, "text.color": C_INK,
    "xtick.color": C_INK, "ytick.color": C_INK,
    "font.size": 12, "axes.titlesize": 13, "figure.dpi": 150,
})


def grid(ax):
    ax.grid(True, linestyle=":", color=C_GRID, alpha=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def bar_labels(ax, bars, fmt="{:.1f}", dy=0.0):
    for b in bars:
        h = b.get_height()
        va = "bottom" if h >= 0 else "top"
        ax.text(b.get_x() + b.get_width() / 2, h + (dy if h >= 0 else -dy),
                fmt.format(h), ha="center", va=va, fontsize=9, color=C_INK)


# --------------------------------------------------------------------------- #
# 样本行情（仅用于方法示意图）
# --------------------------------------------------------------------------- #
def trend_series(n=200, seed=1):
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0016, 0.010, n)
    return 100 * np.exp(np.cumsum(r))


def range_series(n=200, seed=2):
    rng = np.random.default_rng(seed)
    logp = [np.log(100.0)]
    anchor = logp[0]
    for i in range(1, n + 1):
        target = anchor + 0.05 * np.sin(2 * np.pi * 4 * i / n)
        logp.append(target + 0.006 * rng.normal())
    return np.exp(np.array(logp))


def up_then_down(seed=3):
    rng = np.random.default_rng(seed)
    a = rng.normal(0.0018, 0.010, 130)     # 上行
    b = rng.normal(-0.0026, 0.013, 110)    # 下行
    return 100 * np.exp(np.cumsum(np.concatenate([a, b])))


def dates_for(x):
    return pd.bdate_range(end=pd.Timestamp("2026-06-30"), periods=len(x))


# --------------------------------------------------------------------------- #
# 图 1：量化交易系统总体流程框架（对应八个任务）
# --------------------------------------------------------------------------- #
def fig_flow():
    fig, ax = plt.subplots(figsize=(11, 4.4))
    ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis("off")
    steps = [
        ("数据引擎\n获取·存储", C_BENCH),
        ("数据诊断与指标\n清洗·技术指标", C_MA2),
        ("策略与回测\n双均线·海龟", C_UP),
        ("机器学习建模\n分类·选股", C_MA1),
        ("实盘部署\n聚宽·模拟", C_DOWN),
        ("风控与复盘\n止损·评估", C_INK),
    ]
    n = len(steps); bw = 13.5
    gap = (100 - 2 - n * bw) / (n - 1)
    x = 1.0; centers = []
    for label, color in steps:
        ax.add_patch(FancyBboxPatch((x, 12), bw, 15,
                     boxstyle="round,pad=0.6,rounding_size=1.2",
                     linewidth=1.6, edgecolor=color, facecolor=color + "22"))
        ax.text(x + bw / 2, 19.5, label, ha="center", va="center",
                fontsize=11, color=C_INK)
        centers.append(x + bw / 2); x += bw + gap
    for i in range(n - 1):
        ax.add_patch(FancyArrowPatch((centers[i] + bw / 2, 19.5),
                     (centers[i + 1] - bw / 2, 19.5), arrowstyle="-|>",
                     mutation_scale=16, linewidth=1.4, color=C_INK))
    ax.annotate("", xy=(centers[1], 10.5), xytext=(centers[4], 10.5),
                arrowprops=dict(arrowstyle="-|>", color=C_MA1, linewidth=1.3,
                                linestyle="--", connectionstyle="arc3,rad=0.25"))
    ax.text((centers[1] + centers[4]) / 2, 3.4, "回测评估 · 迭代优化",
            ha="center", va="center", fontsize=11, color=C_MA1)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig01_flow.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 2：常用技术指标示意（布林带 / 相对强弱指标 / 平滑异同移动平均）
# --------------------------------------------------------------------------- #
def fig_indicators():
    price = pd.Series(trend_series(180, seed=11))
    d = dates_for(price)
    # 布林带
    mid = price.rolling(20).mean()
    std = price.rolling(20).std()
    up, lo = mid + 2 * std, mid - 2 * std
    # 相对强弱指标
    delta = price.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    # 平滑异同移动平均
    ema12 = price.ewm(span=12, adjust=False).mean()
    ema26 = price.ewm(span=26, adjust=False).mean()
    dif = ema12 - ema26
    dea = dif.ewm(span=9, adjust=False).mean()
    macd = 2 * (dif - dea)

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.4), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1, 1.2]})
    ax0, ax1, ax2 = axes
    ax0.plot(d, price, color=C_PRICE, linewidth=1.4, label="收盘价")
    ax0.plot(d, mid, color=C_MA2, linewidth=1.0, linestyle="--", label="中轨（20日均线）")
    ax0.plot(d, up, color=C_BAND, linewidth=1.0, label="布林带上轨")
    ax0.plot(d, lo, color=C_BAND, linewidth=1.0, label="布林带下轨")
    ax0.fill_between(d, lo, up, color=C_BAND, alpha=0.06)
    ax0.set_ylabel("价格（元）"); grid(ax0)
    ax0.legend(loc="upper left", frameon=False, ncol=2, fontsize=9.5)

    ax1.plot(d, rsi, color=C_MA1, linewidth=1.3)
    ax1.axhline(70, color=C_UP, linewidth=0.9, linestyle="--")
    ax1.axhline(30, color=C_DOWN, linewidth=0.9, linestyle="--")
    ax1.set_ylabel("相对强弱指标"); ax1.set_ylim(0, 100); grid(ax1)
    ax1.text(d[3], 72, "超买线 70", fontsize=8.5, color=C_UP)
    ax1.text(d[3], 20, "超卖线 30", fontsize=8.5, color=C_DOWN)

    ax2.bar(d, macd, color=[C_UP if v >= 0 else C_DOWN for v in macd], width=1.0)
    ax2.plot(d, dif, color=C_MA2, linewidth=1.1, label="快线")
    ax2.plot(d, dea, color=C_MA1, linewidth=1.1, label="慢线")
    ax2.set_ylabel("平滑异同平均"); ax2.set_xlabel("交易日期"); grid(ax2)
    ax2.legend(loc="upper left", frameon=False, ncol=2, fontsize=9.5)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig02_indicators.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 3：双均线策略在趋势与震荡行情下的信号示意
# --------------------------------------------------------------------------- #
def _ma_signals(price, short=5, long=15):
    s = pd.Series(price)
    ma_s = s.rolling(short).mean()
    ma_l = s.rolling(long).mean()
    cross = np.sign(ma_s - ma_l)
    chg = cross.diff()
    buys = np.where(chg > 0)[0]
    sells = np.where(chg < 0)[0]
    return ma_s, ma_l, buys, sells


def fig_dual_ma():
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.2))
    for ax, series, title in [
        (axes[0], trend_series(160, 21), "（甲）趋势行情"),
        (axes[1], range_series(160, 22), "（乙）震荡行情"),
    ]:
        d = dates_for(series)
        ma_s, ma_l, buys, sells = _ma_signals(series)
        ax.plot(d, series, color=C_PRICE, linewidth=1.3, label="收盘价")
        ax.plot(d, ma_s, color=C_MA1, linewidth=1.1, label="5日均线")
        ax.plot(d, ma_l, color=C_MA2, linewidth=1.1, linestyle="--", label="15日均线")
        ax.scatter(d[buys], series[buys], marker="^", color=C_UP, s=60, zorder=5,
                   label="金叉买入")
        ax.scatter(d[sells], series[sells], marker="v", color=C_DOWN, s=60, zorder=5,
                   label="死叉卖出")
        ax.set_ylabel("价格（元）"); grid(ax)
        ax.set_title(title, fontsize=12, loc="left", color=C_INK)
        ax.legend(loc="upper left", frameon=False, ncol=3, fontsize=9)
    axes[1].set_xlabel("交易日期")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig03_dualma.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 4：海龟策略唐奇安通道与交易信号示意
# --------------------------------------------------------------------------- #
def fig_turtle():
    price = pd.Series(up_then_down(3))
    d = dates_for(price)
    upper = price.rolling(20).max().shift(1)   # 入场上轨
    lower = price.rolling(10).min().shift(1)   # 出场下轨
    high, low, prev = price, price, price.shift(1)
    tr = pd.concat([(high - low).abs(), (high - prev).abs(), (low - prev).abs()],
                   axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 20, adjust=False, min_periods=20).mean()

    shares = 0; buys = []; sells = []; stop = 0.0
    p = price.to_numpy()
    for i in range(len(p)):
        if np.isnan(upper.iloc[i]) or np.isnan(lower.iloc[i]):
            continue
        if shares == 0 and p[i] > upper.iloc[i]:
            shares = 1; buys.append(i); stop = p[i] - 2 * atr.iloc[i]
        elif shares == 1 and (p[i] < lower.iloc[i] or p[i] < stop):
            shares = 0; sells.append(i)

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True,
                             gridspec_kw={"height_ratios": [3, 1]})
    ax, axa = axes
    ax.plot(d, price, color=C_PRICE, linewidth=1.4, label="收盘价")
    ax.plot(d, upper, color=C_UP, linewidth=1.0, linestyle="--", label="入场上轨（20日高）")
    ax.plot(d, lower, color=C_DOWN, linewidth=1.0, linestyle="--", label="出场下轨（10日低）")
    ax.scatter(d[buys], price.iloc[buys], marker="^", color=C_UP, s=70, zorder=5,
               label="突破买入")
    ax.scatter(d[sells], price.iloc[sells], marker="v", color=C_DOWN, s=70, zorder=5,
               label="离场卖出")
    ax.set_ylabel("价格（元）"); grid(ax)
    ax.legend(loc="upper left", frameon=False, ncol=2, fontsize=9)
    axa.plot(d, atr, color=C_BAND, linewidth=1.2)
    axa.set_ylabel("平均真实波幅"); axa.set_xlabel("交易日期"); grid(axa)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig04_turtle.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 5：海龟策略入场通道周期的参数敏感性（真实回测数据，来自 TASK4）
# --------------------------------------------------------------------------- #
def fig_turtle_param():
    periods = ["10日", "20日", "30日", "40日", "55日"]
    cum = [10.31, 21.09, -0.04, -1.72, 7.82]
    mdd = [-14.99, -11.95, -14.60, -15.13, -9.83]
    x = np.arange(len(periods)); w = 0.38
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    b1 = ax.bar(x - w / 2, cum, w, color=C_UP, label="累计收益率")
    b2 = ax.bar(x + w / 2, mdd, w, color=C_DOWN, label="最大回撤")
    ax.axhline(0, color=C_INK, linewidth=0.8)
    ax.set_ylabel("百分比（％）"); ax.set_xticks(x); ax.set_xticklabels(periods)
    ax.set_xlabel("入场通道周期"); grid(ax)
    ax.legend(loc="upper right", frameon=False)
    bar_labels(ax, list(b1) + list(b2), dy=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig05_turtle_param.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 6：机器学习分类模型 AUC 对比（真实数据，来自 TASK5）
# --------------------------------------------------------------------------- #
def fig_ml_auc():
    models = ["逻辑回归", "决策树", "随机森林"]
    cancer = [0.998, 0.925, 0.992]
    stock = [0.777, 0.599, 0.755]
    x = np.arange(len(models)); w = 0.38
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    b1 = ax.bar(x - w / 2, cancer, w, color=C_MA2, label="乳腺癌数据集")
    b2 = ax.bar(x + w / 2, stock, w, color=C_MA1, label="股票分类场景")
    ax.axhline(0.5, color=C_BENCH, linewidth=1.0, linestyle="--")
    ax.text(2.35, 0.51, "随机猜测 0.5", fontsize=8.5, color=C_BENCH)
    ax.set_ylabel("曲线下面积"); ax.set_ylim(0, 1.08)
    ax.set_xticks(x); ax.set_xticklabels(models); grid(ax)
    ax.legend(loc="upper right", frameon=False)
    bar_labels(ax, list(b1) + list(b2), fmt="{:.3f}", dy=0.012)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig06_ml_auc.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 7：机器学习选股模型累计收益对比（真实数据，来自 TASK6）
# --------------------------------------------------------------------------- #
def fig_ml_select():
    names = ["决策树", "随机森林", "线性回归", "多空对冲", "市场平均"]
    cum = [5.89, 25.85, 32.55, 127.49, -17.27]
    colors = [C_MA1, C_MA2, C_UP, C_BAND, C_BENCH]
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    bars = ax.bar(names, cum, color=colors, width=0.6)
    ax.axhline(0, color=C_INK, linewidth=0.8)
    ax.set_ylabel("累计收益率（％）"); grid(ax)
    bar_labels(ax, bars, dy=2.0)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig07_ml_select.png"), bbox_inches="tight")
    plt.close(fig)


def main():
    fig_flow()
    fig_indicators()
    fig_dual_ma()
    fig_turtle()
    fig_turtle_param()
    fig_ml_auc()
    fig_ml_select()
    print("图已生成到:", OUT)


if __name__ == "__main__":
    main()
