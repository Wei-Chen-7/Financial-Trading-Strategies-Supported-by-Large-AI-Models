#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 TASK6 答题内容渲染成符合提交要求的 PDF：
    宋体（STSong-Light）、五号字(10.5pt)、1.5 倍行距、0 段间距、两端对齐。
每个统计图含标号、标题与解读。

生成前请先运行 `python ml_strategy.py --demo --compare --long-short`，
在 output/ 下生成 5 张图，再运行本脚本：`python make_pdf.py`。
"""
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
OUT = os.path.join(HERE, "output")
AUTHOR = "陈威"
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK6.pdf")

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


def P(text, style=body):
    return Paragraph(text, style)


def add_image(story, filename, cap, max_w_mm=150):
    """插入 output/ 下的图，带标号标题；图不存在时给出占位提示。"""
    path = os.path.join(OUT, filename)
    if os.path.exists(path):
        img = Image(path)
        max_w = max_w_mm * mm
        ratio = img.imageHeight / float(img.imageWidth)
        img.drawWidth = max_w
        img.drawHeight = max_w * ratio
        story.append(Spacer(1, 4))
        story.append(img)
        story.append(P(cap, caption))
    else:
        story.append(P(f"（未找到图片 {filename}，请先运行 ml_strategy.py 生成）", caption))


story = []

# ------------------------- 标题 -------------------------
story.append(P("TASK6　智能决策者：用机器学习定制专属策略", title))
story.append(P(AUTHOR, caption))
story.append(Spacer(1, 4))
story.append(P(
    "本次任务我尝试把机器学习引入量化选股：用多因子数据训练一个「预测下一季度收益率」"
    "的排序模型，再据此每季度挑出预测收益最高的 30 只股票等权买入，"
    "和「整个市场的平均收益率」做对比回测，最后横向比较决策树、随机森林、"
    "线性回归三种模型的效果。下面按题目要求分四部分作答。", body))

# ============================================================= #
# 一、核心理念与优缺点
# ============================================================= #
story.append(P("一、机器学习交易策略的核心理念与优缺点", h1))
story.append(P("1.1 核心理念", h2))
story.append(P(
    "我的理解是，传统量化策略（如均线金叉、动量、单因子打分）往往由人手工设定"
    "「若干条规则 + 固定权重」；而基于机器学习的交易策略，是把「从行情/财务数据到未来收益」"
    "这件事当成一个<b>可学习的映射</b>，让算法自己从历史数据中拟合出因子与收益之间"
    "复杂的、可能非线性的关系，而不是由人拍脑袋定权重。", body))
story.append(P(
    "具体到本任务，核心理念可以概括为三步：（1）把每只股票在每个季度的"
    "「因子快照」当作一条样本的<b>自变量 X</b>，把它「未来一个季度的收益率」当作"
    "<b>应变量 y</b>；（2）用历史数据训练模型 f，使 f(X) 尽量逼近 y，本质是在学一个"
    "<b>横截面排序</b>——哪些股票会跑赢、哪些会跑输；（3）在样本外，每个季度用模型给"
    "全市场股票打分，买入分数最高的一篮子股票，从而把「预测」转化为「交易决策」。"
    "这也正是当下量价 / 多因子 alpha 策略、乃至许多「AI 量化」产品的底层范式。", body))

story.append(P("1.2 优点", h2))
pros = [
    ("能刻画非线性与交互效应。", "线性打分默认因子独立、线性可加；而决策树、随机森林、"
     "梯度提升、神经网络等能自动捕捉因子之间的非线性与交互（例如「小盘 + 高动量」"
     "才有效），表达能力更强。"),
    ("多因子融合、自动定权。", "面对几十上百个因子，人工调权几乎不可行；"
     "机器学习可以统一输入、由数据决定每个因子的贡献，并给出特征重要性辅助理解。"),
    ("适应性与可迭代。", "市场风格切换时，只要定期用最新数据滚动重训，"
     "模型就能自我更新，比固定规则更有适应性。"),
    ("纪律化、可回测、可复制。", "延续量化交易的共同优点——严格执行、可用历史数据"
     "客观回测、结果可复现，避免情绪化操作。"),
    ("可扩展到另类数据。", "文本、舆情、图像等非结构化数据也能经特征工程纳入模型，"
     "拓宽了信息来源。"),
]
for i, (k, v) in enumerate(pros, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))

story.append(P("1.3 缺点与风险", h2))
cons = [
    ("过拟合风险高。", "模型越复杂越容易「背下」历史噪声，样本内漂亮、样本外失效。"
     "必须靠训练/测试时间划分、交叉验证、正则化、限制树深等手段严防。"),
    ("金融数据信噪比极低。", "股票收益里绝大部分是噪声，真实可预测的 alpha 很弱"
     "（月度/季度 IC 常只有 0.02~0.10），远不如图像、语音任务「好学」。"),
    ("非平稳与结构突变。", "市场规律会随制度、风格、极端事件改变，历史规律可能失效，"
     "存在模型「衰减」问题，需要持续监控与滚动重训。"),
    ("可解释性差（黑箱）。", "复杂模型难以解释每笔决策的依据，给风控、合规与信任带来困难。"),
    ("前视偏差与数据泄露。", "若不小心把「未来信息」混进特征（如用了尚未公布的财报），"
     "回测会虚高，实盘一败涂地。"),
    ("忽略交易成本与容量。", "回测常忽略手续费、冲击成本、涨跌停/停牌与策略容量，"
     "换手过高的模型「纸面收益」会被成本吃掉。"),
]
for i, (k, v) in enumerate(cons, 1):
    story.append(P(f"（{i}）<b>{k}</b>{v}", body))
story.append(P(
    "我的体会是：机器学习不是「点石成金」，它放大的是「好数据 + 严谨方法论」的价值，"
    "同样也会放大「数据泄露 + 过拟合」的危害。所以做 ML 策略，"
    "把严格的样本外验证和风控放在第一位，比堆砌复杂模型更重要。", body))

# ============================================================= #
# 二、自变量因子与应变量
# ============================================================= #
story.append(P("二、常见的自变量因子与应变量定义", h1))
story.append(P(
    "在量化选股的机器学习模型里，通常把数据整理成一张「面板」：每一行是"
    "「某只股票 + 某个时间截面」，若干列是<b>自变量（因子）</b>，另有一列是"
    "<b>应变量（预测目标）</b>。下面分别说明。", body))

story.append(P("2.1 自变量：常见因子", h2))
story.append(P(
    "自变量因子是对股票某一时点特征的量化描述，我把常见因子按大类整理如下：", body))
factors = [
    ("动量 / 反转（Momentum / Reversal）", "过去一段时间的累计收益。中长期（如过去 12 个月）"
     "常表现为动量（强者恒强），短期（如过去 1 个月）常表现为反转。"),
    ("价值（Value）", "估值类因子，如市盈率倒数 1/PE（盈利收益率 E/P）、"
     "市净率倒数 1/PB（账面市值比 B/M）、股息率等，衡量「便宜与否」。"),
    ("规模（Size）", "流通市值或总市值（常取对数）。历史上小盘相对大盘有超额（规模效应）。"),
    ("质量 / 盈利（Quality）", "ROE、毛利率、资产周转率、盈利稳定性、财务杠杆等，"
     "衡量公司「好不好」。"),
    ("成长（Growth）", "营收增速、净利润增速、EPS 增速等。"),
    ("波动率 / 风险（Volatility）", "过去收益的标准差、Beta、特质波动率等。"
     "存在「低波异象」——低波动组合长期风险调整后收益反而更好。"),
    ("流动性 / 换手（Liquidity）", "换手率、成交额、Amihud 非流动性等，反映交易活跃度与拥挤度。"),
    ("技术指标（Technical）", "均线偏离、MACD、RSI、KDJ、布林带位置、量价背离等。"),
]
for i, (k, v) in enumerate(factors, 1):
    story.append(P(f"（{i}）<b>{k}</b>：{v}", body))
story.append(P(
    "工程上还有一个关键细节：由于不同股票、不同时间因子量纲差异很大，"
    "通常要按每个时间截面做<b>横截面标准化（z-score）</b>或分位数处理，"
    "并对极端值做去极值（winsorize），才能让模型「公平地」比较同一天不同股票的强弱。"
    "本任务用到的 7 个因子是：动量 mom、短期反转 reversal、规模 size、"
    "价值 value(1/PE)、账面市值比 bm(1/PB)、波动率 volatility、换手率 turnover。", body))

story.append(P("2.2 应变量：预测目标", h2))
story.append(P(
    "应变量是我们希望模型预测的目标，围绕「未来收益」有几种常见设计：", body))
labels = [
    ("未来收益率（回归目标）", "如未来一个季度 / 一个月的收益率 r(t+1)。"
     "这是最直接的目标，本任务即采用「下一季度收益率 fwd_ret」。"),
    ("未来收益的横截面排名（排序目标）", "把同一截面所有股票的未来收益转成分位排名（0~1）。"
     "因为选股本质是「排序」而非「预测绝对涨跌」，用排名做目标往往更稳健。"),
    ("涨跌方向 / 分组（分类目标）", "如「未来是否跑赢中位数」的 0/1 标签，"
     "或按未来收益分成「输家/中性/赢家」多类，转成分类问题。"),
    ("风险调整后收益", "如未来的信息比率、超额收益（相对基准）等，兼顾收益与风险。"),
]
for i, (k, v) in enumerate(labels, 1):
    story.append(P(f"（{i}）<b>{k}</b>：{v}", body))
story.append(P(
    "本任务我把应变量定义为<b>「下一季度收益率」fwd_ret（回归）</b>，"
    "同时额外保留了它的横截面分位排名 fwd_rank 以便理解为排序问题。"
    "训练时用 fwd_ret 做回归目标，交易时用模型对全市场的预测值排序、取 Top-30。"
    "特别要强调：应变量必须是「未来」的收益，且严格与「当期可得」的自变量在时间上对齐，"
    "绝不能让未来信息泄露进特征，否则回测结果不可信。", body))

# ============================================================= #
# 三、编程实现
# ============================================================= #
story.append(P("三、编程实现：从样本到策略回测", h1))
story.append(P(
    "我把完整流水线封装在 ml_strategy.py 的 MLTradingStrategy 类中，"
    "严格对应题目的 6 个小问。由于当前环境没有 Tushare token / 现成样本，"
    "我编写了一个带<b>真实因子结构</b>的合成面板数据生成器（120 只股票 × 44 个季度），"
    "让整条机器学习流程在离线环境下也能端到端、可复现地跑通；"
    "接口同时支持用 --samples 从真实 CSV 样本加载，替换数据即可用于实盘研究。", body))

story.append(P("3.1（小问1）加载存储的模型样本", h2))
story.append(P(
    "样本是一张面板表，每行 = 某股票某季度的「因子快照 + 未来一季度收益率」。"
    "load_samples() 优先从 CSV 读取并校验必需列，缺数据时自动生成合成样本：", body))
code1 = """def load_samples(self, path=None, demo=False):
    if not demo and path and os.path.exists(path):
        df = pd.read_csv(path)                 # 真实样本
        # 校验必需列：quarter, stock_code, 7个因子, fwd_ret
    else:
        df = generate_synthetic_panel()        # 合成样本(120股 x 44季度)
    return df.sort_values(["quarter", "stock_code"])"""
story.append(Preformatted(code1, code_style))

story.append(P("3.2（小问2）衍生自变量、设计应变量", h2))
story.append(P(
    "build_features() 负责衍生 / 校验因子：若样本只有原始财务行情列，"
    "则派生 value=1/PE、bm=1/PB、size=-log(市值) 等，再逐季度做横截面 z-score 标准化；"
    "build_label() 把应变量定为下一季度收益率 fwd_ret，并附上其横截面分位排名 fwd_rank。", body))
code2 = """# 逐季度横截面标准化，消除量纲、便于同截面比较
for c in FEATURE_COLS:
    g = df.groupby("quarter")[c]
    df[c] = (df[c] - g.transform("mean")) / (g.transform("std") + 1e-9)
