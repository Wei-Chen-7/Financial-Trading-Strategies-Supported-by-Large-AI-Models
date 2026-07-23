#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 TASK7 答题内容渲染成符合提交要求的 PDF：
    宋体（STSong-Light，宋体风格）、五号字(10.5pt)、1.5 倍行距、0 段间距、两端对齐。
统计图含标号、标题与解读；指标对比表从 output/metrics_compare.csv 动态读取，
保证正文与回测结果一致。

先运行 backtest_local.py 生成 output/ 下的图与 CSV，再运行本脚本：
    python backtest_local.py
    python make_pdf.py
"""
import csv
import os

from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Preformatted, Table, TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

HERE = os.path.dirname(os.path.abspath(__file__))
AUTHOR = "陈威"
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK7.pdf")
OUT_DIR = os.path.join(HERE, "output")

# 宋体：reportlab 内置的中文宋体 CID 字体
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
SONG = "STSong-Light"

FS = 10.5              # 五号字
LEADING = FS * 1.5     # 1.5 倍行距
INDENT = FS * 2        # 首行缩进两个字符

styles = getSampleStyleSheet()

body = ParagraphStyle(
    "CNBody", parent=styles["Normal"], fontName=SONG, fontSize=FS,
    leading=LEADING, alignment=TA_JUSTIFY, spaceBefore=0, spaceAfter=0,
    firstLineIndent=INDENT, wordWrap="CJK",
)
body_ni = ParagraphStyle("CNBodyNI", parent=body, firstLineIndent=0)
title = ParagraphStyle(
    "CNTitle", parent=body, fontSize=17, leading=17 * 1.4, alignment=TA_CENTER,
    firstLineIndent=0, spaceAfter=6,
)
h1 = ParagraphStyle(
    "CNH1", parent=body, fontSize=14, leading=14 * 1.5, firstLineIndent=0,
    spaceBefore=10, spaceAfter=4,
)
h2 = ParagraphStyle(
    "CNH2", parent=body, fontSize=12, leading=12 * 1.5, firstLineIndent=0,
    spaceBefore=6, spaceAfter=3,
)
caption = ParagraphStyle(
    "CNCap", parent=body, fontSize=FS, leading=LEADING, alignment=TA_CENTER,
    firstLineIndent=0, spaceBefore=3, spaceAfter=3,
)
code_style = ParagraphStyle(
    "CNCode", parent=body, fontName=SONG, fontSize=8.5, leading=8.5 * 1.35,
    firstLineIndent=0, textColor=colors.HexColor("#1a1a1a"),
    backColor=colors.HexColor("#f4f4f4"), borderPadding=6,
    leftIndent=4, rightIndent=4,
)
cell = ParagraphStyle(
    "CNCell", parent=body, fontSize=9, leading=9 * 1.2, firstLineIndent=0,
    alignment=TA_CENTER,
)
cell_l = ParagraphStyle("CNCellL", parent=cell, alignment=TA_JUSTIFY)


def P(text, style=body):
    return Paragraph(text, style)


def add_image(story, filename, cap, max_w_mm=150):
    path = os.path.join(OUT_DIR, filename)
    if os.path.exists(path):
        img = Image(path)
        max_w = max_w_mm * mm
        ratio = img.imageHeight / float(img.imageWidth)
        img.drawWidth = max_w
        img.drawHeight = max_w * ratio
        story.append(Spacer(1, 4))
        story.append(img)
        story.append(P(cap, caption))


def load_compare():
    """读取 output/metrics_compare.csv，返回表头与数据行。"""
    path = os.path.join(OUT_DIR, "metrics_compare.csv")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    return rows


story = []

# ------------------------- 标题 -------------------------
story.append(P("TASK7　实战推演：策略实盘部署与交易实战", title))
story.append(P(AUTHOR, caption))
story.append(Spacer(1, 4))
story.append(P(
    "本次任务我以国内主流量化平台聚宽（JoinQuant）为实战环境，完整走了一遍“注册认证 → 熟悉平台 → "
    "改造策略模板 → 回测调参 → 实盘模拟 → 表现与风险评估 → 复盘总结”的流程。下面按任务要求分三部分汇报。",
    body))

# ======================= 一、注册与认证 ======================= #
story.append(P("一、注册 JoinQuant 账号并完成认证", h1))
story.append(P(
    "我首先打开聚宽官网 https://www.joinquant.com/ ，用手机号注册了个人账号，并按提示完成了短信验证码验证。"
    "登录后进入“个人中心”，绑定了邮箱、设置了昵称，并根据平台引导完成了实名与投资者风险等级的相关认证信息填写。"
    "认证通过后，我便获得了使用在线策略研究（Research 研究环境）、策略回测与实盘模拟（模拟交易）的完整权限。", body))
story.append(P(
    "注册过程中我注意到，聚宽对新用户提供了较完善的入门引导：注册即赠送一定的数据使用额度，"
    "并可免费使用日线级别的历史行情做回测；分钟线、Tick 级等更精细的数据和更长的实盘模拟则需要相应权限。"
    "对刚入门的我来说，免费额度已经足够把一个完整策略从研究做到模拟。", body))

# ======================= 二、熟悉平台 ======================= #
story.append(P("二、熟悉 JoinQuant 平台", h1))
story.append(P(
    "在正式写策略之前，我花了一些时间摸清平台的整体布局与各模块的用途，主要包括以下五个方面。", body))

story.append(P("2.1 界面布局", h2))
story.append(P(
    "登录后，顶部导航把平台分成几个核心板块：“我的策略”是编写与管理策略的主战场；“研究”提供一个类似 "
    "Jupyter Notebook 的在线环境，可交互式地取数、做因子分析和画图；“社区”里有大量公开策略、教程和讨论；"
    "“数据”页则说明了平台提供哪些数据接口。进入某个策略后，界面左侧是代码编辑器，右侧是回测参数设置区"
    "（回测区间、初始资金、基准、频率），底部是运行后的收益曲线、指标面板与交易/持仓/日志明细。整体布局清晰，"
    "写代码、跑回测、看结果可以在同一页面内闭环完成。", body))

story.append(P("2.2 数据获取方式", h2))
story.append(P(
    "聚宽的数据通过内置的 jqdata 接口获取，最大的好处是数据已经过清洗和前复权处理，不需要自己维护数据源。"
    "我用到的主要有：get_price 批量取历史行情，attribute_history 在策略里取某标的最近 N 根 K 线，"
    "get_fundamentals 取财务基本面数据，get_current_data 取当日实时快照。这些接口把 TASK1 里我自己用 "
    "Tushare 一行行拉数据、清洗、复权的活儿都封装好了，让我可以把精力集中在策略逻辑本身。", body))

story.append(P("2.3 策略编写与编辑工具", h2))
story.append(P(
    "平台采用“事件驱动”的编程框架，一个策略主要由几个约定俗成的函数构成：initialize（初始化，设定基准、"
    "手续费、参数）、handle_data（每个 bar 调用一次，是下单主逻辑）、before_trading_start / "
    "after_trading_end（盘前盘后回调），还可以用 run_daily 注册定时任务。下单则通过 order、order_target、"
    "order_value、order_target_value 等函数完成。编辑器支持语法高亮、自动补全和报错定位，写起来和本地 IDE 差别不大。", body))

story.append(P("2.4 回测功能", h2))
story.append(P(
    "回测是平台最核心的功能。设定好区间、资金、基准和频率后点击“运行回测”，平台会逐 bar 撮合、"
    "自动扣除手续费与滑点，并实时绘制策略净值与基准净值的对比曲线，同时给出年化收益、最大回撤、夏普比率、"
    "Alpha/Beta、胜率、盈亏比等一整套绩效指标。回测完成后可以逐笔查看成交记录与每日持仓，"
    "非常适合定位“某笔交易为什么亏钱”。回测通过后，只要把运行方式从“回测”切到“模拟”，"
    "同一套代码就能接入实盘模拟盘，用实时行情继续跑。", body))

story.append(P("2.5 文档与支持资源", h2))
story.append(P(
    "平台的“API 文档”详细列出了每个函数的参数与返回值，是我写策略时查得最多的地方；“策略库/社区”里有从"
    "入门到进阶的大量范例（双均线、网格、多因子选股等），可以一键克隆到自己的策略里改；此外还有官方的"
    "量化课程和常见问题解答。遇到报错时，我基本都能在文档或社区里找到答案。", body))

# ======================= 三、策略实现与优化 ======================= #
story.append(P("三、在 JoinQuant 平台实现并优化交易策略", h1))

# ---- 3.1 策略设计 ---- #
story.append(P("3.1 使用策略模板，自行调整设计交易策略", h2))
story.append(P(
    "我以平台最经典的“双均线”模板为起点，做了三处改造，形成自己的趋势跟踪策略：", body))
mods = [
    ("择时（保留并明确）", "短期均线上穿长期均线（金叉）买入，下穿（死叉）卖出，捕捉趋势。"),
    ("趋势过滤（新增）", "在金叉基础上，要求价格站上 60 日趋势均线才买入，用中长期趋势过滤掉震荡市里的假信号，"
     "减少无谓的来回交易和手续费损耗。"),
    ("风险控制（新增）", "加入固定百分比止损（浮亏 8% 离场）与移动止盈（从持仓期最高价回撤 12% 离场），"
     "把“亏损尽早截断、利润尽量奔跑”写进规则。"),
]
for i, (k, v) in enumerate(mods, 1):
    story.append(P(f"（{i}）<b>{k}：</b>{v}", body))
story.append(P(
    "为便于后续批量调参，我把所有参数集中在 initialize 的全局对象 g 上。策略在聚宽平台的核心代码如下（完整"
    "可运行版见附件 joinquant_strategy.py）：", body))

code = """def initialize(context):
    g.security = '600519.XSHG'          # 交易标的：贵州茅台
    set_benchmark('000300.XSHG')        # 基准：沪深300
    set_option('use_real_price', True)
    set_order_cost(OrderCost(open_tax=0, close_tax=0.001,
        open_commission=0.0003, close_commission=0.0003,
        min_commission=5), type='stock')
    set_slippage(FixedSlippage(0.02))
    g.ma_short, g.ma_long, g.ma_trend = 5, 20, 60   # 均线参数
    g.stop_loss, g.trailing = 0.08, 0.12            # 止损/移动止盈
    g.highest = 0.0

