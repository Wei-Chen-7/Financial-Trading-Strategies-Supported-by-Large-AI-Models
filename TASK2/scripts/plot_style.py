# -*- coding: utf-8 -*-
"""matplotlib 中文绘图公共配置。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 注册环境中可用的中文字体。优先文泉驿正黑（normal 字重，各字号渲染稳定）；
# AR PL UMing 仅含 Light 字重，指定 fontsize 时图例文字会渲染失败，故作次选。
_CANDIDATES = [
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
]
_FAMILY = "DejaVu Sans"
for _p in _CANDIDATES:
    if os.path.exists(_p):
        try:
            font_manager.fontManager.addfont(_p)
            _FAMILY = font_manager.FontProperties(fname=_p).get_name()
            break
        except Exception:
            continue

plt.rcParams["font.sans-serif"] = [_FAMILY, "WenQuanYi Zen Hei", "DejaVu Sans"]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 130
plt.rcParams["savefig.dpi"] = 130
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3

FIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def savefig(fig, name):
    path = os.path.join(FIG_DIR, name)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    print(f"[figure] 已保存 {os.path.normpath(path)}")
    return path