# 应变量：下一季度收益率(回归目标) + 其横截面分位排名(排序视角)
df["fwd_rank"] = df.groupby("quarter")["fwd_ret"].rank(pct=True)"""
story.append(Preformatted(code2, code_style))

story.append(P("3.3（小问3）划分训练/测试集，构建并训练模型", h2))
story.append(P(
    "金融数据是时间序列，<b>绝不能随机打乱切分</b>，否则会用「未来」预测「过去」造成信息泄露。"
    "我按季度时间先后切分：前 60% 的季度（26 个）训练，后 40%（18 个，2020Q3~2024Q4）"
    "留作样本外回测。模型用 scikit-learn 的回归器，可切换决策树 / 随机森林 / 线性回归：", body))
code3 = """# 按时间划分，杜绝未来信息泄露
quarters = sorted(df["quarter"].unique())
n_train = int(len(quarters) * 0.6)
train = df[df["quarter"].isin(quarters[:n_train])]
test  = df[df["quarter"].isin(quarters[n_train:])]

# 构建并训练随机森林(限制深度与叶子样本数，抑制过拟合)
model = RandomForestRegressor(n_estimators=300, max_depth=6,
                              min_samples_leaf=50, max_features="sqrt",
                              random_state=42, n_jobs=-1)
model.fit(train[FEATURE_COLS].values, train["fwd_ret"].values)"""
story.append(Preformatted(code3, code_style))

story.append(P("3.4（小问4）基于模型建立策略，计算每季度收益率", h2))
story.append(P(
    "策略规则很直接：在测试集的每个季度，用模型预测全市场股票的下一季度收益，"
    "选预测值最高的 30 只等权买入、持有一个季度；策略当季收益 = 这 30 只股票"
    "「真实」收益率的均值。市场基准 = 当季全体股票收益率的等权平均。", body))
code4 = """for q in test_quarters:                     # 逐季度回测
    cur  = test[test["quarter"] == q]
    pred = model.predict(cur[FEATURE_COLS].values)   # 预测下一季度收益
    actual = cur["fwd_ret"].values
    top = np.argsort(pred)[::-1][:30]                # 选预测最高的30只
    strat_ret.append(actual[top].mean())            # 策略当季收益(等权)
    market_ret.append(actual.mean())                # 市场平均收益"""
