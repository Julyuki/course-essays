# -*- coding: utf-8 -*-
"""把三张图导出为可直接插入 Word 的静态 PNG（数据来自 chart_data.json）"""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

OUT = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(OUT, "chart_data.json"), encoding="utf-8"))

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Arial Unicode MS", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160
BRAND, RED, GREEN, AMBER = "#1f4e79", "#c8342a", "#159c5a", "#b26a00"
GRID = "#e8ecf2"


def style(ax, ylabel, xlabel="年份"):
    ax.set_xlabel(xlabel, fontsize=11, color="#4a5666")
    ax.set_ylabel(ylabel, fontsize=11, color="#4a5666")
    ax.grid(axis="y", color=GRID, linewidth=0.9)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c9d2de")
    ax.tick_params(colors="#5a6676", labelsize=9)


# ---------------- 图 1 ----------------
demo = D["demo"]
ys = [r[0] for r in demo]
fig, ax = plt.subplots(figsize=(11, 5.4))
ax.plot(ys, [r[1] for r in demo], "-o", ms=4, lw=2.4, color=BRAND,
        label="有数字化背景高管的公司占比(%)")
ax.plot(ys, [r[2] for r in demo], "-o", ms=4, lw=2.4, color=GREEN,
        label="数字化背景高管占全部高管比例(%)")
ax.fill_between(ys, [r[1] for r in demo], alpha=0.08, color=BRAND)
style(ax, "占比 (%)")
ax.set_ylim(0, 32)
ax.set_xticks(range(2001, 2025, 2))
ax2 = ax.twinx()
ax2.plot(ys, [r[3] for r in demo], "--o", ms=3.5, lw=2, color=AMBER,
         label="高管数字化背景均值(右轴)")
ax2.set_ylabel("均值 (0–1)", fontsize=11, color="#4a5666")
ax2.set_ylim(0, 0.4)
ax2.tick_params(colors="#5a6676", labelsize=9)
for s in ("top", "left"):
    ax2.spines[s].set_visible(False)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=9, ncol=1)
ax.set_title("图 1  高管数字化背景随时间趋势（示意数据）", fontsize=14, fontweight="bold", color="#1c2431", pad=12)
fig.text(0.5, 0.5, "示意数据 · 非真实统计结果", ha="center", va="center",
         fontsize=30, fontweight="bold", color=RED, alpha=0.13, rotation=18)
fig.text(0.012, 0.012, "本机数据集未包含该变量；请替换为按年汇总的真实结果后再用于作业或论文。",
         fontsize=8.5, color=RED)
fig.tight_layout(rect=(0, 0.035, 1, 1))
fig.savefig(os.path.join(OUT, "图1_高管数字化背景趋势_示意.png"), facecolor="white")
plt.close(fig)

# ---------------- 图 2 ----------------
years, cum, new = D["years"], D["cum"], D["new_by_year"]
fig, ax = plt.subplots(figsize=(11, 5.4))
ax.bar(years, new, color=BRAND, width=0.62, label="当年新获批地区数", zorder=2)
style(ax, "当年新获批地区数")
ax.set_ylim(0, 66)
ax.set_xlim(1999.2, 2025.8)
ax.set_xticks(range(2000, 2026, 2))
ax2 = ax.twinx()
ax2.step(years, cum, where="post", color=RED, lw=2.6, marker="o", ms=3.5,
         label="累计获批地区数", zorder=4)
ax2.set_ylabel("累计获批地区数", fontsize=11, color="#4a5666")
ax2.set_ylim(0, 200)
ax2.tick_params(colors="#5a6676", labelsize=9)
for s in ("top", "left"):
    ax2.spines[s].set_visible(False)
for b in D["batches"]:
    ax2.axvline(b["year"], color="#c9d4e2", ls="--", lw=0.8, zorder=1)
    ax2.text(b["year"], 0.95, "第%d批" % b["no"], fontsize=8, color="#6b7686",
             ha="center", va="top", transform=ax2.get_xaxis_transform(), zorder=5,
             bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.5))
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=9)
ax.set_title("图 2  跨境电商综合试验区试点推进（2000—2025，国务院 8 批批复）",
             fontsize=14, fontweight="bold", color="#1c2431", pad=12)
fig.text(0.012, 0.012, "数据来源：中国政府网国务院批复原文（国函〔2015〕44号等 8 份），检索日 2026-12-02。",
         fontsize=8.5, color="#6b7686")
fig.tight_layout(rect=(0, 0.035, 1, 1))
fig.savefig(os.path.join(OUT, "图2_综试区试点推进.png"), facecolor="white")
plt.close(fig)

# ---------------- 图 3 ----------------
bs = D["batches"]
labels = ["第%d批\n%d" % (b["no"], b["year"]) for b in bs]
vals = [b["n"] for b in bs]
colors = [RED if b["year"] == 2022 else BRAND for b in bs]
fig, ax = plt.subplots(figsize=(9, 4.6))
bars = ax.bar(range(len(bs)), vals, color=colors, width=0.6, zorder=2)
style(ax, "获批地区数", xlabel="批次（批复年份）")
ax.set_xticks(range(len(bs)))
ax.set_xticklabels(labels, fontsize=9)
ax.set_ylim(0, 52)
for bar, v in zip(bars, vals):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 0.8, str(v),
            ha="center", fontsize=10, fontweight="bold", color="#1c2431")
ax.set_title("图 3  各批次获批地区数（2022 年含第六、第七两批共 60 个）",
             fontsize=13, fontweight="bold", color="#1c2431", pad=12)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "图3_各批次地区数.png"), facecolor="white")
plt.close(fig)

print("已生成 3 张 PNG")
