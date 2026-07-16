#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 TASK5 答题内容渲染成符合提交要求的 PDF：
    宋体（STSong-Light，宋体风格）、五号字(10.5pt)、1.5 倍行距、0 段间距、两端对齐。
统计图含标号、标题与解读。

运行前请先执行 `python generate_figures.py` 生成 output/ 下的图表与指标 CSV。
输出：陈威TASK5.pdf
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
OUT_PDF = os.path.join(HERE, f"{AUTHOR}TASK5.pdf")
OUT = os.path.join(HERE, "output")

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
# 列表 / 无缩进正文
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
    "CNCode", parent=body, fontName=SONG, fontSize=9, leading=9 * 1.35,
    firstLineIndent=0, textColor=colors.HexColor("#1a1a1a"),
    backColor=colors.HexColor("#f4f4f4"), borderPadding=6,
    leftIndent=4, rightIndent=4,
)


def P(text, style=body):
    return Paragraph(text, style)


def add_image(story, path, width_mm, cap_text):
    """按比例插入图片并加图注。"""
    if not os.path.exists(path):
        story.append(P(f"[缺少图片：{os.path.basename(path)}，请先运行 generate_figures.py]", caption))
        return
    img = Image(path)
    max_w = width_mm * mm
    ratio = img.imageHeight / float(img.imageWidth)
    img.drawWidth = max_w
    img.drawHeight = max_w * ratio
    story.append(Spacer(1, 4))
    story.append(img)
    story.append(P(cap_text, caption))


