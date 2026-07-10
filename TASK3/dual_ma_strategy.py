#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK3 策略首秀：用均线交叉反应市场趋势变化
================================================

在 TASK1 搭建数据引擎、TASK2 完成数据诊断与指标构建的基础上，本脚本实现一个
经典的「双均线策略」（Dual Moving Average Crossover），并对其做模拟交易与回测：

    1) 加载已存储的股价数据（复用 TASK1 生成的 CSV，或用合成数据演示）；
    2) 设定短均线与长均线周期（默认 5 和 15），计算均线；
    3) 计算金叉 / 死叉交易信号；
    4) 绘制股价、长短均线、买入 / 卖出信号标记的可视化图形；
    5) 对策略做模拟交易与回测，计算最大回撤 MDD、夏普比率、累计回报等指标。

策略约定
--------
* 仅做多（long-only）：金叉 -> 满仓持有（仓位 1），死叉 -> 空仓（仓位 0）。
* 信号在收盘后产生，次日按收盘价成交，用 shift(1) 避免「未来函数」。
* 无杠杆、暂不计交易成本（可通过 --cost 加入单边手续费/滑点）。

使用方法
--------
    # 用 TASK1 生成的合成数据跑通全流程
    python dual_ma_strategy.py --csv ../TASK1/output/DEMO.SZ_daily.csv --short 5 --long 15

    # 无 CSV 时用内置合成数据演示
    python dual_ma_strategy.py --demo --short 5 --long 15

    # 对多组均线周期做对比实验
    python dual_ma_strategy.py --demo --compare
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

import matplotlib

# 非交互式后端，保证无显示器的服务器 / CI 也能出图
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


TRADING_DAYS = 252  # 年化用的一年交易日数


