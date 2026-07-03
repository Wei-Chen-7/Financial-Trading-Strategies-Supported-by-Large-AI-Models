#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK1 量化交易初体验：从零搭建数据引擎
=========================================

一个最小可用的量化数据引擎，实现以下功能：
    1) 通过 Tushare Pro 接口获取沪深股市中某只股票过去一年的每日交易数据；
    2) 绘制每日收盘价曲线图；
    3) 将行情数据保存为 CSV 文件，供后续任务使用。

使用方法
--------
1. 在 https://www.tushare.pro/ 注册账号，进入「个人主页 -> 接口TOKEN」复制你的 token。
2. 通过环境变量提供 token（推荐，避免把密钥写进代码）：

       export TUSHARE_TOKEN="你的token"
       python data_engine.py --code 000001.SZ

   或在命令行直接传入：

       python data_engine.py --token 你的token --code 600519.SH

3. 若暂时没有 token，可用演示模式生成一份合成数据，验证画图与保存流程：

       python data_engine.py --demo

生成的文件默认位于 ./output/ 目录下。
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta

import matplotlib

# 使用非交互式后端，保证在无显示器的服务器 / CI 环境也能出图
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
    # 正确显示负号
    plt.rcParams["axes.unicode_minus"] = False


_setup_chinese_font()


