# -*- coding: utf-8 -*-
"""
把「上市公司控制变量」与「华证 ESG 评级评分」合并成一份公司—年度面板。

合并键：数值型证券代码 + 年份
    左表 stkcd (int) <-> 右表 证券代码 / 股票代码 (int)
    注意：左表另有文本列「证券代码」是带前导零的 6 位代码（如 '000002'），
          与 ESG 的 int 代码不能直接字符串匹配，必须用 stkcd 数值键。

右表选用：
    1) 华证年度数据09-25年.dta  —— 年度值实为每年 Q4(10-31) 评级快照
    2) 年均值、中位数/…dta      —— 季度赋分(1~9)的年均值/中位数
    季度明细频率不同，不并入（会把年度面板膨胀成每公司每年 4 行）。

输出（同目录）：
    合并数据_控制变量_华证ESG.dta   Stata 原生，中文列名 + 变量标签
    合并数据_控制变量_华证ESG.csv   UTF-8 BOM，Excel 可直接打开
    合并说明与匹配诊断.md
"""
import pandas as pd
import os

BASE = "/Users/qiyue/Desktop/【2025最新】上市公司ESG评级评分"
CTRL = "/Users/qiyue/Desktop/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta"
OUT = os.path.dirname(os.path.abspath(__file__))

# ---------- 1. 读取 ----------
ctrl = pd.read_stata(CTRL, convert_categoricals=False)
ctrl_labels = pd.io.stata.StataReader(CTRL).variable_labels()
ann = pd.read_stata(BASE + "/华证年度数据09-25年.dta", convert_categoricals=False)
avg = pd.read_stata(BASE + "/年均值、中位数/华证ESG评级和得分（2009-2025年）.dta",
                    convert_categoricals=False)

n_ctrl = len(ctrl)

# ---------- 2. 右表整形 ----------
# 年度表：丢掉键列，其余 16 列全并入
ann = ann.rename(columns={"证券代码": "stkcd", "年份": "year"})
ann_cols = [c for c in ann.columns if c not in ("stkcd", "year")]
ann_r = ann[["stkcd", "year"] + ann_cols].copy()
ann_r["stkcd"] = ann_r["stkcd"].astype("int64")
ann_r["year"] = ann_r["year"].astype("int64")

# 年均值/中位数：只取两个指标列
avg = avg.rename(columns={"股票代码": "stkcd", "年份": "year"})
avg_cols = ["ESG得分_年均值", "ESG得分_年中位数"]
avg_r = avg[["stkcd", "year"] + avg_cols].copy()
avg_r["stkcd"] = avg_r["stkcd"].astype("int64")
avg_r["year"] = avg_r["year"].astype("int64")

assert not ann_r.duplicated(["stkcd", "year"]).any(), "年度表键不唯一"
assert not avg_r.duplicated(["stkcd", "year"]).any(), "年均表键不唯一"
assert not ctrl.duplicated(["stkcd", "year"]).any(), "控制变量表键不唯一"

# ---------- 3. 左连接合并 ----------
left = ctrl.copy()
left["stkcd"] = left["stkcd"].astype("int64")
left["year"] = left["year"].astype("int64")

mg = left.merge(ann_r, on=["stkcd", "year"], how="left", validate="m:1")
mg = mg.merge(avg_r, on=["stkcd", "year"], how="left", validate="m:1")
assert len(mg) == n_ctrl, "合并后行数变化，检查右表键唯一性"

esg_all = ann_cols + avg_cols

# ---------- 4. 匹配诊断 ----------
hit_ann = mg["ESG综合得分"].notna()          # 年度表：有有效值
hit_avg = mg["ESG得分_年均值"].notna()        # 年均表：有有效值
sub = mg["year"].between(2009, 2024)
n_sub = int(sub.sum())

# 键是否匹配（区别于「匹配上但指标本身为空」）
key_ann = left[["stkcd", "year"]].merge(
    ann_r[["stkcd", "year"]].assign(_h=1), on=["stkcd", "year"], how="left")["_h"].notna()
key_avg = left[["stkcd", "year"]].merge(
    avg_r[["stkcd", "year"]].assign(_h=1), on=["stkcd", "year"], how="left")["_h"].notna()
avg_src_null = int(avg["ESG得分_年均值"].isna().sum())

