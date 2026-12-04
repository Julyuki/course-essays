# -*- coding: utf-8 -*-
"""
配对样本成绩变化分析：一键生成结果表、JSON 摘要与高清图。
运行环境：Python 3.10+，依赖 pandas / numpy / scipy / matplotlib。
在 PyCharm 中直接运行本文件即可；所有产物保存在本脚本所在目录。
"""
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent
INPUT = BASE.parent / "配对练习_全校学生综合成绩.csv"
OUT = BASE
X, Y = "2024总评成绩", "2025总评成绩"

# 中文显示
plt.rcParams["font.sans-serif"] = ["PingFang SC", "Microsoft YaHei", "SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titlesize"] = 12
plt.rcParams["axes.labelsize"] = 10
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.dpi"] = 300

C24, C25 = "#4C78A8", "#F58518"
CDIFF = "#3B6D11"
CRED, CBLUE, CGRAY = "#B94A48", "#2F6B9A", "#6B7280"


def fmt_p(p):
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def summarize(frame, analysis, group, label=None):
    d = (frame[Y] - frame[X]).dropna().astype(float)
    n = len(d)
    mean = float(d.mean())
    sd = float(d.std(ddof=1))
    se = sd / np.sqrt(n)
    tcrit = float(stats.t.ppf(0.975, n - 1))
    lo, hi = mean - tcrit * se, mean + tcrit * se
    tstat, p = stats.ttest_rel(frame[Y], frame[X], nan_policy="omit")
    dz = mean / sd
    return {
        "分析": analysis,
        "分组": group,
        "标签": label if label is not None else group,
        "n": n,
        "2024均值": float(frame[X].mean()),
        "2025均值": float(frame[Y].mean()),
        "平均差值": mean,
        "差值标准差": sd,
        "差值标准误": se,
        "CI95下限": lo,
        "CI95上限": hi,
        "t值": float(tstat),
        "自由度": n - 1,
        "p值": float(p),
        "p值显示": fmt_p(float(p)),
        "Cohens_dz": dz,
        "dz_CI95下限": lo / sd,
        "dz_CI95上限": hi / sd,
        "进步人数": int((d > 0).sum()),
        "退步人数": int((d < 0).sum()),
        "不变人数": int((d == 0).sum()),
        "进步比例": float((d > 0).mean()),
        "退步比例": float((d < 0).mean()),
        "不变比例": float((d == 0).mean()),
        "绝对变化大于等于10分比例": float((d.abs() >= 10).mean()),
    }


# ------------------------------------------------------------ 读取与校验
df = pd.read_csv(INPUT, encoding="utf-8-sig")
required = ["学号", "姓名", "性别", "学院", X, Y]
missing_cols = [c for c in required if c not in df.columns]
if missing_cols:
    raise ValueError(f"缺少字段：{missing_cols}")
if df["学号"].duplicated().any():
    raise ValueError("学号存在重复，无法保证一人一行。")
if df[[X, Y]].isna().any().any():
    raise ValueError("成绩存在缺失，请先决定删失或插补策略。")

df["差值"] = df[Y] - df[X]
q1, q3 = df["差值"].quantile([0.25, 0.75])
iqr = q3 - q1
lo_iqr, hi_iqr = q1 - 1.5 * iqr, q3 + 1.5 * iqr
df["差值离群"] = (df["差值"] < lo_iqr) | (df["差值"] > hi_iqr)
df["基线五分位"] = pd.qcut(df[X], 5, labels=["最低20%", "次低20%", "中间20%", "次高20%", "最高20%"])

rows = [summarize(df, "总体", "全体学生", "全体学生")]
rows.append(summarize(df.loc[~df["差值离群"]], "稳健性", "剔除差值离群值", "剔除离群值后"))
for level in df["基线五分位"].cat.categories:
    rows.append(summarize(df.loc[df["基线五分位"] == level], "基线五分位", str(level), str(level)))
for level in sorted(df["性别"].dropna().unique()):
    rows.append(summarize(df.loc[df["性别"] == level], "性别", str(level), str(level)))
for level in sorted(df["学院"].dropna().unique()):
    rows.append(summarize(df.loc[df["学院"] == level], "学院", str(level), str(level)))
results = pd.DataFrame(rows)
results.to_csv(OUT / "配对分析结果汇总.csv", index=False, encoding="utf-8-sig")

