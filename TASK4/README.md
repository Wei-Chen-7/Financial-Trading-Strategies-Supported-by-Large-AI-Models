# TASK4 复刻传奇：海龟交易法则实战演练

本目录实现了工作坊 TASK4 的编程部分：用 Python 完整复刻经典的**海龟交易策略**
（Turtle Trading），并对其进行模拟交易与回测评估。核心内容包括

1. **加载已存储的股价数据**（沿用 TASK1 生成的 CSV，或用 `--demo` 合成行情）；
2. 设定高低价格通道周期（如 20 日），计算**唐奇安通道**（Donchian Channel）上下轨；
3. 计算**平均真实波幅 ATR**；
4. 依据「通道突破入场 + 通道跌破 / ATR 止损离场」计算**买入 / 卖出交易信号**；
5. 绘制可视化图形：**股价、高低价格通道、买入 / 卖出信号标记、资金曲线**；
6. 对策略进行**模拟交易与回测**，计算最大回撤 MDD、夏普比率、累计回报等指标；
7. 通过**调节核心参数**（股票、通道周期）对比收益变化，总结适用场景。

## 目录结构

```
TASK4/
├── turtle_strategy.py    # 海龟策略主程序（通道 / ATR / 信号 / 回测 / 绘图 / 调参）
├── requirements.txt      # 依赖清单
├── README.md             # 使用说明（本文件）
├── TASK4_答题文档.md      # 四道题目的完整作答（可导出为 PDF 提交）
├── make_pdf.py           # 把答题内容渲染成符合排版要求的 PDF
├── 陈威TASK4.pdf         # 最终提交的 PDF
└── output/               # 运行后生成的图表与明细
    ├── DEMO.SZ_turtle_signals.png  # 图1：交易信号与高低价格通道
    ├── DEMO.SZ_turtle_equity.png   # 图2：资金曲线与回撤
    ├── DEMO.SZ_turtle_sweep.png    # 图3：不同通道周期收益对比
    ├── DEMO.SZ_turtle_detail.csv   # 逐日明细（通道、ATR、持仓、净值）
    └── DEMO.SZ_turtle_sweep.csv    # 调参对比表
```

## 环境准备

```bash
pip install -r requirements.txt
```

## 运行

用 TASK1 生成的真实行情回测（例如平安银行）：

```bash
python turtle_strategy.py --csv ../TASK1/output/000001.SZ_daily.csv
```

无真实数据时用合成行情跑通全流程：

```bash
python turtle_strategy.py --demo
```

调整通道周期与 ATR 周期（例如海龟原版的「系统二」55/20）：

```bash
python turtle_strategy.py --demo --entry 55 --exit 20 --atr 20
```

批量对比不同入场通道周期（10/20/30/40/55 日）：

```bash
python turtle_strategy.py --demo --sweep
```

## 主要参数

| 参数 | 含义 | 默认 |
| --- | --- | --- |
| `--csv` | 已存储的股价数据 CSV 路径 | 无 |
| `--demo` | 演示模式，用合成行情跑通流程 | 关闭 |
| `--entry` | 入场通道周期（唐奇安上轨回看天数） | 20 |
| `--exit` | 出场通道周期（唐奇安下轨回看天数） | 10 |
| `--atr` | ATR 计算周期 | 20 |
| `--stop` | 止损倍数（入场价下方 N 倍 ATR） | 2.0 |
| `--sweep` | 批量对比不同入场通道周期 | 关闭 |

## 生成 PDF

```bash
python make_pdf.py
```

会在当前目录生成 `陈威TASK4.pdf`（宋体、五号字、1.5 倍行距、0 段间距、两端对齐）。
