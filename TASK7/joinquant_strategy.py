# -*- coding: utf-8 -*-
"""
TASK7 实战推演：策略实盘部署与交易实战
=====================================

本文件是可直接粘贴到「聚宽 JoinQuant」策略编辑器里运行的策略源码。

策略思路（在官方“双均线”模板基础上自行改造）：
    1) 择时：双均线金叉/死叉。短期均线 MA_short 上穿长期均线 MA_long 视为买入信号，
       下穿视为卖出信号（趋势跟踪）。
    2) 过滤：加入长周期趋势过滤（价格需站上 MA_trend），只在中长期上行趋势中做多，
       以过滤震荡市里的假信号，降低交易频率与手续费损耗。
    3) 风控：加入固定百分比止损（stop_loss）与移动止盈回撤（trailing）。
       单标的持仓浮亏超过阈值立即止损；从持仓期最高价回撤超过阈值则止盈离场。
    4) 仓位：满仓单标的（可扩展为多标的等权），并预留现金缓冲避免下单失败。

参数集中在 initialize 里的 g 对象上，方便在“参数优化”阶段批量调参。

在聚宽平台的使用方法
--------------------
1. 登录 https://www.joinquant.com/ ，进入「我的策略 -> 新建策略」。
2. 把本文件内容整体粘贴进代码编辑器。
3. 右侧设置回测区间（如 2019-01-01 ~ 2023-12-31）、初始资金（如 100000）、
   基准（默认沪深300 000300.XSHG）、调仓频率（本策略按天 handle_data）。
4. 点击“运行回测”查看收益曲线与风险指标；调好参数后点“模拟”进行实盘模拟交易。

注意：本文件依赖聚宽平台内置的 jqdata / API（get_price、attribute_history、
order_target_value 等），在本地无法直接运行；本地复现请使用同目录下的
backtest_local.py（用等价逻辑在合成/离线数据上回测并出图）。
"""

# =============================== 策略主体 =============================== #


def initialize(context):
    """初始化函数，设定基准、手续费、滑点与策略参数。"""
    # ---- 交易标的：这里以贵州茅台为例，可换成任意股票或 ETF ---- #
    g.security = '600519.XSHG'          # 贵州茅台
    set_benchmark('000300.XSHG')        # 基准：沪深300
    set_option('use_real_price', True)  # 使用真实价格（前复权）回测

    # ---- 手续费与滑点：贴近真实交易环境 ---- #
    # 股票：买入万三、卖出万三加千一印花税，最低 5 元；印花税单边收取
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.001,
        open_commission=0.0003, close_commission=0.0003,
        close_today_commission=0, min_commission=5), type='stock')
    set_slippage(FixedSlippage(0.02))   # 固定滑点 2 分钱

    # ---- 策略参数（“参数优化”阶段主要调这几个）---- #
    g.ma_short = 5      # 短期均线窗口
    g.ma_long = 20      # 长期均线窗口
    g.ma_trend = 60     # 长周期趋势过滤窗口
    g.stop_loss = 0.08  # 固定止损：浮亏 8% 离场
    g.trailing = 0.12   # 移动止盈：从最高价回撤 12% 离场
    g.cash_buffer = 0.02  # 预留 2% 现金，避免因滑点/手续费下单失败

    # ---- 运行期状态 ---- #
    g.highest = 0.0     # 记录持仓期内的最高价，用于移动止盈

    # 每天开盘前重置日志计数（可选）
    log.info('策略初始化完成：MA(%d/%d)，趋势%d日，止损%.0f%%，移动止盈%.0f%%'
             % (g.ma_short, g.ma_long, g.ma_trend,
                g.stop_loss * 100, g.trailing * 100))


def handle_data(context, data):
    """每个交易日调用一次，负责计算信号、执行风控与下单。"""
    security = g.security
    # 需要足够长的历史才能算出最长均线
    lookback = g.ma_trend + 2
    hist = attribute_history(security, lookback, '1d', ['close'], df=False)
    closes = hist['close']
    if len(closes) < lookback:
        return  # 数据不足，跳过

    price = data[security].close                # 当前价
    ma_s = closes[-g.ma_short:].mean()          # 短期均线
    ma_l = closes[-g.ma_long:].mean()           # 长期均线
    ma_t = closes[-g.ma_trend:].mean()          # 趋势均线

    # 上一根 bar 的均线，用于判定“交叉”（金叉/死叉）
    prev_s = closes[-g.ma_short - 1:-1].mean()
    prev_l = closes[-g.ma_long - 1:-1].mean()

    position = context.portfolio.positions.get(security)
    holding = position is not None and position.total_amount > 0

    # ------------------- 1) 持仓期风控：止损 / 移动止盈 ------------------- #
    if holding:
        cost = position.avg_cost
        g.highest = max(g.highest, price)
        # 固定止损
        if price < cost * (1 - g.stop_loss):
            order_target_value(security, 0)
            log.info('触发止损：现价%.2f < 成本%.2f 的%.0f%%，清仓'
                     % (price, cost, (1 - g.stop_loss) * 100))
            g.highest = 0.0
            return
        # 移动止盈：从持仓最高价回撤过多
        if price < g.highest * (1 - g.trailing):
            order_target_value(security, 0)
            log.info('触发移动止盈：现价%.2f 从最高%.2f 回撤超%.0f%%，清仓'
                     % (price, g.highest, g.trailing * 100))
            g.highest = 0.0
            return

    # ------------------- 2) 均线择时信号 ------------------- #
    golden_cross = (prev_s <= prev_l) and (ma_s > ma_l)   # 金叉
    dead_cross = (prev_s >= prev_l) and (ma_s < ma_l)     # 死叉
    trend_up = price > ma_t                                # 趋势向上过滤

    if not holding and golden_cross and trend_up:
        # 买入：用可用现金满仓（预留缓冲）
        cash = context.portfolio.available_cash
        value = cash * (1 - g.cash_buffer)
        order_target_value(security, value)
        g.highest = price
        log.info('金叉买入：MA%d=%.2f 上穿 MA%d=%.2f，价%.2f'
                 % (g.ma_short, ma_s, g.ma_long, ma_l, price))

    elif holding and dead_cross:
        # 死叉卖出
        order_target_value(security, 0)
        log.info('死叉卖出：MA%d=%.2f 下穿 MA%d=%.2f，价%.2f'
                 % (g.ma_short, ma_s, g.ma_long, ma_l, price))
        g.highest = 0.0
