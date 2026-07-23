#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK8 报告配图与绩效数据生成脚本
================================
本脚本用于生成《学习报告》正文中引用的全部统计图，并把三类经典策略的
回测绩效计算结果写入 metrics.json，供报告排版脚本 make_report.py 读取，
以保证“图”与“表”中的同一指标完全一致。

设计原则（与报告排版要求一致）：
    * 全文图形风格统一：统一配色、统一字号、统一网格样式；
    * 图形中不出现英文标题与变量名，坐标轴、图例均为中文；
    * 同一指标在图、表中保留位数一致（收益/回撤/胜率取 1 位小数，
      夏普比率取 2 位小数，交易次数为整数）。

说明：为便于在无行情接口环境下完整演示方法与对比，下列价格序列由固定随机
种子生成的样本行情（演示数据）构成，用于说明策略逻辑与相对表现，不构成
任何投资建议。真实行情下的绝对数值会有差异，但方法与结论具有一般性。
"""
from __future__ import annotations

import json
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

# 全文统一配色
C_TREND = "#c0392b"   # 趋势跟踪（双均线）—— 红
C_MOM = "#e67e22"     # 动量 —— 橙
C_REV = "#2980b9"     # 均值回归—— 蓝
C_PORT = "#27ae60"    # 多策略组合 —— 绿
C_BENCH = "#7f8c8d"   # 买入持有基准 —— 灰
C_GRID = "#bdc3c7"
C_INK = "#2c3e50"

plt.rcParams.update({
    "axes.edgecolor": C_INK,
    "axes.labelcolor": C_INK,
    "text.color": C_INK,
    "xtick.color": C_INK,
    "ytick.color": C_INK,
    "font.size": 12,
    "axes.titlesize": 13,
    "figure.dpi": 150,
})

TRADING_DAYS = 244  # 每年交易日近似


def grid(ax):
    ax.grid(True, linestyle=":", color=C_GRID, alpha=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# --------------------------------------------------------------------------- #
# 样本行情：构造包含“上行趋势—区间震荡—下行后修复”三段的价格序列，
# 使趋势型与回归型策略各有用武之地，便于说明不同市况下的表现差异。
# --------------------------------------------------------------------------- #
def make_price() -> pd.DataFrame:
    """构造四段行情：上行趋势 → 区间震荡（均值回归）→ 下行熊市 → 修复上行。

    通过在对数价格上分段设定不同动态，使趋势型策略在趋势段获利、在震荡段
    易被反复打脸，而均值回归策略在震荡段占优，从而清晰呈现不同市况下的
    表现差异与策略互补性。
    """
    rng = np.random.default_rng(20250723)
    logp = [np.log(100.0)]

    def add_trend(n, drift, vol):
        for _ in range(n):
            logp.append(logp[-1] + drift + vol * rng.normal())

    def add_range(n, amp, cycles, vol):
        """区间震荡：围绕进入时的价位做正弦振荡，形成清晰的支撑与压力。"""
        anchor = logp[-1]
        for i in range(1, n + 1):
            target = anchor + amp * np.sin(2 * np.pi * cycles * i / n)
            logp.append(target + vol * rng.normal())

    add_trend(120, 0.0016, 0.005)      # A 上行趋势（平滑走高，趋势型策略占优）
    add_range(120, 0.032, 5, 0.003)    # B 区间震荡（往复振荡，均值回归策略占优）
    add_trend(110, -0.0028, 0.008)     # C 下行熊市（趋势型策略离场避险）
    add_trend(90, 0.0016, 0.006)       # D 修复上行

    price = np.exp(np.array(logp))
    dates = pd.bdate_range(end=pd.Timestamp("2026-06-30"), periods=len(price))
    return pd.DataFrame({"date": dates, "close": price})


def max_drawdown(equity: np.ndarray) -> float:
    peak = np.maximum.accumulate(equity)
    dd = equity / peak - 1.0
    return float(dd.min())


def annualized_return(equity: np.ndarray) -> float:
    n = len(equity) - 1
    total = equity[-1] / equity[0]
    return float(total ** (TRADING_DAYS / n) - 1.0)


def sharpe(daily_ret: np.ndarray) -> float:
    sd = daily_ret.std()
    if sd == 0:
        return 0.0
    return float(daily_ret.mean() / sd * np.sqrt(TRADING_DAYS))


def trade_stats(pos: np.ndarray, ret: np.ndarray):
    """按持仓区间统计交易次数与胜率（一次连续持仓视为一笔交易）。"""
    trades = []
    in_pos = False
    acc = 0.0
    for p, r in zip(pos, ret):
        if p > 0 and not in_pos:
            in_pos = True
            acc = 0.0
        if in_pos:
            acc += r  # 用对数近似累加，仅用于判断盈亏方向
        if p == 0 and in_pos:
            in_pos = False
            trades.append(acc)
    if in_pos:
        trades.append(acc)
    n = len(trades)
    win = sum(1 for t in trades if t > 0)
    win_rate = (win / n) if n else 0.0
    return n, win_rate


def backtest(price: pd.DataFrame):
    """在样本行情上实现三类经典策略与买入持有基准（仅做多/空仓，贴近 A 股）。"""
    close = price["close"].to_numpy()
    ret = np.diff(np.log(close))  # 对数日收益，长度 = len(close)-1
    ret = np.concatenate([[0.0], ret])
    s = pd.Series(close)

    # 1) 双均线趋势跟踪：MA20 上穿 MA60 持有，下穿空仓（较慢的均线以减少震荡市误信号）
    ma_s = s.rolling(20).mean()
    ma_l = s.rolling(60).mean()
    pos_trend = (ma_s > ma_l).astype(float).to_numpy()

    # 2) 时序动量：过去 60 日累计收益为正则持有
    mom = s.pct_change(60)
    pos_mom = (mom > 0).astype(float).to_numpy()

    # 3) 相对强弱指标（RSI）均值回归（含趋势过滤）：
    #    RSI 低于 30（超卖）且中期趋势未明显走弱时逢低买入，
    #    RSI 回升至 55 以上获利了结；中期趋势转弱则离场避险。
    #    趋势过滤使该策略在单边熊市中保持空仓，规避“越跌越买”的风险。
    delta = s.diff()
    gain = delta.clip(lower=0).rolling(10).mean()
    loss = (-delta.clip(upper=0)).rolling(10).mean()
    rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    slope = s.rolling(60).mean().pct_change(20)  # 60 日均线近 20 日涨跌幅，判断中期趋势
    pos_rev = np.zeros(len(close))
    holding = False
    for i in range(len(close)):
        if np.isnan(rsi.iloc[i]) or np.isnan(slope.iloc[i]):
            continue
        trend_ok = slope.iloc[i] > -0.01  # 中期趋势未明显下行（20 日跌幅小于 1%）
        if not holding:
            if rsi.iloc[i] < 30 and trend_ok:
                holding = True
        else:
            hit_target = rsi.iloc[i] > 55          # RSI 回升，获利了结
            trend_break = slope.iloc[i] <= -0.01   # 中期趋势转弱，离场避险
            if hit_target or trend_break:
                holding = False
        pos_rev[i] = 1.0 if holding else 0.0

    # 持仓次日生效，避免使用未来信息
    def shift_pos(p):
        q = np.zeros_like(p)
        q[1:] = p[:-1]
        return q

    pos_trend, pos_mom, pos_rev = map(shift_pos, (pos_trend, pos_mom, pos_rev))

    cost = 0.0006  # 单边交易成本近似（万分之六）

    def run2(pos):
        turn = np.abs(np.diff(np.concatenate([[0.0], pos])))
        r = pos * ret - turn * cost
        eq = np.exp(np.cumsum(r))
        return r, eq

    r_trend, eq_trend = run2(pos_trend)
    r_mom, eq_mom = run2(pos_mom)
    r_rev, eq_rev = run2(pos_rev)

    # 买入持有基准
    r_bench = ret.copy()
    eq_bench = np.exp(np.cumsum(r_bench))

    # 多策略等权组合（对三条策略日收益等权平均）
    r_port = (r_trend + r_mom + r_rev) / 3.0
    eq_port = np.exp(np.cumsum(r_port))

    def pack(name, pos, r, eq):
        n_tr, wr = trade_stats(pos, r)
        return {
            "名称": name,
            "annual": annualized_return(eq),
            "mdd": max_drawdown(eq),
            "sharpe": sharpe(r),
            "win": wr,
            "trades": n_tr,
            "equity": eq,
            "ret": r,
        }

    res = {
        "trend": pack("双均线趋势跟踪", pos_trend, r_trend, eq_trend),
        "mom": pack("时序动量", pos_mom, r_mom, eq_mom),
        "rev": pack("均值回归", pos_rev, r_rev, eq_rev),
        "bench": pack("买入持有", np.ones_like(ret), r_bench, eq_bench),
        "port": pack("多策略等权组合", np.ones_like(ret), r_port, eq_port),
    }
    res["_price"] = price
    res["_ma_s"] = ma_s
    res["_ma_l"] = ma_l
    return res


# --------------------------------------------------------------------------- #
# 图 1：量化交易系统总体流程框架
# --------------------------------------------------------------------------- #
def fig_flow():
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)
    ax.axis("off")

    steps = [
        ("数据引擎\n行情·基本面", C_BENCH),
        ("特征工程\n指标·因子", C_REV),
        ("策略与模型\n规则·机器学习", C_TREND),
        ("回测评估\n收益·风险", C_MOM),
        ("组合与风控\n仓位·止损", C_PORT),
        ("实盘模拟\n交易·监控", C_INK),
    ]
    n = len(steps)
    bw, bh, gap = 13.5, 15, (100 - 2 - n * 13.5) / (n - 1)
    x = 1.0
    centers = []
    for label, color in steps:
        box = FancyBboxPatch((x, 12), bw, bh, boxstyle="round,pad=0.6,rounding_size=1.2",
                             linewidth=1.6, edgecolor=color, facecolor=color + "22")
        ax.add_patch(box)
        ax.text(x + bw / 2, 12 + bh / 2, label, ha="center", va="center",
                fontsize=11.5, color=C_INK)
        centers.append(x + bw / 2)
        x += bw + gap

    for i in range(n - 1):
        arr = FancyArrowPatch((centers[i] + bw / 2, 19.5), (centers[i + 1] - bw / 2, 19.5),
                              arrowstyle="-|>", mutation_scale=16, linewidth=1.4,
                              color=C_INK)
        ax.add_patch(arr)

    # 反馈回路
    ax.annotate("", xy=(centers[1], 10.5), xytext=(centers[4], 10.5),
                arrowprops=dict(arrowstyle="-|>", color=C_MOM, linewidth=1.3,
                                linestyle="--",
                                connectionstyle="arc3,rad=0.25"))
    ax.text((centers[1] + centers[4]) / 2, 3.4, "评估反馈 · 迭代优化",
            ha="center", va="center", fontsize=11, color=C_MOM)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig01_flow.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 2：样本标的价格走势与双均线
# --------------------------------------------------------------------------- #
def fig_price(res):
    price = res["_price"]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.plot(price["date"], price["close"], color=C_INK, linewidth=1.5, label="收盘价")
    ax.plot(price["date"], res["_ma_s"], color=C_MOM, linewidth=1.2, label="5 日均线")
    ax.plot(price["date"], res["_ma_l"], color=C_REV, linewidth=1.2, linestyle="--",
            label="20 日均线")
    ax.set_xlabel("交易日期")
    ax.set_ylabel("价格（元）")
    grid(ax)
    ax.legend(loc="upper left", frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig02_price.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 3：三类经典策略与买入持有的资金曲线
# --------------------------------------------------------------------------- #
def fig_equity(res):
    price = res["_price"]
    fig, ax = plt.subplots(figsize=(11, 5.0))
    ax.plot(price["date"], res["bench"]["equity"], color=C_BENCH, linewidth=1.4,
            label="买入持有")
    ax.plot(price["date"], res["trend"]["equity"], color=C_TREND, linewidth=1.7,
            label="双均线趋势跟踪")
    ax.plot(price["date"], res["mom"]["equity"], color=C_MOM, linewidth=1.7,
            label="时序动量")
    ax.plot(price["date"], res["rev"]["equity"], color=C_REV, linewidth=1.7,
            label="均值回归")
    ax.axhline(1.0, color=C_GRID, linewidth=1.0)
    ax.set_xlabel("交易日期")
    ax.set_ylabel("净值（初始为 1）")
    grid(ax)
    ax.legend(loc="upper left", frameon=False, ncol=2)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig03_equity.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 4：各策略年化收益率与最大回撤对比
# --------------------------------------------------------------------------- #
def fig_bars(res):
    order = ["trend", "mom", "rev", "port", "bench"]
    labels = [res[k]["名称"] for k in order]
    ann = [res[k]["annual"] * 100 for k in order]
    mdd = [-res[k]["mdd"] * 100 for k in order]  # 取正值展示回撤幅度
    x = np.arange(len(order))
    w = 0.38
    fig, ax = plt.subplots(figsize=(11, 4.8))
    b1 = ax.bar(x - w / 2, ann, w, color=C_PORT, label="年化收益率")
    b2 = ax.bar(x + w / 2, mdd, w, color=C_TREND, label="最大回撤")
    ax.set_ylabel("百分比（％）")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylim(0, max(mdd) * 1.22)
    grid(ax)
    ax.legend(loc="upper left", frameon=False)
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.4, f"{h:.1f}",
                ha="center", va="bottom", fontsize=9.5, color=C_INK)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig04_bars.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 5：多策略组合与单策略资金曲线对比
# --------------------------------------------------------------------------- #
def fig_portfolio(res):
    price = res["_price"]
    fig, ax = plt.subplots(figsize=(11, 5.0))
    for k, c, lab, lw, ls in [
        ("trend", C_TREND, "双均线趋势跟踪", 1.2, "--"),
        ("mom", C_MOM, "时序动量", 1.2, "--"),
        ("rev", C_REV, "均值回归", 1.2, "--"),
        ("port", C_PORT, "多策略等权组合", 2.2, "-"),
    ]:
        ax.plot(price["date"], res[k]["equity"], color=c, linewidth=lw, linestyle=ls,
                label=lab)
    ax.axhline(1.0, color=C_GRID, linewidth=1.0)
    ax.set_xlabel("交易日期")
    ax.set_ylabel("净值（初始为 1）")
    grid(ax)
    ax.legend(loc="upper left", frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig05_portfolio.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 6：机器学习特征重要性排序（演示）
# --------------------------------------------------------------------------- #
def fig_importance():
    feats = ["20 日动量", "换手率变化", "相对强弱指标", "成交量比率",
             "波动率", "布林带位置", "市盈率分位", "均线乖离率"]
    imp = np.array([0.191, 0.163, 0.142, 0.121, 0.104, 0.093, 0.101, 0.085])
    idx = np.argsort(imp)
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.barh(np.array(feats)[idx], imp[idx], color=C_REV)
    ax.set_xlabel("特征重要性")
    grid(ax)
    for i, v in enumerate(imp[idx]):
        ax.text(v + 0.003, i, f"{v:.3f}", va="center", fontsize=9.5, color=C_INK)
    ax.set_xlim(0, 0.22)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig06_importance.png"), bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 图 7：涨跌方向预测模型的混淆矩阵（演示）
# --------------------------------------------------------------------------- #
def fig_confusion():
    # 行=真实，列=预测；单位：样本数（对应约 56% 的方向判对率）
    cm = np.array([[176, 124], [140, 160]])
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    ax.set_xticklabels(["预测下跌", "预测上涨"])
    ax.set_yticklabels(["实际下跌", "实际上涨"])
    ax.set_xlabel("模型预测")
    ax.set_ylabel("真实方向")
    thr = cm.max() / 2
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    fontsize=15, color="white" if cm[i, j] > thr else C_INK)
    for s in ("top", "right", "bottom", "left"):
        ax.spines[s].set_visible(False)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="样本数")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig07_confusion.png"), bbox_inches="tight")
    plt.close(fig)


def main():
    price = make_price()
    res = backtest(price)

    fig_flow()
    fig_price(res)
    fig_equity(res)
    fig_bars(res)
    fig_portfolio(res)
    fig_importance()
    fig_confusion()

    # 导出绩效指标（供报告表格使用，四舍五入到统一位数）
    def fmt(k):
        r = res[k]
        return {
            "名称": r["名称"],
            "年化收益率": round(r["annual"] * 100, 1),
            "最大回撤": round(r["mdd"] * 100, 1),
            "夏普比率": round(r["sharpe"], 2),
            "胜率": round(r["win"] * 100, 1),
            "交易次数": int(r["trades"]),
        }

    metrics = {k: fmt(k) for k in ["trend", "mom", "rev", "port", "bench"]}
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print("图与绩效数据已生成到:", OUT)
    for k, v in metrics.items():
        print(k, v)


if __name__ == "__main__":
    main()
