# -*- coding: utf-8 -*-
"""
02_indicators.py  ——  TASK2 第 3 问：RSI / MACD / 布林带 计算与可视化
=====================================================================
1) 加载已存储的股价数据
2) 计算 RSI、MACD、布林带 (Bollinger Bands)
3) 分别绘制对应的可视化图形（图2 布林带、图3 RSI、图4 MACD）
"""

import os
import numpy as np
import pandas as pd

from plot_style import plt, savefig
import indicators as ind

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "AAPL_stock_data.csv")
OUT_DIR = os.path.join(HERE, "..", "outputs")
os.makedirs(OUT_DIR, exist_ok=True)


def load_clean():
    """加载数据并对缺失值做前向填充，保证指标计算连续。"""
    df = pd.read_csv(CSV_PATH, parse_dates=["Date"], index_col="Date")
    # 价格类缺失用前值填充（沿用上一交易日价格，符合行情惯例）
    df[["Open", "High", "Low", "Close"]] = df[["Open", "High", "Low", "Close"]].ffill()
    df["Volume"] = df["Volume"].ffill()
    return df


# ------------------------------------------------------------------ 布林带
def plot_bollinger(df, boll):
    fig, (ax0, ax1) = plt.subplots(
        2, 1, figsize=(11, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]})

    ax0.plot(df.index, df["Close"], color="#333333", lw=1.1, label="收盘价")
    ax0.plot(boll.index, boll["MB"], color="#1f77b4", lw=1.0, label="中轨 MB(20日均线)")
    ax0.plot(boll.index, boll["UP"], color="#d62728", lw=0.9, ls="--", label="上轨 UP")
    ax0.plot(boll.index, boll["DN"], color="#2ca02c", lw=0.9, ls="--", label="下轨 DN")
    ax0.fill_between(boll.index, boll["DN"], boll["UP"], color="#1f77b4", alpha=0.08)
    ax0.set_title("图2  布林带 (Bollinger Bands, 20日, 2倍标准差)")
    ax0.set_ylabel("价格 (美元)")
    ax0.legend(loc="upper left", ncol=2, fontsize=9)

    ax1.plot(boll.index, boll["BW"], color="#9467bd", lw=1.0, label="带宽 Bandwidth")
    ax1.axhline(boll["BW"].mean(), color="#7f7f7f", ls=":", lw=0.9,
                label=f"均值={boll['BW'].mean():.3f}")
    ax1.set_title("带宽 = (上轨-下轨)/中轨，衡量波动率")
    ax1.set_ylabel("带宽")
    ax1.legend(loc="upper right", fontsize=9)

    fig.tight_layout()
    return savefig(fig, "fig2_bollinger.png")


# --------------------------------------------------------------------- RSI
def plot_rsi(df, rsi14):
    fig, (ax0, ax1) = plt.subplots(
        2, 1, figsize=(11, 6.5), sharex=True,
        gridspec_kw={"height_ratios": [2, 1.4]})

    ax0.plot(df.index, df["Close"], color="#333333", lw=1.1, label="收盘价")
    ax0.set_title("图3  RSI 相对强弱指标 (14日)")
    ax0.set_ylabel("价格 (美元)")
    ax0.legend(loc="upper left", fontsize=9)

    ax1.plot(rsi14.index, rsi14, color="#e377c2", lw=1.1, label="RSI(14)")
    ax1.axhline(70, color="#d62728", ls="--", lw=0.9, label="超买线 70")
    ax1.axhline(30, color="#2ca02c", ls="--", lw=0.9, label="超卖线 30")
    ax1.axhline(50, color="#7f7f7f", ls=":", lw=0.8)
    ax1.fill_between(rsi14.index, 70, rsi14, where=(rsi14 >= 70),
                     color="#d62728", alpha=0.25)
    ax1.fill_between(rsi14.index, 30, rsi14, where=(rsi14 <= 30),
                     color="#2ca02c", alpha=0.25)
    ax1.set_ylim(0, 100)
    ax1.set_ylabel("RSI")
    ax1.legend(loc="upper left", ncol=3, fontsize=8)

    fig.tight_layout()
    return savefig(fig, "fig3_rsi.png")


# -------------------------------------------------------------------- MACD
def plot_macd(df, macd_df):
    fig, (ax0, ax1) = plt.subplots(
        2, 1, figsize=(11, 6.5), sharex=True,
        gridspec_kw={"height_ratios": [2, 1.4]})

    ax0.plot(df.index, df["Close"], color="#333333", lw=1.1, label="收盘价")
    ax0.set_title("图4  MACD 指数平滑异同移动平均线 (12,26,9)")
    ax0.set_ylabel("价格 (美元)")
    ax0.legend(loc="upper left", fontsize=9)

    ax1.plot(macd_df.index, macd_df["DIF"], color="#1f77b4", lw=1.0, label="DIF (快线)")
    ax1.plot(macd_df.index, macd_df["DEA"], color="#ff7f0e", lw=1.0, label="DEA (信号线)")
    colors = np.where(macd_df["HIST"] >= 0, "#d62728", "#2ca02c")
    ax1.bar(macd_df.index, macd_df["HIST"], color=colors, width=1.0,
            label="MACD 柱")
    ax1.axhline(0, color="#7f7f7f", lw=0.8)
    ax1.set_ylabel("MACD")
    ax1.legend(loc="upper left", ncol=3, fontsize=8)

    fig.tight_layout()
    return savefig(fig, "fig4_macd.png")


def main():
    df = load_clean()

    rsi14 = ind.rsi(df["Close"], period=14)
    macd_df = ind.macd(df["Close"], fast=12, slow=26, signal=9)
    boll = ind.bollinger_bands(df["Close"], period=20, num_std=2.0)

    # 合并保存指标结果，便于报告与复核
    result = pd.concat(
        [df[["Close"]], rsi14, macd_df.add_prefix("MACD_"),
         boll.add_prefix("BOLL_")], axis=1)
    result.to_csv(os.path.join(OUT_DIR, "indicators_result.csv"),
                  encoding="utf-8")

    print("指标最新 5 日数值：")
    print(result.tail().round(3).to_string())

    plot_bollinger(df, boll)
    plot_rsi(df, rsi14)
    plot_macd(df, macd_df)
    print("\nRSI / MACD / 布林带 计算与绘图完成。")


if __name__ == "__main__":
    main()
