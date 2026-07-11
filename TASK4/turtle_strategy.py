#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK4 复刻传奇：海龟交易法则实战演练
=====================================

在 TASK1 搭建数据引擎、TASK2/TASK3 完成数据诊断与指标构建之后，本模块用
Python 实现经典的「海龟交易策略」，并对其进行模拟交易与回测评估。

功能概览
--------
    1) 加载已存储的股价数据（CSV），无数据时可用 --demo 生成合成行情；
    2) 设定高低价格通道（唐奇安通道 Donchian Channel）周期，计算上下轨；
    3) 计算平均真实波幅 ATR；
    4) 依据通道突破 + ATR 止损，计算买入 / 卖出交易信号；
    5) 绘制可视化图形：股价、高低价格通道、买入 / 卖出信号标记、资金曲线；
    6) 对策略进行模拟交易与回测，计算最大回撤 MDD、夏普比率、累计回报等指标；
    7) 支持批量调参（股票、通道周期），对比不同参数下的收益表现。

使用方法
--------
    # 用 TASK1 生成的数据回测（例如平安银行）
    python turtle_strategy.py --csv ../TASK1/output/000001.SZ_daily.csv

    # 没有真实数据时，用合成行情跑通全流程
    python turtle_strategy.py --demo

    # 调整通道周期与 ATR 周期
    python turtle_strategy.py --demo --entry 55 --exit 20 --atr 20

    # 批量调参对比（不同入场通道周期）
    python turtle_strategy.py --demo --sweep

生成的图片与结果默认位于 ./output/ 目录下。
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

import matplotlib