rows = {
    "n_ctrl": n_ctrl,
    "n_cols": len(mg.columns),
    "n_esg": len(esg_all),
    "n_ann": len(ann_r),
    "n_avg": len(avg_r),
    "key_ann_all": int(key_ann.sum()),
    "key_ann_pct": key_ann.mean() * 100,
    "key_avg_all": int(key_avg.sum()),
    "key_avg_pct": key_avg.mean() * 100,
    "avg_src_null": avg_src_null,
    "hit_ann_all": int(hit_ann.sum()),
    "hit_ann_pct": hit_ann.mean() * 100,
    "hit_avg_all": int(hit_avg.sum()),
    "hit_avg_pct": hit_avg.mean() * 100,
    "n_sub": n_sub,
    "hit_ann_sub": int((hit_ann & sub).sum()),
    "hit_ann_sub_pct": (hit_ann & sub).sum() / n_sub * 100,
    "hit_avg_sub": int((hit_avg & sub).sum()),
    "hit_avg_sub_pct": (hit_avg & sub).sum() / n_sub * 100,
    "n_pre2009": int((mg["year"] < 2009).sum()),
    "miss_ann_sub": int((~hit_ann & sub).sum()),
    "miss_avg_sub": int((~hit_avg & sub).sum()),
    "n_firms": int(mg["stkcd"].nunique()),
    "ymin": int(mg["year"].min()),
    "ymax": int(mg["year"].max()),
}

# ---------- 5. 变量标签 ----------
labels = {c: ctrl_labels.get(c, c) for c in ctrl.columns}
labels.update({
    "证券简称": "证券简称（来自华证ESG年度数据，随年份变化）",
    "ESG综合评级": "华证ESG综合评级 C~AAA（年度值=当年Q4快照）",
    "ESG综合赋分": "华证ESG综合评级赋分 C=1~AAA=9（年度值=当年Q4快照）",
    "ESG综合得分": "华证ESG综合得分 0~100（年度值=当年Q4快照）",
    "E评级": "华证E环境评级 C~AAA（年度Q4快照）",
    "E赋分": "华证E环境评级赋分 1~9（年度Q4快照）",
    "E得分": "华证E环境得分 0~100（年度Q4快照）",
    "S评级": "华证S社会评级 C~AAA（年度Q4快照）",
    "S赋分": "华证S社会评级赋分 1~9（年度Q4快照）",
    "S得分": "华证S社会得分 0~100（年度Q4快照）",
    "G评级": "华证G治理评级 C~AAA（年度Q4快照）",
    "G赋分": "华证G治理评级赋分 1~9（年度Q4快照）",
    "G得分": "华证G治理得分 0~100（年度Q4快照）",
    "证监会行业新": "证监会行业分类（来自华证ESG数据源）",
    "同花顺行业新": "同花顺行业分类（来自华证ESG数据源）",
    "申万行业": "申万行业分类（来自华证ESG数据源）",
    "ESG得分_年均值": "注意：取值1~9，实为季度『赋分』的年均值，非0~100得分",
    "ESG得分_年中位数": "注意：取值1~9，实为季度『赋分』的年中位数，非0~100得分",
})
labels = {k: str(v)[:300] for k, v in labels.items() if k in mg.columns}

# ---------- 6. 输出 ----------
p_dta = os.path.join(OUT, "合并数据_控制变量_华证ESG.dta")
p_csv = os.path.join(OUT, "合并数据_控制变量_华证ESG.csv")
mg.to_stata(p_dta, write_index=False, version=118, variable_labels=labels)
mg.to_csv(p_csv, index=False, encoding="utf-8-sig")

