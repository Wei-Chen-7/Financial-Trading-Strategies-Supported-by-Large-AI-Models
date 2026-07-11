# -*- coding: utf-8 -*-
"""
indicators.py
=============
交易技术指标的纯函数实现，供 TASK2 各脚本复用。

包含：
    - rsi()            相对强弱指标 (Relative Strength Index)
    - macd()           指数平滑异同移动平均线 (MACD)
    - bollinger_bands()布林带 (Bollinger Bands)
    - kdj()            随机指标 (KDJ，扩展指标)

所有函数输入为 pandas.Series / DataFrame，输出为 Series / DataFrame，
不修改原始数据，便于组合调用。
"""

import numpy as np
import pandas as pd


# --------------------------------------------------------------------- RSI
def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """相对强弱指标 RSI。

    计算步骤：
      1. 计算相邻收盘价的变化 delta = close_t - close_{t-1}
      2. 涨幅 gain = max(delta, 0)，跌幅 loss = max(-delta, 0)
      3. 用 Wilder 平滑（等价于 alpha = 1/period 的指数移动平均）
         分别求平均涨幅 avg_gain、平均跌幅 avg_loss
      4. 相对强度 RS = avg_gain / avg_loss
      5. RSI = 100 - 100 / (1 + RS)，取值范围 [0, 100]
    """
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    # Wilder 平滑：首值用简单均值，其后递归平滑
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss
    out = 100 - 100 / (1 + rs)
    # 当平均跌幅为 0（连续上涨）时，RSI 定义为 100
    out = out.where(avg_loss != 0, 100.0)
    return out.rename(f"RSI{period}")


# -------------------------------------------------------------------- MACD
def macd(close: pd.Series, fast: int = 12, slow: int = 26,
         signal: int = 9) -> pd.DataFrame:
    """指数平滑异同移动平均线 MACD。

    计算步骤：
      1. 快线 EMA_fast  = 收盘价的 12 日指数移动平均
      2. 慢线 EMA_slow  = 收盘价的 26 日指数移动平均
      3. DIF (MACD 线)  = EMA_fast - EMA_slow
      4. DEA (信号线)   = DIF 的 9 日指数移动平均
      5. 柱状图 MACD    = 2 * (DIF - DEA)   （常见画法乘以 2 放大视觉）
    返回含 DIF / DEA / HIST 三列的 DataFrame。
    """
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=signal, adjust=False).mean()
    hist = 2 * (dif - dea)
    return pd.DataFrame({"DIF": dif, "DEA": dea, "HIST": hist})


# -------------------------------------------------------- Bollinger Bands
def bollinger_bands(close: pd.Series, period: int = 20,
                    num_std: float = 2.0) -> pd.DataFrame:
    """布林带 Bollinger Bands。

    计算步骤：
      1. 中轨 MB = 收盘价的 20 日简单移动平均 (SMA)
      2. 标准差 SD = 收盘价 20 日滚动样本标准差
      3. 上轨 UP = MB + k * SD  （k 一般取 2）
      4. 下轨 DN = MB - k * SD
      5. 带宽 Bandwidth = (UP - DN) / MB，衡量波动率高低
    返回含 MB / UP / DN / BW 四列的 DataFrame。
    """
    mb = close.rolling(window=period).mean()
    sd = close.rolling(window=period).std(ddof=0)
    up = mb + num_std * sd
    dn = mb - num_std * sd
    bw = (up - dn) / mb
    return pd.DataFrame({"MB": mb, "UP": up, "DN": dn, "BW": bw})


# --------------------------------------------------------------------- KDJ
def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
        n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
    """随机指标 KDJ（扩展指标）。

    计算步骤：
      1. 未成熟随机值
         RSV = (Close - Ln) / (Hn - Ln) * 100
         其中 Hn、Ln 为最近 n 日（默认 9）的最高价、最低价
      2. K = RSV 的 m1 日移动平均（用 alpha=1/m1 的平滑，初值 50）
      3. D = K   的 m2 日移动平均（用 alpha=1/m2 的平滑，初值 50）
      4. J = 3K - 2D，对超买超卖更敏感
    返回含 K / D / J 三列的 DataFrame。
    """
    ln = low.rolling(window=n).min()
    hn = high.rolling(window=n).max()
    rsv = (close - ln) / (hn - ln) * 100
    rsv = rsv.fillna(50.0)  # 前 n-1 日无法计算，用中性值 50 填充

    k = rsv.ewm(alpha=1 / m1, adjust=False).mean()
    d = k.ewm(alpha=1 / m2, adjust=False).mean()
    j = 3 * k - 2 * d
    return pd.DataFrame({"K": k, "D": d, "J": j})
