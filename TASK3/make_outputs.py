#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一次性生成 TASK3 答题 PDF 需要的所有数据与图表：
  - 趋势行情 / 震荡行情两份合成数据的信号图与回测；
  - 5/15 均线在两类行情下的对比；
  - 均线周期网格搜索热力图；
  - 汇总指标 CSV，供 make_pdf.py 读取。
"""
import json
import os

import pandas as pd

import dual_ma_strategy as S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)


def run_case(kind: str, ts_code: str, short: int, long: int, fig_no: int, seed: int = 7):
    price = S.generate_demo(kind=kind, ts_code=ts_code, seed=seed)
    strat = S.DualMAStrategy(short=short, long=long)
    d = strat.run(price)
    m = strat.metrics(d)
    png = os.path.join(OUT, f"{ts_code}_signals_{short}_{long}.png")
    S.plot_signals(d, short, long, ts_code, png, fig_no=fig_no)
    # 保存明细
    cols = ["trade_date", "close", "ma_short", "ma_long", "signal",
            "golden_cross", "death_cross", "position", "strat_ret", "equity", "bench_equity"]
    d[cols].to_csv(os.path.join(OUT, f"{ts_code}_backtest_{short}_{long}.csv"),
                   index=False, encoding="utf-8-sig")
    return price, d, m


results = {}

# 图1：趋势行情（双均线舒适区）
price_t, d_t, m_t = run_case("trend", "趋势股TREND", 5, 15, fig_no=1)
results["trend_5_15"] = m_t
S.print_metrics("趋势行情 5/15", m_t)

# 图2：震荡行情（双均线易被反复打脸）
price_r, d_r, m_r = run_case("range", "震荡股RANGE", 5, 15, fig_no=2, seed=4)
results["range_5_15"] = m_r
S.print_metrics("震荡行情 5/15", m_r)

# 图3：趋势行情下的均线周期网格搜索热力图
heat_png = os.path.join(OUT, "趋势股TREND_heatmap.png")
_, grid_df = S.plot_param_heatmap(
    price_t, "趋势股TREND", heat_png,
    shorts=[3, 5, 10, 15, 20], longs=[10, 15, 20, 30, 60], fig_no=3)
grid_df.to_csv(os.path.join(OUT, "趋势股TREND_grid.csv"),
               index=False, encoding="utf-8-sig")

# 参数对比表（趋势行情）
combos = [(5, 15), (5, 20), (10, 30), (20, 60)]
compare_rows = []
for s, l in combos:
    di = S.DualMAStrategy(short=s, long=l).run(price_t)
    mi = S.DualMAStrategy(short=s, long=l).metrics(di)
    compare_rows.append(mi)
    S.print_metrics(f"趋势行情 {s}/{l}", mi)
compare_df = pd.DataFrame(compare_rows)
compare_df.to_csv(os.path.join(OUT, "趋势股TREND_param_compare.csv"),
                  index=False, encoding="utf-8-sig")

# 汇总指标写入 JSON，供 make_pdf 读取，保证文档数字与代码一致
summary = {
    "trend_5_15": m_t,
    "range_5_15": m_r,
    "compare": compare_rows,
    "n_days": int(len(price_t)),
    "date_start": str(price_t["trade_date"].min().date()),
    "date_end": str(price_t["trade_date"].max().date()),
}
with open(os.path.join(OUT, "metrics_summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print("\n[完成] 所有图表与指标已生成到:", OUT)
