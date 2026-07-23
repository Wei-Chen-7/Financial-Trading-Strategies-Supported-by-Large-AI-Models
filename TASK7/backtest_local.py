#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK7 本地回测复现与出图
========================

聚宽平台的回测/模拟结果无法在本地环境直接跑（依赖平台内置数据与撮合引擎），
本文件用与 joinquant_strategy.py 完全等价的策略逻辑，在离线/合成日线数据上
复现一遍回测，用来：

    1) 计算收益与风险指标（年化收益、最大回撤、夏普比率、胜率、Beta 等）；
    2) 生成答题 PDF 所需的统计图：
        图1 策略净值 vs 基准净值（附买卖点）
        图2 参数敏感性热力图（不同双均线组合的年化收益）
        图3 策略回撤曲线
    3) 把关键指标写成 CSV，供答题文档引用。

运行方式
--------
    python backtest_local.py            # 用内置合成数据（含多空震荡三种行情）
    python backtest_local.py --csv 行情.csv   # 用真实日线（需含 trade_date, close 列）

生成的图与 CSV 位于 ./output/ 目录下。
"""

from __future__ import annotations

import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "output")
TRADING_DAYS = 252
RISK_FREE = 0.03  # 无风险利率，用于夏普比率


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
    chosen = [n for n in candidates if n in available]
    if chosen:
        plt.rcParams["font.sans-serif"] = chosen + plt.rcParams["font.sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False


_setup_chinese_font()


# --------------------------------------------------------------------------- #
# 1) 数据：合成一段“上涨—震荡—下跌—反弹”的行情，逼真复现趋势与假信号
# --------------------------------------------------------------------------- #
def make_synthetic_prices(n_days: int = 5 * TRADING_DAYS, seed: int = 5) -> pd.DataFrame:
    """
    用分段漂移的几何布朗运动生成日线收盘价：
    人为设置牛市 / 震荡 / 熊市 / 反弹四个阶段，
    既能让趋势跟踪策略吃到趋势，也会在震荡市里产生假信号，便于讨论优缺点。
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n_days)

    # (占比, 日漂移 mu, 日波动 sigma)
    regimes = [
        (0.28, 0.0016, 0.013),   # 牛市：稳步上行
        (0.22, 0.0000, 0.019),   # 震荡：无方向、波动放大（趋势策略易吃假信号）
        (0.20, -0.0020, 0.024),  # 熊市：下行 + 高波动
        (0.30, 0.0015, 0.015),   # 反弹：温和回升
    ]
    mus, sigmas = [], []
    for frac, mu, sig in regimes:
        k = int(round(frac * n_days))
        mus.append(np.full(k, mu))
        sigmas.append(np.full(k, sig))
    mu_arr = np.concatenate(mus)[:n_days]
    sig_arr = np.concatenate(sigmas)[:n_days]
    # 长度对齐（四舍五入可能差 1~2 个）
    if len(mu_arr) < n_days:
        pad = n_days - len(mu_arr)
        mu_arr = np.concatenate([mu_arr, np.full(pad, regimes[-1][1])])
        sig_arr = np.concatenate([sig_arr, np.full(pad, regimes[-1][2])])

    shocks = rng.normal(mu_arr, sig_arr)
    close = 100.0 * np.exp(np.cumsum(shocks))
    return pd.DataFrame({"trade_date": dates, "close": np.round(close, 2)})


