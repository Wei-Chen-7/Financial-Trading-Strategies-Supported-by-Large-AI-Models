# -*- coding: utf-8 -*-
"""
01_data_diagnosis.py  ——  TASK2 第 1 问：数据基础诊断分析
===========================================================
1) 加载已存储的股价数据
2) 缺失值检查（数量、占比、分布位置）
3) 描述性统计量（count/mean/std/min/分位数/max、偏度、峰度等）
4) 输出诊断结论文本 + 数据概览图（图1）
"""

import os
import numpy as np
import pandas as pd

from plot_style import plt, savefig

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "AAPL_stock_data.csv")
OUT_DIR = os.path.join(HERE, "..", "outputs")
os.makedirs(OUT_DIR, exist_ok=True)


def load_data():
    df = pd.read_csv(CSV_PATH, parse_dates=["Date"], index_col="Date")
    return df


def missing_report(df):
    n = len(df)
    miss = df.isna().sum()
    ratio = (miss / n * 100).round(2)
    rep = pd.DataFrame({"缺失数量": miss, "缺失占比(%)": ratio})
    return rep


def describe_report(df):
    desc = df.describe().T  # count/mean/std/min/25%/50%/75%/max
    desc["偏度skew"] = df.skew()
    desc["峰度kurt"] = df.kurt()
    return desc.round(2)


def make_overview_figure(df):
    """图1：价格走势 + 成交量 + 日收益率分布，兼顾缺失值标注。"""
    close = df["Close"]
    ret = close.pct_change()

    fig, axes = plt.subplots(3, 1, figsize=(10, 9),
                             gridspec_kw={"height_ratios": [2.2, 1, 1.2]})

    # (a) 收盘价
    ax0 = axes[0]
    ax0.plot(df.index, close, color="#1f77b4", lw=1.2, label="收盘价 Close")
    # 标注收盘价缺失位置
    miss_close = close[close.isna()]
    for d in miss_close.index:
        ax0.axvline(d, color="#d62728", ls="--", lw=0.8, alpha=0.7)
    ax0.set_title("图1(a)  AAPL 收盘价走势（红色虚线为收盘价缺失日）")
    ax0.set_ylabel("价格 (美元)")
    ax0.legend(loc="upper left")

    # (b) 成交量
    ax1 = axes[1]
    ax1.bar(df.index, df["Volume"] / 1e6, color="#7f7f7f", width=1.0)
    ax1.set_title("图1(b)  成交量（百万股）")
    ax1.set_ylabel("成交量(百万)")

    # (c) 日收益率分布
    ax2 = axes[2]
    ax2.hist(ret.dropna(), bins=50, color="#2ca02c", alpha=0.8)
    ax2.axvline(ret.mean(), color="#d62728", ls="--",
                label=f"均值={ret.mean():.4f}")
    ax2.set_title("图1(c)  日收益率分布直方图")
    ax2.set_xlabel("日收益率")
    ax2.set_ylabel("频数")
    ax2.legend(loc="upper right")

    fig.tight_layout()
    return savefig(fig, "fig1_data_overview.png")


def main():
    df = load_data()
    print("=" * 60)
    print(f"数据形状：{df.shape[0]} 行 × {df.shape[1]} 列")
    print(f"时间跨度：{df.index.min().date()} ~ {df.index.max().date()}")
    print(f"数据类型：\n{df.dtypes}")

    print("\n" + "=" * 60)
    print("【一】缺失值检查")
    rep = missing_report(df)
    print(rep.to_string())
    print(f"\n含缺失值的行数：{int(df.isna().any(axis=1).sum())}")

    print("\n" + "=" * 60)
    print("【二】描述性统计量")
    desc = describe_report(df)
    print(desc.to_string())

    # 保存文本报表，供报告引用
    with open(os.path.join(OUT_DIR, "diagnosis_missing.txt"), "w",
              encoding="utf-8") as f:
        f.write(rep.to_string())
    with open(os.path.join(OUT_DIR, "diagnosis_describe.txt"), "w",
              encoding="utf-8") as f:
        f.write(desc.to_string())

    make_overview_figure(df)
    print("\n诊断完成。")


if __name__ == "__main__":
    main()
