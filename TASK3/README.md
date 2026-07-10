# TASK3 策略首秀：用均线交叉反应市场趋势变化

本目录实现了工作坊 TASK3 的编程部分：一个完整的**双均线策略**（Dual Moving Average
Crossover），并对其做**信号可视化、模拟交易与回测**。

1. 加载已存储的股价数据（复用 TASK1 生成的 CSV，或用内置合成数据演示）；
2. 设定短 / 长均线周期（默认 5 和 15），计算两条均线；
3. 计算金叉 / 死叉交易信号；
4. 绘制股价、长短均线、买入（金叉）/ 卖出（死叉）信号标记的图形；
5. 模拟交易并回测，计算**累计回报、最大回撤（MDD）、夏普比率（Sharpe）**等指标；
6. 对不同均线周期做对比实验（含参数网格热力图），总结策略适用场景。

## 目录结构

```
TASK3/
├── dual_ma_strategy.py   # 双均线策略主程序（信号 + 可视化 + 回测）
├── make_outputs.py       # 一次性生成答题所需的全部图表与指标
├── make_pdf.py           # 把答题内容渲染成提交用 PDF
├── requirements.txt      # 依赖清单
├── README.md             # 使用说明（本文件）
├── 陈威TASK3.pdf          # 提交的答题 PDF
└── output/               # 运行后生成的图、回测明细 CSV 与指标 JSON
    ├── 趋势股TREND_signals_5_15.png   # 图1 趋势行情信号图
    ├── 震荡股RANGE_signals_5_15.png   # 图2 震荡行情信号图
    ├── 趋势股TREND_heatmap.png        # 图3 均线周期热力图
    ├── *_backtest_5_15.csv            # 回测明细
    └── metrics_summary.json           # 汇总指标（供 make_pdf 读取）
```

## 环境准备

```bash
pip install -r requirements.txt
```

## 运行

用 TASK1 生成的股价 CSV 跑双均线策略（5/15）：

```bash
python dual_ma_strategy.py --csv ../TASK1/output/DEMO.SZ_daily.csv --short 5 --long 15
```

无 CSV 时用内置合成数据演示（`--kind trend` 趋势行情 / `--kind range` 震荡行情）：

```bash
python dual_ma_strategy.py --demo --kind trend --short 5 --long 15
```

对多组均线周期做对比实验，并可加入单边交易成本：

```bash
python dual_ma_strategy.py --demo --compare --cost 0.001
```

一次性重现答题里的全部图表与指标：

```bash
python make_outputs.py    # 生成 output/ 下的图与 metrics_summary.json
python make_pdf.py        # 生成 陈威TASK3.pdf
```

## 策略约定

- 仅做多（long-only）：金叉 → 满仓持有（仓位 1），死叉 → 空仓（仓位 0）；
- 信号在收盘后确认，**次日**按收盘价成交（`shift(1)`），避免「未来函数」；
- 默认不计交易成本，可用 `--cost` 加入单边手续费 / 滑点。

## 关键指标（默认合成数据回测）

| 行情 | 均线 | 累计回报 | 最大回撤 | 夏普比率 | 信号次数 |
| --- | --- | --- | --- | --- | --- |
| 趋势行情 | 5/15 | +25.74% | −7.65% | 2.31 | 10 |
| 震荡行情 | 5/15 | −9.95% | −22.41% | −0.13 | 16 |

> 结论：双均线策略在**趋势行情**里能吃到趋势、控制回撤、显著跑赢买入持有；
> 在**震荡行情**里则容易被交叉信号反复「打脸」（whipsaw），频繁交易反而亏损。