# ------------------------------------------------------------ 统计摘要
d = df["差值"]
overall = summarize(df, "总体", "全体学生")
no_out = summarize(df.loc[~df["差值离群"]], "稳健性", "剔除差值离群值")
tstat, p_t = stats.ttest_rel(df[Y], df[X])
wstat, p_w = stats.wilcoxon(d, alternative="two-sided", zero_method="wilcox")
sign_n = int((d != 0).sum())
sign_pos = int((d > 0).sum())
p_sign = stats.binomtest(sign_pos, sign_n, p=0.5, alternative="two-sided").pvalue
r_pearson, p_r = stats.pearsonr(df[X], df[Y])
r_diff, p_diff = stats.pearsonr(df[X], d)
slope, intercept, r_reg, p_reg, se_slope = stats.linregress(df[X], d)
shap = stats.shapiro(d)
normaltest = stats.normaltest(d)
(osm, osr), (qq_slope, qq_intercept, qq_r) = stats.probplot(d, dist="norm")
groups_for_kw = [g["差值"].values for _, g in df.groupby("基线五分位", observed=True)]
h_kw, p_kw = stats.kruskal(*groups_for_kw)

summary = {
    "数据文件": str(INPUT),
    "样本量": int(len(df)),
    "字段": list(df.columns[:6]),
    "缺失值总数": int(df[required].isna().sum().sum()),
    "重复学号数": int(df["学号"].duplicated().sum()),
    "完全重复行数": int(df[required].duplicated().sum()),
    "2024描述统计": {k: float(v) for k, v in df[X].describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).items()},
    "2025描述统计": {k: float(v) for k, v in df[Y].describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).items()},
    "差值描述统计": {k: float(v) for k, v in d.describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).items()},
    "差值偏度": float(stats.skew(d, bias=False)),
    "差值峰度": float(stats.kurtosis(d, bias=False)),
    "差值Shapiro": {"W": float(shap.statistic), "p": float(shap.pvalue)},
    "差值DAgostino": {"K2": float(normaltest.statistic), "p": float(normaltest.pvalue)},
    "差值QQ相关系数": float(qq_r),
    "离群值": {"IQR下限": float(lo_iqr), "IQR上限": float(hi_iqr), "人数": int(df["差值离群"].sum()), "比例": float(df["差值离群"].mean())},
    "配对检验": {"t": float(tstat), "df": len(df) - 1, "p": float(p_t), "平均差": overall["平均差值"], "CI95": [overall["CI95下限"], overall["CI95上限"]], "dz": overall["Cohens_dz"], "dz_CI95": [overall["dz_CI95下限"], overall["dz_CI95上限"]]},
    "Wilcoxon": {"W": float(wstat), "p": float(p_w)},
    "符号检验": {"进步人数": sign_pos, "非零差值人数": sign_n, "p": float(p_sign)},
    "稳健性_剔除离群": {"n": no_out["n"], "平均差": no_out["平均差值"], "CI95": [no_out["CI95下限"], no_out["CI95上限"]], "dz": no_out["Cohens_dz"]},
    "两年度相关": {"Pearson_r": float(r_pearson), "p": float(p_r)},
    "差值与基线相关": {"Pearson_r": float(r_diff), "p": float(p_diff), "回归斜率": float(slope), "回归截距": float(intercept), "回归p": float(p_reg)},
    "五分位组间差异": {"Kruskal_H": float(h_kw), "p": float(p_kw)},
    "人数构成": {"进步": overall["进步人数"], "退步": overall["退步人数"], "不变": overall["不变人数"]},
}
with open(OUT / "配对分析结果摘要.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

# ------------------------------------------------------------ 图1 效应量森林图
forest_rows = results.loc[
    (results["分析"] == "总体") |
    (results["分析"] == "稳健性") |
    (results["分析"] == "基线五分位") |
    (results["分析"] == "性别") |
    (results["分析"] == "学院")
].copy()
color_map = {"总体": "#1F4E79", "稳健性": "#5B9BD5", "基线五分位": "#70AD47", "性别": "#ED7D31", "学院": "#A5A5A5"}
fig, ax = plt.subplots(figsize=(11.2, 8.2))
ypos = np.arange(len(forest_rows))[::-1]
for y, (_, row) in zip(ypos, forest_rows.iterrows()):
    c = color_map[row["分析"]]
    ax.errorbar(row["Cohens_dz"], y,
                xerr=[[row["Cohens_dz"] - row["dz_CI95下限"]], [row["dz_CI95上限"] - row["Cohens_dz"]]],
                fmt="o", color=c, ecolor=c, capsize=3, markersize=6, linewidth=1.6)
    ax.text(0.98, y, f'{row["平均差值"]:+.2f}  [{row["CI95下限"]:+.2f}, {row["CI95上限"]:+.2f}]',
            transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8.5, color="#374151")
ax.axvline(0, color="#9CA3AF", linestyle="--", linewidth=1)
ax.axvline(0.2, color="#BFDBFE", linestyle=":", linewidth=1)
ax.axvline(0.5, color="#FDE68A", linestyle=":", linewidth=1)
ax.axvline(0.8, color="#FECACA", linestyle=":", linewidth=1)
ax.set_yticks(ypos)
ax.set_yticklabels(forest_rows["标签"], fontsize=9.5)
ax.set_xlabel("标准化效应量 Cohen's dz（正值表示进步）")
ax.set_title("配对成绩变化的效应量森林图", fontsize=15, fontweight="bold", pad=18)
ax.text(0.0, 1.015, "误差线为 95% 置信区间；右侧为原始分差 [95% CI]",
        transform=ax.transAxes, fontsize=10, color="#6B7280")
ax.grid(axis="x", color="#E5E7EB", linewidth=.6)
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(min(-0.25, forest_rows["dz_CI95下限"].min() - .08), max(1.0, forest_rows["dz_CI95上限"].max() + .08))
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=k) for k, c in color_map.items()],
          loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=5, frameon=False, fontsize=9)