def metrics_table(csv_path, table_no, title_text):
    """把指标 CSV 读成一个带标题的表格 flowable 列表。"""
    flows = [P(f"表{table_no}　{title_text}", caption)]
    if not os.path.exists(csv_path):
        flows.append(P(f"[缺少数据：{os.path.basename(csv_path)}]", caption))
        return flows
    with open(csv_path, encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    data = [[P(c, ParagraphStyle("cell", parent=body_ni, alignment=TA_CENTER,
                                 fontSize=9.5, leading=9.5 * 1.3)) for c in r]
            for r in rows]
    tbl = Table(data, hAlign="CENTER", colWidths=[70] + [62] * (len(rows[0]) - 1))
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#888888")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe7ef")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    flows.append(tbl)
    return flows


story = []

# ------------------------- 标题 -------------------------
story.append(P("TASK5　AI 交易引擎：机器学习算法与场景应用", title))
story.append(P(AUTHOR, caption))
story.append(Spacer(1, 4))
story.append(P(
    "本次任务我围绕分类型机器学习算法展开学习与实践：先梳理逻辑回归、决策树、随机森林三类"
    "常用分类算法的原理，再理解混淆矩阵、ROC 曲线、AUC 等模型评价指标，最后用 Python 与 "
    "scikit-learn 完整跑通「加载数据 → 划分训练/测试集 → 训练分类模型 → 评估并计算 AUC → "
    "绘制 ROC 曲线」的流程，并把它迁移到量化交易中的股票涨跌分类场景。", body))

# ========================= 一 =========================
story.append(P("一、分类型机器学习算法", h1))
story.append(P(
    "机器学习按标签形式大致分为监督学习与无监督学习。分类（Classification）属于监督学习，"
    "特点是应变量（标签）为离散的类别；当类别只有两种、通常用 0 和 1 表示时，称为二分类问题。"
    "本次用到的乳腺癌数据集（0 恶性 / 1 良性）以及量化中的股票「涨 / 跌」判断都是典型的二分类。"
    "下面我分别整理逻辑回归、决策树、随机森林三种算法。", body))

story.append(P("1. 逻辑回归（Logistic Regression）", h2))
story.append(P(
    "逻辑回归虽然名字里带「回归」，本质上却是一种分类算法。它先像线性回归那样对特征做线性"
    "加权求和得到 z = w·x + b，再通过 Sigmoid 函数 σ(z)=1/(1+e^(−z)) 把结果压缩到 (0,1) 区间，"
    "作为样本属于正类的概率。以 0.5 为默认阈值：概率大于阈值判为 1，否则判为 0。模型训练时"
    "通过最大似然估计（等价于最小化交叉熵损失）来求解权重 w。它的优点是简单、训练快、可解释"
    "性强——每个特征的系数正负与大小直接反映其对结果的影响方向和强度，并且输出的是概率，"
    "天然适合排序与设定阈值；缺点是本质为线性分类器，对特征与标签之间复杂的非线性关系刻画"
    "能力有限。在量化中，逻辑回归常用来根据财务/技术指标估计一只股票「上涨」的概率。", body))

story.append(P("2. 决策树（Decision Tree）", h2))
story.append(P(
    "决策树是一种树形结构的分类模型，它模拟人「层层设问」的判断过程：从根节点开始，每个内部"
    "节点针对某个特征设一个判别条件（如「ROE 是否大于 12%」），根据样本是否满足条件把数据"
    "分到不同子节点，一路向下，直到叶子节点给出类别。构建时算法在每个节点上选择使「不纯度」"
    "下降最多的特征与切分点，常用的不纯度度量是基尼系数（Gini）或信息熵（Entropy）。它的最大"
    "优点是直观、可解释，决策路径可以画成一棵树、像一套 if-else 规则，且对特征量纲不敏感、无需"
    "标准化；缺点是单棵树容易过拟合——树长得越深越会把训练集里的噪声也学进去，导致在测试集上"
    "表现不稳定。实践中常通过限制最大深度、叶子最小样本数等方式做「剪枝」来抑制过拟合。", body))

story.append(P("3. 随机森林（Random Forest）", h2))
story.append(P(
    "随机森林是集成学习中 Bagging 思想的代表，它不是训练一棵树，而是训练很多棵决策树再「投票」。"
    "它引入两重随机性：一是对训练样本做有放回抽样（Bootstrap），让每棵树看到的数据略有不同；"
    "二是每次分裂节点时只从随机抽取的一部分特征里挑最优切分。最终分类结果由所有树多数投票"
    "（或概率平均）决定。这种「集体决策」通过降低方差显著缓解了单棵决策树的过拟合问题，通常"
    "精度更高、也更稳健；同时它还能给出特征重要性排序，帮助我们判断哪些指标对预测最关键。"
    "代价是模型不再是一棵可读的树，可解释性下降，训练和预测的计算量也更大。在量化选股中，"
    "随机森林是把多因子（估值、成长、动量等）非线性组合起来做涨跌/优劣分类的常用工具。", body))

# ========================= 二 =========================
story.append(P("二、机器学习模型评价指标", h1))
story.append(P(
    "模型训练完成后必须用客观指标评估其在「没见过的数据」上的表现。对分类模型而言，仅看准确率"
    "往往不够（尤其在正负样本不均衡时），因此需要混淆矩阵、ROC 曲线与 AUC 等更细致的工具。", body))

story.append(P("1. 混淆矩阵（Confusion Matrix）", h2))
story.append(P(
    "混淆矩阵是评估分类结果的基础，它是一张 2×2 的表格（二分类），把预测类别与真实类别交叉统计。"
    "以正类为 1、负类为 0 为例，四个格子分别是：", body))
for k, v in [
    ("TP（真正例，True Positive）", "真实为 1、预测也为 1，即「正确地判为正」。"),
    ("TN（真反例，True Negative）", "真实为 0、预测也为 0，即「正确地判为负」。"),
    ("FP（假正例，False Positive）", "真实为 0、却被预测成 1，即「误报」（第一类错误）。"),
    ("FN（假反例，False Negative）", "真实为 1、却被预测成 0，即「漏报」（第二类错误）。"),
]:
    story.append(P(f"·<b>{k}</b>：{v}", body_ni))
story.append(P(
    "由这四个数可以派生出一系列指标：准确率 Accuracy=(TP+TN)/总数，衡量整体判对的比例；"
    "精确率 Precision=TP/(TP+FP)，即「预测为正的里面有多少真的是正」，关注误报；召回率 "
    "Recall=TP/(TP+FN)，即「真正的正类里有多少被找了出来」，关注漏报；F1 值为精确率与召回率的"
    "调和平均，兼顾二者。在量化交易里，如果把「上涨」当正类，精确率对应「预测会涨的股票里真正"
    "涨了的比例」，直接关系到资金投出去的胜率，往往是我最关心的指标之一。", body))

story.append(P("2. ROC 曲线（Receiver Operating Characteristic）", h2))
story.append(P(
    "很多分类模型（如逻辑回归、随机森林）输出的是概率，需要设定一个阈值才能得到 0/1 判定。"
    "阈值取得高，判为正的样本少、精确但可能漏报多；阈值取得低则相反。ROC 曲线正是为了摆脱"
    "对单一阈值的依赖：它把阈值从 1 连续滑动到 0，在每个阈值下计算两个量——真正例率 "
    "TPR=TP/(TP+FN)（即召回率、灵敏度）作为纵轴，假正例率 FPR=FP/(FP+TN)（1−特异度）作为横轴，"
    "把这些点连成一条曲线。曲线越向左上角凸（TPR 高而 FPR 低），说明模型在各种阈值下都能"
    "较好地把正负类分开；图中对角虚线代表「随机猜测」的基准，曲线越远离它、越靠左上就越好。", body))

story.append(P("3. AUC（Area Under Curve）", h2))
story.append(P(
    "AUC 就是 ROC 曲线下方的面积，用一个 0~1 之间的数把整条曲线的好坏概括成单一指标，便于横向"
    "比较不同模型。它有一个直观的概率解释：随机抽一个正样本和一个负样本，模型给正样本打的分"
    "（预测概率）高于负样本的概率，就等于 AUC。取值含义大致为：AUC=0.5 相当于随机猜测（毫无"
    "区分力）；0.5~0.7 区分能力较弱；0.7~0.9 较好；0.9 以上非常优秀；等于 1 则是完美分类。"
    "AUC 的一大优点是不依赖具体阈值、且对类别不平衡相对稳健，因此常被用作分类模型的首选综合"
    "评价指标——本次任务第 4 步要求计算的正是它。", body))

# ========================= 三 =========================
story.append(P("三、Python 编程实现", h1))
story.append(P("3.1 实现思路与流程", h2))
story.append(P(
    "我用 scikit-learn 搭了一个分类引擎，按任务要求依次完成五步：（1）加载分类数据，主数据集"
    "选用 sklearn 内置的乳腺癌二分类数据集（应变量 0 恶性 / 1 良性，569 个样本、30 个特征）；"
    "（2）用 train_test_split 按 7:3 划分训练集与测试集，并用 stratify 保持正负比例一致，同时对"
    "特征做标准化（只在训练集上拟合，避免数据泄露）；（3）分别构建并训练逻辑回归、决策树、"
    "随机森林三个模型；（4）在测试集上评估，计算混淆矩阵、准确率/精确率/召回率/F1 以及 AUC；"
    "（5）绘制三个模型的 ROC 曲线做对比。核心代码如下：", body))

code = """from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, roc_curve, auc
import matplotlib.pyplot as plt

# 1) 加载分类数据（应变量为 0/1）
data = load_breast_cancer()
X, y = data.data, data.target

# 2) 划分训练集 / 测试集（7:3），并标准化
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y)
scaler = StandardScaler().fit(X_tr)
X_tr, X_te = scaler.transform(X_tr), scaler.transform(X_te)

# 3) 构建并训练分类模型
models = {
    "逻辑回归": LogisticRegression(max_iter=1000, random_state=42),
    "决策树":   DecisionTreeClassifier(max_depth=4, random_state=42),
    "随机森林": RandomForestClassifier(n_estimators=200, random_state=42),
}

plt.figure(figsize=(8, 7))
for name, model in models.items():
    model.fit(X_tr, y_tr)
    y_score = model.predict_proba(X_te)[:, 1]     # 取正类概率
    # 4) 评估：混淆矩阵 + AUC
    cm = confusion_matrix(y_te, model.predict(X_te))
    fpr, tpr, _ = roc_curve(y_te, y_score)
    roc_auc = auc(fpr, tpr)
    print(name, "AUC =", round(roc_auc, 4))
    # 5) 画 ROC 曲线
    plt.plot(fpr, tpr, label=f"{name}（AUC={roc_auc:.3f}）")

plt.plot([0, 1], [0, 1], "--", color="gray")     # 随机猜测基准线
plt.xlabel("假正例率 FPR"); plt.ylabel("真正例率 TPR")
plt.legend(); plt.savefig("roc_curve.png", dpi=150)"""
story.append(Preformatted(code, code_style))
story.append(Spacer(1, 4))
story.append(P(
    "为便于复用，我把上述逻辑封装进 ml_engine.py 的 ClassificationEngine 类，并支持命令行："
    "python ml_engine.py 跑乳腺癌数据集，python ml_engine.py --dataset stock 跑股票分类场景。", body))

story.append(P("3.2 运行结果与模型评估", h2))
story.append(P(
    "训练集 398 条、测试集 171 条。三个模型在测试集上的评估指标汇总如表 1，其中 AUC 是重点。", body))
for f in metrics_table(os.path.join(OUT, "cancer_metrics.csv"), 1,
                       "乳腺癌数据集上三种模型的评估指标"):
    story.append(f)
story.append(Spacer(1, 4))
story.append(P(
    "从表 1 可以看出，三个模型的 AUC 都很高：逻辑回归 0.998、随机森林 0.992、决策树 0.925。"
    "逻辑回归和随机森林明显优于单棵决策树，这与前面「集成能降低单棵树过拟合」的分析一致；"
    "在这份特征区分度很高的数据上，线性的逻辑回归甚至取得了最好的 AUC。下面结合三张图进一步解读。", body))

add_image(story, os.path.join(OUT, "cancer_roc.png"), 135,
          "图 1　三种分类模型的 ROC 曲线对比（乳腺癌数据集）")
story.append(P(
    "图表解读：图 1 横轴为假正例率 FPR、纵轴为真正例率 TPR，对角灰色虚线是随机猜测基准。"
    "三条曲线都紧贴左上角、远离对角线，说明三个模型都有很强的区分能力；逻辑回归（蓝）与随机"
    "森林（红）几乎贴着左上角，对应最高的 AUC，决策树（绿）略靠内侧，AUC 相对低一些。图中"
    "曲线越靠左上、下方面积（AUC）越大，模型越好——这与表 1 的数值排序完全吻合。", body))

add_image(story, os.path.join(OUT, "cancer_confusion.png"), 115,
          "图 2　随机森林模型在测试集上的混淆矩阵")
story.append(P(
    "图表解读：图 2 是随机森林在 171 个测试样本上的混淆矩阵，行是真实类别、列是预测类别。"
    "左上真阴性 TN=58（恶性正确判为恶性）、右下真正例 TP=103（良性正确判为良性），二者占了"
    "绝大多数，说明预测基本正确；右上假正例 FP=6（把恶性误判为良性）、左下假反例 FN=4（把良性"
    "误判为恶性）都很少。由此可算出准确率≈(58+103)/171≈94.2%，与表 1 一致。在医疗场景里，把"
    "恶性误判为良性（FP）的代价更高，混淆矩阵能让我清楚看到这类错误的多少，这是单看准确率做不到的。", body))

add_image(story, os.path.join(OUT, "cancer_importance.png"), 135,
          "图 3　随机森林模型的特征重要性排序（前 10 名）")
story.append(P(
    "图表解读：图 3 是随机森林输出的特征重要性排序。可以看到「worst perimeter（最差周长）」"
    "「worst area（最差面积）」「worst concave points（最差凹点数）」等描述细胞核形态的指标"
    "重要性最高，说明模型主要依据这些形态特征来区分良恶性。这种可解释性正是树模型相对于「黑箱」"
    "的优势——迁移到量化选股中，同样的方法可以告诉我哪些财务/技术因子对预测涨跌贡献最大。", body))

story.append(P("3.3 场景应用：股票财务指标分类", h2))
story.append(P(
    "为把方法落到量化交易，我又构造了一份「股票财务指标 → 次期涨跌」的分类数据集：自变量为"
    "PE、PB、ROE、营收增速、资产负债率、换手率、动量等常见因子，应变量为下一期收益是否为正"
    "（1 上涨 / 0 下跌）。用完全相同的流程训练与评估，结果如表 2、ROC 曲线如图 4。", body))
for f in metrics_table(os.path.join(OUT, "stock_metrics.csv"), 2,
                       "股票分类场景下三种模型的评估指标"):
    story.append(f)
add_image(story, os.path.join(OUT, "stock_roc.png"), 135,
          "图 4　三种分类模型的 ROC 曲线对比（股票分类场景）")
story.append(P(
    "图表解读：与乳腺癌数据集相比，图 4 中三条曲线离左上角明显更远，AUC 降到 0.6~0.78 之间"
    "（逻辑回归 0.777、随机森林 0.755、决策树仅 0.599）。这非常真实地反映了金融市场「信噪比低、"
    "可预测性弱」的特点——股票涨跌本就难以精确预测，模型只能抓住一部分规律，AUC 略高于随机猜测"
    "（0.5）已属不易。这也提醒我：在量化实践中，不能盲目追求训练集上的高精度，更要警惕过拟合，"
    "并结合严格的回测与风险控制来使用模型的预测结果。", body))

story.append(P("3.4 小结", h2))
story.append(P(
    "通过本次任务，我完整实践了一个分类型机器学习的最小闭环：加载数据 → 划分训练/测试集 → "
    "训练逻辑回归/决策树/随机森林 → 用混淆矩阵和 AUC 评估 → 绘制 ROC 曲线，并理解了这些指标"
    "背后的含义。更重要的是，我把同一套方法从乳腺癌诊断迁移到了股票涨跌分类，切身体会到机器"
    "学习在量化交易中的价值与局限——它能从多因子中挖掘非线性规律辅助决策，但金融数据的低信噪比"
    "决定了必须以严谨的评估和风控为前提。这为我后续在 AI 交易引擎中应用更复杂的模型打下了基础。", body))


def build():
    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22 * mm, bottomMargin=22 * mm,
        title="TASK5 AI交易引擎：机器学习算法与场景应用", author=AUTHOR,
    )
    doc.build(story)
    print("PDF 已生成:", OUT_PDF)


if __name__ == "__main__":
    build()
