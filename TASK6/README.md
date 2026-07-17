# TASK6 智能决策者：用机器学习定制专属策略

本目录实现工作坊 TASK6 的编程部分：用机器学习对股票**下一季度收益率**做横截面
预测排序，据此构建选股策略——每个季度买入模型预测收益最高的 **30 只**股票（等权
持有一个季度），与「整个市场平均收益率」（等权持有全部股票）做对比回测，并横向
比较**决策树、随机森林、线性回归**三种模型的效果。

## 目录结构

```
TASK6/
├── ml_strategy.py         # 机器学习选股策略主程序（数据→因子→模型→回测→出图）
├── make_pdf.py            # 把答题内容渲染成提交用 PDF
├── requirements.txt       # 依赖清单
├── README.md              # 使用说明（本文件）
├── TASK6_答题文档.md       # 三道题目 + 附加题的完整作答
├── 陈威TASK6.pdf          # 最终提交的 PDF（宋体/五号/1.5倍行距/两端对齐）
└── output/                # 运行后生成的样本 CSV 与图表
    ├── samples.csv        # 合成/加载的模型样本（面板数据）
    ├── cumulative.png     # 图1 策略 vs 市场 净值曲线
    ├── quarterly.png      # 图2 各季度收益率对比
    ├── importance.png     # 图3 随机森林因子重要性
    ├── compare.png        # 图4 三种模型效果对比
    └── long_short.png     # 图5 附加题：多空对冲策略净值曲线
```

## 环境准备

```bash
pip install -r requirements.txt
```

## 运行

一键跑通全流程（生成合成样本 → 三模型对比 → 附加题多空对冲 → 出全部图表）：

```bash
python ml_strategy.py --demo --compare --long-short --save-samples
```

只跑单个模型（`rf` 随机森林 / `dt` 决策树 / `linear` 线性回归）：

```bash
python ml_strategy.py --demo --model rf
python ml_strategy.py --demo --model dt
python ml_strategy.py --demo --model linear
```

生成提交 PDF（需先运行上面的命令生成 output/ 下的图）：

```bash
python make_pdf.py          # 生成 陈威TASK6.pdf
```

## 使用真实数据

`ml_strategy.py` 支持从 CSV 加载「模型样本」，只要样本包含以下列即可：

```
quarter, stock_code, mom, reversal, size, value, bm, volatility, turnover, fwd_ret
```

其中 `fwd_ret` 为「下一季度收益率」（应变量），其余为标准化因子（自变量）。
若只有原始财务/行情列（`pe, pb, total_mv, turnover_rate` 等），程序会自动衍生
`value=1/PE`、`bm=1/PB`、`size=-log(市值)` 等因子并做逐季度横截面标准化。

```bash
python ml_strategy.py --samples output/samples.csv --compare
```

## 无数据时的演示模式

当前示例使用 `--demo` 生成一份**带真实因子结构**的合成面板数据
（120 只股票 × 44 个季度），因子与未来收益之间存在真实但含噪的关系，
因此模型能学到有效的排序信号、策略能跑出超额收益。把 `--samples` 换成真实样本
即可用于实盘研究。

## 核心思路（对应任务 6 个小问）

| 小问 | 方法 | 说明 |
| --- | --- | --- |
| 1 加载样本 | `load_samples()` | 从 CSV 读取面板样本，或生成合成样本 |
| 2 衍生自变量/设计应变量 | `build_features()` / `build_label()` | 因子横截面标准化；标签=下一季度收益率 |
| 3 划分训练/测试、训练模型 | `time_split()` / `train_model()` | 按时间前 60% 训练、后 40% 回测，杜绝未来信息泄露 |
| 4 建立策略、算季度收益 | `backtest()` | 每季度选预测 Top-30 等权买入 |
| 5 回测、算指标、画图 | `metrics()` / `plot_*()` | 累计/年化收益、夏普、最大回撤、胜率、IC |
| 6 多模型对比 | `compare_models()` | 决策树 vs 随机森林 vs 线性回归 |
| 附加题 | `backtest_long_short()` | 多空对冲（市场中性）策略 |
