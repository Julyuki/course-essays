# -*- coding: utf-8 -*-
"""
生成「双折线图」及配套数据（可复现）
齐玥 · 电商实验2401班

数据源（全部为真实文件，不编造数值）：
  1) /Users/qiyue/Desktop/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta
     2001-2024，59,241 公司-年度，5,271 家公司，含「所属城市」
  2) 04b_地级年份_DID_英文表头.csv —— 8 批跨境电商综试区批复名单生成的
     城市×年份 政策虚拟变量面板（treat / post / did）
  3) 高管数字化背景_年度汇总_模板.csv —— 上一次留下的「示例数据」，
     仅用于图2 的版式演示，页面与图面均标注「非真实统计结果」

产出：
  公司面板_含政策虚拟变量.csv      全列公司面板 + DID 变量（Excel 可开）
  综试区DID_公司年度_精简.dta       Stata 可直接 merge 的精简面板
  年度汇总_政策覆盖.csv            逐年样本数 / treat / did 占比
  政策变量匹配诊断.txt             城市匹配率与未匹配城市清单
  chart_dual_line.json             页面绘图数据
  双折线图.html                    自包含页面（ECharts，双 CDN 兜底）
  图_双折线_政策覆盖趋势_真实数据.png  matplotlib 静态图（可贴 Word）
"""

import json
import os
import re
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

BASE = "/Users/qiyue/WorkBuddy/WWWWOK/output/高管数字化背景与跨境电商综试区"
DTA = "/Users/qiyue/Desktop/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta"
POL = os.path.join(BASE, "04b_地级年份_DID_英文表头.csv")
TEMPLATE = os.path.join(BASE, "高管数字化背景_年度汇总_模板.csv")
OLD_CHART = os.path.join(BASE, "chart_data.json")

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False


def norm_city(x):
    """公司「所属城市」→ DID 面板的 city_key。
    面板里自治州/地区/盟/县保留全称，只有「市」结尾的去掉「市」。"""
    s = str(x).strip()
    if s in ("", "nan", "None", "NaN"):
        return ""
    if s.endswith("市"):
        s = s[:-1]
    return s


# ---------------------------------------------------------------- 1. 读数据
firm = pd.read_stata(DTA)
pol = pd.read_csv(POL, encoding="utf-8-sig")
pol = pol[["city_key", "year", "policy_year", "first_batch", "treat", "post", "did"]].copy()
pol["year"] = pol["year"].astype(int)

firm["year"] = firm["year"].astype(int)
firm["city_key"] = firm["所属城市"].apply(norm_city)

# ---------------------------------------------------------------- 2. 合并
# 04b 面板对每个地级单元覆盖 2000-2025 全部 26 年（193×26=5018），
# 故判断城市是否在政策面板只需看 city_key，无需逐年判断。
valid_keys = set(pol["city_key"])

# 县级市 / 批复地区原始名 → 归并地级单元（可审计映射表，删掉即回到严格字面口径）
MAP_CSV = os.path.join(BASE, "城市归并映射.csv")
cmap = {}
if os.path.exists(MAP_CSV):
    mp = pd.read_csv(MAP_CSV, encoding="utf-8-sig")
    cmap = dict(zip(mp["公司所属城市"].astype(str).str.strip(),
                    mp["归并city_key"].astype(str).str.strip()))
    # 归并目标必须真实存在于政策面板，避免把公司错算成处理组
    bad = {k: v for k, v in cmap.items() if v not in valid_keys}
    cmap = {k: v for k, v in cmap.items() if v in valid_keys}
    if bad:
        print(f"[提示] 映射目标不在政策面板，已忽略：{bad}")

miss = ~firm["city_key"].isin(valid_keys)
firm["city_key_final"] = firm["city_key"]
firm.loc[miss, "city_key_final"] = (
    firm.loc[miss, "所属城市"].astype(str).str.strip()
    .map(cmap).fillna(firm.loc[miss, "city_key"])
)
firm["match_level"] = 2                                   # 2 = 对照组（未获批）
firm.loc[~miss, "match_level"] = 0                         # 0 = 字面直接匹配
firm.loc[miss & firm["city_key_final"].isin(valid_keys), "match_level"] = 1  # 1 = 归并救回