story.append(Preformatted(code4, code_style))

story.append(P("3.5（小问5）回测策略：核心指标与图形", h2))
story.append(P(
    "把每季度收益率串起来，即可计算核心回测指标：累计收益率、年化收益率、"
    "年化波动率、夏普比率、最大回撤、季度胜率（跑赢市场的季度占比），"
    "以及衡量模型选股能力的<b>排序 IC</b>（预测值与真实收益的 Spearman 秩相关）。"
    "以随机森林为例，样本外回测结果如下表（测试期 2020Q3~2024Q4，共 18 个季度）：", body))

# 指标对比表：随机森林 vs 市场
tbl_data = [
    ["指标", "ML策略(随机森林)", "市场平均"],
    ["累计收益率", "25.85%", "-17.27%"],
    ["年化收益率", "5.24%", "-4.13%"],
    ["年化波动率", "14.40%", "12.91%"],
    ["夏普比率", "0.36", "-0.32"],
    ["最大回撤", "-17.86%", "-35.66%"],
    ["季度胜率(跑赢市场)", "83.33%", "—"],
    ["平均排序IC", "0.160", "—"],
]
tbl = Table(tbl_data, colWidths=[52 * mm, 50 * mm, 40 * mm], hAlign="CENTER")
tbl.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, -1), SONG),
    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495e")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#b0b0b0")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]))
