# -*- coding: utf-8 -*-
"""
03_extra_indicator_kdj.py  ——  TASK2 第 4 问：扩展指标 KDJ 随机指标
====================================================================
选取 KDJ（随机指标, Stochastic Oscillator 的变体）作为扩展指标：
1) 加载已存储的股价数据
2) 计算 KDJ（K、D、J 三线）
3) 绘制可视化图形（图5 KDJ）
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
    df = pd.read_csv(CSV_PATH, parse_dates=["Date"], index_col="Date")
    df[["Open", "High", "Low", "Close"]] = df[["Open", "High", "Low", "Close"]].ffill()
    return df


def plot_kdj(df, kdj_df):
    fig, (ax0, ax1) = plt.subplots(
        2, 1, figsize=(11, 6.5), sharex=True,
        gridspec_kw={"height_ratios": [2, 1.5]})

    ax0.plot(df.index, df["Close"], color="#333333", lw=1.1, label="收盘价")
    ax0.set_title("图5  KDJ 随机指标 (9,3,3)")
    ax0.set_ylabel("价格 (美元)")
    ax0.legend(loc="upper left", fontsize=9)

    ax1.plot(kdj_df.index, kdj_df["K"], color="#1f77b4", lw=1.0, label="K 线")
    ax1.plot(kdj_df.index, kdj_df["D"], color="#ff7f0e", lw=1.0, label="D 线")
    ax1.plot(kdj_df.index, kdj_df["J"], color="#9467bd", lw=0.9, alpha=0.8, label="J 线")
    ax1.axhline(80, color="#d62728", ls="--", lw=0.9, label="超买线 80")
    ax1.axhline(20, color="#2ca02c", ls="--", lw=0.9, label="超卖线 20")
    ax1.axhline(50, color="#7f7f7f", ls=":", lw=0.8)
    ax1.set_ylim(-20, 120)
    ax1.set_ylabel("KDJ")
    ax1.legend(loc="upper left", ncol=3, fontsize=8)

    fig.tight_layout()
    return savefig(fig, "fig5_kdj.png")


def main():
    df = load_clean()
    kdj_df = ind.kdj(df["High"], df["Low"], df["Close"], n=9, m1=3, m2=3)

    out = pd.concat([df[["Close"]], kdj_df], axis=1)
    out.to_csv(os.path.join(OUT_DIR, "kdj_result.csv"), encoding="utf-8")

    print("KDJ 最新 5 日数值：")
    print(out.tail().round(3).to_string())

    plot_kdj(df, kdj_df)
    print("\nKDJ 计算与绘图完成。")


if __name__ == "__main__":
    main()