def load_prices(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df = df.sort_values("trade_date").reset_index(drop=True)
    return df[["trade_date", "close"]]


# --------------------------------------------------------------------------- #
# 2) 策略回测：与 joinquant_strategy.py 等价的双均线 + 趋势过滤 + 止损/移动止盈
# --------------------------------------------------------------------------- #
def backtest(
    prices: pd.DataFrame,
    ma_short: int = 5,
    ma_long: int = 20,
    ma_trend: int = 60,
    stop_loss: float = 0.08,
    trailing: float = 0.12,
    cost: float = 0.0013,  # 单边成本（手续费+印花税+滑点）近似
) -> dict:
    """
    逐日模拟：金叉且趋势向上则满仓买入，死叉卖出；
    持仓期内触发固定止损或移动止盈则清仓。
    返回净值序列、每日仓位、成交记录与各项指标。
    """
    close = prices["close"].to_numpy(dtype=float)
    dates = prices["trade_date"].to_numpy()
    n = len(close)

    ma_s = pd.Series(close).rolling(ma_short).mean().to_numpy()
    ma_l = pd.Series(close).rolling(ma_long).mean().to_numpy()
    ma_t = pd.Series(close).rolling(ma_trend).mean().to_numpy()

    equity = np.ones(n)          # 策略净值（初始 1.0）
    position = np.zeros(n)        # 每日仓位（0 空仓 / 1 满仓）
    in_pos = False
    entry_price = 0.0
    highest = 0.0
    trades = []                   # (entry_idx, exit_idx, ret, reason)
    buy_pts, sell_pts = [], []    # 用于画买卖点

    start = ma_trend + 1
    for i in range(start, n):
        price = close[i]
        # ---- 先按前一日仓位结算今日净值 ----
        daily_ret = close[i] / close[i - 1] - 1.0
        equity[i] = equity[i - 1] * (1 + daily_ret if in_pos else 1.0)
        position[i] = 1.0 if in_pos else 0.0

        golden = ma_s[i - 1] <= ma_l[i - 1] and ma_s[i] > ma_l[i]
        dead = ma_s[i - 1] >= ma_l[i - 1] and ma_s[i] < ma_l[i]
        trend_up = price > ma_t[i]

        if in_pos:
            highest = max(highest, price)
            exit_reason = None
            if price < entry_price * (1 - stop_loss):
                exit_reason = "止损"
            elif price < highest * (1 - trailing):
                exit_reason = "移动止盈"
            elif dead:
                exit_reason = "死叉"
            if exit_reason:
                equity[i] *= (1 - cost)          # 卖出成本
                ret = price / entry_price - 1 - 2 * cost
                trades.append((entry_idx, i, ret, exit_reason))
                sell_pts.append((i, price))
                in_pos = False
                position[i] = 0.0
                highest = 0.0
        else:
            if golden and trend_up:
                equity[i] *= (1 - cost)          # 买入成本
                in_pos = True
                entry_price = price
                entry_idx = i
                highest = price
                position[i] = 1.0
                buy_pts.append((i, price))

    # 期末仍持仓则按最后一日平仓结算（用于统计胜率）
    if in_pos:
        ret = close[-1] / entry_price - 1 - 2 * cost
        trades.append((entry_idx, n - 1, ret, "期末平仓"))

    # 基准：买入并持有
    benchmark = close / close[start] * equity[start]
    benchmark[:start] = 1.0

    metrics = compute_metrics(equity[start:], benchmark[start:], trades, n - start)
    return {
        "dates": dates, "close": close, "equity": equity, "benchmark": benchmark,
        "position": position, "trades": trades, "buy_pts": buy_pts,
        "sell_pts": sell_pts, "start": start, "metrics": metrics,
        "ma_short": ma_short, "ma_long": ma_long,
    }


def compute_metrics(equity: np.ndarray, benchmark: np.ndarray,
                    trades: list, n_days: int) -> dict:
    """由净值序列计算年化收益、最大回撤、夏普、胜率、Beta 等指标。"""
    total_ret = equity[-1] / equity[0] - 1
    years = n_days / TRADING_DAYS
    ann_ret = (1 + total_ret) ** (1 / years) - 1 if years > 0 else 0.0

    daily = np.diff(equity) / equity[:-1]
    ann_vol = np.std(daily, ddof=1) * np.sqrt(TRADING_DAYS) if len(daily) > 1 else 0.0
    sharpe = (ann_ret - RISK_FREE) / ann_vol if ann_vol > 0 else 0.0

    # 最大回撤
    peak = np.maximum.accumulate(equity)
    drawdown = equity / peak - 1
    max_dd = drawdown.min()

    # 基准同口径指标
    bench_total = benchmark[-1] / benchmark[0] - 1
    bench_ann = (1 + bench_total) ** (1 / years) - 1 if years > 0 else 0.0
    bench_daily = np.diff(benchmark) / benchmark[:-1]
    bench_peak = np.maximum.accumulate(benchmark)
    bench_dd = (benchmark / bench_peak - 1).min()

    # Beta / Alpha（对基准）
    if len(daily) > 1 and np.var(bench_daily) > 0:
        beta = np.cov(daily, bench_daily)[0, 1] / np.var(bench_daily)
        alpha = ann_ret - (RISK_FREE + beta * (bench_ann - RISK_FREE))
    else:
        beta, alpha = 0.0, 0.0

    # 交易层面
    n_trades = len(trades)
    wins = [t for t in trades if t[2] > 0]
    win_rate = len(wins) / n_trades if n_trades > 0 else 0.0
    avg_win = np.mean([t[2] for t in wins]) if wins else 0.0
    losses = [t for t in trades if t[2] <= 0]
    avg_loss = np.mean([t[2] for t in losses]) if losses else 0.0
    profit_factor = (
        abs(sum(t[2] for t in wins) / sum(t[2] for t in losses))
        if losses and sum(t[2] for t in losses) != 0 else float("inf")
    )

    return {
        "total_return": total_ret, "annual_return": ann_ret,
        "annual_vol": ann_vol, "sharpe": sharpe, "max_drawdown": max_dd,
        "bench_total": bench_total, "bench_annual": bench_ann,
        "bench_max_dd": bench_dd, "beta": beta, "alpha": alpha,
        "n_trades": n_trades, "win_rate": win_rate,
        "avg_win": avg_win, "avg_loss": avg_loss, "profit_factor": profit_factor,
    }


# --------------------------------------------------------------------------- #
# 3) 参数寻优：扫描不同 (ma_short, ma_long) 组合，记录年化收益与夏普
# --------------------------------------------------------------------------- #
def parameter_sweep(prices: pd.DataFrame,
                    shorts=(3, 5, 8, 10, 12, 15),
                    longs=(20, 30, 40, 50, 60, 80)) -> pd.DataFrame:
    rows = []
    for s in shorts:
        for l in longs:
            if s >= l:
                rows.append((s, l, np.nan, np.nan, np.nan))
                continue
            r = backtest(prices, ma_short=s, ma_long=l)
            m = r["metrics"]
            rows.append((s, l, m["annual_return"], m["sharpe"], m["max_drawdown"]))
    return pd.DataFrame(rows, columns=["ma_short", "ma_long",
                                       "annual_return", "sharpe", "max_drawdown"])


# --------------------------------------------------------------------------- #
# 4) 出图
# --------------------------------------------------------------------------- #
def plot_equity(res: dict, path: str) -> None:
    s = res["start"]
    dates = res["dates"][s:]
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(dates, res["equity"][s:], color="#c0392b", lw=1.6, label="双均线策略净值")
    ax.plot(dates, res["benchmark"][s:], color="#2980b9", lw=1.3, ls="--",
            label="基准（买入持有）")
    # 买卖点
    bx = [res["dates"][i] for i, _ in res["buy_pts"]]
    by = [res["equity"][i] for i, _ in res["buy_pts"]]
    sx = [res["dates"][i] for i, _ in res["sell_pts"]]
    sy = [res["equity"][i] for i, _ in res["sell_pts"]]
    ax.scatter(bx, by, marker="^", color="#e74c3c", s=55, zorder=5, label="买入")
    ax.scatter(sx, sy, marker="v", color="#27ae60", s=55, zorder=5, label="卖出")
    ax.set_title("图1  双均线策略净值 vs 基准净值（含买卖点）",
                 fontsize=15, fontweight="bold")
    ax.set_xlabel("交易日期")
    ax.set_ylabel("净值（初始=1.0）")
    ax.grid(True, ls=":", alpha=0.6)
    ax.legend(loc="best")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_heatmap(sweep: pd.DataFrame, path: str) -> None:
    pivot = sweep.pivot(index="ma_short", columns="ma_long", values="annual_return")
    fig, ax = plt.subplots(figsize=(10, 6))
    data = pivot.to_numpy(dtype=float) * 100
    im = ax.imshow(data, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index)
    ax.set_xlabel("长期均线窗口 MA_long")
    ax.set_ylabel("短期均线窗口 MA_short")
    ax.set_title("图2  参数敏感性热力图（不同双均线组合的年化收益率 %）",
                 fontsize=14, fontweight="bold")
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                        fontsize=9, color="black")
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("年化收益率（%）")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_drawdown(res: dict, path: str) -> None:
    s = res["start"]
    eq = res["equity"][s:]
    dates = res["dates"][s:]
    peak = np.maximum.accumulate(eq)
    dd = (eq / peak - 1) * 100
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.fill_between(dates, dd, 0, color="#c0392b", alpha=0.35)
    ax.plot(dates, dd, color="#c0392b", lw=1.2)
    ax.set_title("图3  策略回撤曲线（Underwater Curve）",
                 fontsize=15, fontweight="bold")
    ax.set_xlabel("交易日期")
    ax.set_ylabel("回撤（%）")
    ax.grid(True, ls=":", alpha=0.6)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="TASK7 本地回测复现与出图")
    ap.add_argument("--csv", default=None, help="真实日线 CSV（含 trade_date, close 列）")
    ap.add_argument("--short", type=int, default=5)
    ap.add_argument("--long", type=int, default=20)
    args = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    prices = load_prices(args.csv) if args.csv else make_synthetic_prices()
    print(f"行情区间：{prices['trade_date'].min().date()} ~ "
          f"{prices['trade_date'].max().date()}，共 {len(prices)} 个交易日")

    # ---- 1) 初始参数回测（未优化的基准版本）---- #
    base_res = backtest(prices, ma_short=args.short, ma_long=args.long)
    base_m = base_res["metrics"]

    # ---- 2) 参数寻优：扫描网格，按夏普挑最优 ---- #
    sweep = parameter_sweep(prices)
    best = sweep.loc[sweep["sharpe"].idxmax()]
    bs, bl_ = int(best.ma_short), int(best.ma_long)
    print(f"最优参数（按夏普）：MA{bs}/{bl_}，"
          f"年化 {best.annual_return:.2%}，夏普 {best.sharpe:.2f}")

    # ---- 3) 优化后参数回测（最终部署版本）---- #
    opt_res = backtest(prices, ma_short=bs, ma_long=bl_)
    opt_m = opt_res["metrics"]

    # ---- 4) 出图：以优化后策略为主 ---- #
    plot_equity(opt_res, os.path.join(OUT_DIR, "equity_curve.png"))
    plot_heatmap(sweep, os.path.join(OUT_DIR, "param_heatmap.png"))
    plot_drawdown(opt_res, os.path.join(OUT_DIR, "drawdown.png"))

    # ---- 5) 指标对比落盘：初始 vs 优化 vs 基准 ---- #
    def fmt(m, label, param):
        return {
            "版本": label, "参数": param,
            "年化收益率": f"{m['annual_return']:.2%}",
            "年化波动率": f"{m['annual_vol']:.2%}",
            "夏普比率": f"{m['sharpe']:.2f}",
            "最大回撤": f"{m['max_drawdown']:.2%}",
            "Beta": f"{m['beta']:.2f}",
            "Alpha": f"{m['alpha']:.2%}",
            "交易次数": m["n_trades"],
            "胜率": f"{m['win_rate']:.2%}",
            "盈亏比": (f"{m['profit_factor']:.2f}"
                     if np.isfinite(m["profit_factor"]) else "∞"),
        }

    bench_row = {
        "版本": "基准(买入持有)", "参数": "—",
        "年化收益率": f"{base_m['bench_annual']:.2%}",
        "年化波动率": "—", "夏普比率": "—",
        "最大回撤": f"{base_m['bench_max_dd']:.2%}",
        "Beta": "1.00", "Alpha": "0.00%", "交易次数": 1,
        "胜率": "—", "盈亏比": "—",
    }
    compare = pd.DataFrame([
        fmt(base_m, "初始策略", f"MA{args.short}/{args.long}"),
        fmt(opt_m, "优化策略", f"MA{bs}/{bl_}"),
        bench_row,
    ])
    compare.to_csv(os.path.join(OUT_DIR, "metrics_compare.csv"),
                   index=False, encoding="utf-8-sig")
    sweep.to_csv(os.path.join(OUT_DIR, "param_sweep.csv"),
                 index=False, encoding="utf-8-sig")

    print("\n===== 指标对比（初始 / 优化 / 基准）=====")
    with pd.option_context("display.unicode.east_asian_width", True,
                           "display.width", 200):
        print(compare.to_string(index=False))
    print(f"\n图与 CSV 已输出到 {OUT_DIR}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