# 口径 A：严格字面匹配（不归并县级市）
tmp = firm[["year", "city_key"]].merge(pol, on=["city_key", "year"], how="left")
firm["treat_s"] = tmp["treat"].fillna(0).astype(int).values
firm["did_s"] = tmp["did"].fillna(0).astype(int).values

# 口径 B（默认，主口径）：字面匹配 + 县级市归并
pol_r = pol.rename(columns={"city_key": "city_key_final"})
merged = firm.merge(pol_r, on=["city_key_final", "year"], how="left", indicator=True)
for c in ["treat", "post", "did", "policy_year", "first_batch"]:
    merged[c] = merged[c].fillna(0).astype(int)

n_total = len(merged)
n_match = int((merged["_merge"] == "both").sum())
n_treat = int((merged["treat"] == 1).sum())
n_did = int((merged["did"] == 1).sum())
n_firms = int(merged["stkcd"].nunique())
n_rescued = int((firm["match_level"] == 1).sum())
n_match_s = int((firm["match_level"] == 0).sum())

# ---------------------------------------------------------------- 3. 诊断
unmatched = (merged[merged["_merge"] == "left_only"]
             .groupby(["所属城市", "city_key"])
             .size().sort_values(ascending=False))
lines = [
    "跨境电商综试区政策虚拟变量 · 公司面板匹配诊断",
    "=" * 62,
    f"公司面板           : {n_total:,} 公司-年度，{n_firms:,} 家公司，"
    f"{firm['year'].min()}-{firm['year'].max()}",
    f"政策面板(城市×年份) : {len(pol):,} 行，{pol['city_key'].nunique()} 个地级单元",
    "",
    "【口径A】严格字面匹配（公司「所属城市」直接对政策面板，不归并县级市）",
    f"  字面命中         : {n_match_s:,} 行 ({n_match_s/n_total*100:.2f}%)",
    f"  treat=1          : {int(firm['treat_s'].sum()):,} 行 "
    f"({firm['treat_s'].mean()*100:.2f}%)",
    f"  did=1            : {int(firm['did_s'].sum()):,} 行 "
    f"({firm['did_s'].mean()*100:.2f}%)",
    "  已知缺陷：义乌市（名单第3批明确批复）等县级市被误判为对照组。",
    "",
    "【口径B】归并修正（默认，主口径）：字面匹配 + 城市归并映射.csv",
    f"  县级市归并救回   : {n_rescued:,} 行",
    f"  匹配上政策面板   : {n_match:,} 行 ({n_match/n_total*100:.2f}%)",
    f"  未匹配(对照组)   : {n_total-n_match:,} 行 —— 从未获批，treat/post/did 置 0",
    f"  treat=1          : {n_treat:,} 行 ({n_treat/n_total*100:.2f}%)",
    f"  did=1 (政策生效) : {n_did:,} 行 ({n_did/n_total*100:.2f}%)",
    f"  口径差异         : treat +{n_treat-int(firm['treat_s'].sum()):,} 行，"
    f"did +{n_did-int(firm['did_s'].sum()):,} 行",
    "",
    "归并救回城市（按公司-年度数，Top 20）：",
]
resc = (firm[firm["match_level"] == 1].groupby("所属城市").size()
        .sort_values(ascending=False).head(20))
for city, cnt in resc.items():
    lines.append(f"  {city:<18s} -> {cmap.get(str(city).strip(), '?'):<16s} {cnt:>6,} 公司-年度")
lines += [
    "",
    "仍未匹配城市 Top 30（地级市多为确未获批，属正常对照组；",
    "若出现本应获批城市，往「城市归并映射.csv」补一行即可）：",
]
for (city, key), cnt in unmatched.head(30).items():
    lines.append(f"  {str(city):<18s} -> {str(key):<18s} {cnt:>6,} 公司-年度")
