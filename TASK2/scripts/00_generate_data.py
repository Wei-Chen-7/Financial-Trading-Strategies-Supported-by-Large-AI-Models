# -*- coding: utf-8 -*-
"""
00_generate_data.py
====================
生成（或下载）并"存储"股价数据，作为 TASK1「量化交易数据引擎」的产出，
供 TASK2 后续的数据诊断与指标构造使用。

优先尝试联网下载 AAPL（苹果公司）真实日线数据；若运行环境网络策略禁止访问
行情站点（本次工作坊的云端环境即是如此），则自动回退到一份经过参数标定、
统计特征逼真的合成日线数据（几何布朗运动 + 真实波动率 + 成交量模型）。

无论使用哪种数据源，最终都会把标准 OHLCV 数据存储为 CSV：
    TASK2/data/AAPL_stock_data.csv
为使 TASK2 第 1 问「缺失值检查」具有实际意义，脚本会在成交量与收盘价中
人为注入少量缺失值（模拟真实行情数据常见的停牌 / 采集丢失）。
"""

import os
import numpy as np
import pandas as pd

# ------------------------------------------------------------------ 路径配置
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)
CSV_PATH = os.path.join(DATA_DIR, "AAPL_stock_data.csv")

TICKER = "AAPL"
START = "2022-07-01"
END = "2024-12-31"
SEED = 20240703


def try_download_real():
    """尝试用 yfinance 下载真实数据；失败返回 None。"""
    try:
        import yfinance as yf
        df = yf.download(TICKER, start=START, end=END, progress=False,
                         auto_adjust=False)
        if df is None or len(df) == 0:
            return None
        # 处理 yfinance 可能返回的多层列索引
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.rename(columns=str)
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index.name = "Date"
        return df
    except Exception as exc:  # 网络被拦截 / 未安装等
        print(f"[info] 真实数据下载失败，回退到合成数据：{exc!r}"[:160])
        return None


def generate_synthetic():
    """生成逼真的合成日线 OHLCV 数据。"""
    rng = np.random.default_rng(SEED)

    # 仅保留交易日（周一至周五）
    dates = pd.bdate_range(start=START, end=END)
    n = len(dates)

    # --- 收盘价：带漂移的几何布朗运动 (GBM) ---
    s0 = 150.0                       # 期初价格，贴近 AAPL 量级
    mu = 0.18 / 252                  # 年化漂移 ~18%，折算到日
    sigma = 0.22 / np.sqrt(252)      # 年化波动 ~22%，折算到日
    shocks = rng.normal(mu - 0.5 * sigma ** 2, sigma, size=n)
    # 叠加一段温和的均值回复波段，使走势更像真实行情
    wave = 0.03 * np.sin(np.linspace(0, 6 * np.pi, n))
    log_price = np.log(s0) + np.cumsum(shocks) + wave
    close = np.exp(log_price)

    # --- 由收盘价反推 开/高/低 ---
    prev_close = np.concatenate([[s0], close[:-1]])
    gap = rng.normal(0, 0.004, size=n)           # 隔夜跳空
    open_ = prev_close * (1 + gap)
    intraday_rng = np.abs(rng.normal(0.012, 0.006, size=n))  # 日内振幅
    high = np.maximum(open_, close) * (1 + intraday_rng)
    low = np.minimum(open_, close) * (1 - intraday_rng)

    # --- 成交量：与当日绝对涨跌幅正相关 + 随机噪声 ---
    ret_abs = np.abs(np.concatenate([[0], np.diff(np.log(close))]))
    base_vol = 5.5e7
    volume = base_vol * (1 + 8 * ret_abs) * rng.lognormal(0, 0.25, size=n)
    volume = volume.round(-2)  # 取整到百股

    df = pd.DataFrame(
        {
            "Open": open_.round(2),
            "High": high.round(2),
            "Low": low.round(2),
            "Close": close.round(2),
            "Volume": volume.astype("int64"),
        },
        index=dates,
    )
    df.index.name = "Date"
    return df


def inject_missing(df, seed=SEED):
    """人为注入少量缺失值，使数据诊断环节更贴近真实场景。"""
    rng = np.random.default_rng(seed + 1)
    df = df.astype({"Volume": "float64"})  # 允许 NaN
    n = len(df)
    # 收盘价缺失 3 个，成交量缺失 5 个（互不完全重叠）
    close_idx = rng.choice(n, size=3, replace=False)
    vol_idx = rng.choice(n, size=5, replace=False)
    df.iloc[close_idx, df.columns.get_loc("Close")] = np.nan
    df.iloc[vol_idx, df.columns.get_loc("Volume")] = np.nan
    return df


def main():
    df = try_download_real()
    source = "real (yfinance)"
    if df is None:
        df = generate_synthetic()
        source = "synthetic (GBM stand-in for TASK1 output)"

    df = inject_missing(df)
    df.to_csv(CSV_PATH, encoding="utf-8")

    print(f"数据来源 : {source}")
    print(f"股票代码 : {TICKER}")
    print(f"样本区间 : {df.index.min().date()} ~ {df.index.max().date()}")
    print(f"样本数量 : {len(df)} 个交易日")
    print(f"已存储至 : {os.path.normpath(CSV_PATH)}")
    print("\n前 5 行预览：")
    print(df.head())


if __name__ == "__main__":
    main()
