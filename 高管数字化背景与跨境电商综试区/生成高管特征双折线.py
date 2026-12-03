# -*- coding: utf-8 -*-
"""
高管特征年度趋势 · 双折线图（真实数据，非数字化背景）
齐玥 · 电商实验2401班

重要：源数据 46 列中并「无高管数字化背景」变量。本脚本只用文件里真实存在的
高管特征代理指标（管理层持股比例、高管薪酬、两职合一等），图上与页面均醒目标注
「非数字化背景」，不作为该变量的实证结论。

数据源：/Users/qiyue/Desktop/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta
        2001-2024，59,241 公司-年度，5,271 家公司，已缩尾

产出：
  高管特征_年度汇总.csv        全部高管相关变量的逐年均值/中位数/有效样本数
  chart_exec.json              页面绘图数据
  高管特征双折线图.html        可切换指标与均值的交互双折线
  图_高管特征趋势_双折线_真实数据.png   默认双折线静态图（可贴 Word）
"""

import json
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

BASE = "/Users/qiyue/WorkBuddy/WWWWOK/output/高管数字化背景与跨境电商综试区"
DTA = "/Users/qiyue/Desktop/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta"

# (变量名, 中文名, 单位, 是否比例型)
VARS = [
    ("Mshare", "管理层持股比例", "%", True),
    ("Pay",    "高管薪酬（对数）", "ln(薪酬)", False),
    ("Dual",   "两职合一比例", "0/1 均值", True),
    ("Indep",  "独立董事占比", "%", True),
    ("Board",  "董事人数（对数）", "ln(人数)", False),
    ("Mfee",   "管理费用率", "比率", False),
    ("INST",   "机构投资者持股比例", "比例", True),
    ("Top1",   "第一大股东持股比例", "比例", True),
    ("Employ", "员工总人数", "人", False),
    ("Cap1",   "人均资产（对数）", "ln(元/人)", False),
    ("Cap2",   "资产营收比", "倍", False),
]

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

df = pd.read_stata(DTA)
df["year"] = df["year"].astype(int)

# ---------------------------------------------------------------- 1. 年度汇总
rows = []
for y, grp in df.groupby("year"):
    rec = {"year": int(y), "样本公司数": int(grp["stkcd"].nunique()),
           "公司-年度数": int(len(grp))}
    for v, _, _, _ in VARS:
        s = pd.to_numeric(grp[v], errors="coerce").dropna()
        rec[v + "_均值"] = round(float(s.mean()), 4) if len(s) else None
        rec[v + "_中位数"] = round(float(s.median()), 4) if len(s) else None
        rec[v + "_有效数"] = int(len(s))
    rows.append(rec)
summary = pd.DataFrame(rows)
summary.to_csv(os.path.join(BASE, "高管特征_年度汇总.csv"),
               index=False, encoding="utf-8-sig")

years = summary["year"].tolist()
chart = {
    "years": years,
    "n_firms": summary["样本公司数"].tolist(),
    "vars": {},
    "default": ["Mshare", "Pay"],
}
for v, cn, unit, is_ratio in VARS:
    chart["vars"][v] = {
        "name": cn,
        "unit": unit,
        "ratio": is_ratio,
        "mean": summary[v + "_均值"].tolist(),
        "median": summary[v + "_中位数"].tolist(),
        "n": summary[v + "_有效数"].tolist(),
    }