story.append(P("表 1　随机森林选股策略 vs 市场平均 核心指标对比", caption))
story.append(tbl)
story.append(Spacer(1, 4))
story.append(P(
    "可以看到，同一段行情里市场平均是亏钱的（累计 -17.27%），"
    "而随机森林选股策略取得了 +25.85% 的累计收益、约 9 个百分点的年化超额，"
    "最大回撤也从 -35.66% 收窄到 -17.86%，且有 83% 的季度跑赢市场——"
    "说明模型确实学到了有效的横截面排序信号。下面用四张图直观展示。", body))

add_image(story, "cumulative.png", "图 1　ML 选股策略 vs 市场平均 净值曲线（随机森林，Top30）")
story.append(P(
    "图表解读：图 1 横轴为季度，纵轴为净值（初始=1）。红色实线为策略净值，"
    "蓝色虚线为市场平均净值。可以看到两条曲线在测试期初期同步上行，但随后市场持续走弱、"
    "净值跌破 1（最低约 0.78），策略却始终稳稳压制在市场之上，尤其在 2023 年市场大幅回撤时"
    "策略回撤明显更浅。这条「策略在上、市场在下」的持续劈叉，正是模型选股超额收益的直观体现。", body))

add_image(story, "quarterly.png", "图 2　各季度收益率对比（策略 vs 市场）")
story.append(P(
    "图表解读：图 2 逐季度对比策略（红）与市场（蓝）的收益率。"
    "绝大多数季度里红柱高于蓝柱：市场上涨时策略涨得更多，市场下跌时策略跌得更少甚至逆势翻红。"
    "这与「季度胜率 83%」一致，说明超额收益不是靠个别季度的运气，而是较为稳定地逐季累积出来的。", body))