# 非交互式后端，保证无显示器的服务器 / CI 环境也能出图
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# --------------------------------------------------------------------------- #
# 中文字体配置：优先使用系统里存在的中文字体，避免图中中文变成方框
# --------------------------------------------------------------------------- #
def _setup_chinese_font() -> None:
    candidates = [
        "Noto Sans CJK SC",
        "Noto Serif CJK SC",
        "Source Han Sans SC",
        "WenQuanYi Zen Hei",
        "WenQuanYi Micro Hei",
        "SimHei",
        "Microsoft YaHei",
        "PingFang SC",
        "Arial Unicode MS",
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
# 数据加载 / 合成
# --------------------------------------------------------------------------- #
def load_csv(path: str) -> pd.DataFrame:
    """加载已存储的股价数据 CSV，标准化列名与日期。"""
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    # 兼容不同的日期列命名
    date_col = None
    for c in ("trade_date", "date", "datetime", "time"):
        if c in df.columns:
            date_col = c
            break
    if date_col is None:
        raise ValueError(f"CSV 中未找到日期列（trade_date/date），实际列为：{list(df.columns)}")
    df = df.rename(columns={date_col: "trade_date"})
    df["trade_date"] = pd.to_datetime(df["trade_date"])

    needed = {"open", "high", "low", "close"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"CSV 缺少必要列 {missing}，实际列为：{list(df.columns)}")

    df = df.sort_values("trade_date").reset_index(drop=True)
    return df


def generate_demo(ts_code: str = "DEMO.SZ", days: int = 500, seed: int = 16) -> pd.DataFrame:
    """
    生成一段带有明显趋势段的合成日线行情，便于展示海龟策略的趋势跟踪特性。
    价格由「几何布朗运动 + 分段漂移」构成，人为制造若干上涨 / 下跌趋势。
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=datetime.today(), periods=days)

    # 分段漂移：制造牛熊交替的趋势段，让通道突破策略有用武之地
    drift = np.zeros(days)
    seg = 0
    while seg < days:
        length = rng.integers(40, 90)
        mu = rng.choice([0.0016, 0.0011, -0.0013, 0.0003, -0.0008])
        drift[seg:seg + length] = mu
        seg += length
    sigma = 0.016
    shocks = rng.normal(0, sigma, size=days) + drift
    close = 15.0 * np.exp(np.cumsum(shocks))

    open_ = close * (1 + rng.normal(0, 0.004, size=days))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.006, days)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.006, days)))
    vol = rng.integers(500_000, 5_000_000, size=days)

    return pd.DataFrame(
        {
            "ts_code": ts_code,
            "trade_date": dates,
            "open": open_.round(2),
            "high": high.round(2),
            "low": low.round(2),
            "close": close.round(2),
            "vol": vol,
        }
    )


# --------------------------------------------------------------------------- #
# 指标计算：唐奇安通道、ATR
# --------------------------------------------------------------------------- #
def donchian_channel(df: pd.DataFrame, entry_n: int = 20, exit_n: int = 10) -> pd.DataFrame:
    """
    计算高低价格通道（唐奇安通道）。

    - 入场上轨 = 过去 entry_n 日的最高价（不含当日，用于判断向上突破）；
    - 出场下轨 = 过去 exit_n  日的最低价（不含当日，用于判断向下跌破离场）。

    用 shift(1) 排除当日，避免「用当日最高价判断当日突破」的前视偏差。
    """
    out = df.copy()
    out["upper"] = out["high"].rolling(entry_n).max().shift(1)   # 入场上轨
    out["lower"] = out["low"].rolling(exit_n).min().shift(1)     # 出场下轨
    # 再补一条入场下轨，仅用于画图展示完整通道
    out["entry_lower"] = out["low"].rolling(entry_n).min().shift(1)
    return out


def average_true_range(df: pd.DataFrame, n: int = 20) -> pd.Series:
    """
    计算平均真实波幅 ATR。

    真实波幅 TR = max(
        当日最高 - 当日最低,
        |当日最高 - 昨日收盘|,
        |当日最低 - 昨日收盘|,
    )
    ATR 采用 Wilder 平滑（等价于 alpha = 1/n 的指数移动平均）。
    """
    high, low, prev_close = df["high"], df["low"], df["close"].shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    atr = tr.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    return atr


# --------------------------------------------------------------------------- #
# 信号计算与回测
# --------------------------------------------------------------------------- #
class TurtleStrategy:
    """海龟交易策略（多头、单标的）：通道突破入场，通道跌破 / ATR 止损离场。"""

    def __init__(
        self,
        entry_n: int = 20,
        exit_n: int = 10,
        atr_n: int = 20,
        stop_atr: float = 2.0,
        init_cash: float = 1_000_000.0,
        risk_free: float = 0.0,
    ):
        self.entry_n = entry_n
        self.exit_n = exit_n
        self.atr_n = atr_n
        self.stop_atr = stop_atr          # 止损距离 = stop_atr 倍 ATR
        self.init_cash = init_cash
        self.risk_free = risk_free        # 无风险日利率（默认 0）

    # ------------------------------------------------------------------ #
    def prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        data = donchian_channel(df, self.entry_n, self.exit_n)
        data["atr"] = average_true_range(df, self.atr_n)
        return data

    # ------------------------------------------------------------------ #
    def run(self, df: pd.DataFrame) -> dict:
        """
        逐日模拟交易，返回包含逐日明细与绩效指标的字典。

        规则（多头）：
            入场：收盘价向上突破入场上轨（过去 entry_n 日最高） -> 满仓买入；
            离场：收盘价向下跌破出场下轨（过去 exit_n 日最低）  -> 清仓；
                  或收盘价跌破止损位（入场价 - stop_atr * 入场时 ATR） -> 清仓。
        为避免前视偏差，当日产生的信号在「下一交易日开盘价」成交。
        """
        data = self.prepare(df).reset_index(drop=True)
        n = len(data)

        cash = self.init_cash
        shares = 0.0
        entry_price = np.nan
        stop_price = np.nan

        position = np.zeros(n, dtype=int)   # 当日收盘时是否持仓（1/0）
        equity = np.zeros(n)                # 每日收盘后总资产
        buy_idx, sell_idx = [], []          # 成交位置（用于画图）
        pending = None                      # 待下一日开盘执行的动作：'buy' / 'sell'

        for i in range(n):
            price_open = data["open"].iloc[i]
            price_close = data["close"].iloc[i]

            # ---- 1) 在开盘执行上一日挂出的指令 ----
            if pending == "buy" and shares == 0 and np.isfinite(price_open):
                shares = cash / price_open
                cash = 0.0
                entry_price = price_open
                atr_now = data["atr"].iloc[i - 1] if i > 0 else np.nan
                stop_price = entry_price - self.stop_atr * atr_now
                buy_idx.append(i)
            elif pending == "sell" and shares > 0 and np.isfinite(price_open):
                cash = shares * price_open
                shares = 0.0
                entry_price = np.nan
                stop_price = np.nan
                sell_idx.append(i)
            pending = None

            # ---- 2) 收盘后依据信号决定下一日动作 ----
            upper = data["upper"].iloc[i]
            lower = data["lower"].iloc[i]
            atr_i = data["atr"].iloc[i]

            if shares == 0:
                # 空仓：突破入场上轨则次日买入
                if np.isfinite(upper) and np.isfinite(atr_i) and price_close > upper:
                    pending = "buy"
            else:
                # 持仓：跌破出场下轨或止损位则次日卖出
                hit_exit = np.isfinite(lower) and price_close < lower
                hit_stop = np.isfinite(stop_price) and price_close < stop_price
                if hit_exit or hit_stop:
                    pending = "sell"

            position[i] = 1 if shares > 0 else 0
            equity[i] = cash + shares * price_close

        data["position"] = position
        data["equity"] = equity
        data["ret"] = pd.Series(equity).pct_change().fillna(0.0)

        metrics = self._metrics(data)
        metrics.update(
            {
                "entry_n": self.entry_n,
                "exit_n": self.exit_n,
                "atr_n": self.atr_n,
                "n_trades": len(sell_idx) + (1 if shares > 0 else 0),
            }
        )
        return {
            "data": data,
            "buy_idx": buy_idx,
            "sell_idx": sell_idx,
            "metrics": metrics,
        }

    # ------------------------------------------------------------------ #
    def _metrics(self, data: pd.DataFrame) -> dict:
        """计算累计回报、年化收益、最大回撤、夏普比率等绩效指标。"""
        equity = data["equity"].to_numpy()
        ret = data["ret"].to_numpy()
        n = len(equity)

        cum_return = equity[-1] / equity[0] - 1.0
        years = n / 252.0
        ann_return = (equity[-1] / equity[0]) ** (1.0 / years) - 1.0 if years > 0 else np.nan

        # 最大回撤 MDD
        peak = np.maximum.accumulate(equity)
        drawdown = equity / peak - 1.0
        mdd = drawdown.min()

        # 夏普比率（按日收益年化）
        excess = ret - self.risk_free
        std = excess.std(ddof=1)
        sharpe = (excess.mean() / std * np.sqrt(252)) if std > 1e-12 else np.nan

        # 买入持有基准的累计回报（对照）
        bh_return = data["close"].iloc[-1] / data["close"].iloc[0] - 1.0

        return {
            "cum_return": cum_return,
            "ann_return": ann_return,
            "mdd": mdd,
            "sharpe": sharpe,
            "buy_hold_return": bh_return,
            "final_equity": equity[-1],
        }


# --------------------------------------------------------------------------- #
# 可视化
# --------------------------------------------------------------------------- #
def plot_signals(result: dict, ts_code: str, out_dir: str, fig_no: int = 1) -> str:
    """绘制股价、高低价格通道、买入 / 卖出信号标记，并附 ATR 子图。"""
    data = result["data"]
    x = data["trade_date"]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(13, 8), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )

    ax1.plot(x, data["close"], color="#333333", linewidth=1.3, label="收盘价", zorder=3)
    ax1.plot(x, data["upper"], color="#c0392b", linewidth=1.0, linestyle="--",
             label=f"入场上轨（{result['metrics']['entry_n']}日高）")
    ax1.plot(x, data["lower"], color="#27ae60", linewidth=1.0, linestyle="--",
             label=f"出场下轨（{result['metrics']['exit_n']}日低）")
    ax1.fill_between(x, data["lower"], data["upper"], color="#95a5a6", alpha=0.10)

    if result["buy_idx"]:
        bi = result["buy_idx"]
        ax1.scatter(x.iloc[bi], data["open"].iloc[bi], marker="^", s=90,
                    color="#e74c3c", edgecolor="k", linewidths=0.5,
                    label="买入信号", zorder=5)
    if result["sell_idx"]:
        si = result["sell_idx"]
        ax1.scatter(x.iloc[si], data["open"].iloc[si], marker="v", s=90,
                    color="#2ecc71", edgecolor="k", linewidths=0.5,
                    label="卖出信号", zorder=5)

    ax1.set_title(f"图{fig_no}  {ts_code} 海龟策略交易信号与高低价格通道",
                  fontsize=15, fontweight="bold")
    ax1.set_ylabel("价格（元）")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="best", ncol=2, fontsize=9)

    ax2.plot(x, data["atr"], color="#8e44ad", linewidth=1.2, label="ATR")
    ax2.set_ylabel("ATR")
    ax2.set_xlabel("交易日期")
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="best", fontsize=9)

    fig.autofmt_xdate()
    fig.tight_layout()
    path = os.path.join(out_dir, f"{ts_code}_turtle_signals.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_equity(result: dict, ts_code: str, out_dir: str, fig_no: int = 2) -> str:
    """绘制策略资金曲线与买入持有基准、回撤曲线的对比。"""
    data = result["data"]
    x = data["trade_date"]
    strat_nav = data["equity"] / data["equity"].iloc[0]
    bh_nav = data["close"] / data["close"].iloc[0]

    peak = np.maximum.accumulate(strat_nav.to_numpy())
    dd = strat_nav.to_numpy() / peak - 1.0

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(13, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )

    ax1.plot(x, strat_nav, color="#c0392b", linewidth=1.6, label="海龟策略净值")
    ax1.plot(x, bh_nav, color="#2980b9", linewidth=1.2, linestyle="--", label="买入持有净值")
    ax1.axhline(1.0, color="gray", linewidth=0.8, linestyle=":")
    ax1.set_title(f"图{fig_no}  {ts_code} 海龟策略资金曲线与回撤",
                  fontsize=15, fontweight="bold")
    ax1.set_ylabel("净值（初始=1）")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="best")

    ax2.fill_between(x, dd, 0, color="#e67e22", alpha=0.4)
    ax2.plot(x, dd, color="#d35400", linewidth=1.0)
    ax2.set_ylabel("回撤")
    ax2.set_xlabel("交易日期")
    ax2.grid(True, linestyle=":", alpha=0.6)

    fig.autofmt_xdate()
    fig.tight_layout()
    path = os.path.join(out_dir, f"{ts_code}_turtle_equity.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_sweep(sweep_df: pd.DataFrame, ts_code: str, out_dir: str, fig_no: int = 3) -> str:
    """绘制不同入场通道周期下的累计回报与最大回撤对比柱状图。"""
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(sweep_df))
    width = 0.38
    cum = sweep_df["cum_return"] * 100
    mdd = sweep_df["mdd"] * 100

    b1 = ax.bar(x - width / 2, cum, width, color="#c0392b", label="累计回报（%）")
    b2 = ax.bar(x + width / 2, mdd, width, color="#2980b9", label="最大回撤（%）")

    # 在柱顶 / 柱底标注数值，方便阅读
    for xi, v in zip(x - width / 2, cum):
        ax.text(xi, v + (0.6 if v >= 0 else -1.4), f"{v:+.1f}",
                ha="center", fontsize=8, color="#c0392b")
    for xi, v in zip(x + width / 2, mdd):
        ax.text(xi, v - 1.4, f"{v:.1f}", ha="center", fontsize=8, color="#2980b9")

    ax.set_xticks(x)
    ax.set_xticklabels([f"{int(n)}日" for n in sweep_df["entry_n"]])
    ax.set_xlabel("入场通道周期")
    ax.set_ylabel("百分比（%）")
    ax.axhline(0, color="gray", linewidth=0.9)
    ax.set_title(f"图{fig_no}  {ts_code} 不同入场通道周期下的收益与回撤对比",
                 fontsize=15, fontweight="bold")
    ax.legend(loc="upper right", framealpha=0.95)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    ax.set_ylim(mdd.min() * 1.35, max(cum.max() * 1.35, 5))

    fig.tight_layout()
    path = os.path.join(out_dir, f"{ts_code}_turtle_sweep.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


# --------------------------------------------------------------------------- #
# 打印与调参
# --------------------------------------------------------------------------- #
def print_metrics(m: dict, ts_code: str) -> None:
    print(f"\n===== {ts_code} 海龟策略回测结果 "
          f"(入场{m['entry_n']}日/出场{m['exit_n']}日/ATR{m['atr_n']}日) =====")
    print(f"累计回报        : {m['cum_return']:+.2%}")
    print(f"年化收益        : {m['ann_return']:+.2%}")
    print(f"最大回撤 MDD    : {m['mdd']:+.2%}")
    print(f"夏普比率 Sharpe : {m['sharpe']:.2f}")
    print(f"交易次数        : {m['n_trades']}")
    print(f"买入持有累计回报: {m['buy_hold_return']:+.2%}（基准对照）")


def run_sweep(df: pd.DataFrame, entry_list, exit_n: int, atr_n: int) -> pd.DataFrame:
    """对多个入场通道周期批量回测，返回汇总表。"""
    rows = []
    for en in entry_list:
        ex = min(exit_n, max(2, en // 2))
        strat = TurtleStrategy(entry_n=en, exit_n=ex, atr_n=atr_n)
        m = strat.run(df)["metrics"]
        rows.append(
            {
                "entry_n": en,
                "exit_n": ex,
                "cum_return": m["cum_return"],
                "ann_return": m["ann_return"],
                "mdd": m["mdd"],
                "sharpe": m["sharpe"],
                "n_trades": m["n_trades"],
            }
        )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# 命令行入口
# --------------------------------------------------------------------------- #
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="TASK4 海龟交易策略：通道突破 + ATR 止损 -> 回测评估"
    )
    p.add_argument("--csv", default=None, help="已存储的股价数据 CSV 路径")
    p.add_argument("--demo", action="store_true", help="演示模式：用合成行情跑通全流程")
    p.add_argument("--entry", type=int, default=20, help="入场通道周期（默认 20）")
    p.add_argument("--exit", type=int, default=10, help="出场通道周期（默认 10）")
    p.add_argument("--atr", type=int, default=20, help="ATR 周期（默认 20）")
    p.add_argument("--stop", type=float, default=2.0, help="止损倍数（默认 2 倍 ATR）")
    p.add_argument("--out", default="output", help="输出目录，默认 ./output")
    p.add_argument("--sweep", action="store_true", help="批量对比不同入场通道周期")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    # 1) 加载数据
    if args.csv:
        try:
            df = load_csv(args.csv)
            ts_code = str(df["ts_code"].iloc[0]) if "ts_code" in df.columns else \
                os.path.splitext(os.path.basename(args.csv))[0]
        except Exception as e:  # noqa: BLE001
            print(f"[错误] 读取 CSV 失败：{e}", file=sys.stderr)
            return 1
    else:
        if not args.demo:
            print("未提供 --csv，自动切换到演示模式（--demo）。", file=sys.stderr)
        df = generate_demo()
        ts_code = "DEMO.SZ"

    print(f"共加载 {len(df)} 个交易日，区间 "
          f"{df['trade_date'].min().date()} ~ {df['trade_date'].max().date()}")

    # 2~5) 计算通道、ATR、信号并回测
    strat = TurtleStrategy(
        entry_n=args.entry, exit_n=args.exit, atr_n=args.atr, stop_atr=args.stop
    )
    result = strat.run(df)
    print_metrics(result["metrics"], ts_code)

    # 6) 可视化
    sig_png = plot_signals(result, ts_code, args.out, fig_no=1)
    eq_png = plot_equity(result, ts_code, args.out, fig_no=2)
    print(f"[完成] 交易信号图：{sig_png}")
    print(f"[完成] 资金曲线图：{eq_png}")

    # 保存逐日明细
    detail_cols = ["trade_date", "open", "high", "low", "close",
                   "upper", "lower", "atr", "position", "equity"]
    detail_path = os.path.join(args.out, f"{ts_code}_turtle_detail.csv")
    result["data"][detail_cols].to_csv(detail_path, index=False, encoding="utf-8-sig")
    print(f"[完成] 逐日明细：{detail_path}")

    # 7) 批量调参
    if args.sweep:
        sweep_df = run_sweep(df, [10, 20, 30, 40, 55], args.exit, args.atr)
        print("\n===== 不同入场通道周期对比 =====")
        print(sweep_df.to_string(index=False,
              formatters={
                  "cum_return": "{:+.2%}".format,
                  "ann_return": "{:+.2%}".format,
                  "mdd": "{:+.2%}".format,
                  "sharpe": "{:.2f}".format,
              }))
        sweep_png = plot_sweep(sweep_df, ts_code, args.out, fig_no=3)
        sweep_csv = os.path.join(args.out, f"{ts_code}_turtle_sweep.csv")
        sweep_df.to_csv(sweep_csv, index=False, encoding="utf-8-sig")
        print(f"[完成] 调参对比图：{sweep_png}")
        print(f"[完成] 调参对比表：{sweep_csv}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
