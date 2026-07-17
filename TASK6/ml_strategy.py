#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK6 智能决策者：用机器学习定制专属策略
==========================================

用机器学习对股票「下一季度收益率」做横截面预测排序，并据此构建交易策略：
每个季度买入模型预测收益最好的 30 只股票（等权持有一个季度），
与「整个市场平均收益率」（等权持有全部股票）做对比回测。

流程对应任务的 6 个编程小问：
    1) 加载存储的模型样本            -> load_samples()
    2) 衍生模型自变量、设计应变量指标   -> build_features() / build_label()
    3) 划分训练集/测试集、构建并训练模型 -> time_split() / train_model()
    4) 基于模型建立策略、算每季度收益率  -> backtest()
    5) 回测策略、算核心指标、画图        -> metrics() / plot_*()
    6) 对比决策树、随机森林等模型效果    -> compare_models()

数据说明
--------
真实场景下，「模型样本」通常是一张多股票、多季度的面板数据（每行 = 某股票某季度
的因子快照 + 未来一个季度的收益率）。本脚本优先从 CSV 加载这样的样本
（--samples 指定路径）；若没有样本，则用 --demo 生成一份带有真实因子结构的
合成面板数据，保证整条机器学习流水线可以在无外网、无 token 的环境下端到端跑通。

使用方法
--------
    # 无数据时：生成合成样本并跑通完整流程（随机森林）
    python ml_strategy.py --demo

    # 指定模型：决策树 / 随机森林 / 线性回归
    python ml_strategy.py --demo --model rf
    python ml_strategy.py --demo --model dt
    python ml_strategy.py --demo --model linear

    # 对比多种模型
    python ml_strategy.py --demo --compare

    # 从已有样本 CSV 加载（列见 REQUIRED_COLS）
    python ml_strategy.py --samples output/samples.csv --compare
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field

import matplotlib

# 非交互式后端，保证无显示器的服务器 / CI 环境也能出图
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor


# --------------------------------------------------------------------------- #
# 中文字体：优先使用系统里存在的中文字体，避免图中中文变成方框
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


# 模型样本必须包含的列（因子快照 + 未来一季度收益率标签）
FEATURE_COLS = ["mom", "reversal", "size", "value", "bm", "volatility", "turnover"]
LABEL_COL = "fwd_ret"
REQUIRED_COLS = ["quarter", "stock_code"] + FEATURE_COLS + [LABEL_COL]


