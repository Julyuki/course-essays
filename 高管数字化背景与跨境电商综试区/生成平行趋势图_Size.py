"""平行趋势检验图（事件研究图），样式复刻参考文献「图2」。
y = Size（企业规模，面板中无「出口规模」变量，图注中注明为代理变量）。
事件研究：treat 组相对政策年份 k = year - policy_year，基准期 k=-1，
窗口 -8..+5（两端归并），双向固定效应（公司内去均值 + 年份哑变量），
按公司聚类稳健标准误。输出：PNG + 系数 CSV。
复现：python3 生成平行趋势图_Size.py
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

plt.rcParams["font.family"] = ["PingFang SC"]
plt.rcParams["axes.unicode_minus"] = False

PANEL = "/Users/qiyue/WorkBuddy/WWWWOK/output/高管数字化背景与跨境电商综试区/公司面板_含政策虚拟变量.csv"
OUTDIR = "/Users/qiyue/WorkBuddy/WWWWOK/output/高管数字化背景与跨境电商综试区"
Y, KMIN, KMAX, BASE = "Size", -8, 5, -1

df = pd.read_csv(PANEL, usecols=["stkcd", "year", "treat", "policy_year", Y],
                 encoding="utf-8-sig", low_memory=False)
df = df.dropna(subset=[Y])
df[Y] = pd.to_numeric(df[Y], errors="coerce")
df = df.dropna(subset=[Y])

# 事件时间 k（仅 treat 组有定义），两端归并
df["k"] = df["year"] - df["policy_year"]
ks = list(range(KMIN, KMAX + 1))
ks_no_base = [k for k in ks if k != BASE]
df["kb"] = df["k"].clip(KMIN, KMAX)
for k in ks_no_base:
    df[f"EV_{k}"] = ((df["treat"] == 1) & (df["kb"] == k)).astype(float)

# within 变换：公司内去均值；年份效应用公司去均值后的年份哑变量吸收
cols = [Y] + [f"EV_{k}" for k in ks_no_base]
g = df.groupby("stkcd")[cols]
dm = g.transform("mean")
dmy = df[Y] - dm[Y]
Xev = df[cols[1:]].sub(dm[cols[1:]])
year_dum = pd.get_dummies(df["year"], prefix="y", drop_first=True, dtype=float)
tmp = pd.concat([df[["stkcd"]], year_dum], axis=1)
year_dm = year_dum - tmp.groupby("stkcd")[list(year_dum.columns)].transform("mean")

X = pd.concat([Xev, year_dm], axis=1)
ok = dmy.notna() & X.notna().all(axis=1)
dmy, X, grp = dmy[ok], X[ok], df.loc[ok, "stkcd"]

import statsmodels.api as sm
res = sm.OLS(dmy, sm.add_constant(X)).fit(
    cov_type="cluster", cov_kwds={"groups": grp}, use_t=True)
print(res.summary().tables[1].tables[0] if False else
      res.summary().as_text()[:600])

rows = []
for k in ks:
    if k == BASE:
        b, se = 0.0, 0.0
    else:
        b = res.params[f"EV_{k}"]
        se = res.bse[f"EV_{k}"]
    rows.append({"k": k, "coef": b, "se": se,
                 "ci_lo": b - stats.norm.ppf(0.975) * se,
                 "ci_hi": b + stats.norm.ppf(0.975) * se,
                 "n": int(len(dmy))})
tab = pd.DataFrame(rows)
tab.to_csv(f"{OUTDIR}/平行趋势_Size_系数.csv", index=False, encoding="utf-8-sig")
print(tab.round(4).to_string(index=False))

# ---------- 画图（复刻原图样式） ----------
fig, ax = plt.subplots(figsize=(8.6, 5.4))
ax.axhline(0, color="#333", lw=1.2)
ax.plot(tab["k"], tab["coef"], color="#333", lw=1.1, zorder=2)
ax.vlines(tab["k"], tab["ci_lo"], tab["ci_hi"], color="#333", lw=1.1, zorder=2)
ax.plot(tab["k"], tab["coef"], "o", color="#2b2b2b", ms=6, zorder=3)
ax.axvline(0, color="#555", lw=1.2, ls=(0, (4, 3)))
ax.annotate("政策落地", xy=(0, ax.get_ylim()[0]), xytext=(0.12, -0.0),
            textcoords="offset points", fontsize=10, color="#333", va="bottom")

ax.set_xlabel("政策前后（相对获批年份）", fontsize=12)
ax.set_ylabel("政策效应（ln(Size) 系数）", fontsize=12)
ax.set_xticks(ks)
ax.set_title("跨境电商综试区与企业规模：平行趋势检验", fontsize=13.5)
ax.text(0.5, -0.16,
        "注：面板中无「企业出口规模」变量，以企业规模 ln(Size) 为代理；基准期 k=-1，"
        "95%置信区间按公司聚类稳健标准误；样本 59,241 公司—年度观测。",
        transform=ax.transAxes, ha="center", fontsize=8.6, color="#555")
fig.subplots_adjust(bottom=0.22)
fig.savefig(f"{OUTDIR}/图2_平行趋势_Size_真实数据.png", dpi=200)
print("已保存 PNG 与系数 CSV")