fig.text(0.01, 0.01, "参考线：|dz|=0.2 小效应，0.5 中等效应，0.8 大效应。分层结果为组内配对检验。", fontsize=9, color="#6B7280")
fig.tight_layout(rect=[0, .06, 1, 1])
fig.savefig(OUT / "01_效应量森林图.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ------------------------------------------------------------ 图2 总体两期与差值
fig, axes = plt.subplots(2, 2, figsize=(12, 8.6))
ax = axes[0, 0]
bins = np.arange(40, 105, 2.5)
ax.hist(df[X], bins=bins, density=True, alpha=.55, color=C24, label="2024", edgecolor="white", linewidth=.4)
ax.hist(df[Y], bins=bins, density=True, alpha=.55, color=C25, label="2025", edgecolor="white", linewidth=.4)
ax.axvline(df[X].mean(), color=C24, linestyle="--", linewidth=1.3)
ax.axvline(df[Y].mean(), color=C25, linestyle="--", linewidth=1.3)
ax.set_title("A. 两年度成绩分布", loc="left", fontweight="bold")
ax.set_xlabel("总评成绩（分）")
ax.set_ylabel("密度")
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[0, 1]
ax.hist(d, bins=np.arange(-18, 19, 1), color=CDIFF, alpha=.72, edgecolor="white", linewidth=.4)
ax.axvline(0, color="#374151", linestyle="--", linewidth=1)
ax.axvline(d.mean(), color=CRED, linestyle="-", linewidth=1.8, label=f"均值 {d.mean():.2f}")
ax.axvspan(overall["CI95下限"], overall["CI95上限"], color=CRED, alpha=.12, label="均值 95% CI")
ax.set_title("B. 配对差值分布（2025−2024）", loc="left", fontweight="bold")
ax.set_xlabel("分差（分）")
ax.set_ylabel("人数")
ax.legend(frameon=False, fontsize=9)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1, 0]
g = df.groupby("基线五分位", observed=True).agg(m24=(X, "mean"), m25=(Y, "mean"), md=("差值", "mean"))
xx = np.arange(len(g))
ax.bar(xx - .19, g["m24"], width=.38, color=C24, label="2024")
ax.bar(xx + .19, g["m25"], width=.38, color=C25, label="2025")
for i, v in enumerate(g["md"]):
    ax.text(i, max(g["m24"].iloc[i], g["m25"].iloc[i]) + .7, f"{v:+.2f}", ha="center", fontsize=9, color="#374151")
ax.set_xticks(xx, g.index, rotation=15)
ax.set_ylim(55, 95)
ax.set_ylabel("平均成绩（分）")
ax.set_title("C. 基线五分位组的两期均值对比", loc="left", fontweight="bold")
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1, 1]
parts = ax.boxplot([df.loc[df["基线五分位"] == lev, "差值"] for lev in g.index],
                   patch_artist=True, widths=.55, showfliers=True,
                   medianprops={"color": "#111827", "linewidth": 1.4},
                   flierprops={"marker": ".", "markersize": 2, "markerfacecolor": "#9CA3AF", "markeredgecolor": "none"})
