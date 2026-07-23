# TASK7 实战推演：策略实盘部署与交易实战

本目录是工作坊 TASK7 的作业成果：在量化平台 **聚宽（JoinQuant）** 上以“双均线”
模板为起点，改造出一个 **趋势跟踪 + 风控** 策略，完成回测、参数优化、实盘模拟与
风险评估，并把全过程整理成可提交的 PDF。

## 目录结构

```
TASK7/
├── joinquant_strategy.py   # 可直接粘贴到聚宽平台运行的策略源码
├── backtest_local.py       # 本地等价回测：算指标、出图（聚宽结果无法本地跑）
├── make_pdf.py             # 把答题内容渲染成提交用 PDF
├── requirements.txt        # 依赖清单
├── README.md               # 使用说明（本文件）
├── TASK7_答题文档.md        # 三道题目的完整作答（Markdown 版，便于阅读）
├── 陈威TASK7.pdf           # 最终提交的作业 PDF
└── output/                 # 回测生成的图与 CSV
    ├── equity_curve.png    # 图1 策略净值 vs 基准净值（含买卖点）
    ├── param_heatmap.png   # 图2 参数敏感性热力图
    ├── drawdown.png        # 图3 策略回撤曲线
    ├── metrics_compare.csv # 初始/优化/基准 指标对比
    └── param_sweep.csv     # 参数网格搜索明细
```

## 策略简介

在官方“双均线”模板基础上做了三处改造：

1. **择时**：短期均线金叉买入、死叉卖出（趋势跟踪）；
2. **趋势过滤**：要求价格站上 60 日趋势均线才买入，过滤震荡市假信号；
3. **风控**：固定止损（浮亏 8% 离场）+ 移动止盈（从最高价回撤 12% 离场）。

所有参数集中在 `initialize` 的全局对象 `g` 上，便于批量调参。

## 环境准备

```bash
pip install -r requirements.txt
```

## 运行

先跑本地回测生成图与指标，再生成 PDF：

```bash
python backtest_local.py      # 用内置合成行情（含牛/震荡/熊/反弹四段）
python make_pdf.py            # 生成 陈威TASK7.pdf
```

也可用真实日线数据回测（CSV 需含 `trade_date`、`close` 两列，可复用 TASK1 的输出）：

```bash
python backtest_local.py --csv ../TASK1/output/DEMO.SZ_daily.csv
```

## 在聚宽平台上运行

1. 登录 <https://www.joinquant.com/> ，进入「我的策略 → 新建策略」；
2. 把 `joinquant_strategy.py` 的内容整体粘贴进代码编辑器；
3. 设置回测区间、初始资金、基准（默认沪深300）后运行回测；
4. 调好参数后，把运行方式切换为「模拟」，即可进行实盘模拟交易。

> 说明：`joinquant_strategy.py` 依赖聚宽平台内置的 `jqdata` 接口，**无法在本地直接运行**；
> 本地复现请使用逻辑等价的 `backtest_local.py`。

## 主要回测结果（合成行情，仅供演示）

| 版本 | 参数 | 年化收益 | 夏普 | 最大回撤 | 胜率 |
| --- | --- | --- | --- | --- | --- |
| 初始策略 | MA5/20 | 21.71% | 1.03 | -24.86% | 46.15% |
| 优化策略 | MA3/50 | 44.06% | 2.02 | -16.04% | 54.55% |
| 基准(买入持有) | — | 27.71% | — | -51.16% | — |

> 注：优化后指标“过于漂亮”本身即是样本内过拟合的警示；实盘前应做样本外与滚动前推验证。
