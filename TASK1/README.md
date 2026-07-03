# TASK1 量化交易初体验：从零搭建数据引擎

本目录实现了工作坊 TASK1 的编程部分：一个最小可用的量化数据引擎，能够

1. 通过 [Tushare Pro](https://www.tushare.pro/) 获取沪深股市某只股票**过去一年**的每日交易数据；
2. 绘制**每日收盘价曲线图**（并叠加 20 日均线辅助观察趋势）；
3. 将行情数据**保存为 CSV**，供后续任务使用。

## 目录结构

```
TASK1/
├── data_engine.py        # 数据引擎主程序
├── requirements.txt      # 依赖清单
├── README.md             # 使用说明（本文件）
├── TASK1_答题文档.md      # 三道题目的完整作答（可导出为 PDF 提交）
└── output/               # 运行后生成的 CSV 与 PNG
    ├── DEMO.SZ_daily.csv # 演示模式生成的示例数据
    └── DEMO.SZ_close.png # 演示模式生成的示例收盘价曲线
```

## 环境准备

```bash
pip install -r requirements.txt
```

## 获取 Tushare Token

1. 打开 https://www.tushare.pro/ 注册并登录；
2. 进入「个人主页 → 接口 TOKEN」，复制你的 token；
3. 推荐用环境变量提供 token，避免把密钥写进代码：

```bash
export TUSHARE_TOKEN="你的token"
```

## 运行

获取平安银行（`000001.SZ`）近一年日线并出图、存 CSV：

```bash
python data_engine.py --code 000001.SZ
```

也可指定其它股票，例如贵州茅台：

```bash
python data_engine.py --code 600519.SH
```

自定义区间（默认「今天往前一年」到「今天」）：

```bash
python data_engine.py --code 000001.SZ --start 20250101 --end 20251231
```

### 无 token 时的演示模式

若暂时还没拿到 token，可用演示模式（用几何布朗运动生成一份合成行情）
先把画图与保存流程跑通：

```bash
python data_engine.py --demo
```

运行后会在 `output/` 下生成对应的 `*_daily.csv` 与 `*_close.png`。

## 常见股票代码（Tushare 格式）

| 代码 | 名称 | 市场 |
| --- | --- | --- |
| 000001.SZ | 平安银行 | 深圳 |
| 000651.SZ | 格力电器 | 深圳 |
| 600519.SH | 贵州茅台 | 上海 |
| 600036.SH | 招商银行 | 上海 |

> 说明：`.SZ` 表示深圳交易所，`.SH` 表示上海交易所。