# --------------------------------------------------------------------------- #
# 中文字体配置：优先使用系统里存在的中文字体，避免图中中文变成方框
# --------------------------------------------------------------------------- #
def _setup_chinese_font() -> None:
    candidates = [
        "Noto Sans CJK SC", "Noto Serif CJK SC", "Source Han Sans SC",
        "WenQuanYi Zen Hei", "WenQuanYi Micro Hei", "SimHei",
        "Microsoft YaHei", "PingFang SC", "Arial Unicode MS",
    ]
    from matplotlib.font_manager import findSystemFonts, FontProperties

    available = set()
    for path in findSystemFonts():
        try:
            available.add(FontProperties(fname=path).get_name())
        except Exception:
            continue
    chosen = [name for name in candidates if name in available]
    if chosen:
        plt.rcParams["font.sans-serif"] = chosen + plt.rcParams["font.sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False


_setup_chinese_font()


# --------------------------------------------------------------------------- #
# 数据加载
# --------------------------------------------------------------------------- #
def load_price(csv_path: str) -> pd.DataFrame:
    """从 CSV 加载股价数据，要求包含 trade_date 与 close 两列。"""
    df = pd.read_csv(csv_path)
    if "trade_date" not in df.columns or "close" not in df.columns:
        raise ValueError("CSV 需包含 trade_date 与 close 列（可用 TASK1 的数据引擎生成）。")
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df = df.sort_values("trade_date").reset_index(drop=True)
    return df


def generate_demo(kind: str = "trend", n: int = 244, seed: int = 7,
                  ts_code: str = "DEMO.SZ") -> pd.DataFrame:
    """
    生成一份合成日线数据，用于在没有真实行情时演示策略。

    kind:
        "trend"  —— 带明显趋势的行情（双均线策略的「舒适区」）；
        "range"  —— 无趋势、反复震荡的行情（双均线策略易频繁被套的场景）。
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=datetime.today(), periods=n)
    s0 = 12.0

    if kind == "trend":
        # 明显的上行趋势：先强势上涨、中途一段回调、再继续走高；
        # 趋势项较强、噪声较小 —— 双均线策略的「舒适区」。
        a, b = int(n * 0.45), int(n * 0.65)
        drift = np.concatenate([
            np.full(a, 0.0030),            # 第一段：强势上涨
            np.full(b - a, -0.0022),       # 第二段：中途回调
            np.full(n - b, 0.0026),        # 第三段：再度上行
        ])
        sigma = 0.010
        shocks = drift + rng.normal(0, sigma, size=n)
        close = s0 * np.exp(np.cumsum(shocks))
    else:  # range
        # 均值回复（Ornstein-Uhlenbeck 思路）：价格被拉回中枢，围绕中枢反复震荡，
        # 无整体趋势 —— 双均线在此频繁产生假信号、被「打脸」。
        theta, sigma = 0.05, 0.032   # theta 越大回复越强，sigma 为日波动
        log_center = np.log(s0)
        x = np.empty(n)
        x[0] = log_center
        for t in range(1, n):
            x[t] = x[t - 1] + theta * (log_center - x[t - 1]) + rng.normal(0, sigma)
        close = np.exp(x)

    open_ = close * (1 + rng.normal(0, 0.004, size=n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.005, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.005, n)))
    vol = rng.integers(500_000, 5_000_000, size=n)
    return pd.DataFrame({
        "ts_code": ts_code,
        "trade_date": dates,
        "open": open_.round(2),
        "high": high.round(2),
        "low": low.round(2),
        "close": close.round(2),
        "vol": vol,
    })


# --------------------------------------------------------------------------- #
# 双均线策略
# --------------------------------------------------------------------------- #
class DualMAStrategy:
    """双均线交叉策略：金叉做多、死叉离场，并给出回测指标。"""

    def __init__(self, short: int = 5, long: int = 15, cost: float = 0.0):
        if short >= long:
            raise ValueError("短均线周期必须小于长均线周期。")
        self.short = short
        self.long = long
        self.cost = cost  # 单边交易成本（手续费 + 滑点），如 0.001 表示千分之一

    # ---------------- 1) 计算均线与信号 ---------------- #
    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        """在价格数据上计算均线、交易信号、仓位与策略收益，返回带指标的 DataFrame。"""
        d = df.copy().reset_index(drop=True)
        d["ma_short"] = d["close"].rolling(self.short).mean()
        d["ma_long"] = d["close"].rolling(self.long).mean()

        # 金叉：短线上穿长线 -> 目标满仓(1)；死叉：短线下穿长线 -> 目标空仓(0)
        above = d["ma_short"] > d["ma_long"]
        d["signal"] = np.where(above, 1, 0)
        d.loc[d["ma_long"].isna(), "signal"] = np.nan  # 均线未成形前无信号

        # 交叉点：signal 相对前一日发生变化的位置
        change = d["signal"].diff()
        d["golden_cross"] = change == 1   # 金叉（买入点）
        d["death_cross"] = change == -1   # 死叉（卖出点）

        # 次日执行：今日信号，次日建仓/离场，避免使用未来信息
        d["position"] = d["signal"].shift(1).fillna(0)

        # 标的与策略日收益
        d["ret"] = d["close"].pct_change().fillna(0)
        d["strat_ret"] = d["position"] * d["ret"]

        # 交易成本：仓位发生变化的当日按换手比例扣减
        if self.cost > 0:
            turnover = d["position"].diff().abs().fillna(0)
            d["strat_ret"] -= turnover * self.cost

        # 净值曲线（累计回报）
        d["equity"] = (1 + d["strat_ret"]).cumprod()
        d["bench_equity"] = (1 + d["ret"]).cumprod()  # 买入持有基准
        return d

    # ---------------- 2) 回测指标 ---------------- #
    @staticmethod
    def max_drawdown(equity: pd.Series) -> float:
        """最大回撤 MDD：净值从历史高点回落的最大幅度（负数，如 -0.23）。"""
        running_max = equity.cummax()
        drawdown = equity / running_max - 1.0
        return float(drawdown.min())

    @staticmethod
    def sharpe(daily_ret: pd.Series, rf: float = 0.0) -> float:
        """年化夏普比率：超额收益均值 / 波动率，再按交易日数年化。"""
        excess = daily_ret - rf / TRADING_DAYS
        std = excess.std()
        if std == 0 or np.isnan(std):
            return 0.0
        return float(excess.mean() / std * np.sqrt(TRADING_DAYS))

    def metrics(self, d: pd.DataFrame) -> dict:
        """汇总策略与基准的关键回测指标。"""
        strat_ret = d["strat_ret"]
        n_trades = int(d["golden_cross"].sum() + d["death_cross"].sum())
        cum_return = float(d["equity"].iloc[-1] - 1)
        bench_return = float(d["bench_equity"].iloc[-1] - 1)

        # 年化收益（几何）
        years = len(d) / TRADING_DAYS
        ann_return = float(d["equity"].iloc[-1] ** (1 / years) - 1) if years > 0 else 0.0

        # 胜率：以每个「金叉->死叉」完整持仓段的收益是否为正来统计
        win_rate = self._win_rate(d)

        return {
            "short": self.short,
            "long": self.long,
            "n_signals": n_trades,
            "cum_return": cum_return,
            "ann_return": ann_return,
            "mdd": self.max_drawdown(d["equity"]),
            "sharpe": self.sharpe(strat_ret),
            "win_rate": win_rate,
            "bench_return": bench_return,
            "bench_mdd": self.max_drawdown(d["bench_equity"]),
            "bench_sharpe": self.sharpe(d["ret"]),
        }

    @staticmethod
    def _win_rate(d: pd.DataFrame) -> float:
        """统计每一段持仓（仓位=1 的连续区间）盈亏，返回盈利段占比。"""
        pos = d["position"].values
        rets = d["strat_ret"].values
        segments, cur, holding = [], 0.0, False
        for p, r in zip(pos, rets):
            if p == 1:
                cur += r
                holding = True
            elif holding:
                segments.append(cur)
                cur, holding = 0.0, False
        if holding:
            segments.append(cur)
        if not segments:
            return 0.0
        wins = sum(1 for s in segments if s > 0)
        return wins / len(segments)


# --------------------------------------------------------------------------- #
# 可视化
# --------------------------------------------------------------------------- #
def plot_signals(d: pd.DataFrame, short: int, long: int, ts_code: str,
                 save_path: str, fig_no: int = 1) -> str:
    """绘制股价 + 长短均线 + 买卖信号标记，上图价格下图净值。"""
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12, 8), sharex=True,
        gridspec_kw={"height_ratios": [2.2, 1]})

    # 上：价格与均线
    ax1.plot(d["trade_date"], d["close"], color="#7f8c8d", linewidth=1.2,
             label="收盘价", alpha=0.9)
    ax1.plot(d["trade_date"], d["ma_short"], color="#e67e22", linewidth=1.4,
             label=f"{short}日均线（短）")
    ax1.plot(d["trade_date"], d["ma_long"], color="#2980b9", linewidth=1.4,
             label=f"{long}日均线（长）")

    buys = d[d["golden_cross"]]
    sells = d[d["death_cross"]]
    ax1.scatter(buys["trade_date"], buys["close"], marker="^", s=110,
                color="#c0392b", zorder=5, label="金叉·买入")
    ax1.scatter(sells["trade_date"], sells["close"], marker="v", s=110,
                color="#27ae60", zorder=5, label="死叉·卖出")

    ax1.set_title(f"图{fig_no}  {ts_code} 双均线（{short}/{long}）交易信号",
                  fontsize=15, fontweight="bold")
    ax1.set_ylabel("价格（元）")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="best", ncol=2, fontsize=9)

    # 下：策略净值 vs 买入持有
    ax2.plot(d["trade_date"], d["equity"], color="#c0392b", linewidth=1.6,
             label="双均线策略净值")
    ax2.plot(d["trade_date"], d["bench_equity"], color="#95a5a6", linewidth=1.3,
             linestyle="--", label="买入持有基准")
    ax2.axhline(1.0, color="#bbbbbb", linewidth=0.8)
    ax2.set_ylabel("净值")
    ax2.set_xlabel("交易日期")
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="best", fontsize=9)

    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    return save_path


def plot_param_heatmap(price: pd.DataFrame, ts_code: str, save_path: str,
                       shorts, longs, fig_no: int = 3) -> tuple[str, pd.DataFrame]:
    """对不同短/长均线组合做网格搜索，画累计回报热力图，返回图路径与结果表。"""
    rows = []
    grid = np.full((len(shorts), len(longs)), np.nan)
    for i, s in enumerate(shorts):
        for j, l in enumerate(longs):
            if s >= l:
                continue
            d = DualMAStrategy(short=s, long=l).run(price)
            m = DualMAStrategy(short=s, long=l).metrics(d)
            grid[i, j] = m["cum_return"] * 100
            rows.append({"short": s, "long": l, **m})

    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(grid, cmap="RdYlGn", aspect="auto", origin="lower")
    ax.set_xticks(range(len(longs)))
    ax.set_xticklabels(longs)
    ax.set_yticks(range(len(shorts)))
    ax.set_yticklabels(shorts)
    ax.set_xlabel("长均线周期")
    ax.set_ylabel("短均线周期")
    ax.set_title(f"图{fig_no}  {ts_code} 不同均线周期组合的累计回报(%)",
                 fontsize=14, fontweight="bold")
    for i in range(len(shorts)):
        for j in range(len(longs)):
            if not np.isnan(grid[i, j]):
                ax.text(j, i, f"{grid[i, j]:.0f}", ha="center", va="center",
                        fontsize=8, color="#222222")
    fig.colorbar(im, ax=ax, label="累计回报 (%)")
    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    return save_path, pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# 打印工具
# --------------------------------------------------------------------------- #
def print_metrics(title: str, m: dict) -> None:
    print(f"\n===== {title} =====")
    print(f"  均线周期        : 短 {m['short']} / 长 {m['long']}")
    print(f"  交易信号次数    : {m['n_signals']}")
    print(f"  累计回报        : {m['cum_return']*100:6.2f}%   (买入持有 {m['bench_return']*100:6.2f}%)")
    print(f"  年化收益        : {m['ann_return']*100:6.2f}%")
    print(f"  最大回撤 MDD    : {m['mdd']*100:6.2f}%   (买入持有 {m['bench_mdd']*100:6.2f}%)")
    print(f"  夏普比率 Sharpe : {m['sharpe']:6.2f}   (买入持有 {m['bench_sharpe']:6.2f})")
    print(f"  持仓段胜率      : {m['win_rate']*100:6.2f}%")


# --------------------------------------------------------------------------- #
# 命令行入口
# --------------------------------------------------------------------------- #
def parse_args(argv=None):
    p = argparse.ArgumentParser(description="TASK3 双均线策略：信号计算 + 可视化 + 回测")
    p.add_argument("--csv", default=None, help="股价 CSV 路径（含 trade_date, close）")
    p.add_argument("--demo", action="store_true", help="使用内置合成数据演示")
    p.add_argument("--kind", default="trend", choices=["trend", "range"],
                   help="演示数据类型：trend 趋势行情 / range 震荡行情")
    p.add_argument("--short", type=int, default=5, help="短均线周期，默认 5")
    p.add_argument("--long", type=int, default=15, help="长均线周期，默认 15")
    p.add_argument("--cost", type=float, default=0.0, help="单边交易成本，如 0.001")
    p.add_argument("--out", default="output", help="输出目录，默认 ./output")
    p.add_argument("--compare", action="store_true", help="对多组均线周期做对比实验")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    if args.csv:
        price = load_price(args.csv)
        ts_code = str(price["ts_code"].iloc[0]) if "ts_code" in price.columns else "STOCK"
    else:
        if not args.demo:
            print("[提示] 未提供 --csv，自动切换到 --demo 合成数据模式。")
        price = generate_demo(kind=args.kind)
        ts_code = f"DEMO-{args.kind}"

    print(f"共加载 {len(price)} 个交易日，区间 "
          f"{price['trade_date'].min().date()} ~ {price['trade_date'].max().date()}")

    # 主策略
    strat = DualMAStrategy(short=args.short, long=args.long, cost=args.cost)
    d = strat.run(price)
    m = strat.metrics(d)
    print_metrics(f"双均线 {args.short}/{args.long} 回测结果", m)

    sig_png = os.path.join(args.out, f"{ts_code}_signals_{args.short}_{args.long}.png")
    plot_signals(d, args.short, args.long, ts_code, sig_png, fig_no=1)
    print(f"[完成] 交易信号图：{sig_png}")

    # 保存带信号的明细
    detail_csv = os.path.join(args.out, f"{ts_code}_backtest_{args.short}_{args.long}.csv")
    cols = ["trade_date", "close", "ma_short", "ma_long", "signal",
            "golden_cross", "death_cross", "position", "strat_ret", "equity", "bench_equity"]
    d[cols].to_csv(detail_csv, index=False, encoding="utf-8-sig")
    print(f"[完成] 回测明细：{detail_csv}")

    # 对比实验
    if args.compare:
        combos = [(5, 15), (5, 20), (10, 30), (20, 60)]
        rows = []
        for s, l in combos:
            di = DualMAStrategy(short=s, long=l, cost=args.cost).run(price)
            mi = DualMAStrategy(short=s, long=l, cost=args.cost).metrics(di)
            rows.append(mi)
            print_metrics(f"双均线 {s}/{l}", mi)
        pd.DataFrame(rows).to_csv(
            os.path.join(args.out, f"{ts_code}_param_compare.csv"),
            index=False, encoding="utf-8-sig")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