with open(os.path.join(BASE, "chart_exec.json"), "w", encoding="utf-8") as f:
    json.dump(chart, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- 2. PNG
ms = summary["Mshare_均值"].tolist()
pay = summary["Pay_均值"].tolist()
fig, ax1 = plt.subplots(figsize=(11, 5.8), dpi=170)
fig.patch.set_facecolor("white")
ax1.set_facecolor("white")

c1, c2 = "#1f4e79", "#c8342a"
l1, = ax1.plot(years, ms, color=c1, lw=2.6, marker="o", ms=4.6,
               label="管理层持股比例 Mshare（均值，左轴）")
ax1.set_xlabel("年份", fontsize=11)
ax1.set_ylabel("管理层持股比例（%）", fontsize=11, color=c1)
ax1.tick_params(axis="y", labelcolor=c1)
ax1.set_xlim(2000.4, 2024.6)
ax1.set_ylim(0, max(ms) * 1.18)
ax1.xaxis.set_major_locator(MultipleLocator(2))

ax2 = ax1.twinx()
l2, = ax2.plot(years, pay, color=c2, lw=2.6, marker="s", ms=4.4,
               label="高管薪酬 Pay 对数（均值，右轴）")
ax2.set_ylabel("高管薪酬（ln）", fontsize=11, color=c2)
ax2.tick_params(axis="y", labelcolor=c2)
ax2.set_ylim(11.5, 16.5)

ax1.axvline(2005, color="#aab3bf", ls="--", lw=1.1)
ax1.annotate("2005 股权分置改革", xy=(2005, max(ms) * 0.35),
             xytext=(2006.6, max(ms) * 0.62), fontsize=9.5, color="#5a6472",
             arrowprops=dict(arrowstyle="->", color="#aab3bf", lw=1))

ax1.set_title("高管特征年度趋势 · 双折线（真实数据）\n"
              "【注意】数据中没有「高管数字化背景」变量；本图为管理层持股与薪酬，不能等同数字化背景",
              fontsize=13, fontweight="bold", pad=16, color="#1c2431")
ax1.grid(axis="y", color="#e4e7ec", lw=0.9)
ax1.grid(axis="x", color="#f2f4f7", lw=0.7)
for s in ax1.spines.values():
    s.set_color("#d8dde4")
for s in ax2.spines.values():
    s.set_color("#d8dde4")
ax1.legend(handles=[l1, l2], frameon=False, fontsize=10, loc="upper left")
ax1.text(0.5, -0.22,
         "来源：上市公司控制变量面板（剔除金融、ST/PT、已缩尾），59,241 公司-年度，2001–2024。"
         "按年取均值；缺失值不参与计算。",
         transform=ax1.transAxes, ha="center", fontsize=8.4, color="#6b7686")
fig.subplots_adjust(bottom=0.24, top=0.84, left=0.085, right=0.92)
fig.savefig(os.path.join(BASE, "图_高管特征趋势_双折线_真实数据.png"), facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 3. HTML
DATA = json.dumps(chart, ensure_ascii=False)
html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>高管特征年度趋势 · 双折线图（真实数据，非数字化背景）</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"
        onerror="this.onerror=null;this.src='https://unpkg.com/echarts@5/dist/echarts.min.js'"></script>
<style>
  :root{--bg:#f6f7f9;--card:#fff;--line:#e4e7ec;--soft:#f1f4f8;--text:#1c2431;
    --muted:#6b7686;--brand:#1f4e79;--red:#c8342a;--amber:#b26a00;
    --warnbg:#fff3f1;--warnline:#ffc9c2;--warntx:#9c1c14;}
  *{box-sizing:border-box}
  body{margin:0;padding:28px 18px 70px;background:var(--bg);color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
    -webkit-font-smoothing:antialiased;line-height:1.65}
  .wrap{max-width:1080px;margin:0 auto}
  h1{font-size:23px;margin:0 0 6px}
  .sub{color:var(--muted);font-size:13px;margin-bottom:18px}
  h2{font-size:18px;margin:0 0 3px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin-bottom:18px}
  .note{color:var(--muted);font-size:12.5px;margin:2px 0 13px}
  .banner{background:var(--warnbg);border:1px solid var(--warnline);border-left:4px solid var(--red);
    border-radius:8px;padding:13px 16px;margin-bottom:18px;color:var(--warntx);font-size:13px}
  .banner b{font-size:14px}
  .banner ul{margin:8px 0 0;padding-left:20px}.banner li{margin:3px 0}
  .chart{width:100%;height:420px}
  .toolbar{display:flex;flex-wrap:wrap;gap:9px;align-items:center;margin:10px 0 4px}
  select,button{font:inherit;font-size:12.5px;padding:6px 10px;border-radius:6px;
    border:1px solid var(--line);background:#fff;color:var(--text);cursor:pointer}
  label{font-size:12.5px;color:var(--muted)}
  .pill{display:inline-block;font-size:11px;padding:2px 9px;border-radius:12px;
    background:#eef4fa;color:var(--brand);border:1px solid #cddfee;font-weight:600}
  .stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:0 0 18px}
  .stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
  .stat .k{font-size:12px;color:var(--muted)}
  .stat .v{font-size:22px;font-weight:600;color:var(--brand);margin-top:3px}
  .stat .u{font-size:11px;color:var(--muted)}
  table{border-collapse:collapse;width:100%;font-size:12.5px}
  th,td{border-bottom:1px solid var(--line);padding:7px 9px;text-align:right}
  th{background:var(--soft);color:var(--muted);font-weight:600;position:sticky;top:0}
  td:first-child,th:first-child{text-align:left}
  .scroll{max-height:320px;overflow:auto;border:1px solid var(--line);border-radius:8px}
  code{background:var(--soft);padding:1px 5px;border-radius:4px;font-size:12px}
  .foot{color:var(--muted);font-size:12px;margin-top:22px;text-align:center}
</style>
</head>
<body>
<div class="wrap">
  <h1>高管特征年度趋势 · 双折线图<span class="pill">真实数据</span></h1>
  <div class="sub">齐玥 · 电商实验2401班　|　源数据已缩尾，2001–2024，59,241 公司-年度</div>

  <div class="banner">
    <b>⚠ 这不是「高管数字化背景」，请勿当作该变量的实证结论</b>
    <ul>
      <li>源 <code>.dta</code> 共 46 列，全部是财务与治理控制变量（Size / Lev / ROA / Mshare / Pay 等），<b>没有高管数字化背景</b>；华证 ESG 数据也只有评级与得分。</li>
      <li>本图改用文件里<b>真实存在的高管特征代理指标</b>：默认画管理层持股比例（Mshare）与高管薪酬（Pay）。它们能回答「高管特征是否随时间变化」，但<b>不能代表数字化经历/背景</b>。</li>
      <li>要出「高管数字化背景」的真图，需提供含高管简历或数字化经历 0/1 标记的原始数据。</li>
    </ul>
  </div>

  <div class="stats">
    <div class="stat"><div class="k">样本公司-年度</div><div class="v">59,241</div><div class="u">2001–2024</div></div>
    <div class="stat"><div class="k">上市公司数</div><div class="v">5,271</div><div class="u">家</div></div>
    <div class="stat"><div class="k">Mshare 首→末</div><div class="v" id="delta">—</div><div class="u">管理层持股比例均值</div></div>
  </div>

  <div class="card">
    <h2>图 1　高管特征年度趋势（双折线）</h2>
    <div class="note">两条折线分别使用左轴与右轴，可自由切换指标；默认按年度<b>均值</b>（缩尾后数据）。切换「中位数」可做稳健性对照。</div>
    <div class="toolbar">
      <label>左轴指标</label><select id="selA" onchange="draw()"></select>
      <label>右轴指标</label><select id="selB" onchange="draw()"></select>
      <label>统计量</label>
      <select id="selStat" onchange="draw()">
        <option value="mean">年度均值</option><option value="median">年度中位数</option>
      </select>
      <button onclick="reset()">恢复默认</button>
    </div>
    <div id="chart" class="chart"></div>
    <div class="note" style="margin-top:10px" id="note"></div>
  </div>

  <div class="card">
    <h2>逐年明细（全部高管相关变量）</h2>
    <div class="note">「有效数」为该年该变量非缺失的公司-年度数。2001–2004 年 Mshare 均值极低，与股权分置改革前管理层持股制度背景一致。</div>
    <div class="scroll"><table id="tbl"><thead><tr>
      <th>年份</th><th>样本公司数</th><th>Mshare 均值(%)</th><th>Pay 均值(ln)</th>
      <th>Dual 均值</th><th>Indep 均值(%)</th><th>Board 均值(ln)</th>
    </tr></thead><tbody></tbody></table></div>
  </div>

  <div class="card">
    <h2>口径与复现</h2>
    <div class="note" style="line-height:1.95">
      <b>数据源</b>：<code>/Users/qiyue/Desktop/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta</code><br>
      <b>处理</b>：按 <code>year</code> 分组，对高管相关变量取年度均值/中位数；缺失值不参与计算；原始面板已缩尾。<br>
      <b>变量含义</b>：<code>Mshare</code>=管理层持股比例；<code>Pay</code>=高管薪酬（对数量纲）；<code>Dual</code>=两职合一（0/1）；<code>Indep</code>=独立董事占比；<code>Board</code>=董事人数（对数量纲）。<br>
      <b>复现</b>：<code>生成高管特征双折线.py</code> 一键重建全部产物；<code>高管特征_年度汇总.csv</code> 为逐年明细；<code>chart_exec.json</code> 为绘图数据。
    </div>
  </div>

  <div class="foot">真实数据 · 明确标注非数字化背景 · 拿到高管数字化原始数据后可直接替换本图</div>
</div>

<script>
var D = __CHART_DATA__;
var C = echarts.init(document.getElementById('chart'));
var BRAND='#1f4e79', RED='#c8342a', AMBER='#b26a00', MUTED='#6b7686', LINE='#e4e7ec';
var KEYS = Object.keys(D.vars);

KEYS.forEach(function(k){
  ['selA','selB'].forEach(function(id){
    var o=document.createElement('option'); o.value=k; o.textContent=D.vars[k].name;
    document.getElementById(id).appendChild(o);
  });
});
document.getElementById('selA').value=D.default[0];
document.getElementById('selB').value=D.default[1];

function fmt(v,unit){
  if(v===null||v===undefined) return '—';
  if(unit==='%'||unit==='ln(薪酬)'||unit==='ln(人数)'||unit==='ln(元/人)') return v.toFixed(2)+unit;
  if(unit==='倍'||unit==='比率'||unit==='比例'||unit==='0/1 均值') return v.toFixed(4);
  return Math.round(v).toLocaleString();
}
function draw(){
  var a=document.getElementById('selA').value, b=document.getElementById('selB').value;
  var st=document.getElementById('selStat').value;
  var A=D.vars[a], B=D.vars[b];
  C.setOption({
    animationDuration:650,
    grid:{left:70,right:74,top:54,bottom:58},
    tooltip:{trigger:'axis',backgroundColor:'#fff',borderColor:LINE,borderWidth:1,
      textStyle:{color:'#1c2431',fontSize:12.5},
      axisPointer:{type:'line',lineStyle:{color:'#b6c0cc',type:'dashed'}},
      formatter:function(ps){
        var i=ps[0].dataIndex;
        return '<b>'+D.years[i]+' 年</b>　样本 '+D.n_firms[i].toLocaleString()+' 家<br>'
          +ps.map(function(p){return p.marker+p.seriesName+'：<b>'+fmt(p.value,p.seriesName.indexOf(D.vars[a].name)>=0?A.unit:B.unit)+'</b>'}).join('<br>');
      }},
    legend:{top:8,itemWidth:22,itemHeight:11,textStyle:{color:MUTED,fontSize:12}},
    xAxis:{type:'category',data:D.years,boundaryGap:false,
      axisLine:{lineStyle:{color:'#c9d0d9'}},axisTick:{show:false},
      axisLabel:{color:MUTED,fontSize:11,interval:1}},
    yAxis:[
      {type:'value',name:A.name+'（'+A.unit+'）',nameTextStyle:{color:BRAND,fontSize:11},
       axisLine:{show:false},axisTick:{show:false},axisLabel:{color:BRAND,fontSize:11},
       splitLine:{lineStyle:{color:LINE}}},
      {type:'value',name:B.name+'（'+B.unit+'）',nameTextStyle:{color:RED,fontSize:11},
       axisLine:{show:false},axisTick:{show:false},axisLabel:{color:RED,fontSize:11},
       splitLine:{show:false}}
    ],
    series:[
      {name:A.name,type:'line',yAxisIndex:0,data:A[st],smooth:false,symbol:'circle',symbolSize:6,
       lineStyle:{width:2.6,color:BRAND},itemStyle:{color:BRAND},connectNulls:true},
      {name:B.name,type:'line',yAxisIndex:1,data:B[st],smooth:false,symbol:'rect',symbolSize:6,
       lineStyle:{width:2.6,color:RED},itemStyle:{color:RED},connectNulls:true}
    ]
  },true);
  document.getElementById('note').innerHTML=
    '当前显示：<b>'+A.name+'</b>（左轴，'+A.unit+'）与 <b>'+B.name+'</b>（右轴，'+B.unit+'），'
    +(st==='mean'?'年度均值':'年度中位数')+'。'
    +'⚠ 两者均为真实高管特征，<b>不是「高管数字化背景」</b>。';
}
function reset(){
  document.getElementById('selA').value=D.default[0];
  document.getElementById('selB').value=D.default[1];
  document.getElementById('selStat').value='mean';
  draw();
}
var tb=document.querySelector('#tbl tbody');
D.years.forEach(function(y,i){
  var tr=document.createElement('tr');
  [y,D.n_firms[i].toLocaleString(),D.vars.Mshare.mean[i],D.vars.Pay.mean[i],
   D.vars.Dual.mean[i],D.vars.Indep.mean[i],D.vars.Board.mean[i]]
   .forEach(function(v,j){var td=document.createElement('td');
     td.textContent=j>=2?fmt(v,[null,null,'%','ln(薪酬)','0/1 均值','%','ln(人数)'][j]):v;
     tr.appendChild(td)});
  tb.appendChild(tr);
});
var ms=D.vars.Mshare.mean;
document.getElementById('delta').textContent=fmt(ms[0],'%')+' → '+fmt(ms[ms.length-1],'%');
draw();
window.addEventListener('resize',function(){C.resize()});
</script>
</body>
</html>
"""
html = html.replace("__CHART_DATA__", DATA)
with open(os.path.join(BASE, "高管特征双折线图.html"), "w", encoding="utf-8") as f:
    f.write(html)

print("完成。Mshare 2001→2024:", round(ms[0], 4), "→", round(ms[-1], 4))
print("Pay    2001→2024:", round(pay[0], 4), "→", round(pay[-1], 4))
print("产出：")
for fn in ["高管特征_年度汇总.csv", "chart_exec.json", "高管特征双折线图.html",
           "图_高管特征趋势_双折线_真实数据.png"]:
    p = os.path.join(BASE, fn)
    print(f"  {fn:<40s} {os.path.getsize(p)/1024:>8.1f} KB")
