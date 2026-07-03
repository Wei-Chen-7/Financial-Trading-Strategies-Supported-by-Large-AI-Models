# TASK2 数据炼金术：数据诊断与构造交易指标

量化交易工作坊第二个任务：对已存储的股价数据进行基础诊断，并构造 RSI、MACD、
布林带等关键交易指标；扩展实现 KDJ 随机指标。全部代码可复现，最终产出报告 PDF。

## 目录结构

```
TASK2/
├── 陈威TASK2.pdf              # 【提交物】任务报告（宋体·五号·1.5倍行距·两端对齐）
├── 陈威TASK2.docx             # 报告的可编辑 Word 源文件（内容同 PDF）
├── data/
│   └── AAPL_stock_data.csv    # 已存储的股价数据（OHLCV，含少量缺失值）
├── figures/                   # 全部图形（图1~图5）
│   ├── fig1_data_overview.png
│   ├── fig2_bollinger.png
│   ├── fig3_rsi.png
│   ├── fig4_macd.png
│   └── fig5_kdj.png
├── outputs/                   # 诊断/指标计算的中间结果（txt、csv）
└── scripts/                   # 全部 Python 源码
    ├── 00_generate_data.py       # 下载/生成并"存储"股价数据
    ├── indicators.py             # RSI/MACD/布林带/KDJ 纯函数实现
    ├── plot_style.py             # matplotlib 中文绘图公共配置
    ├── 01_data_diagnosis.py      # 问题1：缺失值检查 + 描述性统计（图1）
    ├── 02_indicators.py          # 问题3：RSI/MACD/布林带 计算与绘图（图2~4）
    ├── 03_extra_indicator_kdj.py # 问题4：扩展指标 KDJ（图5）
    ├── build_report.py           # 生成 .docx 报告
    └── build_pdf.py              # 直接生成 .pdf 报告（reportlab，字体内嵌）
```

## 任务问题对照

| 问题 | 内容 | 对应文件 |
| --- | --- | --- |
| 1 | 数据基础诊断（缺失值、描述性统计） | `01_data_diagnosis.py` |
| 2 | RSI/MACD/布林带 原理（计算方法与作用） | 报告第三章 |
| 3 | Python 实现：加载数据→计算→可视化 | `02_indicators.py`、`indicators.py` |
| 4 | 扩展指标 KDJ：介绍、计算、绘图 | `03_extra_indicator_kdj.py` |

## 复现步骤

```bash
cd TASK2/scripts
python3 00_generate_data.py        # 生成/下载并存储股价数据
python3 01_data_diagnosis.py       # 数据诊断 + 图1
python3 02_indicators.py           # RSI/MACD/布林带 + 图2~4
python3 03_extra_indicator_kdj.py  # KDJ + 图5
python3 build_pdf.py               # 生成最终报告 PDF
```

依赖：`pandas numpy matplotlib reportlab python-docx`（`00_generate_data.py`
可选 `yfinance` 以下载真实数据）。

## 数据来源说明

任务要求"加载已存储的股价数据"。`00_generate_data.py` 优先尝试用 yfinance
下载 AAPL（苹果公司）真实日线数据；若运行环境网络策略禁止访问行情站点
（本次云端环境即是如此），则自动回退到一份经过参数标定、统计特征逼真的合成
日线数据（几何布朗运动），作为 TASK1"已存储股价数据"的替身，并人为注入少量
缺失值，使数据诊断环节更贴近真实场景。在网络允许时，同一套代码可无缝切换为
真实数据。