# --------------------------------------------------------------------------- #
# 合成面板数据：带真实因子结构，保证模型能学到、策略能跑出超额收益
# --------------------------------------------------------------------------- #
def generate_synthetic_panel(
    n_stocks: int = 120,
    n_quarters: int = 44,
    seed: int = 42,
) -> pd.DataFrame:
    """
    生成一份多股票、多季度的合成面板数据。

    因子（自变量）与「下一季度收益率」（应变量）之间存在真实但含噪的线性关系：
        fwd_ret = 市场收益 + Σ βk · 因子k + 个股噪声
    因此机器学习模型可以从因子中学到排序信号，策略选出的股票能跑赢市场平均。

    返回的 DataFrame 每一行 = 某股票某季度的「因子快照 + 未来一季度收益率」。
    """
    rng = np.random.default_rng(seed)

    # 季度标签，例如 2014Q1, 2014Q2, ...
    start_year = 2026 - (n_quarters // 4) - 1
    periods = pd.period_range(start=f"{start_year}Q1", periods=n_quarters, freq="Q")
    codes = [f"STK{i:03d}" for i in range(1, n_stocks + 1)]

    # 每只股票的「因子暴露」有一定持续性：用带均值回复的随机游走生成
    # 因子真实定价系数（β_k），正号=因子越大未来收益越高
    true_beta = {
        "mom": 0.9,        # 动量：过去强势 -> 未来偏强
        "reversal": -0.6,  # 短期反转：上季度涨太多 -> 未来回吐
        "size": -0.5,      # 规模：小盘略有超额（size 已取负向标准化）
        "value": 0.7,      # 价值（盈利收益率 1/PE）：便宜 -> 未来偏强
        "bm": 0.5,         # 账面市值比：便宜 -> 未来偏强
        "volatility": -0.4,  # 波动率：高波动 -> 未来偏弱（低波异象）
        "turnover": -0.3,  # 换手率：过热 -> 未来偏弱
    }
    alpha_scale = 0.012   # 因子信号对季度收益的整体贡献强度
    noise_sigma = 0.10    # 个股特质波动（噪声），使问题有难度

    # 初始化每只股票的潜在因子状态（标准正态）
    state = {k: rng.normal(0, 1, n_stocks) for k in FEATURE_COLS}
    rho = 0.75  # 因子的季度自相关（持续性）

    rows = []
    for t in range(n_quarters):
        # 因子状态做均值回复的更新
        for k in FEATURE_COLS:
            state[k] = rho * state[k] + np.sqrt(1 - rho ** 2) * rng.normal(0, 1, n_stocks)

        # 横截面标准化，得到当季因子值
        factors = {k: (state[k] - state[k].mean()) / (state[k].std() + 1e-9)
                   for k in FEATURE_COLS}

        # 该季度的「真实 alpha 信号」（未来收益中可被因子解释的部分）
        signal = np.zeros(n_stocks)
        for k in FEATURE_COLS:
            signal += true_beta[k] * factors[k]
        signal *= alpha_scale

        # 下一季度的市场收益（共同项）与个股噪声
        market_ret = rng.normal(0.02, 0.08)          # 季度市场收益 均值2% 波动8%
        idio = rng.normal(0, noise_sigma, n_stocks)  # 个股特质收益
        fwd_ret = market_ret + signal + idio

        # 由标准化因子反推一些「像财务数据」的原始量，便于展示可解释性
        pe = np.clip(30 * np.exp(-0.4 * factors["value"]), 3, 200)
        pb = np.clip(4 * np.exp(-0.4 * factors["bm"]), 0.3, 30)
        total_mv = np.exp(11 + 1.2 * (-factors["size"]))   # size 已负向，反推市值
        turnover_rate = np.clip(2.0 * np.exp(0.5 * factors["turnover"]), 0.05, 40)

        for i in range(n_stocks):
            rows.append({
                "quarter": str(periods[t]),
                "stock_code": codes[i],
                # 原始「财务/行情」列（供展示与自定义衍生）
                "pe": round(float(pe[i]), 2),
                "pb": round(float(pb[i]), 3),
                "total_mv": round(float(total_mv[i]), 2),
                "turnover_rate": round(float(turnover_rate[i]), 3),
                # 直接给出标准化因子（自变量）
                "mom": round(float(factors["mom"][i]), 4),
                "reversal": round(float(factors["reversal"][i]), 4),
                "size": round(float(factors["size"][i]), 4),
                "value": round(float(factors["value"][i]), 4),
                "bm": round(float(factors["bm"][i]), 4),
                "volatility": round(float(factors["volatility"][i]), 4),
                "turnover": round(float(factors["turnover"][i]), 4),
                # 应变量：未来一个季度的收益率
                "fwd_ret": round(float(fwd_ret[i]), 5),
            })

    df = pd.DataFrame(rows)
    # 最后一个季度的「未来收益」在现实中不可知，这里保留（合成可知），
    # 但回测时会自然地把每个季度当作可交易季度处理。
    return df


@dataclass
class BacktestResult:
    """一次回测的结果容器。"""
    model_name: str
    quarters: list                         # 测试集季度标签
    strat_ret: np.ndarray                  # 策略每季度收益率
    market_ret: np.ndarray                 # 市场（等权全体）每季度收益率
    metrics: dict = field(default_factory=dict)
    feature_importance: dict | None = None
    rank_ic: float = float("nan")


class MLTradingStrategy:
    """机器学习选股策略：预测下一季度收益率 -> 每季度买入 Top-N。"""

    def __init__(self, top_n: int = 30, out_dir: str = "output"):
        self.top_n = top_n
        self.out_dir = out_dir
        os.makedirs(self.out_dir, exist_ok=True)
        self.df: pd.DataFrame | None = None

    # ------------------------------------------------------------------ #
    # 1) 加载存储的模型样本
    # ------------------------------------------------------------------ #
    def load_samples(self, path: str | None = None, demo: bool = False) -> pd.DataFrame:
        """从 CSV 加载模型样本；若 demo=True 或文件不存在，则生成合成样本。"""
        if not demo and path and os.path.exists(path):
            df = pd.read_csv(path)
            missing = [c for c in REQUIRED_COLS if c not in df.columns]
            if missing:
                raise ValueError(
                    f"样本缺少必要列：{missing}\n需要的列为：{REQUIRED_COLS}")
            print(f"[加载] 从 {path} 读取样本，共 {len(df)} 行。")
        else:
            df = generate_synthetic_panel()
            print(f"[演示] 已生成合成面板样本，共 {len(df)} 行 "
                  f"（{df['stock_code'].nunique()} 只股票 × "
                  f"{df['quarter'].nunique()} 个季度）。")
        df = df.sort_values(["quarter", "stock_code"]).reset_index(drop=True)
        self.df = df
        return df

    # ------------------------------------------------------------------ #
    # 2) 衍生自变量（因子） / 设计应变量（标签）
    # ------------------------------------------------------------------ #
    @staticmethod
    def build_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        衍生 / 校验模型自变量。

        若样本里已带标准化因子列，直接使用；否则从原始财务行情列衍生：
            value = 1/pe（盈利收益率）、bm = 1/pb（账面市值比）、
            size = -log(total_mv)（小盘为正）、turnover = log(turnover_rate) 等，
        再做横截面标准化（z-score）。
        """
        df = df.copy()
        need_derive = any(c not in df.columns for c in FEATURE_COLS)
        if need_derive:
            df["value"] = 1.0 / df["pe"]
            df["bm"] = 1.0 / df["pb"]
            df["size"] = -np.log(df["total_mv"])
            df["turnover"] = np.log(df["turnover_rate"] + 1e-6)
            # mom / reversal / volatility 若无法从现有列得到，则置 0（占位）
            for c in ["mom", "reversal", "volatility"]:
                if c not in df.columns:
                    df[c] = 0.0
            # 逐季度横截面标准化
            for c in FEATURE_COLS:
                g = df.groupby("quarter")[c]
                df[c] = (df[c] - g.transform("mean")) / (g.transform("std") + 1e-9)
        return df

    @staticmethod
    def build_label(df: pd.DataFrame) -> pd.DataFrame:
        """
        设计应变量（预测目标）。

        本任务预测「下一季度收益率」fwd_ret，用于横截面排序选股。
        这里额外给出该季度收益率的横截面分位排名 fwd_rank（0~1），
        方便把回归问题理解为「排序问题」。
        """
        df = df.copy()
        df["fwd_rank"] = df.groupby("quarter")[LABEL_COL].rank(pct=True)
        return df

    # ------------------------------------------------------------------ #
    # 3) 划分训练集 / 测试集
    # ------------------------------------------------------------------ #
    @staticmethod
    def time_split(df: pd.DataFrame, train_ratio: float = 0.6):
        """
        按时间先后切分训练集 / 测试集（避免未来信息泄露）。
        前 train_ratio 的季度用于训练，其余用于样本外回测。
        """
        quarters = sorted(df["quarter"].unique())
        n_train = max(1, int(len(quarters) * train_ratio))
        train_qs = set(quarters[:n_train])
        test_qs = quarters[n_train:]
        train = df[df["quarter"].isin(train_qs)].copy()
        test = df[df["quarter"].isin(test_qs)].copy()
        return train, test, sorted(train_qs), test_qs

    # ------------------------------------------------------------------ #
    # 构建并训练模型
    # ------------------------------------------------------------------ #
    @staticmethod
    def make_model(kind: str):
        """按名称构建 sklearn 回归模型。"""
        kind = kind.lower()
        if kind in ("rf", "randomforest", "random_forest"):
            return RandomForestRegressor(
                n_estimators=300, max_depth=6, min_samples_leaf=50,
                max_features="sqrt", random_state=42, n_jobs=-1), "随机森林"
        if kind in ("dt", "tree", "decisiontree", "decision_tree"):
            return DecisionTreeRegressor(
                max_depth=5, min_samples_leaf=80, random_state=42), "决策树"
        if kind in ("linear", "ols", "lr"):
            return LinearRegression(), "线性回归"
        raise ValueError(f"未知模型类型：{kind}")

    def train_model(self, train: pd.DataFrame, kind: str = "rf"):
        """在训练集上拟合模型。"""
        model, name = self.make_model(kind)
        X = train[FEATURE_COLS].values
        y = train[LABEL_COL].values
        model.fit(X, y)
        return model, name

    # ------------------------------------------------------------------ #
    # 4) + 5) 基于模型建立策略、逐季度回测、算指标
    # ------------------------------------------------------------------ #
    def backtest(self, model, model_name: str, test: pd.DataFrame) -> BacktestResult:
        """
        对测试集逐季度回测：
            每季度用模型预测全体股票的下一季度收益率，选预测最高的 top_n 只，
            等权买入，持有一个季度；用这些股票「真实的」fwd_ret 均值作为策略当季收益。
            市场基准 = 当季全体股票 fwd_ret 的等权平均。
        """
        quarters = sorted(test["quarter"].unique())
        strat_ret, market_ret = [], []
        ic_list = []

        for q in quarters:
            cur = test[test["quarter"] == q]
            X = cur[FEATURE_COLS].values
            pred = model.predict(X)
            actual = cur[LABEL_COL].values

            # 排序 IC：预测值与真实收益的秩相关，衡量选股方向是否正确
            if len(cur) > 3 and np.std(pred) > 1e-12:
                ic = pd.Series(pred).corr(pd.Series(actual), method="spearman")
                ic_list.append(ic)

            # 选预测收益最高的 top_n 只，等权
            k = min(self.top_n, len(cur))
            top_idx = np.argsort(pred)[::-1][:k]
            strat_ret.append(float(np.mean(actual[top_idx])))
            market_ret.append(float(np.mean(actual)))

        strat_ret = np.asarray(strat_ret)
        market_ret = np.asarray(market_ret)

        res = BacktestResult(
            model_name=model_name, quarters=quarters,
            strat_ret=strat_ret, market_ret=market_ret,
            rank_ic=float(np.nanmean(ic_list)) if ic_list else float("nan"),
        )
        res.metrics = self.metrics(strat_ret, market_ret)

        # 特征重要性（树模型有 feature_importances_，线性模型用系数绝对值）
        if hasattr(model, "feature_importances_"):
            imp = model.feature_importances_
            res.feature_importance = dict(zip(FEATURE_COLS, imp))
        elif hasattr(model, "coef_"):
            coef = np.abs(model.coef_)
            coef = coef / (coef.sum() + 1e-12)
            res.feature_importance = dict(zip(FEATURE_COLS, coef))
        return res

    def backtest_long_short(self, model, model_name: str,
                            test: pd.DataFrame) -> BacktestResult:
        """
        附加题：基于同一模型设计「多空对冲」策略。
            每季度买入预测最高的 top_n 只（多头），同时卖空预测最低的 top_n 只（空头），
            策略收益 = 多头收益 - 空头收益（市场中性，剥离市场涨跌影响）。
        """
        quarters = sorted(test["quarter"].unique())
        strat_ret, market_ret = [], []
        for q in quarters:
            cur = test[test["quarter"] == q]
            pred = model.predict(cur[FEATURE_COLS].values)
            actual = cur[LABEL_COL].values
            k = min(self.top_n, len(cur) // 2)
            order = np.argsort(pred)[::-1]
            long_ret = float(np.mean(actual[order[:k]]))
            short_ret = float(np.mean(actual[order[-k:]]))
            strat_ret.append(long_ret - short_ret)   # 多空对冲
            market_ret.append(float(np.mean(actual)))
        strat_ret = np.asarray(strat_ret)
        market_ret = np.asarray(market_ret)
        res = BacktestResult(
            model_name=f"{model_name}·多空对冲", quarters=quarters,
            strat_ret=strat_ret, market_ret=market_ret)
        res.metrics = self.metrics(strat_ret, market_ret)
        return res

    # ------------------------------------------------------------------ #
    # 核心回测指标
    # ------------------------------------------------------------------ #
    @staticmethod
    def metrics(strat_ret: np.ndarray, market_ret: np.ndarray) -> dict:
        """计算策略的核心回测指标（季度频率，年化按每年 4 个季度）。"""

        def _annualized_return(rets):
            cum = np.prod(1 + rets)
            years = len(rets) / 4.0
            return cum ** (1 / years) - 1 if years > 0 else float("nan")

        def _max_drawdown(rets):
            nav = np.cumprod(1 + rets)
            peak = np.maximum.accumulate(nav)
            dd = nav / peak - 1
            return float(dd.min())

        strat_cum = float(np.prod(1 + strat_ret) - 1)
        mkt_cum = float(np.prod(1 + market_ret) - 1)
        strat_ann = _annualized_return(strat_ret)
        mkt_ann = _annualized_return(market_ret)
        strat_vol = float(np.std(strat_ret, ddof=1) * np.sqrt(4)) if len(strat_ret) > 1 else float("nan")
        mkt_vol = float(np.std(market_ret, ddof=1) * np.sqrt(4)) if len(market_ret) > 1 else float("nan")
        # 无风险利率取 0 简化
        strat_sharpe = strat_ann / strat_vol if strat_vol and strat_vol > 0 else float("nan")
        mkt_sharpe = mkt_ann / mkt_vol if mkt_vol and mkt_vol > 0 else float("nan")
        excess = strat_ret - market_ret
        win_rate = float(np.mean(excess > 0))            # 跑赢市场的季度占比
        pos_rate = float(np.mean(strat_ret > 0))         # 正收益季度占比

        return {
            "累计收益率": strat_cum,
            "市场累计收益率": mkt_cum,
            "年化收益率": strat_ann,
            "市场年化收益率": mkt_ann,
            "年化波动率": strat_vol,
            "夏普比率": strat_sharpe,
            "市场夏普比率": mkt_sharpe,
            "最大回撤": _max_drawdown(strat_ret),
            "市场最大回撤": _max_drawdown(market_ret),
            "季度胜率(跑赢市场)": win_rate,
            "正收益季度占比": pos_rate,
            "年化超额收益": strat_ann - mkt_ann,
        }

    # ------------------------------------------------------------------ #
    # 绘图
    # ------------------------------------------------------------------ #
    def plot_cumulative(self, res: BacktestResult, fig_no: int = 1,
                        save_name: str = "cumulative.png") -> str:
        """图：策略 vs 市场 的净值（累计收益）曲线。"""
        nav_s = np.cumprod(1 + res.strat_ret)
        nav_m = np.cumprod(1 + res.market_ret)
        x = np.arange(len(res.quarters))

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(x, nav_s, color="#c0392b", linewidth=2,
                marker="o", markersize=3, label=f"ML策略（{res.model_name}，Top{self.top_n}）")
        ax.plot(x, nav_m, color="#2980b9", linewidth=2,
                marker="s", markersize=3, linestyle="--", label="市场平均（等权全体）")
        ax.axhline(1.0, color="gray", linewidth=0.8, linestyle=":")
        step = max(1, len(res.quarters) // 12)
        ax.set_xticks(x[::step])
        ax.set_xticklabels([res.quarters[i] for i in range(0, len(res.quarters), step)],
                           rotation=45, ha="right")
        ax.set_title(f"图{fig_no}  ML选股策略 vs 市场平均 净值曲线", fontsize=15, fontweight="bold")
        ax.set_xlabel("季度")
        ax.set_ylabel("净值（初始=1）")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(loc="best")
        fig.tight_layout()
        path = os.path.join(self.out_dir, save_name)
        fig.savefig(path, dpi=150)
        plt.close(fig)
        return path

    def plot_quarterly_bars(self, res: BacktestResult, fig_no: int = 2,
                            save_name: str = "quarterly.png") -> str:
        """图：每季度收益率柱状对比（策略 vs 市场）。"""
        x = np.arange(len(res.quarters))
        w = 0.4
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.bar(x - w / 2, res.strat_ret * 100, width=w, color="#c0392b",
               label=f"ML策略（{res.model_name}）")
        ax.bar(x + w / 2, res.market_ret * 100, width=w, color="#2980b9",
               label="市场平均")
        ax.axhline(0, color="black", linewidth=0.8)
        step = max(1, len(res.quarters) // 12)
        ax.set_xticks(x[::step])
        ax.set_xticklabels([res.quarters[i] for i in range(0, len(res.quarters), step)],
                           rotation=45, ha="right")
        ax.set_title(f"图{fig_no}  各季度收益率对比（策略 vs 市场）", fontsize=15, fontweight="bold")
        ax.set_xlabel("季度")
        ax.set_ylabel("季度收益率（%）")
        ax.grid(True, axis="y", linestyle=":", alpha=0.6)
        ax.legend(loc="best")
        fig.tight_layout()
        path = os.path.join(self.out_dir, save_name)
        fig.savefig(path, dpi=150)
        plt.close(fig)
        return path

    def plot_feature_importance(self, res: BacktestResult, fig_no: int = 3,
                                save_name: str = "importance.png") -> str | None:
        """图：模型特征重要性（因子贡献）。"""
        if not res.feature_importance:
            return None
        items = sorted(res.feature_importance.items(), key=lambda kv: kv[1])
        names = [k for k, _ in items]
        vals = [v for _, v in items]
        name_cn = {
            "mom": "动量 mom", "reversal": "反转 reversal", "size": "规模 size",
            "value": "价值 value(1/PE)", "bm": "账面市值比 bm(1/PB)",
            "volatility": "波动率 volatility", "turnover": "换手率 turnover",
        }
        labels = [name_cn.get(n, n) for n in names]
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.barh(labels, vals, color="#16a085")
        ax.set_title(f"图{fig_no}  {res.model_name} 因子重要性", fontsize=15, fontweight="bold")
        ax.set_xlabel("重要性（归一化）")
        ax.grid(True, axis="x", linestyle=":", alpha=0.6)
        fig.tight_layout()
        path = os.path.join(self.out_dir, save_name)
        fig.savefig(path, dpi=150)
        plt.close(fig)
        return path

    def plot_model_comparison(self, results: dict, fig_no: int = 4,
                              save_name: str = "compare.png") -> str:
        """图：不同模型的核心指标对比（年化收益、夏普、年化超额、排序IC）。"""
        models = list(results.keys())
        ann = [results[m].metrics["年化收益率"] * 100 for m in models]
        sharpe = [results[m].metrics["夏普比率"] for m in models]
        excess = [results[m].metrics["年化超额收益"] * 100 for m in models]
        ic = [results[m].rank_ic for m in models]

        fig, axes = plt.subplots(2, 2, figsize=(12, 8))
        panels = [
            (axes[0, 0], ann, "年化收益率（%）", "#c0392b"),
            (axes[0, 1], excess, "年化超额收益（%）", "#e67e22"),
            (axes[1, 0], sharpe, "夏普比率", "#8e44ad"),
            (axes[1, 1], ic, "平均排序IC", "#16a085"),
        ]
        for ax, vals, title, color in panels:
            bars = ax.bar(models, vals, color=color, width=0.55)
            ax.set_title(title, fontsize=12)
            ax.grid(True, axis="y", linestyle=":", alpha=0.6)
            ax.axhline(0, color="black", linewidth=0.6)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v,
                        f"{v:.2f}", ha="center",
                        va="bottom" if v >= 0 else "top", fontsize=9)
        fig.suptitle(f"图{fig_no}  决策树 / 随机森林 / 线性回归 效果对比",
                     fontsize=15, fontweight="bold")
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        path = os.path.join(self.out_dir, save_name)
        fig.savefig(path, dpi=150)
        plt.close(fig)
        return path

    # ------------------------------------------------------------------ #
    # 6) 对比多种模型
    # ------------------------------------------------------------------ #
    def compare_models(self, train: pd.DataFrame, test: pd.DataFrame,
                       kinds=("dt", "rf", "linear")) -> dict:
        """在同一训练/测试划分下，训练并回测多种模型，返回 {模型名: 结果}。"""
        results = {}
        for kind in kinds:
            model, name = self.train_model(train, kind)
            res = self.backtest(model, name, test)
            results[name] = res
        return results


# --------------------------------------------------------------------------- #
# 打印指标
# --------------------------------------------------------------------------- #
def _print_metrics(res: BacktestResult) -> None:
    print(f"\n===== 回测结果：{res.model_name}（Top-N 选股） =====")
    print(f"测试集季度数：{len(res.quarters)}"
          f"（{res.quarters[0]} ~ {res.quarters[-1]}）")
    print(f"平均排序IC：{res.rank_ic:.4f}")
    m = res.metrics
    fmt_pct = ["累计收益率", "市场累计收益率", "年化收益率", "市场年化收益率",
               "年化波动率", "最大回撤", "市场最大回撤",
               "季度胜率(跑赢市场)", "正收益季度占比", "年化超额收益"]
    for k, v in m.items():
        if k in fmt_pct:
            print(f"  {k:<16}: {v*100:6.2f}%")
        else:
            print(f"  {k:<16}: {v:6.3f}")


# --------------------------------------------------------------------------- #
# 命令行入口
# --------------------------------------------------------------------------- #
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="TASK6 机器学习选股策略：预测下一季度收益 -> 每季度买入 Top-N")
    p.add_argument("--samples", default=None, help="模型样本 CSV 路径")
    p.add_argument("--demo", action="store_true", help="演示模式：生成合成样本跑通全流程")
    p.add_argument("--model", default="rf", choices=["rf", "dt", "linear"],
                   help="模型类型：rf=随机森林, dt=决策树, linear=线性回归")
    p.add_argument("--top-n", type=int, default=30, help="每季度买入的股票数量，默认30")
    p.add_argument("--train-ratio", type=float, default=0.6, help="训练集季度占比，默认0.6")
    p.add_argument("--compare", action="store_true", help="对比决策树/随机森林/线性回归")
    p.add_argument("--long-short", action="store_true",
                   help="附加题：额外跑一个多空对冲策略并出图")
    p.add_argument("--out", default="output", help="输出目录，默认 ./output")
    p.add_argument("--save-samples", action="store_true",
                   help="把加载/生成的样本保存到 output/samples.csv")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    strat = MLTradingStrategy(top_n=args.top_n, out_dir=args.out)

    # 1) 加载样本
    try:
        df = strat.load_samples(path=args.samples, demo=args.demo)
    except Exception as e:  # noqa: BLE001
        print(f"[错误] {e}", file=sys.stderr)
        print("提示：可用 `python ml_strategy.py --demo` 生成合成样本跑通流程。",
              file=sys.stderr)
        return 1

    # 2) 衍生自变量、设计应变量
    df = strat.build_features(df)
    df = strat.build_label(df)
    if args.save_samples:
        sp = os.path.join(args.out, "samples.csv")
        df.to_csv(sp, index=False, encoding="utf-8-sig")
        print(f"[保存] 样本已写入 {sp}")

    # 3) 划分训练/测试集
    train, test, train_qs, test_qs = strat.time_split(df, train_ratio=args.train_ratio)
    print(f"[划分] 训练集季度 {len(train_qs)} 个（{train_qs[0]}~{train_qs[-1]}），"
          f"测试集季度 {len(test_qs)} 个（{test_qs[0]}~{test_qs[-1]}）。")

    if args.compare:
        # 6) 对比多种模型
        results = strat.compare_models(train, test)
        for res in results.values():
            _print_metrics(res)
        cmp_path = strat.plot_model_comparison(results, fig_no=4)
        print(f"\n[图] 模型对比图已保存：{cmp_path}")

        # 主模型（随机森林）出净值/季度/重要性图
        main_res = results.get("随机森林") or list(results.values())[0]
        p1 = strat.plot_cumulative(main_res, fig_no=1)
        p2 = strat.plot_quarterly_bars(main_res, fig_no=2)
        p3 = strat.plot_feature_importance(main_res, fig_no=3)
        print(f"[图] 净值曲线：{p1}")
        print(f"[图] 季度收益：{p2}")
        if p3:
            print(f"[图] 因子重要性：{p3}")
    else:
        # 3)+4)+5) 单模型：训练 -> 回测 -> 画图
        model, name = strat.train_model(train, kind=args.model)
        res = strat.backtest(model, name, test)
        _print_metrics(res)
        p1 = strat.plot_cumulative(res, fig_no=1)
        p2 = strat.plot_quarterly_bars(res, fig_no=2)
        p3 = strat.plot_feature_importance(res, fig_no=3)
        print(f"\n[图] 净值曲线：{p1}")
        print(f"[图] 季度收益：{p2}")
        if p3:
            print(f"[图] 因子重要性：{p3}")

    # 附加题：多空对冲策略（用随机森林做示范）
    if args.long_short:
        model, name = strat.train_model(train, kind="rf")
        ls_res = strat.backtest_long_short(model, name, test)
        _print_metrics(ls_res)
        p5 = strat.plot_cumulative(ls_res, fig_no=5, save_name="long_short.png")
        print(f"[图] 多空对冲净值曲线：{p5}")

    print("\n[完成] TASK6 机器学习选股策略回测结束。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
