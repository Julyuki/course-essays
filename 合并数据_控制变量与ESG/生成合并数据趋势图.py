# -*- coding: utf-8 -*-
"""
基于「合并数据_控制变量_华证ESG.dta」生成描述性统计图 1（年度趋势折线图）。

重要：合并数据里没有「高管数字化背景」变量，本图不画该变量、不编数据。
展示的是合并数据中真实可得的高管特征 / 治理 / ESG 指标的年度趋势。

产出（同目录）：
    合并数据_年度趋势数据.json
    图1_真实数据_高管特征与ESG趋势.html   纯 SVG 零依赖，可切换变量 / 均值中位数 / 双 Y 轴
    图1_真实数据_高管特征与ESG趋势.png    静态图，可直接插入作业
"""
import pandas as pd
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(OUT, "合并数据_控制变量_华证ESG.dta")

# 可选变量：全部来自合并数据，均为真实字段。scale 用于把 0~1 比例转成百分数。
VARS = {
    "Mshare":         {"name": "管理层持股比例",   "unit": "%",    "scale": 1,   "cat": "高管/治理", "note": "管理层持股数占总股本比例"},
    "Pay":            {"name": "高管薪酬(对数)",   "unit": "ln",   "scale": 1,   "cat": "高管/治理", "note": "高管薪酬总额取自然对数"},
    "Dual":           {"name": "两职合一公司占比", "unit": "%",    "scale": 100, "cat": "高管/治理", "note": "董事长兼任总经理的公司占比（原始为0/1，此处×100）"},
    "Indep":          {"name": "独立董事占比",     "unit": "%",    "scale": 1,   "cat": "高管/治理", "note": "独立董事人数占董事会人数比例"},
    "Board":          {"name": "董事会规模(对数)", "unit": "ln",   "scale": 1,   "cat": "高管/治理", "note": "董事人数取自然对数"},
    "Mfee":           {"name": "管理费用率",       "unit": "",     "scale": 1,   "cat": "高管/治理", "note": "管理费用占营业收入比例"},
    "INST":           {"name": "机构持股比例",     "unit": "%",    "scale": 100, "cat": "高管/治理", "note": "机构投资者持股比例（原始0~1，此处×100）"},
    "ESG综合得分":     {"name": "华证ESG综合得分",  "unit": "分",   "scale": 1,   "cat": "ESG",       "note": "0~100，年度值=当年Q4(10-31)快照，2009年起"},
    "ESG综合赋分":     {"name": "华证ESG综合赋分",  "unit": "1-9",  "scale": 1,   "cat": "ESG",       "note": "九档评级C~AAA赋值1~9，2009年起"},
    "ESG得分_年均值":  {"name": "ESG赋分年均值",   "unit": "1-9",  "scale": 1,   "cat": "ESG",       "note": "注意：名为『得分』实为季度赋分1~9的年均，2009年起"},
    "E得分":          {"name": "华证E环境得分",    "unit": "分",   "scale": 1,   "cat": "ESG",       "note": "0~100，2009年起"},
    "S得分":          {"name": "华证S社会得分",    "unit": "分",   "scale": 1,   "cat": "ESG",       "note": "0~100，2009年起"},
    "G得分":          {"name": "华证G治理得分",    "unit": "分",   "scale": 1,   "cat": "ESG",       "note": "0~100，2009年起"},
    "Size":           {"name": "公司规模(对数)",   "unit": "ln",   "scale": 1,   "cat": "公司特征",  "note": "总资产取自然对数"},
    "ROA":            {"name": "总资产净利润率",   "unit": "",     "scale": 1,   "cat": "公司特征",  "note": "净利润/总资产"},
    "TobinQ":         {"name": "托宾Q值",          "unit": "",     "scale": 1,   "cat": "公司特征",  "note": "市场价值/重置成本"},
}

df = pd.read_stata(SRC, convert_categoricals=False)
years = sorted(int(y) for y in df["year"].unique())

payload = {"years": years, "vars": VARS, "data": {}, "n_firms": {}}
for k in VARS:
    g = df.groupby("year")[k]
    mean_s, med_s, cnt_s = g.mean(), g.median(), g.count()
    payload["data"][k] = {
        "mean":   [None if pd.isna(mean_s.get(y)) else round(float(mean_s.get(y)), 4) for y in years],
        "median": [None if pd.isna(med_s.get(y)) else round(float(med_s.get(y)), 4) for y in years],
        "n":      [int(cnt_s.get(y, 0)) for y in years],
    }