for patch in parts["boxes"]:
    patch.set_facecolor("#DCEBD5")
    patch.set_edgecolor("#70AD47")
ax.axhline(0, color="#374151", linestyle="--", linewidth=1)
ax.set_xticks(range(1, len(g) + 1), g.index, rotation=15)
ax.set_ylabel("分差（分）")
ax.set_title("D. 各基线五分位组的差值分布", loc="left", fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("两期成绩、基线与配对差值的总体对比", fontsize=16, fontweight="bold", y=1.01)
fig.tight_layout()
fig.savefig(OUT / "02_两期对比_基线与差值.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ------------------------------------------------------------ 图3 分组两期与差值
fig, axes = plt.subplots(1, 3, figsize=(15, 5.4), sharey=False)
order = list(g.index)
base_data = [df.loc[df["基线五分位"] == lev, X] for lev in order]
post_data = [df.loc[df["基线五分位"] == lev, Y] for lev in order]
diff_data = [df.loc[df["基线五分位"] == lev, "差值"] for lev in order]
for ax, data, title, color in [
    (axes[0], base_data, "A. 2024 基线分布", C24),
    (axes[1], post_data, "B. 2025 追踪分布", C25),
    (axes[2], diff_data, "C. 配对差值分布", CDIFF),
]:
    bp = ax.boxplot(data, patch_artist=True, widths=.58, showfliers=False,
                    medianprops={"color": "#111827", "linewidth": 1.3})
    for patch in bp["boxes"]:
        patch.set_facecolor(color)
        patch.set_alpha(.45)
        patch.set_edgecolor(color)
    ax.axhline(0 if ax is axes[2] else 50, color="#9CA3AF", linestyle="--", linewidth=.8)
    ax.set_xticks(range(1, 6), [s.replace("20%", "") for s in order], rotation=0)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.grid(axis="y", color="#E5E7EB", linewidth=.5)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("成绩（分）")
axes[1].set_ylabel("成绩（分）")
axes[2].set_ylabel("分差（分）")
axes[2].axhline(0, color="#374151", linestyle="--", linewidth=1)
fig.suptitle("基线五分位组：两期分布与差值分布", fontsize=16, fontweight="bold", y=1.02)
fig.tight_layout()
fig.savefig(OUT / "03_分组两期与差值分布.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

# ------------------------------------------------------------ 图4 配对散点与回归
fig, ax = plt.subplots(figsize=(7.6, 6.8))
sample = df.sample(min(2500, len(df)), random_state=20261204)
ax.scatter(sample[X], sample[Y], s=8, alpha=.18, color=CBLUE, edgecolors="none")
xx = np.linspace(df[X].min(), df[X].max(), 200)
ax.plot(xx, xx, color="#6B7280", linestyle="--", linewidth=1.2, label="无变化线：2025=2024")
ax.plot(xx, intercept + (1 + slope) * xx, color=CRED, linewidth=2, label=f"2025 对 2024 回归：斜率={1+slope:.3f}")
ax.set_xlabel("2024 总评成绩（分）")
ax.set_ylabel("2025 总评成绩（分）")
ax.set_title("同一学生两期成绩的配对关系", fontsize=14, fontweight="bold", pad=12)
ax.text(.02, .98, f"Pearson r = {r_pearson:.3f}\n2025 对 2024 回归斜率 = {1+slope:.3f}\n差值与基线 r = {r_diff:.3f}",
        transform=ax.transAxes, va="top", fontsize=10,
        bbox={"boxstyle": "round,pad=.45", "facecolor": "white", "edgecolor": "#D1D5DB"})
ax.legend(frameon=False, loc="lower right")
ax.grid(color="#E5E7EB", linewidth=.5)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "04_配对散点与回归趋势.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

print("分析完成，产物目录：", OUT)
print("样本量：", len(df))
print(f"平均差：{overall['平均差值']:.4f}，95%CI [{overall['CI95下限']:.4f}, {overall['CI95上限']:.4f}]")
print(f"t({len(df)-1}) = {tstat:.4f}, p = {p_t:.3e}, dz = {overall['Cohens_dz']:.4f}")
print(f"Wilcoxon p = {p_w:.3e}; 符号检验 p = {p_sign:.3e}")
print(f"离群值 {df['差值离群'].sum()} 人；剔除后平均差 {no_out['平均差值']:.4f}")