add_image(story, "importance.png", "图 3　随机森林因子重要性")
story.append(P(
    "图表解读：图 3 是随机森林给出的因子重要性排序。动量、反转、价值、账面市值比等因子"
    "贡献靠前，与合成数据里预设的定价逻辑（动量正向、反转与波动率负向、价值正向）基本吻合，"
    "也和现实中这些经典因子长期有效的经验一致。特征重要性为「黑箱」模型提供了一定的可解释性，"
    "帮助我们理解模型到底在依赖哪些信息做决策。", body))

story.append(P("3.6（小问6）对比决策树、随机森林等模型的效果", h2))
story.append(P(
    "在完全相同的训练/测试划分下，我用同一套因子分别训练决策树、随机森林、线性回归三种模型，"
    "各自跑一遍 Top-30 选股回测，结果汇总如表 2、图 4：", body))

tbl2 = [
    ["模型", "累计收益", "年化收益", "夏普", "最大回撤", "季度胜率", "排序IC"],
    ["决策树", "5.89%", "1.28%", "0.10", "-20.74%", "77.8%", "0.110"],
    ["随机森林", "25.85%", "5.24%", "0.36", "-17.86%", "83.3%", "0.160"],
    ["线性回归", "32.55%", "6.46%", "0.45", "-18.01%", "100%", "0.201"],
    ["市场平均", "-17.27%", "-4.13%", "-0.32", "-35.66%", "—", "—"],
]
t2 = Table(tbl2, colWidths=[24 * mm, 22 * mm, 22 * mm, 16 * mm, 24 * mm, 20 * mm, 18 * mm],
           hAlign="CENTER")
t2.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (-1, -1), SONG),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495e")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#b0b0b0")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]))
story.append(P("表 2　三种模型 + 市场基准 的回测指标对比", caption))
story.append(t2)
story.append(Spacer(1, 4))

add_image(story, "compare.png", "图 4　决策树 / 随机森林 / 线性回归 效果对比")
story.append(P(
    "图表解读：图 4 从年化收益、年化超额、夏普比率、平均排序 IC 四个维度对比三种模型。"
    "三者都显著跑赢了同期亏损的市场，验证了「机器学习选股」这一思路的有效性；"
    "但三者也有明显差异：<b>单棵决策树最弱</b>（年化仅 1.28%），因为它方差大、容易过拟合、"
    "预测粗糙；<b>随机森林明显优于单棵树</b>，因为它用 Bagging 集成多棵树、平滑了噪声、更稳健；"
    "有意思的是<b>线性回归在本数据上最好</b>（年化 6.46%、IC 0.20）。", body))
story.append(P(
    "我对「线性回归反而最好」这一现象的理解是：本任务的合成数据里，因子与收益之间是"
    "<b>近似线性</b>的关系，此时线性模型「用对了先验」、参数少、几乎不会过拟合，"
    "自然表现最佳；而随机森林更擅长非线性/交互结构，在纯线性、强噪声的场景下反而"
    "会因为「切分噪声」损失一点效率。这恰恰印证了一个重要观点——<b>没有普适最优的模型，"
    "模型好坏取决于它的假设是否匹配数据的真实结构</b>。在真实市场里，"
    "收益与因子常存在非线性和交互，届时随机森林、梯度提升等往往会体现出相对线性模型的优势；"
    "实践中通常需要用样本外表现来做最终选择。", body))