payload["n_firms"] = {str(y): int((df["year"] == y).sum()) for y in years}

with open(os.path.join(OUT, "合并数据_年度趋势数据.json"), "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False)

# ---------------- HTML ----------------
HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>图 1　合并数据年度趋势（真实数据）</title>
<style>
  :root{--bg:#f6f7f9;--card:#fff;--line:#e4e7ec;--soft:#f1f4f8;--text:#1c2431;
    --muted:#6b7686;--brand:#1f4e79;--red:#c8342a;--green:#12663e;
    --warnbg:#fff3f1;--warnline:#ffc9c2;--warntx:#9c1c14;}
  *{box-sizing:border-box}
  body{margin:0;padding:28px 18px 70px;background:var(--bg);color:var(--text);
    font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
    -webkit-font-smoothing:antialiased;line-height:1.65}
  .wrap{max-width:1000px;margin:0 auto}
  h1{font-size:24px;margin:0 0 6px}
  .sub{color:var(--muted);font-size:13px;margin-bottom:18px}
  h2{font-size:17px;margin:0 0 4px}
  h3{font-size:14px;margin:20px 0 6px;color:var(--brand)}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin-bottom:18px}
  .note{color:var(--muted);font-size:12.5px;margin:2px 0 12px}
  .banner{background:var(--warnbg);border:1px solid var(--warnline);border-left:4px solid var(--red);
    border-radius:8px;padding:13px 16px;margin-bottom:18px;color:var(--warntx);font-size:13px}
  .banner b{font-size:14px}
  .banner ul{margin:8px 0 0;padding-left:20px}
  .banner li{margin:3px 0}
  .badge{display:inline-block;font-size:11px;padding:2px 9px;border-radius:12px;margin-left:8px;
    vertical-align:middle;font-weight:600;background:#e6f2ea;color:var(--green);border:1px solid #b9ddc7}
  .ctrl{display:flex;gap:16px;flex-wrap:wrap;align-items:flex-end;margin:10px 0 4px}
  .ctrl label{font-size:12.5px;color:var(--muted);display:block;margin-bottom:4px}
  select,button{font:inherit;font-size:13px;padding:7px 11px;border:1px solid var(--line);
    border-radius:7px;background:#fff;color:var(--text);cursor:pointer}
  select{min-width:210px}
  button:hover{background:var(--soft)}
  .radios{font-size:13px;display:flex;gap:14px;align-items:center;padding-bottom:7px}
  .radios label{cursor:pointer;color:var(--text)}
  .chartbox{position:relative;width:100%}
  svg{width:100%;height:auto;display:block}
  .tip{position:absolute;pointer-events:none;background:rgba(28,36,49,.94);color:#fff;font-size:12px;
    padding:7px 10px;border-radius:6px;line-height:1.55;white-space:nowrap;opacity:0;transition:opacity .12s;z-index:5}
  .legend{display:flex;gap:24px;flex-wrap:wrap;font-size:12.5px;margin:4px 0 8px;color:var(--muted)}
  .legend i{display:inline-block;width:22px;height:3px;border-radius:2px;vertical-align:middle;margin-right:7px}
  .actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
  details{margin-top:14px;border-top:1px solid var(--line);padding-top:10px}
  summary{cursor:pointer;font-size:13px;color:var(--brand)}
  table{border-collapse:collapse;width:100%;font-size:12.5px;margin-top:10px}
  th,td{border-bottom:1px solid var(--line);padding:5px 8px;text-align:right}
  th:first-child,td:first-child{text-align:left}
  th{color:var(--muted);font-weight:600;background:var(--soft)}
  code{background:var(--soft);padding:1px 5px;border-radius:4px;font-size:12px}
  .foot{color:var(--muted);font-size:12px;text-align:center;margin-top:26px}
  .kv{display:grid;grid-template-columns:120px 1fr;gap:5px 14px;font-size:12.5px}
  .kv b{color:var(--brand);font-weight:600}
</style>
</head>
<body>
<div class="wrap">
  <h1>图 1　上市公司年度趋势折线图 <span class="badge">真实数据</span></h1>
  <div class="sub">齐玥 · 电商实验2401班　|　数据源：合并数据_控制变量_华证ESG.dta（59,241 公司—年度，2001–2024）　|　生成于 2026-12-03</div>

  <div class="banner">
    <b>⚠ 本图不含「高管数字化背景」变量，也绝不代表它的趋势</b>
    <ul>
      <li>合并后的 64 列数据里，<b>没有任何高管个人背景 / 简历字段</b>；新增的 18 列全部是华证 ESG 评级、得分与行业分类。</li>
      <li>「高管数字化背景」必须从高管简历文本中识别（专业、学历、任职经历、技术职务等），<b>无法由财务、治理或 ESG 评级数据推算</b>，我不会编造。</li>
      <li>下面画的是合并数据中<b>真实可得</b>的高管特征 / 治理 / ESG 指标的年度趋势，作为描述性统计图 1 的可交付版本。</li>
      <li>拿到真实的高管数字化背景数据后，用 <code>补数据后一键生成图1.py</code> 或 <code>图1_高管数字化背景趋势.html</code> 出正牌图 1。</li>
    </ul>
  </div>

  <div class="card">
    <h2>年度趋势（双 Y 轴，可切换变量）</h2>
    <div class="note">左轴 / 右轴各选一个变量，可选均值或中位数。ESG 类变量自 <b>2009 年</b>起才有值，折线自动从 2009 开始，不是数据缺失错误。</div>
    <div class="ctrl">
      <div><label>左轴变量</label><select id="selL" onchange="render()"></select></div>
      <div><label>右轴变量</label><select id="selR" onchange="render()"></select></div>
      <div class="radios">
        <label><input type="radio" name="stat" value="mean" checked onchange="render()"> 年度均值</label>
        <label><input type="radio" name="stat" value="median" onchange="render()"> 年度中位数</label>
      </div>
    </div>
    <div class="chartbox">
      <svg id="chart" viewBox="0 0 960 430" role="img" aria-label="年度趋势双折线图"></svg>
      <div class="tip" id="tip"></div>
    </div>
    <div class="legend" id="legend"></div>
    <div class="actions">
      <button onclick="downloadSVG()">下载 SVG 图</button>
      <button onclick="copyTable()">复制当前两列数据</button>
      <button onclick="reset()">恢复默认</button>
    </div>
    <details><summary>查看逐年数值</summary><table id="tbl"></table></details>
  </div>

  <div class="card">
    <h2>变量口径（别混用）</h2>
    <div class="kv" id="kv"></div>
    <h3>常见坑</h3>
    <p style="font-size:12.5px;margin:4px 0">① <code>ESG得分_年均值</code> 名字叫「得分」，取值却是 <b>1–9</b>，实际是季度「赋分」的年均，不是 0–100 得分；② 「华证年度数据」的年度值是 <b>当年 Q4(10-31) 快照</b>，不是四个季度的平均；③ <code>Dual</code>、<code>INST</code> 原始是 0–1，本图已 ×100 显示为百分比；④ <b>2024 年 ESG 综合得分均值由 74.22 降至 71.89，标准差由 3.9 扩至 8.6</b>，源头是华证自 2024 Q2 起整体下调、分布变宽（非合并错误），属评级口径调整，<b>不宜解读为「企业 ESG 表现恶化」</b>；跨年比较建议同时看赋分(1–9) 或 <code>ESG得分_年均值</code>。</p>
  </div>

  <div class="card">
    <h2>想要正牌的「高管数字化背景趋势图」，下一步怎么做</h2>
    <div class="kv">
      <b>缺什么</b><span>公司—年度层面的 <code>stkcd, year, 是否有数字化背景高管(0/1)</code>，能再加 <code>数字化背景高管人数, 高管总人数</code> 更好</span>
      <b>从哪拿</b><span>CSMAR / CNRDS「高管人物特征」「董监高个人特征」、年报「董事、监事、高级管理人员情况」简历、Wind 高管简历库</span>
      <b>怎么判定</b><span>满足任一记为 1：计算机/软件/电子信息/电子商务/信息管理等专业或学历；曾在互联网、IT、通信、数字经济类企业任职；曾任 CIO/CTO/技术或数字化总监</span>
      <b>给我之后</b><span>运行 <code>补数据后一键生成图1.py</code>，自动并入合并面板、算年度占比、生成正牌图 1；或把三列汇总粘进 <code>图1_高管数字化背景趋势.html</code> 即时重绘</span>
    </div>
  </div>

  <div class="foot">本页全部数值来自合并数据真实统计 · 不含任何示例或编造数据 · 不含高管数字化背景变量</div>
</div>

<script>
const D = __DATA__;
const C1='#1f4e79', C2='#c07a12';
const Y=D.years;
let selL='Mshare', selR='ESG综合得分';

function opts(sel, cur){
  const cats=[...new Set(Object.values(D.vars).map(v=>v.cat))];
  sel.innerHTML=cats.map(c=>'<optgroup label="'+c+'">'+
    Object.keys(D.vars).filter(k=>D.vars[k].cat===c)
      .map(k=>'<option value="'+k+'"'+(k===cur?' selected':'')+'>'+D.vars[k].name+'（'+D.vars[k].unit+'）</option>').join('')+
    '</optgroup>').join('');
}
function stat(){ return document.querySelector('input[name=stat]:checked').value; }
function series(k){
  const m=D.vars[k];
  return D.data[k][stat()].map(v=>v===null?null:+(v*m.scale).toFixed(3));
}
function extent(a){
  const v=a.filter(x=>x!==null);
  if(!v.length) return [0,1];
  const mn=Math.min(...v), mx=Math.max(...v);
  const pad=(mx-mn)*0.12 || Math.max(1,Math.abs(mx)*0.1);
  return [Math.max(0,mn-pad), mx+pad];
}
function fmt(x){ return (Math.abs(x)>=100? x.toFixed(1) : Math.abs(x)>=10? x.toFixed(2) : x.toFixed(3)); }

function render(){
  selL=document.getElementById('selL').value;
  selR=document.getElementById('selR').value;
  const a=series(selL), b=series(selR), mL=D.vars[selL], mR=D.vars[selR];
  const svg=document.getElementById('chart');
  const W=960,H=430,L=76,R=76,T=28,B=52, iw=W-L-R, ih=H-T-B;
  const [lo1,hi1]=extent(a), [lo2,hi2]=extent(b);
  const x=i=>L+iw*i/(Y.length-1);
  const y1=v=>T+ih-(v-lo1)/(hi1-lo1)*ih;
  const y2=v=>T+ih-(v-lo2)/(hi2-lo2)*ih;
  let s='<rect x="0" y="0" width="'+W+'" height="'+H+'" fill="#ffffff"/>';
  // 网格（按左轴 5 档）
  for(let i=0;i<=4;i++){
    const yy=T+ih*i/4;
    s+='<line x1="'+L+'" y1="'+yy+'" x2="'+(W-R)+'" y2="'+yy+'" stroke="#e8ecf1" stroke-width="1"/>';
    s+='<text x="'+(L-9)+'" y="'+(yy+4)+'" text-anchor="end" font-size="11" fill="'+C1+'">'+fmt(hi1-(hi1-lo1)*i/4)+'</text>';
    s+='<text x="'+(W-R+9)+'" y="'+(yy+4)+'" text-anchor="start" font-size="11" fill="'+C2+'">'+fmt(hi2-(hi2-lo2)*i/4)+'</text>';
  }
  s+='<line x1="'+L+'" y1="'+T+'" x2="'+L+'" y2="'+(T+ih)+'" stroke="#aab3c0"/>';
  s+='<line x1="'+(W-R)+'" y1="'+T+'" x2="'+(W-R)+'" y2="'+(T+ih)+'" stroke="#aab3c0"/>';
  s+='<line x1="'+L+'" y1="'+(T+ih)+'" x2="'+(W-R)+'" y2="'+(T+ih)+'" stroke="#aab3c0"/>';
  Y.forEach((yr,i)=>{ s+='<text x="'+x(i)+'" y="'+(T+ih+20)+'" text-anchor="middle" font-size="10.5" fill="#6b7686">'+yr+'</text>'; });
  s+='<text x="'+(L-9)+'" y="'+(T-9)+'" text-anchor="end" font-size="11" fill="'+C1+'">'+mL.unit+'</text>';
  s+='<text x="'+(W-R+9)+'" y="'+(T-9)+'" text-anchor="start" font-size="11" fill="'+C2+'">'+mR.unit+'</text>';
  // 折线
  function line(arr,yf,color,dash){
    const pts=arr.map((v,i)=>v===null?null:[x(i),yf(v)]).filter(Boolean);
    if(!pts.length) return '';
    let o='<polyline fill="none" stroke="'+color+'" stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round"'+dash+' points="'+pts.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ')+'"/>';
    pts.forEach(p=>{o+='<circle cx="'+p[0].toFixed(1)+'" cy="'+p[1].toFixed(1)+'" r="3.4" fill="#fff" stroke="'+color+'" stroke-width="2"/>';});
    return o;
  }
  s+=line(a,y1,C1,'');
  s+=line(b,y2,C2,' stroke-dasharray="7 4"');
  // 起始年份标注
  const firstY=(arr)=>{const i=arr.findIndex(v=>v!==null);return i<0?null:Y[i];};
  s+='<text x="'+(L+6)+'" y="'+(T+16)+'" font-size="11" fill="'+C1+'">'+mL.name+'（起 '+firstY(a)+'）</text>';
  s+='<text x="'+(W-R-6)+'" y="'+(T+16)+'" text-anchor="end" font-size="11" fill="'+C2+'">'+mR.name+'（起 '+firstY(b)+'）</text>';
  s+='<text x="'+(W-R)+'" y="'+(H-8)+'" text-anchor="end" font-size="11" fill="#6b7686">年份</text>';
  // hover
  const bw=iw/(Y.length-1);
  Y.forEach((yr,i)=>{
    s+='<rect x="'+(x(i)-bw/2)+'" y="'+T+'" width="'+bw+'" height="'+ih+'" fill="transparent" data-i="'+i+'" class="hot"/>';
  });
  svg.innerHTML=s;

  document.getElementById('legend').innerHTML=
    '<span><i style="background:'+C1+'"></i><b style="color:'+C1+'">左轴</b>　'+mL.name+'（'+mL.unit+'）</span>'+
    '<span><i style="background:'+C2+'"></i><b style="color:'+C2+'">右轴</b>　'+mR.name+'（'+mR.unit+'）</span>';
  document.getElementById('kv').innerHTML=
    '<b>左轴</b><span>'+mL.name+'：'+mL.note+'</span>'+
    '<b>右轴</b><span>'+mR.name+'：'+mR.note+'</span>'+
    '<b>统计量</b><span>'+(stat()==='mean'?'逐年公司—年度均值':'逐年公司—年度中位数')+'；逐年样本公司数见下表</span>';

  const t=document.getElementById('tbl');
  t.innerHTML='<tr><th>年份</th><th>'+mL.name+'（'+mL.unit+'）</th><th>'+mR.name+'（'+mR.unit+'）</th><th>样本公司数</th></tr>'+
    Y.map((yr,i)=>'<tr><td>'+yr+'</td><td>'+(a[i]===null?'—':a[i].toFixed(3))+'</td><td>'+(b[i]===null?'—':b[i].toFixed(3))+'</td><td>'+D.n_firms[yr]+'</td></tr>').join('');

  const tip=document.getElementById('tip');
  svg.querySelectorAll('.hot').forEach(el=>{
    el.addEventListener('mouseenter',()=>{
      const i=+el.dataset.i;
      tip.innerHTML='<b>'+Y[i]+' 年</b>　样本 '+D.n_firms[Y[i]]+' 家<br>'+mL.name+'：'+(a[i]===null?'—':a[i].toFixed(3)+' '+mL.unit)+'<br>'+mR.name+'：'+(b[i]===null?'—':b[i].toFixed(3)+' '+mR.unit);
      tip.style.opacity=1;
    });
    el.addEventListener('mousemove',e=>{
      const box=svg.getBoundingClientRect();
      tip.style.left=Math.min(e.clientX-box.left+14,box.width-230)+'px';
      tip.style.top=(e.clientY-box.top-10)+'px';
    });
    el.addEventListener('mouseleave',()=>tip.style.opacity=0);
  });
}
function downloadSVG(){
  const c=document.getElementById('chart').cloneNode(true);
  c.setAttribute('xmlns','http://www.w3.org/2000/svg');
  c.querySelectorAll('.hot').forEach(e=>e.remove());
  const src='<?xml version="1.0" encoding="UTF-8"?>\n'+new XMLSerializer().serializeToString(c);
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([src],{type:'image/svg+xml;charset=utf-8'}));
  a.download='图1_真实数据_年度趋势.svg'; a.click(); URL.revokeObjectURL(a.href);
}
function copyTable(){
  const a=series(selL),b=series(selR),mL=D.vars[selL],mR=D.vars[selR];
  const csv='year,'+mL.name+'('+mL.unit+'),'+mR.name+'('+mR.unit+'),样本公司数\n'+
    Y.map((y,i)=>[y,a[i]===null?'':a[i],b[i]===null?'':b[i],D.n_firms[y]].join(',')).join('\n');
  navigator.clipboard.writeText(csv).then(()=>alert('当前两列数据已复制')).catch(()=>alert('复制失败，请从下方表格手动选取'));
}
function reset(){
  opts(document.getElementById('selL'),'Mshare'); opts(document.getElementById('selR'),'ESG综合得分');
  document.querySelector('input[value=mean]').checked=true; render();
}
opts(document.getElementById('selL'),'Mshare');
opts(document.getElementById('selR'),'ESG综合得分');
render();
</script>
</body>
</html>
"""
html = HTML.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
with open(os.path.join(OUT, "图1_真实数据_高管特征与ESG趋势.html"), "w", encoding="utf-8") as f:
    f.write(html)

# ---------------- PNG ----------------
plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False
k1, k2 = "Mshare", "ESG综合得分"
a = [None if v is None else v * VARS[k1]["scale"] for v in payload["data"][k1]["mean"]]
b = [None if v is None else v * VARS[k2]["scale"] for v in payload["data"][k2]["mean"]]

fig, ax1 = plt.subplots(figsize=(11.5, 5.4), dpi=170)
fig.patch.set_facecolor("white")
ax1.set_facecolor("white")
ax1.plot(years, a, color="#1f4e79", lw=2.4, marker="o", ms=3.6,
         mfc="white", mec="#1f4e79", mew=1.3, label="管理层持股比例（%，左轴）")
ax1.set_ylabel("管理层持股比例（%）", color="#1f4e79", fontsize=11)
ax1.tick_params(axis="y", labelcolor="#1f4e79")
ax1.set_xlabel("年份", fontsize=11)
ax1.set_xlim(2000, 2025)
ax1.set_xticks(range(2001, 2025, 2))
ax1.tick_params(axis="x", rotation=45, labelsize=9)
ax1.grid(alpha=0.25, ls="--", lw=0.7)

ax2 = ax1.twinx()
ax2.plot(years, b, color="#c07a12", lw=2.4, ls="--", marker="s", ms=3.6,
         mfc="white", mec="#c07a12", mew=1.3, label="华证ESG综合得分（分，右轴）")
ax2.set_ylabel("华证ESG综合得分（0–100）", color="#c07a12", fontsize=11)
ax2.tick_params(axis="y", labelcolor="#c07a12")

ax1.set_title("图 1　上市公司年度趋势（真实数据）", fontsize=14, pad=12)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=9.5, framealpha=0.9)
fig.text(0.5, 0.015,
         "注：本图不含「高管数字化背景」变量；ESG 自 2009 年起有值，2024 年华证评级口径调整致得分下移，不宜解读为 ESG 表现恶化。",
         ha="center", fontsize=9, color="#c8342a")
fig.text(0.99, 0.975, "齐玥 · 电商实验2401班　|　数据源：合并数据_控制变量_华证ESG.dta",
         ha="right", va="top", fontsize=8, color="#6b7686")
fig.tight_layout(rect=[0, 0.045, 1, 0.96])
png = os.path.join(OUT, "图1_真实数据_高管特征与ESG趋势.png")
fig.savefig(png, facecolor="white")
plt.close(fig)

print("已生成：")
for fn in ["合并数据_年度趋势数据.json", "图1_真实数据_高管特征与ESG趋势.html",
           "图1_真实数据_高管特征与ESG趋势.png"]:
    print("  ", fn, os.path.getsize(os.path.join(OUT, fn)), "bytes")
print("年份:", years[0], "-", years[-1], " 可选变量:", len(VARS))