class QuantDataEngine:
    """一个简单的量化数据引擎，负责数据获取、可视化与持久化。"""

    def __init__(self, token: str | None = None, out_dir: str = "output"):
        self.token = token or os.environ.get("TUSHARE_TOKEN")
        self.out_dir = out_dir
        os.makedirs(self.out_dir, exist_ok=True)
        self._pro = None  # 延迟初始化 tushare pro 接口

    # ------------------------------------------------------------------ #
    # 1) 数据获取
    # ------------------------------------------------------------------ #
    def fetch_daily(
        self,
        ts_code: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        """
        获取某只股票在指定区间的每日行情。

        参数
        ----
        ts_code : str
            Tushare 股票代码，形如 '000001.SZ'（平安银行）、'600519.SH'（贵州茅台）。
        start_date, end_date : str, 可选
            格式 'YYYYMMDD'。默认取「今天往前一年」到「今天」。

        返回
        ----
        pandas.DataFrame，按交易日升序排列，包含 open/high/low/close/vol 等字段。
        """
        if end_date is None:
            end_date = datetime.today().strftime("%Y%m%d")
        if start_date is None:
            start_date = (datetime.today() - timedelta(days=365)).strftime("%Y%m%d")

        pro = self._get_pro()
        # daily 接口返回不复权行情
        df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if df is None or df.empty:
            raise RuntimeError(
                f"未获取到 {ts_code} 在 {start_date}~{end_date} 的数据，"
                "请检查股票代码、token 权限或日期区间。"
            )

        # tushare 返回的是按日期倒序，转成升序并把 trade_date 变为 datetime
        df = df.sort_values("trade_date").reset_index(drop=True)
        df["trade_date"] = pd.to_datetime(df["trade_date"], format="%Y%m%d")
        return df

    def _get_pro(self):
        if self._pro is not None:
            return self._pro
        if not self.token:
            raise RuntimeError(
                "缺少 Tushare token。请通过环境变量 TUSHARE_TOKEN 或 --token 参数提供，"
                "或使用 --demo 运行演示模式。"
            )
        import tushare as ts

        ts.set_token(self.token)
        self._pro = ts.pro_api()
        return self._pro

    # ------------------------------------------------------------------ #
    # 演示模式：无 token 时用几何布朗运动生成一份合成行情
    # ------------------------------------------------------------------ #
    def generate_demo(self, ts_code: str = "DEMO.SZ", days: int = 244) -> pd.DataFrame:
        """在没有 token 时生成一份逼真的合成日线数据，用于验证画图与保存流程。"""
        rng = np.random.default_rng(42)
        # 只取工作日近似交易日
        dates = pd.bdate_range(end=datetime.today(), periods=days)
        # 几何布朗运动模拟收盘价
        mu, sigma, s0 = 0.0004, 0.018, 12.0
        shocks = rng.normal(mu, sigma, size=len(dates))
        close = s0 * np.exp(np.cumsum(shocks))
        open_ = close * (1 + rng.normal(0, 0.005, size=len(dates)))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.006, len(dates))))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.006, len(dates))))
        vol = rng.integers(5_000_00, 5_000_000, size=len(dates))
        df = pd.DataFrame(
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
        return df

    # ------------------------------------------------------------------ #
    # 2) 绘制收盘价曲线
    # ------------------------------------------------------------------ #
    def plot_close(self, df: pd.DataFrame, ts_code: str, save_path: str | None = None) -> str:
        """绘制每日收盘价曲线并保存为 PNG，返回图片路径。"""
        if save_path is None:
            save_path = os.path.join(self.out_dir, f"{ts_code}_close.png")

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(df["trade_date"], df["close"], color="#c0392b", linewidth=1.5, label="收盘价")

        # 叠加 20 日均线，便于观察趋势
        if len(df) >= 20:
            ma20 = df["close"].rolling(20).mean()
            ax.plot(df["trade_date"], ma20, color="#2980b9", linewidth=1.2,
                    linestyle="--", label="20日均线")

        ax.set_title(f"图1  {ts_code} 近一年每日收盘价走势", fontsize=15, fontweight="bold")
        ax.set_xlabel("交易日期")
        ax.set_ylabel("收盘价（元）")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(loc="best")
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(save_path, dpi=150)
        plt.close(fig)
        return save_path

    # ------------------------------------------------------------------ #
    # 3) 保存 CSV
    # ------------------------------------------------------------------ #
    def save_csv(self, df: pd.DataFrame, ts_code: str, save_path: str | None = None) -> str:
        """把行情数据保存成 CSV，返回文件路径。"""
        if save_path is None:
            save_path = os.path.join(self.out_dir, f"{ts_code}_daily.csv")
        # utf-8-sig 便于 Excel 正确识别中文与列名
        df.to_csv(save_path, index=False, encoding="utf-8-sig")
        return save_path


# --------------------------------------------------------------------------- #
# 命令行入口
# --------------------------------------------------------------------------- #
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="TASK1 量化交易数据引擎：拉取日线 -> 画收盘价曲线 -> 存 CSV"
    )
    p.add_argument("--code", default="000001.SZ",
                   help="股票代码，例如 000001.SZ（平安银行）、600519.SH（贵州茅台）")
    p.add_argument("--token", default=None, help="Tushare token（也可用环境变量 TUSHARE_TOKEN）")
    p.add_argument("--start", default=None, help="开始日期 YYYYMMDD，默认一年前")
    p.add_argument("--end", default=None, help="结束日期 YYYYMMDD，默认今天")
    p.add_argument("--out", default="output", help="输出目录，默认 ./output")
    p.add_argument("--demo", action="store_true",
                   help="演示模式：无需 token，用合成数据跑通全流程")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    engine = QuantDataEngine(token=args.token, out_dir=args.out)

    if args.demo:
        code = "DEMO.SZ"
        print("[演示模式] 未使用真实行情，正在生成合成数据 ...")
        df = engine.generate_demo(ts_code=code)
    else:
        code = args.code
        print(f"正在通过 Tushare 获取 {code} 的日线数据 ...")
        try:
            df = engine.fetch_daily(code, start_date=args.start, end_date=args.end)
        except Exception as e:  # noqa: BLE001
            print(f"[错误] {e}", file=sys.stderr)
            print("提示：可先用 `python data_engine.py --demo` 验证画图与保存流程。",
                  file=sys.stderr)
            return 1

    print(f"共获取 {len(df)} 个交易日的数据，区间 "
          f"{df['trade_date'].min().date()} ~ {df['trade_date'].max().date()}")

    csv_path = engine.save_csv(df, code)
    png_path = engine.plot_close(df, code)

    print(f"[完成] CSV 已保存：{csv_path}")
    print(f"[完成] 收盘价曲线已保存：{png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