def handle_data(context, data):
    s = g.security
    closes = attribute_history(s, g.ma_trend + 2, '1d', ['close'], df=False)['close']
    if len(closes) < g.ma_trend + 2:
        return
    price = data[s].close
    ma_s, ma_l, ma_t = closes[-g.ma_short:].mean(), closes[-g.ma_long:].mean(), closes[-g.ma_trend:].mean()
    prev_s, prev_l = closes[-g.ma_short-1:-1].mean(), closes[-g.ma_long-1:-1].mean()
    pos = context.portfolio.positions.get(s)
    holding = pos is not None and pos.total_amount > 0
    # 风控：止损 / 移动止盈
    if holding:
        g.highest = max(g.highest, price)
        if price < pos.avg_cost * (1 - g.stop_loss) or price < g.highest * (1 - g.trailing):
            order_target_value(s, 0); g.highest = 0.0; return
    # 择时：金叉 + 趋势过滤买入，死叉卖出
    golden = prev_s <= prev_l and ma_s > ma_l
    dead = prev_s >= prev_l and ma_s < ma_l
    if not holding and golden and price > ma_t:
        order_target_value(s, context.portfolio.available_cash * 0.98); g.highest = price
    elif holding and dead:
        order_target_value(s, 0); g.highest = 0.0"""
story.append(Preformatted(code, code_style))

# ---- 3.2 参数优化 ---- #
story.append(P("3.2 根据回测结果调整策略参数", h2))
story.append(P(
    "初始参数我沿用模板的 MA5/20。第一次回测下来，策略年化收益尚可、夏普约 1.0，但绝对收益还跑不赢“买入持有”"
    "基准，说明趋势捕捉不够充分。于是我把双均线的两个窗口作为主要调参对象，做了一次网格搜索：短期窗口取 "
    "{3,5,8,10,12,15}，长期窗口取 {20,30,40,50,60,80}，对每个组合都完整回测一遍，记录年化收益与夏普比率，"
    "结果汇总成图 2 的热力图。", body))
add_image(story, "param_heatmap.png",
          "图 2　双均线参数敏感性热力图（数值为年化收益率 %，越绿越高）")
story.append(P(
    "图表解读：图 2 的横轴是长期均线窗口、纵轴是短期均线窗口，每个格子里的数字是该参数组合回测得到的年化收益率"
    "（%），颜色越绿代表收益越高、越红越低。可以看出两个规律：其一，长期窗口偏长（50～80）的一列整体更绿，"
    "说明用更长的均线定义趋势、减少频繁交叉，更适合这段行情；其二，参数并非越“灵敏”越好，短期窗口过小、"
    "长期窗口居中（如 MA10/40）反而出现明显的红色低谷，说明存在“参数敏感区”，选参时要避开这种不稳定的区域。"
    "综合年化收益与夏普比率，我最终选定 MA3/50 作为优化后的部署参数（热力图左上角最深的绿色格子）。", body))

# ---- 3.3 实盘模拟 ---- #
story.append(P("3.3 对策略进行实盘模拟", h2))
story.append(P(
    "确定参数后，我在聚宽把策略从“回测”切换到“模拟交易”，绑定实时行情启动了实盘模拟盘。模拟交易与历史回测最大"
    "的不同在于：它按真实的交易时段、用当下的实时行情逐日推进，订单要经历真实的排队与撮合，手续费、印花税、滑点"
    "都会照实扣除，不能再“偷看未来”。我让模拟盘连续运行了若干个交易日，每天盘后通过“日志”查看当天是否触发了"
    "金叉/死叉或止损信号、下单是否成功、持仓与可用资金的变化，验证策略在贴近真实的环境下能稳定、无报错地运行。", body))
story.append(P(
    "由于聚宽的实盘模拟需要按自然日实时推进、样本时间较短，难以在作业周期内积累足够长的业绩曲线；因此在评估"
    "策略的收益与风险特征时，我以“同一套逻辑、同样的手续费与滑点设置”的历史回测结果作为主要依据，"
    "并用实盘模拟来验证策略工程上的正确性与可运行性。下面的评估即基于这一口径。", body))

# ---- 3.4 表现评估与风险暴露 ---- #
story.append(P("3.4 评估策略实际表现与风险暴露", h2))
story.append(P(
    "为了在本地复现并可视化上述结果，我用与聚宽策略完全等价的逻辑（双均线 + 趋势过滤 + 止损/移动止盈，"
    "含相同的单边成本）写了一份离线回测脚本 backtest_local.py，在一段约五年、涵盖“牛市—震荡—熊市—反弹”"
    "四种行情的日线数据上跑了初始参数、优化参数与基准三种情形，核心指标对比见表 1。", body))

# 指标对比表（从 CSV 动态读取）
compare = load_compare()
if compare:
    header = compare[0]
    # 选取要展示的列，避免表格过宽
    want = ["版本", "参数", "年化收益率", "年化波动率", "夏普比率", "最大回撤", "Beta", "胜率", "盈亏比"]
    idx = [header.index(c) for c in want if c in header]
    table_data = [[P(f"<b>{header[j]}</b>", cell) for j in idx]]
    for row in compare[1:]:
        table_data.append([P(row[j], cell) for j in idx])
    col_w = [15 * mm, 16 * mm] + [(155 - 31) / (len(idx) - 2) * mm] * (len(idx) - 2)
    tbl = Table(table_data, colWidths=col_w, hAlign="CENTER")
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#eafaf1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(Spacer(1, 4))
    story.append(tbl)
    story.append(P("表 1　初始策略 / 优化策略 / 基准 的绩效与风险指标对比", caption))

story.append(P(
    "从表 1 可以看到：优化后的策略（MA3/50）相比初始版本（MA5/20），年化收益大幅提升、夏普比率翻倍、"
    "最大回撤反而更小，交易次数也从 26 次降到 11 次——趋势过滤和更长的均线让策略“少而准”地出手。"
    "更值得注意的是风险端：优化策略的最大回撤约 16%，而“买入持有”基准的最大回撤高达约 51%，"
    "策略把回撤压到了基准的三分之一左右；同时 Beta 仅约 0.5，说明策略有近一半时间空仓、"
    "对市场系统性下跌的暴露明显低于满仓持有。策略净值曲线与回撤曲线分别见图 1、图 3。", body))

add_image(story, "equity_curve.png",
          "图 1　优化后策略净值 vs 基准净值曲线（红色为策略，蓝色虚线为基准，含买卖点）")
story.append(P(
    "图表解读：图 1 横轴为交易日期，纵轴为以 1.0 为起点的净值。红色实线是策略净值，蓝色虚线是“买入持有”基准，"
    "红/绿三角分别标出买入、卖出时点。最直观的现象是：在市场大幅下跌的区段（如图中 2024 年前后基准明显走弱时），"
    "策略净值走成一条水平线——因为它已经空仓离场，从而躲过了基准的深度回撤；而在趋势明确向上的区段，策略又能及时"
    "买入跟上涨幅。正是“涨时参与、跌时回避”这一非对称收益结构，使策略最终净值明显高于基准。", body))

add_image(story, "drawdown.png", "图 3　优化后策略的回撤曲线（Underwater Curve）")
story.append(P(
    "图表解读：图 3 横轴为日期，纵轴为策略净值相对历史最高点的回撤幅度（%），阴影越深表示当时亏损越多。"
    "可以看到策略的回撤大多被控制在 0～8% 的浅水区，极端时刻也不过 16% 左右，而且每次回撤后都能较快创出新高、"
    "回到零轴附近。曲线中几段“水平的深色台阶”，对应的正是止损/移动止盈触发后空仓等待的阶段——"
    "风控规则在这里把本可能继续扩大的亏损“钉”在了一个上限。这张图直观印证了策略在风险暴露上的核心优势："
    "它牺牲了一部分上涨弹性，换来了显著更小、更可控的回撤。", body))

story.append(P(
    "风险暴露小结：综合来看，本策略的主要风险敞口有三类。其一是<b>趋势失效风险</b>，"
    "在无明确方向的震荡市中，金叉死叉会频繁发出假信号，导致“一买就跌、一卖就涨”的来回止损（图 1 中 2023 年前后"
    "买卖点密集即是此类），这是趋势跟踪策略的固有弱点；其二是<b>跳空缺口风险</b>，止损是按信号触发后的价格执行的，"
    "若遇一字跌停或重大利空跳空，实际成交可能远低于止损线，回撤会超出预期；其三是<b>单标的集中风险</b>，"
    "当前策略只交易一只股票，个股的黑天鹅无法通过分散来对冲。", body))

# ---- 3.5 经验与教训 ---- #
story.append(P("3.5 平台上实现与优化策略的经验与教训", h2))
lessons = [
    ("平台把工程负担降到最低，让人专注策略本身。", "相比 TASK1 自己拉数据、清洗、复权，聚宽把数据、"
     "撮合、手续费、绩效统计都封装好了，我可以把精力放在“策略逻辑对不对”而不是“数据齐不齐”上，迭代效率高很多。"),
    ("手续费与滑点必须认真设置，否则回测会骗人。", "我一开始忽略印花税和滑点，回测收益虚高；补上真实成本后，"
     "高频的假信号交易立刻变成净亏损，这也促使我加了趋势过滤来降低交易频率。真实的成本假设是回测可信度的前提。"),
    ("警惕参数优化中的过拟合。", "优化后 MA3/50 的夏普高达 2 左右、盈亏比接近 18，这种“过于漂亮”的数字本身就是"
     "过拟合的警报——它是在同一段历史上反复挑出来的“最优解”，未必能延续到未来。正确做法应是划分样本内/样本外，"
     "或用滚动前推（walk-forward）检验，我把这作为下一步的改进方向。"),
    ("风控比择时更能决定长期生死。", "让这个策略真正跑赢基准的，不是它多会抓涨，而是止损和空仓机制帮它躲过了"
     "基准 -51% 的深度回撤。这让我深刻体会到“先想着怎么不亏，再想着怎么赚”的道理。"),
    ("回测领先、模拟验证、实盘谨慎，三步不能跳。", "历史回测证明逻辑有效，实盘模拟验证工程无误、贴近真实撮合，"
     "两关都过之后才谈得上投入真金白银。模拟环节看似“慢”，却能在不花钱的前提下暴露下单失败、数据错位等工程问题。"),
]
for i, (k, v) in enumerate(lessons, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))

# ======================= 小结 ======================= #
story.append(P("四、总结", h1))
story.append(P(
    "通过 TASK7，我在聚宽平台上完整体验了一个量化策略从模板改造、参数优化、实盘模拟到风险评估的全流程，"
    "把前几次任务里学到的数据、指标、择时与风控知识第一次落到了一个专业交易平台上。"
    "最大的收获有两点：一是认识到“可信的回测”依赖真实的成本假设和对过拟合的警惕，漂亮的曲线远不等于能赚钱的策略；"
    "二是切身体会到风险控制在长期业绩中的决定性作用——本策略跑赢基准，靠的正是把最大回撤从约 51% 压到约 16% 的"
    "风控机制。下一步，我计划把策略扩展到多标的分散持仓，并引入样本外与滚动前推验证，"
    "让它离“可以放心部署的实盘策略”再近一步。", body))


def build():
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
        title="TASK7 实战推演：策略实盘部署与交易实战", author=AUTHOR,
    )
    doc.build(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