# ============================================================= #
# 四、附加题
# ============================================================= #
story.append(P("四、附加题：自选数据构建模型并设计投资策略", h1))
story.append(P(
    "附加题我在同一套因子数据上，换了一种<b>策略构造方式</b>来「定制专属策略」："
    "把前面的「纯多头 Top-30」升级为<b>多空对冲（市场中性）策略</b>——"
    "每季度用随机森林打分后，<b>买入预测最高的 30 只（多头）、同时卖空预测最低的 30 只（空头）</b>，"
    "策略收益 = 多头收益 − 空头收益。这样做的目的是<b>剥离市场整体涨跌（Beta）</b>，"
    "只赚取模型「排序能力」本身带来的纯 alpha，从而降低组合波动。", body))
code5 = """order = np.argsort(pred)[::-1]          # 按预测收益从高到低排序
long_ret  = actual[order[:30]].mean()  # 多头:预测最高的30只
short_ret = actual[order[-30:]].mean() # 空头:预测最低的30只
strat_ret.append(long_ret - short_ret) # 多空对冲收益(市场中性)"""
story.append(Preformatted(code5, code_style))
story.append(P(
    "回测结果非常亮眼：多空对冲策略在测试期取得累计收益 127.49%、年化约 20.04%，"
    "而年化波动率仅 5.18%、夏普比率高达 3.87、最大回撤几乎为 0、100% 的季度都是正收益。"
    "对比之下同期市场是 -17.27%。净值曲线见图 5：", body))
add_image(story, "long_short.png", "图 5　多空对冲策略 vs 市场平均 净值曲线（附加题）")
story.append(P(
    "图表解读：图 5 中多空对冲策略（红线）几乎是一条稳健向上的直线，"
    "与剧烈波动、总体向下的市场（蓝虚线）形成鲜明对比。原因在于：多空对冲同时持有多头和空头，"
    "市场普涨普跌时多空两端相互抵消，组合几乎不承担市场 Beta，"
    "赚到的是「好股票跑赢差股票」这一相对收益，因此波动小、回撤浅、夏普极高。", body))
story.append(P(
    "需要客观说明的是：图 5 这样近乎完美的曲线，很大程度上得益于合成数据的信号较干净、"
    "且未计入交易成本、融券成本与做空限制（A 股做空门槛较高）。"
    "在真实市场中，多空策略的夏普通常远没有这么高，还要面对借券难、冲击成本、"
    "以及模型 alpha 衰减等现实约束。但这个实验清晰地演示了一个重要思想——"
    "<b>同一个预测模型，配合不同的策略构造（纯多头 / 多空对冲 / 加杠杆 / 行业中性等），"
    "可以定制出风险收益特征迥异的「专属策略」</b>，这正是本任务标题「智能决策者：定制专属策略」"
    "的核心含义。", body))

# ============================================================= #
# 五、小结
# ============================================================= #
story.append(P("五、总结与体会", h1))
story.append(P(
    "通过本任务，我完整走通了一条「机器学习量化选股」的流水线："
    "加载样本 → 衍生因子(自变量) / 设计标签(应变量) → 按时间划分训练集与测试集 → "
    "训练模型 → Top-N 选股 → 逐季度回测 → 计算核心指标与画图 → 多模型横向对比 → "
    "附加的多空对冲策略。几点主要体会：其一，机器学习把选股问题转化为"
    "「学习因子到未来收益的横截面排序」，能融合多因子、刻画非线性；"
    "其二，模型没有「最优解」，要用严格的样本外回测来选择，警惕过拟合与数据泄露；"
    "其三，预测只是第一步，如何把预测转化为策略（选多少只、纯多头还是多空、如何控风险）"
    "同样决定了最终的风险收益特征。把这套框架接上真实数据与合理的交易成本假设，"
    "就能为后续更贴近实盘的研究打下基础。", body))
story.append(Spacer(1, 6))
story.append(P(
    "附：本任务代码见 ml_strategy.py，复现命令为 "
    "python ml_strategy.py --demo --compare --long-short；"
    "运行环境依赖见 requirements.txt。", body_ni))


def build():
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
        title="TASK6 用机器学习定制专属策略", author=AUTHOR,
    )
    doc.build(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
