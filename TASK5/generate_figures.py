#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为 TASK5 答题文档 / PDF 生成全部图表与指标表。

复用 ml_engine.py 中的 ClassificationEngine，分别在「乳腺癌二分类数据集」和
「合成股票财务指标分类数据集」上跑通 加载 -> 划分 -> 训练 -> 评估 -> 出图，
并把图表以固定文件名保存到 output/，供 make_pdf.py 引用：

    output/cancer_roc.png         图1  三模型 ROC 曲线（乳腺癌）
    output/cancer_confusion.png   图2  随机森林混淆矩阵（乳腺癌）
    output/cancer_importance.png  图3  随机森林特征重要性（乳腺癌）
    output/stock_roc.png          图4  三模型 ROC 曲线（股票分类场景）

同时导出两份指标汇总 CSV：cancer_metrics.csv / stock_metrics.csv。
"""

import os

from ml_engine import ClassificationEngine

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)


def run(dataset: str, prefix: str, roc_no: int, cm_no: int, fi_no: int):
    engine = ClassificationEngine(out_dir=OUT)
    results = engine.train_and_evaluate(dataset=dataset)

    engine.plot_roc(
        results, save_path=os.path.join(OUT, f"{prefix}_roc.png"), fig_no=roc_no,
    )
    engine.plot_confusion_matrix(
        results, name="随机森林",
        save_path=os.path.join(OUT, f"{prefix}_confusion.png"), fig_no=cm_no,
    )
    engine.plot_feature_importance(
        results, name="随机森林",
        save_path=os.path.join(OUT, f"{prefix}_importance.png"), fig_no=fi_no,
    )

    table = engine.summarize(results, save_csv=False)
    table.to_csv(os.path.join(OUT, f"{prefix}_metrics.csv"),
                 index=False, encoding="utf-8-sig")

    print(f"[{dataset}] 训练集 {engine._n_train} / 测试集 {engine._n_test}")
    print(table.to_string(index=False))
    print()
    return table


if __name__ == "__main__":
    # 乳腺癌数据集：图1(ROC) / 图2(混淆矩阵) / 图3(特征重要性)
    print("===== 乳腺癌二分类数据集 =====")
    run("cancer", "cancer", roc_no=1, cm_no=2, fi_no=3)
    # 股票分类场景：图4(ROC)，其混淆矩阵 / 特征重要性图仅备用，编号沿用 2/3
    print("===== 合成股票财务指标分类数据集 =====")
    run("stock", "stock", roc_no=4, cm_no=5, fi_no=6)
    print("全部图表已生成至:", OUT)