# ---------- 7. 说明文档 ----------
ctrl_list = "、".join(ctrl.columns)
ann_list = "、".join(ann_cols)
avg_list = "、".join(avg_cols)
md = f"""# 控制变量 × 华证 ESG 合并说明与匹配诊断

生成时间：2026-12-03　|　可复现脚本：`合并ESG与控制变量.py`

## 一、合并结果

| 项目 | 内容 |
|---|---|
| 合并后数据 | **{rows['n_ctrl']:,} 行 × {rows['n_cols']} 列** |
| 样本 | {rows['n_firms']:,} 家公司，{rows['ymin']}–{rows['ymax']} 年公司—年度面板 |
| 左表（基表） | `上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta`：{rows['n_ctrl']:,} 行 × 46 列，原样保留 |
| 右表① | `华证年度数据09-25年.dta`：{rows['n_ann']:,} 行，并入 {len(ann_cols)} 列 |
| 右表② | `华证ESG评级和得分（2009-2025年）.dta`（年均值、中位数）：{rows['n_avg']:,} 行，并入 {len(avg_cols)} 列 |
| 合并方式 | 左连接 `how='left'`，`validate='m:1'`；合并前后行数一致，公司—年度键仍唯一 |
| 合并键 | `stkcd`（数值型证券代码）+ `year` |

> **键的坑（重要）**：左表 `stkcd` 是 int（如 `2`），另有一列文本 `证券代码` 是带前导零的 6 位代码（如 `'000002'`）。ESG 表里是 int 代码。若拿文本列去字符串匹配，只有约 62% 能对上，**必须用数值 `stkcd`**。CSV 用 Excel 打开时 `证券代码` 列的前导零会被吃掉，属正常显示问题，分析一律用 `stkcd`。

## 二、匹配率与缺失

合并后共 {rows['n_ctrl']:,} 行。下表区分「键匹配」（左表的公司—年度在 ESG 表里能找到记录）与「有有效值」（找到记录且该指标非空）；对年均值表两者并不相同。

| 口径 | 键匹配（全样本） | 有有效值（全样本） | 2009–2024 子样本有有效值 |
|---|---|---|---|
| 华证年度评级（Q4 快照） | {rows['key_ann_all']:,} 行（{rows['key_ann_pct']:.2f}%） | {rows['hit_ann_all']:,} 行（{rows['hit_ann_pct']:.2f}%） | **{rows['hit_ann_sub']:,} / {rows['n_sub']:,} 行（{rows['hit_ann_sub_pct']:.2f}%）** |
| 季度赋分年均值/中位数 | {rows['key_avg_all']:,} 行（{rows['key_avg_pct']:.2f}%） | {rows['hit_avg_all']:,} 行（{rows['hit_avg_pct']:.2f}%） | **{rows['hit_avg_sub']:,} / {rows['n_sub']:,} 行（{rows['hit_avg_sub_pct']:.2f}%）** |

> 年均表源文件里本身就有 **{rows['avg_src_null']:,} 行** `ESG得分_年均值` / `ESG得分_年中位数` 为空，所以它的「键匹配」高于「有有效值」，属源数据缺失，不是合并出错。

未匹配原因拆解（以年度口径为例）：
- {rows['ymin']}–2008 年共 **{rows['n_pre2009']:,} 行**：华证 ESG 自 2009 年才开始评级，这批必然全缺失；
- 2009–2024 子样本中仍有 **{rows['miss_ann_sub']:,} 行**未匹配（年均口径按有效值算为 {rows['miss_avg_sub']:,} 行）：主要是未被华证覆盖的公司（如部分北交所、退市/新上市年份错配）；
- ESG 数据含 2025 年，左表无 2025 年样本，左连接时自动丢弃，不影响。

**做回归时建议限定 `year >= 2009`**，否则 2001–2008 的 ESG 全为缺失会被整体删掉。

## 三、ESG 口径辨析（别混用）

| 数据 | 实际口径 | 取值 |
|---|---|---|
| `ESG综合评级` / `E评级` / `S评级` / `G评级` | 年度值 = **当年 Q4（10-31）评级快照**，不是年均 | C、CC、CCC、B、BB、BBB、A、AA、AAA 九档 |
| `*_赋分` | 九档评级由低到高赋值 1–9（年度 Q4 快照） | 1–9 |
| `*_得分` | 华证原始得分（年度 Q4 快照） | 0–100 |
| `ESG得分_年均值` / `ESG得分_年中位数` | 把**四个季度的赋分(1–9)**求均值/中位数得到的年度值；**名字叫「得分」但其实是赋分**，别当成 0–100 得分 | 1–9 |

口径核对示例（仅针对 ESG 源数据；平安银行属金融业，已被基表「剔除金融」排除，不在合并样本内）：平安银行 2009 年四个季度综合得分为 82.56 / 82.26 / 82.81 / 82.38，年度表记录 **82.38** = Q4 值；年均表记录 6.0 = 四个季度赋分 6/6/6/6 的均值。

季度明细（`华证季度数据09-25年.dta`，225,754 行、2009–2025 共 68 个季度）**未并入**：它是季度频率，直接横向合并会把一个公司—年度拆成 4 行、破坏基表结构。若需要季度面板可另行按 `stkcd + 季度日期` 单独合并。

## 四、列清单

**原控制变量 46 列**（原样保留）：
{ctrl_list}

**并入的华证年度数据 {len(ann_cols)} 列**：
{ann_list}

**并入的年均值/中位数 {len(avg_cols)} 列**：
{avg_list}

## 五、输出文件

- `合并数据_控制变量_华证ESG.dta` —— Stata 原生格式（version 118），中文列名，全部列带中文变量标签，`use` 后 `describe` 可看口径说明。
- `合并数据_控制变量_华证ESG.csv` —— 同一份数据的 UTF-8 BOM 版本，Excel 可直接双击打开。
- 两个文件内容完全一致，只是格式不同，任选其一即可。
"""
with open(os.path.join(OUT, "合并说明与匹配诊断.md"), "w", encoding="utf-8") as f:
    f.write(md)

print("合并完成：", mg.shape)
print("年度口径 有效值覆盖率(全样本/2009-2024): %.2f%% / %.2f%%" % (rows['hit_ann_pct'], rows['hit_ann_sub_pct']))
print("年均口径 有效值覆盖率(全样本/2009-2024): %.2f%% / %.2f%%（源数据另有 %d 行为空）" % (rows['hit_avg_pct'], rows['hit_avg_sub_pct'], rows['avg_src_null']))
print("输出:", p_dta, p_csv, sep="\n  ")