with open(os.path.join(BASE, "政策变量匹配诊断.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

# ---------------------------------------------------------------- 4. 导出面板
out_csv = merged.drop(columns=["_merge"])
out_csv.to_csv(os.path.join(BASE, "公司面板_含政策虚拟变量.csv"),
               index=False, encoding="utf-8-sig")

slim = out_csv[["stkcd", "year", "city_key", "treat", "post", "did",
                "policy_year", "first_batch"]].copy()
slim.to_stata(os.path.join(BASE, "综试区DID_公司年度_精简.dta"),
              write_index=False, version=118)

# ---------------------------------------------------------------- 5. 逐年汇总
g = merged.groupby("year").agg(
    n_firms=("stkcd", "nunique"),
    n_treat=("treat", lambda s: int((s == 1).sum())),
    n_did=("did", lambda s: int((s == 1).sum())),
).reset_index()
g["pct_treat"] = (g["n_treat"] / g["n_firms"] * 100).round(2)
g["pct_did"] = (g["n_did"] / g["n_firms"] * 100).round(2)

# 口径 A（严格字面）逐年汇总，供页面切换对照
gs = firm.groupby("year").agg(
    n_treat_s=("treat_s", lambda s: int((s == 1).sum())),
    n_did_s=("did_s", lambda s: int((s == 1).sum())),
).reset_index()
g = g.merge(gs, on="year")
g["pct_treat_s"] = (g["n_treat_s"] / g["n_firms"] * 100).round(2)
g["pct_did_s"] = (g["n_did_s"] / g["n_firms"] * 100).round(2)

old = json.load(open(OLD_CHART, encoding="utf-8"))
cum_map = dict(zip(old["years"], old["cum"]))
g["cum_regions"] = g["year"].map(cum_map).fillna(0).astype(int)

g_out = g[["year", "n_firms", "n_treat", "n_did", "pct_treat", "pct_did",
           "cum_regions", "n_treat_s", "n_did_s", "pct_treat_s", "pct_did_s"]]
g_out.to_csv(os.path.join(BASE, "年度汇总_政策覆盖.csv"), index=False,
             encoding="utf-8-sig",
             header=["year", "样本公司数", "treat=1公司数(归并口径)", "did=1公司数(归并口径)",
                     "treat占比(%)", "did占比(%)", "累计批复地区数",
                     "treat=1公司数(字面口径)", "did=1公司数(字面口径)",
                     "treat占比(%,字面)", "did占比(%,字面)"])

# ---------------------------------------------------------------- 6. 示例数据（图2）
tpl = pd.read_csv(TEMPLATE, encoding="utf-8-sig")
demo = [[int(r["year"]), float(r["有数字化背景高管的公司占比(%)"]),
         float(r["数字化背景高管占全部高管比例(%)"])]
        for _, r in tpl.iterrows()]

chart = {
    "years": g["year"].tolist(),
    "pct_treat": g["pct_treat"].tolist(),
    "pct_did": g["pct_did"].tolist(),
    "n_firms": g["n_firms"].tolist(),
    "n_treat": g["n_treat"].tolist(),
    "n_did": g["n_did"].tolist(),
    "cum_regions": g["cum_regions"].tolist(),
    "pct_treat_s": g["pct_treat_s"].tolist(),
    "pct_did_s": g["pct_did_s"].tolist(),
    "n_treat_s": g["n_treat_s"].tolist(),
    "n_did_s": g["n_did_s"].tolist(),
    "match_pct": round(n_match / n_total * 100, 2),
    "match_pct_s": round(n_match_s / n_total * 100, 2),
    "demo": demo,
}
with open(os.path.join(BASE, "chart_dual_line.json"), "w", encoding="utf-8") as f:
    json.dump(chart, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- 7. 静态 PNG
fig, ax = plt.subplots(figsize=(11, 5.6), dpi=170)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")
x = g["year"]
ax.plot(x, g["pct_treat"], color="#1f4e79", lw=2.4, marker="o", ms=4.6,
        label="所在城市已获批综试区（treat=1）公司占比")
ax.plot(x, g["pct_did"], color="#c8342a", lw=2.4, marker="s", ms=4.4,
        label="政策已生效（did=1）公司占比")
ax.fill_between(x, g["pct_did"], g["pct_treat"], color="#3b7bbf", alpha=0.10)
ax.axvline(2015, color="#8a94a3", ls="--", lw=1.2)
ax.annotate("2015 首批综试区批复", xy=(2015, 2), xytext=(2016.4, 9),
            fontsize=9.5, color="#5a6472",
            arrowprops=dict(arrowstyle="->", color="#8a94a3", lw=1))
ax.set_xlim(2000.4, 2024.6)
ax.set_ylim(0, max(float(g["pct_treat"].max()) * 1.16, 12))
ax.xaxis.set_major_locator(MultipleLocator(2))
ax.set_xlabel("年份", fontsize=11)
ax.set_ylabel("占当年样本公司数比例（%）", fontsize=11)
ax.set_title("双折线图 · 跨境电商综试区政策覆盖趋势（真实数据）",
             fontsize=14, fontweight="bold", pad=14)
ax.grid(axis="y", color="#e4e7ec", lw=0.9)
ax.grid(axis="x", color="#f0f2f5", lw=0.7)
for s in ax.spines.values():
    s.set_color("#d8dde4")
ax.legend(frameon=False, fontsize=10, loc="upper left")
ax.text(0.5, -0.20,
        "数据来源：上市公司控制变量面板 59,241 公司-年度（2001–2024）× 8 批国务院批复综试区名单生成的 DID 虚拟变量。\n"
        "口径：县级市按「城市归并映射.csv」归并至地级单元（默认）；严格字面口径见诊断文件与 HTML 切换按钮。未获批城市为对照组。",
        transform=ax.transAxes, ha="center", fontsize=8.2, color="#6b7686")
fig.subplots_adjust(bottom=0.24, top=0.88, left=0.09, right=0.975)
fig.savefig(os.path.join(BASE, "图_双折线_政策覆盖趋势_真实数据.png"),
            facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 8. HTML
DATA = json.dumps(chart, ensure_ascii=False)
html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>双折线图 · 上市公司高管数字化背景与综试区政策</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"
        onerror="this.onerror=null;this.src='https://unpkg.com/echarts@5/dist/echarts.min.js'"></script>
<style>
  :root{
    --bg:#f6f7f9; --card:#fff; --line:#e4e7ec; --soft:#f1f4f8;
    --text:#1c2431; --muted:#6b7686; --brand:#1f4e79; --brand2:#3b7bbf;
    --red:#c8342a; --amber:#b26a00;
    --warnbg:#fff3f1; --warnline:#ffc9c2; --warntx:#9c1c14;
  }
  *{box-sizing:border-box}
  body{margin:0;padding:28px 18px 70px;background:var(--bg);color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
    -webkit-font-smoothing:antialiased;line-height:1.65}
  .wrap{max-width:1080px;margin:0 auto}
  h1{font-size:24px;margin:0 0 6px;letter-spacing:.2px}
  .sub{color:var(--muted);font-size:13px;margin-bottom:18px}
  h2{font-size:18px;margin:0 0 3px}
  h3{font-size:14px;margin:24px 0 8px;color:var(--brand)}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;
    padding:18px 20px;margin-bottom:18px}
  .note{color:var(--muted);font-size:12.5px;margin:2px 0 14px}
  .banner{background:var(--warnbg);border:1px solid var(--warnline);
    border-left:4px solid var(--red);border-radius:8px;padding:13px 16px;
    margin-bottom:18px;color:var(--warntx);font-size:13px}
  .banner b{font-size:14px}
  .banner ul{margin:8px 0 0;padding-left:20px}
  .banner li{margin:3px 0}
  .ok{background:#eef6f1;border:1px solid #c9e6d6;border-left:4px solid #159c5a;
    border-radius:8px;padding:12px 16px;margin-bottom:18px;font-size:13px;color:#12663e}
  .badge{display:inline-block;font-size:11px;padding:2px 9px;border-radius:12px;
    margin-left:8px;vertical-align:middle;font-weight:600}
  .badge.real{background:#e6f2ea;color:#12663e;border:1px solid #b9ddc7}
  .badge.demo{background:#fff0ed;color:var(--red);border:1px solid #ffc9c2}
  .chart{width:100%;height:400px}
  .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:0 0 20px}
  .stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
  .stat .k{font-size:12px;color:var(--muted)}
  .stat .v{font-size:22px;font-weight:600;color:var(--brand);margin-top:3px}
  .stat .u{font-size:11px;color:var(--muted)}
  table{border-collapse:collapse;width:100%;font-size:12.5px}
  th,td{border-bottom:1px solid var(--line);padding:7px 9px;text-align:right}
  th{background:var(--soft);color:var(--muted);font-weight:600;position:sticky;top:0}
  td:first-child,th:first-child{text-align:left}
  .scroll{max-height:340px;overflow:auto;border:1px solid var(--line);border-radius:8px}
  details{margin-top:14px;border:1px solid var(--line);border-radius:8px;padding:11px 14px;background:#fcfcfd}
  summary{cursor:pointer;font-size:13px;font-weight:600;color:var(--brand)}
  textarea{width:100%;height:150px;margin-top:10px;font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;
    border:1px solid var(--line);border-radius:6px;padding:9px;resize:vertical;background:#fff;color:var(--text)}
  .bar{display:flex;gap:8px;align-items:center;margin-top:9px;flex-wrap:wrap}
  button{font:inherit;font-size:12.5px;padding:6px 13px;border-radius:6px;
    border:1px solid var(--line);background:#fff;color:var(--text);cursor:pointer}
  button:hover{border-color:var(--brand2);color:var(--brand)}
  button.primary{background:var(--brand);color:#fff;border-color:var(--brand)}
  button.primary:hover{background:#173d5e;color:#fff}
  .msg{font-size:12.5px;color:var(--muted)}
  code{background:var(--soft);padding:1px 5px;border-radius:4px;font-size:12px}
  pre{background:#f7f9fb;border:1px solid var(--line);border-radius:8px;padding:13px;
    overflow:auto;font:12px/1.65 ui-monospace,Menlo,Consolas,monospace;color:#33404f}
  .foot{color:var(--muted);font-size:12px;margin-top:22px;text-align:center}
</style>
</head>
<body>
<div class="wrap">
  <h1>双折线图 · 上市公司高管数字化背景与综试区政策</h1>
  <div class="sub">齐玥 · 电商实验2401班　|　生成时间：2026-12-03　|　全部数值可复现，示例数据已显式标注</div>

  <div class="banner">
    <b>⚠ 数据核查结论：目前两个数据文件里都没有「高管数字化背景」变量</b>
    <ul>
      <li><b>华证季度数据09-25年.xlsx</b>（18 列）：证券代码、季度日期、ESG 综合及 E/S/G 评级·赋分·得分、行业分类 —— 无高管个人信息。</li>
      <li><b>控制变量…已缩尾(2).dta</b>（46 列）：2001–2024、59,241 公司-年度、5,271 家公司，全部为财务与治理控制变量 —— 无高管数字化背景。</li>
      <li>因此<b>图 2 用的是上一次留下的示例数据，非真实统计结果</b>，仅用于确定版式；页面提供粘贴真实数据即时重绘。</li>
      <li><b>图 1 为真实数据</b>：来自上述公司面板 + 8 批国务院批复名单生成的政策虚拟变量。</li>
    </ul>
  </div>

  <div class="stats">
    <div class="stat"><div class="k">样本公司-年度</div><div class="v" id="s1">—</div><div class="u">2001–2024</div></div>
    <div class="stat"><div class="k">样本公司数</div><div class="v" id="s2">—</div><div class="u">家上市公司</div></div>
    <div class="stat"><div class="k">综试区批复地区</div><div class="v" id="s3">—</div><div class="u">8 批 / 归并 193 个地级单元</div></div>
    <div class="stat"><div class="k">did=1 公司-年度</div><div class="v" id="s4">—</div><div class="u">政策已生效</div></div>
  </div>

  <div class="card">
    <h2>图 1　跨境电商综试区政策覆盖趋势<span class="badge real">真实数据</span></h2>
    <div class="note">两条折线：① 所在城市最终获批综试区的公司占比（treat=1，含政策生效前）；② 政策已生效的公司占比（did=1）。两线之差即「已获批但尚未生效」的部分，直观呈现政策分批推进。</div>
    <div class="bar" style="margin:0 0 6px">
      <span class="msg">城市口径：</span>
      <button class="primary" id="btnR" onclick="setMode('revised')">归并修正（默认）</button>
      <button id="btnS" onclick="setMode('strict')">严格字面匹配</button>
      <span class="msg" id="mnote"></span>
    </div>
    <div id="c1" class="chart"></div>
    <div class="note" style="margin-top:10px">
      <b>为什么要两种口径：</b>公司「所属城市」里有大量县级市（江阴、昆山、义乌…），
      其中「义乌市」本身就是名单第 3 批明确批复的综试区。严格按字面匹配会把它们误判为对照组；
      归并口径按 <code>城市归并映射.csv</code> 把县级市归到所属地级单元。删掉该映射文件重跑即回到严格口径。
    </div>
  </div>

  <div class="card">
    <h2>图 2　高管数字化背景随时间变化<span class="badge demo" id="b2">示例数据 · 非真实</span></h2>
    <div class="note" id="n2">两条折线：① 有数字化背景高管的公司占比（%）；② 数字化背景高管占全部高管比例（%）。<b style="color:var(--red)">当前为示例数据，不能作为实证结论。</b> 在下方粘贴真实数据即可立即重绘并去掉水印。</div>
    <div id="c2" class="chart"></div>
    <details>
      <summary>填入真实数据，一键重绘图 2</summary>
      <div class="note" style="margin-top:9px">
        粘贴三列 CSV（含表头）：<code>year,公司占比(%),高管占比(%)</code>，例如
        <code>2015,14.5,6.9</code>。也支持直接粘贴 Excel 复制的两列/三列（用逗号或制表符分隔）。
        年份需落在 2001–2024；缺失年份自动跳过。
      </div>
      <textarea id="ta" placeholder="year,公司占比(%),高管占比(%)
2001,2.1,0.8
2002,2.45,0.93
..."></textarea>
      <div class="bar">
        <button class="primary" onclick="applyData()">用这份数据重绘</button>
        <button onclick="resetDemo()">恢复示例</button>
        <span class="msg" id="msg">等待输入…</span>
      </div>
    </details>
  </div>

  <div class="card">
    <h2>图 1 逐年明细（真实数据）</h2>
    <div class="note">treat/post/did 由「城市×年份」政策面板按 <code>所属城市 + year</code> 左连接生成；未匹配城市（从未获批）视为对照组，全部置 0。<b>本表随图 1 的口径按钮同步切换。</b></div>
    <div class="scroll"><table id="tbl"><thead><tr>
      <th>年份</th><th>样本公司数</th><th>treat=1</th><th>did=1</th>
      <th>treat 占比(%)</th><th>did 占比(%)</th><th>累计批复地区数</th>
    </tr></thead><tbody></tbody></table></div>
  </div>

  <div class="card">
    <h2>口径与复现</h2>
    <h3>Stata：把政策虚拟变量合并回原公司面板</h3>
    <pre>use "上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta", clear
merge 1:1 stkcd year using "综试区DID_公司年度_精简.dta", ///
    keepusing(treat post did policy_year first_batch) nogen

* 描述性检查
tab year did
* 多期 DID（把 Y 换成你的被解释变量，$controls 换成控制变量）
* xtset stkcd year
* reghdfe Y did $controls, absorb(stkcd year) vce(cluster stkcd)</pre>
    <h3>变量定义</h3>
    <div class="note" style="line-height:1.9">
      <code>treat</code> = 公司所在地级行政区最终获批综试区（1/0，不随年份变化）；<br>
      <code>post</code> = 该城市获批当年及以后（1/0）；<br>
      <code>did</code> = treat × post，即多期 DID 核心解释变量；<br>
      <code>policy_year</code> = 该城市首批获批年份，未获批为 0。<br>
      第八批（国函〔2025〕40 号）含海南全岛并撤销海口、三亚、阿拉山口市级综试区；2020 年 1 月「零售进口试点扩围」是另一政策，未混入名单。
    </div>
    <h3>数据文件</h3>
    <div class="note" style="line-height:1.9">
      <code>公司面板_含政策虚拟变量.csv</code> 全列（52 列，Excel 可开）　·
      <code>综试区DID_公司年度_精简.dta</code> Stata 精简面板　·
      <code>年度汇总_政策覆盖.csv</code> 逐年汇总　·
      <code>政策变量匹配诊断.txt</code> 双口径匹配率与未匹配城市　·
      <code>城市归并映射.csv</code> 县级市→地级单元（可编辑，删掉即回严格口径）　·
      <code>chart_dual_line.json</code> 绘图数据　·
      <code>生成双折线图.py</code> 一键复现全部产物
    </div>
  </div>

  <div class="foot">真实部分可复现 · 示例部分已标注 · 图 2 需补「高管数字化背景」原始数据后方可作为实证结论</div>
</div>

<script>
var D = __CHART_DATA__;
var C1 = echarts.init(document.getElementById('c1'));
var C2 = echarts.init(document.getElementById('c2'));
var BRAND='#1f4e79', RED='#c8342a', AMBER='#b26a00', MUTED='#6b7686', LINE='#e4e7ec';
var MODE = 'revised';

function M(){
  return MODE==='strict'
    ? {a:D.pct_treat_s, b:D.pct_did_s, nt:D.n_treat_s, nd:D.n_did_s,
       mp:D.match_pct_s, label:'严格字面匹配'}
    : {a:D.pct_treat,   b:D.pct_did,   nt:D.n_treat,   nd:D.n_did,
       mp:D.match_pct,   label:'归并修正口径'};
}
function renderStats(){
  var m=M();
  document.getElementById('s1').textContent = D.n_firms.reduce(function(a,b){return a+b},0).toLocaleString();
  document.getElementById('s2').textContent = '5,271';
  document.getElementById('s3').textContent = '181';
  document.getElementById('s4').textContent = m.nd.reduce(function(a,b){return a+b},0).toLocaleString();
  document.getElementById('mnote').textContent = m.label+' · 城市匹配率 '+m.mp+'%';
}
function renderTable(){
  var tb=document.querySelector('#tbl tbody'); tb.innerHTML='';
  var m=M();
  D.years.forEach(function(y,i){
    var tr=document.createElement('tr');
    [y, D.n_firms[i].toLocaleString(), m.nt[i].toLocaleString(), m.nd[i].toLocaleString(),
     m.a[i].toFixed(2), m.b[i].toFixed(2), D.cum_regions[i]]
     .forEach(function(v){var td=document.createElement('td');td.textContent=v;tr.appendChild(td)});
    tb.appendChild(tr);
  });
}
renderStats(); renderTable();

function baseOpt(x, series, yName, maxY){
  return {
    animationDuration: 700,
    grid:{left:64,right:26,top:52,bottom:52},
    tooltip:{trigger:'axis', backgroundColor:'#fff',borderColor:LINE,borderWidth:1,
      textStyle:{color:'#1c2431',fontSize:12.5},
      axisPointer:{type:'line',lineStyle:{color:'#b6c0cc',type:'dashed'}}},
    legend:{top:8,itemWidth:22,itemHeight:11,textStyle:{color:MUTED,fontSize:12}},
    xAxis:{type:'category',data:x,boundaryGap:false,
      axisLine:{lineStyle:{color:'#c9d0d9'}},axisTick:{show:false},
      axisLabel:{color:MUTED,fontSize:11,interval:1}},
    yAxis:{type:'value',name:yName,min:0,max:maxY,nameTextStyle:{color:MUTED,fontSize:11},
      axisLine:{show:false},axisTick:{show:false},
      axisLabel:{color:MUTED,fontSize:11},
      splitLine:{lineStyle:{color:LINE,type:'solid'}}},
    series:series
  };
}
function line(name,data,color,symbol,area){
  return {name:name,type:'line',data:data,smooth:false,symbol:symbol,symbolSize:6,
    lineStyle:{width:2.6,color:color},itemStyle:{color:color},
    areaStyle: area ? {color:color,opacity:0.07} : undefined,
    emphasis:{focus:'series'}};
}

function drawC1(){
  var m=M();
  C1.setOption(baseOpt(D.years, [
    line('所在城市已获批综试区（treat=1）公司占比', m.a, BRAND, 'circle', false),
    line('政策已生效（did=1）公司占比', m.b, RED, 'rect', false)
  ], '占当年样本公司数比例（%）', 100), true);
}
function setMode(x){
  MODE=x;
  document.getElementById('btnR').className = x==='revised' ? 'primary' : '';
  document.getElementById('btnS').className = x==='strict'  ? 'primary' : '';
  renderStats(); renderTable(); drawC1();
}
drawC1();

var demoYears = D.demo.map(function(r){return r[0]});
function drawC2(years, a, b, isDemo){
  var opt = baseOpt(years, [
    line('有数字化背景高管的公司占比(%)', a, BRAND, 'circle', false),
    line('数字化背景高管占全部高管比例(%)', b, AMBER, 'rect', false)
  ], '比例（%）', null);
  opt.yAxis.max = function(v){ return Math.ceil(v.max*1.18) || 30; };
  if(isDemo){
    opt.graphic=[{type:'group',left:'center',top:'42%',children:[
      {type:'text',style:{text:'示例数据 · 非真实统计结果',fill:'#c8342a',
        font:'600 26px "PingFang SC",sans-serif',textAlign:'center'},left:'center'},
      {type:'text',style:{text:'请在下方粘贴真实数据后重绘',fill:'#9c1c14',
        font:'14px "PingFang SC",sans-serif',textAlign:'center'},top:38,left:'center'}]}];
    opt.series.forEach(function(s){s.lineStyle.opacity=0.42;s.areaStyle={color:s.itemStyle.color,opacity:0.05};});
  }
  C2.setOption(opt, true);
}
drawC2(demoYears, D.demo.map(function(r){return r[1]}), D.demo.map(function(r){return r[2]}), true);

function applyData(){
  var raw = document.getElementById('ta').value.trim();
  var msg = document.getElementById('msg');
  if(!raw){ msg.textContent='请先粘贴数据'; return; }
  var rows=[], bad=0;
  raw.split(/\r?\n/).forEach(function(ln){
    if(!ln.trim()) return;
    var p = ln.split(/[,\t;，]+/).map(function(s){return s.trim()});
    if(p.length<3){bad++;return;}
    var y=parseInt(p[0],10), a=parseFloat(p[1]), b=parseFloat(p[2]);
    if(isNaN(y)||isNaN(a)||isNaN(b)){bad++;return;}
    if(y<2001||y>2024){bad++;return;}
    rows.push([y,a,b]);
  });
  if(rows.length<3){ msg.textContent='有效数据不足 3 年，请检查格式'; return; }
  rows.sort(function(x,y){return x[0]-y[0]});
  drawC2(rows.map(function(r){return r[0]}), rows.map(function(r){return r[1]}),
         rows.map(function(r){return r[2]}), false);
  var badge=document.getElementById('b2');
  badge.textContent='已填入自定义数据'; badge.style.background='#e6f2ea';
  badge.style.color='#12663e'; badge.style.borderColor='#b9ddc7';
  document.getElementById('n2').innerHTML='两条折线：① 有数字化背景高管的公司占比（%）；② 数字化背景高管占全部高管比例（%）。<b style="color:#12663e">当前使用你粘贴的数据，共 '+rows.length+' 个年份。</b>';
  msg.textContent='已重绘：'+rows.length+' 年'+(bad?('，跳过 '+bad+' 行无效/表头'):'');
}
function resetDemo(){
  drawC2(demoYears, D.demo.map(function(r){return r[1]}), D.demo.map(function(r){return r[2]}), true);
  var badge=document.getElementById('b2');
  badge.textContent='示例数据 · 非真实'; badge.style.background='#fff0ed';
  badge.style.color='#c8342a'; badge.style.borderColor='#ffc9c2';
  document.getElementById('n2').innerHTML='两条折线：① 有数字化背景高管的公司占比（%）；② 数字化背景高管占全部高管比例（%）。<b style="color:var(--red)">当前为示例数据，不能作为实证结论。</b> 在下方粘贴真实数据即可立即重绘并去掉水印。';
  document.getElementById('msg').textContent='已恢复示例数据';
}
window.addEventListener('resize',function(){C1.resize();C2.resize();});
</script>
</body>
</html>
"""
html = html.replace("__CHART_DATA__", DATA)
with open(os.path.join(BASE, "双折线图.html"), "w", encoding="utf-8") as f:
    f.write(html)

# ---------------------------------------------------------------- 9. 空模板
blank = pd.DataFrame({"year": g["year"]})
blank["有数字化背景高管的公司占比(%)"] = ""
blank["数字化背景高管占全部高管比例(%)"] = ""
blank["样本公司数"] = g["n_firms"].values
blank["备注"] = "请填入真实统计结果；留空年份绘图时自动跳过"
blank.to_csv(os.path.join(BASE, "高管数字化背景_年度汇总_真实数据_待填.csv"),
             index=False, encoding="utf-8-sig")

print("完成。诊断摘要：")
print("\n".join(lines[:11]))
print("\n逐年汇总（首3 / 末3）：")
print(g.head(3).to_string(index=False))
print("...")
print(g.tail(3).to_string(index=False))
print("\n产出文件：")
for fn in ["公司面板_含政策虚拟变量.csv", "综试区DID_公司年度_精简.dta",
           "年度汇总_政策覆盖.csv", "政策变量匹配诊断.txt", "chart_dual_line.json",
           "双折线图.html", "图_双折线_政策覆盖趋势_真实数据.png",
           "高管数字化背景_年度汇总_真实数据_待填.csv", "城市归并映射.csv"]:
    p = os.path.join(BASE, fn)
    print(f"  {fn:<42s} {os.path.getsize(p)/1024:>9.1f} KB")
