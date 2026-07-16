#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TASK5 AI 交易引擎：机器学习算法与场景应用
=========================================

一个最小可用的分类型机器学习引擎，实现工作坊 TASK5 编程部分的全部要求：

    1) 加载分类数据（默认使用 scikit-learn 内置的乳腺癌二分类数据集，
       应变量为 0 / 1；也可用 --dataset stock 生成一份「股票财务指标 -> 次期
       涨跌」的合成分类数据，模拟量化交易中的分类场景）；
    2) 划分训练集与测试集；
    3) 构建并训练分类模型（逻辑回归、决策树、随机森林）；
    4) 对模型进行评估：混淆矩阵、准确率 / 精确率 / 召回率 / F1、AUC；
    5) 绘制 ROC 曲线（三个模型同图对比），并附混淆矩阵与特征重要性图。

使用方法
--------
    # 使用乳腺癌数据集（默认）
    python ml_engine.py

    # 使用合成的股票财务指标分类数据集
    python ml_engine.py --dataset stock

生成的图片与结果文件默认位于 ./output/ 目录下。
"""

from __future__ import annotations

import argparse
import os
import sys

import matplotlib

# 使用非交互式后端，保证在无显示器的服务器 / CI 环境也能出图
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    auc,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier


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


class ClassificationEngine:
    """一个简单的分类型机器学习引擎，负责数据加载、划分、训练、评估与可视化。"""

    # 统一的配色，便于三个模型在图中区分
    COLORS = {
        "逻辑回归": "#2980b9",
        "决策树": "#27ae60",
        "随机森林": "#c0392b",
    }

    def __init__(self, out_dir: str = "output", random_state: int = 42):
        self.out_dir = out_dir
        self.random_state = random_state
        os.makedirs(self.out_dir, exist_ok=True)
        self.feature_names: list[str] = []
        self.target_names = ("阴性(0)", "阳性(1)")

    # ------------------------------------------------------------------ #
    # 1) 数据加载
    # ------------------------------------------------------------------ #
    def load_breast_cancer(self) -> tuple[pd.DataFrame, pd.Series]:
        """加载 scikit-learn 内置的乳腺癌二分类数据集（应变量为 0/1）。"""
        data = load_breast_cancer()
        X = pd.DataFrame(data.data, columns=data.feature_names)
        y = pd.Series(data.target, name="target")
        self.feature_names = list(data.feature_names)
        # sklearn 中 0=malignant(恶性)，1=benign(良性)
        self.target_names = ("恶性(0)", "良性(1)")
        return X, y

    def load_stock_returns(self, n_samples: int = 800) -> tuple[pd.DataFrame, pd.Series]:
        """
        生成一份「股票财务指标 -> 次期涨跌」的合成二分类数据集。

        自变量为若干常见财务 / 估值指标（PE、PB、ROE、营收增速、资产负债率、
        换手率、动量等），应变量 y 为该股票下一期收益是否为正（1=上涨，0=下跌）。
        真实的涨跌由若干指标线性组合加噪声后取符号得到，从而让模型「有规律可学」，
        同时保留一定随机性，贴近真实市场的信噪比。
        """
        rng = np.random.default_rng(self.random_state)
        n = n_samples

        pe = rng.normal(25, 12, n).clip(3, 90)            # 市盈率
        pb = rng.normal(3.0, 1.8, n).clip(0.3, 12)        # 市净率
        roe = rng.normal(0.12, 0.08, n).clip(-0.15, 0.45)  # 净资产收益率
        rev_growth = rng.normal(0.15, 0.20, n)            # 营收同比增速
        debt_ratio = rng.normal(0.45, 0.18, n).clip(0.05, 0.9)  # 资产负债率
        turnover = rng.normal(0.02, 0.015, n).clip(0.001, 0.1)  # 换手率
        momentum = rng.normal(0.0, 0.08, n)               # 过去 20 日动量

        X = pd.DataFrame(
            {
                "PE_市盈率": pe.round(2),
                "PB_市净率": pb.round(2),
                "ROE_净资产收益率": roe.round(4),
                "营收增速": rev_growth.round(4),
                "资产负债率": debt_ratio.round(4),
                "换手率": turnover.round(4),
                "动量": momentum.round(4),
            }
        )

        # 用「价值 + 成长 + 动量」逻辑合成潜在收益：低估值、高 ROE、高成长、
        # 强动量、低负债更可能上涨；再叠加噪声模拟市场不确定性。
        score = (
            -0.020 * (pe - 25)
            - 0.10 * (pb - 3.0)
            + 4.0 * roe
            + 1.5 * rev_growth
            - 1.2 * (debt_ratio - 0.45)
            + 6.0 * momentum
        )
        noise = rng.normal(0, 1.0, n)
        y = (score + noise > 0).astype(int)

        self.feature_names = list(X.columns)
        self.target_names = ("下跌(0)", "上涨(1)")
        return X, pd.Series(y, name="target")

    def load_data(self, dataset: str = "cancer") -> tuple[pd.DataFrame, pd.Series]:
        if dataset == "stock":
            return self.load_stock_returns()
        return self.load_breast_cancer()

    # ------------------------------------------------------------------ #
    # 2) 划分训练集与测试集
    # ------------------------------------------------------------------ #
    def split(self, X: pd.DataFrame, y: pd.Series, test_size: float = 0.3):
        """按 test_size 比例划分训练 / 测试集，并对特征做标准化。

        标准化只用训练集拟合，再变换测试集，避免数据泄露。逻辑回归对量纲敏感，
        标准化后收敛更稳；树模型对量纲不敏感，用同一份数据不影响其结果。
        """
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )
        scaler = StandardScaler().fit(X_train)
        X_train_s = scaler.transform(X_train)
        X_test_s = scaler.transform(X_test)
        return X_train_s, X_test_s, y_train, y_test

    # ------------------------------------------------------------------ #
    # 3) 构建并训练分类模型
    # ------------------------------------------------------------------ #
    def build_models(self) -> dict:
        """返回待训练的三个分类模型：逻辑回归、决策树、随机森林。"""
        return {
            "逻辑回归": LogisticRegression(max_iter=1000, random_state=self.random_state),
            "决策树": DecisionTreeClassifier(
                max_depth=4, random_state=self.random_state
            ),
            "随机森林": RandomForestClassifier(
                n_estimators=200, max_depth=None, random_state=self.random_state
            ),
        }

    def train_and_evaluate(self, dataset: str = "cancer") -> dict:
        """完整跑通：加载 -> 划分 -> 训练 -> 评估，返回结果字典。"""
        X, y = self.load_data(dataset)
        X_train, X_test, y_train, y_test = self.split(X, y)

        results = {}
        for name, model in self.build_models().items():
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            # 取正类概率用于计算 ROC / AUC
            y_score = model.predict_proba(X_test)[:, 1]

            fpr, tpr, _ = roc_curve(y_test, y_score)
            roc_auc = auc(fpr, tpr)
            cm = confusion_matrix(y_test, y_pred)

            results[name] = {
                "model": model,
                "y_test": y_test,
                "y_pred": y_pred,
                "y_score": y_score,
                "fpr": fpr,
                "tpr": tpr,
                "auc": roc_auc,
                "cm": cm,
                "accuracy": accuracy_score(y_test, y_pred),
                "precision": precision_score(y_test, y_pred),
                "recall": recall_score(y_test, y_pred),
                "f1": f1_score(y_test, y_pred),
            }
        self._n_train = len(y_train)
        self._n_test = len(y_test)
        return results

    # ------------------------------------------------------------------ #
    # 4) 可视化：ROC 曲线
    # ------------------------------------------------------------------ #
    def plot_roc(self, results: dict, save_path: str | None = None,
                 fig_no: int = 1) -> str:
        """把三个模型的 ROC 曲线画在同一张图上对比。"""
        if save_path is None:
            save_path = os.path.join(self.out_dir, "roc_curve.png")

        fig, ax = plt.subplots(figsize=(8, 7))
        for name, r in results.items():
            ax.plot(
                r["fpr"], r["tpr"], linewidth=2,
                color=self.COLORS.get(name),
                label=f"{name}（AUC = {r['auc']:.3f}）",
            )
        # 随机猜测的对角基准线
        ax.plot([0, 1], [0, 1], color="gray", linestyle="--", linewidth=1,
                label="随机猜测（AUC = 0.5）")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("假正例率 FPR（1 - 特异度）")
        ax.set_ylabel("真正例率 TPR（灵敏度 / 召回率）")
        ax.set_title(f"图{fig_no}  三种分类模型的 ROC 曲线对比", fontsize=14,
                     fontweight="bold")
        ax.legend(loc="lower right")
        ax.grid(True, linestyle=":", alpha=0.6)
        fig.tight_layout()
        fig.savefig(save_path, dpi=150)
        plt.close(fig)
        return save_path

    # ------------------------------------------------------------------ #
    # 混淆矩阵热力图
    # ------------------------------------------------------------------ #
    def plot_confusion_matrix(self, results: dict, name: str = "随机森林",
                              save_path: str | None = None, fig_no: int = 2) -> str:
        """绘制指定模型的混淆矩阵热力图。"""
        if save_path is None:
            save_path = os.path.join(self.out_dir, "confusion_matrix.png")
        cm = results[name]["cm"]

        fig, ax = plt.subplots(figsize=(6, 5.2))
        im = ax.imshow(cm, cmap="Blues")
        labels = list(self.target_names)
        ax.set_xticks([0, 1], labels=labels)
        ax.set_yticks([0, 1], labels=labels)
        ax.set_xlabel("预测类别")
        ax.set_ylabel("真实类别")
        ax.set_title(f"图{fig_no}  {name}模型的混淆矩阵", fontsize=14, fontweight="bold")

        # 在每个格子上标注数值，颜色随背景深浅自适应
        thresh = cm.max() / 2.0
        cell_names = [["真阴性 TN", "假正例 FP"], ["假反例 FN", "真正例 TP"]]
        for i in range(2):
            for j in range(2):
                ax.text(
                    j, i, f"{cell_names[i][j]}\n{cm[i, j]}",
                    ha="center", va="center", fontsize=12,
                    color="white" if cm[i, j] > thresh else "black",
                )
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        fig.tight_layout()
        fig.savefig(save_path, dpi=150)
        plt.close(fig)
        return save_path

    # ------------------------------------------------------------------ #
    # 特征重要性（随机森林）
    # ------------------------------------------------------------------ #
    def plot_feature_importance(self, results: dict, name: str = "随机森林",
                                top_k: int = 10, save_path: str | None = None,
                                fig_no: int = 3) -> str:
        """绘制随机森林给出的特征重要性排序（前 top_k 个）。"""
        if save_path is None:
            save_path = os.path.join(self.out_dir, "feature_importance.png")
        model = results[name]["model"]
        importances = pd.Series(model.feature_importances_, index=self.feature_names)
        importances = importances.sort_values(ascending=True).tail(top_k)

        fig, ax = plt.subplots(figsize=(9, 6))
        ax.barh(importances.index, importances.values, color="#c0392b", alpha=0.85)
        ax.set_xlabel("特征重要性")
        ax.set_title(f"图{fig_no}  {name}模型的特征重要性排序（前{len(importances)}名）",
                     fontsize=13, fontweight="bold")
        ax.grid(True, axis="x", linestyle=":", alpha=0.6)
        fig.tight_layout()
        fig.savefig(save_path, dpi=150)
        plt.close(fig)
        return save_path

    # ------------------------------------------------------------------ #
    # 结果汇总打印 / 保存
    # ------------------------------------------------------------------ #
    def summarize(self, results: dict, save_csv: bool = True) -> pd.DataFrame:
        rows = []
        for name, r in results.items():
            rows.append(
                {
                    "模型": name,
                    "准确率": round(r["accuracy"], 4),
                    "精确率": round(r["precision"], 4),
                    "召回率": round(r["recall"], 4),
                    "F1": round(r["f1"], 4),
                    "AUC": round(r["auc"], 4),
                }
            )
        table = pd.DataFrame(rows)
        if save_csv:
            path = os.path.join(self.out_dir, "metrics_summary.csv")
            table.to_csv(path, index=False, encoding="utf-8-sig")
        return table


# --------------------------------------------------------------------------- #
# 命令行入口
# --------------------------------------------------------------------------- #
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="TASK5 AI 交易引擎：加载分类数据 -> 训练模型 -> 评估 AUC -> 画 ROC 曲线"
    )
    p.add_argument(
        "--dataset", default="cancer", choices=["cancer", "stock"],
        help="选择数据集：cancer=乳腺癌二分类（默认），stock=合成的股票财务指标分类数据",
    )
    p.add_argument("--out", default="output", help="输出目录，默认 ./output")
    p.add_argument("--test-size", type=float, default=0.3, help="测试集比例，默认 0.3")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    engine = ClassificationEngine(out_dir=args.out)

    ds_name = "乳腺癌二分类数据集" if args.dataset == "cancer" else "合成股票财务指标分类数据集"
    print(f"正在加载并训练模型，数据集：{ds_name} ...")
    results = engine.train_and_evaluate(dataset=args.dataset)

    print(f"训练集样本数：{engine._n_train}，测试集样本数：{engine._n_test}\n")
    table = engine.summarize(results)
    print("各模型在测试集上的评估指标：")
    print(table.to_string(index=False))

    roc_path = engine.plot_roc(results)
    cm_path = engine.plot_confusion_matrix(results, name="随机森林")
    fi_path = engine.plot_feature_importance(results, name="随机森林")

    best = max(results, key=lambda k: results[k]["auc"])
    print(f"\nAUC 最高的模型：{best}（AUC = {results[best]['auc']:.4f}）")
    print(f"[完成] ROC 曲线已保存：{roc_path}")
    print(f"[完成] 混淆矩阵已保存：{cm_path}")
    print(f"[完成] 特征重要性图已保存：{fi_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
