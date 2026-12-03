# -*- coding: utf-8 -*-
"""
拿到「高管数字化背景」真实数据后，一键生成正牌图 1 及可回归的合并面板。

本脚本不生成、不编造任何数据；没有 --input 时只打印用法。

用法：
    python 补数据后一键生成图1.py --input /路径/高管数字化背景.csv

输入 CSV（含表头，列名可用中文，见 ALIASES），至少三列：
    stkcd, year, has_digital
    stkcd          数值型证券代码（如 2；不要用带前导零的 '000002'）
    year           年份 2001~2024
    has_digital    该公司该年度是否至少有 1 名数字化背景高管，0/1
可选两列（有则同时算「高管占比」）：
    n_digital      该公司该年度数字化背景高管人数
    n_total        该公司该年度高管总人数

输出（同目录）：
    高管数字化背景_年度汇总_真实数据.csv     三列，可直接粘进 图1_高管数字化背景趋势.html
    合并数据_含高管数字化背景.dta / .csv     并入主面板，可直接跑回归
    图1_高管数字化背景趋势_真实数据.png      静态图，可插入作业
    补数据诊断.txt                           匹配率与口径记录
"""
import argparse
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.join(OUT, "合并数据_控制变量_华证ESG.dta")

ALIASES = {
    "stkcd": ["stkcd", "证券代码", "股票代码", "code", "代码", "symbol", "证券代码_数值"],
    "year": ["year", "年份", "会计年度", "accper", "年度"],
    "has": ["has_digital", "has_dig", "是否有数字化背景高管", "是否有", "digit",
            "digital", "flag", "dummy", "高管数字化背景", "数字化背景", "是否数字化"],
    "nd": ["n_digital", "n_dig", "数字化背景高管人数", "数字背景人数", "数字化人数", "dig_num"],
    "nt": ["n_total", "n_all", "高管总人数", "高管人数", "总人数", "total_num"],
}


def normalize(df):
    """把输入列名映射到标准名"""
    ren = {}
    low = {str(c).strip().lower(): c for c in df.columns}
    for std, names in ALIASES.items():
        for n in names:
            if n.lower() in low:
                ren[low[n.lower()]] = std
                break
    d = df.rename(columns=ren)
    missing = [k for k in ("stkcd", "year", "has") if k not in d.columns]
    if missing:
        raise ValueError("缺少必需列 %s；当前识别到的列：%s" % (missing, list(d.columns)))
    return d


def main():
    global OUT
    ap = argparse.ArgumentParser(description="用真实的高管数字化背景数据生成图1与合并面板")
    ap.add_argument("--input", required=False, help="公司—年度明细 CSV 路径")
    ap.add_argument("--panel", default=PANEL, help="主面板 dta 路径")
    ap.add_argument("--out", default=None, help="输出目录（默认脚本所在目录；自测时可指到 /tmp）")
    args = ap.parse_args()

    if args.out:
        OUT = args.out
        os.makedirs(OUT, exist_ok=True)

    if not args.input:
        print(__doc__)
        print("当前未指定 --input，未生成任何文件（不编造数据）。")
        return
    if not os.path.exists(args.input):
        raise SystemExit("输入文件不存在：" + args.input)

    raw = pd.read_csv(args.input, encoding="utf-8-sig", dtype=str)
    d = normalize(raw)
    for c in ["stkcd", "year", "has", "nd", "nt"]:
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")

    n_raw = len(d)
    d = d.dropna(subset=["stkcd", "year", "has"])
    d["stkcd"] = d["stkcd"].astype("int64")
    d["year"] = d["year"].astype("int64")
    bad_has = int((~d["has"].isin([0, 1])).sum())
    d = d[d["has"].isin([0, 1])]
    dup = int(d.duplicated(["stkcd", "year"]).sum())
    if dup:
        d = d.groupby(["stkcd", "year"], as_index=False).agg(
            {**{"has": "max"},
             **({"nd": "max"} if "nd" in d.columns else {}),
             **({"nt": "max"} if "nt" in d.columns else {})})

    has_num = all(c in d.columns for c in ("nd", "nt"))
    g = d.groupby("year")
    out = pd.DataFrame({
        "year": g.size().index,
        "有数字化背景高管的公司占比(%)": (g["has"].mean() * 100).round(2).values,
        "样本公司数": g.size().values,
    })
    if has_num:
        s = g.apply(lambda x: pd.Series({
            "pct": (x["nd"].sum() / x["nt"].sum() * 100) if x["nt"].sum() > 0 else None
        }), include_groups=False)
        out["数字化背景高管占全部高管比例(%)"] = out["year"].map(s["pct"]).round(2)
    else:
        out["数字化背景高管占全部高管比例(%)"] = None
    out = out[["year", "有数字化背景高管的公司占比(%)",
               "数字化背景高管占全部高管比例(%)", "样本公司数"]]

    f_csv = os.path.join(OUT, "高管数字化背景_年度汇总_真实数据.csv")
    out.to_csv(f_csv, index=False, encoding="utf-8-sig")

    # 并入主面板
    panel = pd.read_stata(args.panel, convert_categoricals=False)
    panel["stkcd"] = panel["stkcd"].astype("int64")
    panel["year"] = panel["year"].astype("int64")
    add_cols = ["stkcd", "year", "has"] + (["nd", "nt"] if has_num else [])
    add = d[add_cols].rename(columns={"has": "has_digital"})
    mg = panel.merge(add, on=["stkcd", "year"], how="left", validate="m:1")
    hit = mg["has_digital"].notna()
    f_dta = os.path.join(OUT, "合并数据_含高管数字化背景.dta")
    f_pcsv = os.path.join(OUT, "合并数据_含高管数字化背景.csv")
    labels = {"has_digital": "是否有数字化背景高管(0/1)，来自用户提供的真实数据"}
    if has_num:
        labels.update({"nd": "数字化背景高管人数", "nt": "高管总人数"})
    mg.to_stata(f_dta, write_index=False, version=118, variable_labels=labels)
    mg.to_csv(f_pcsv, index=False, encoding="utf-8-sig")

    # 静态图
    plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB", "Arial Unicode MS"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=170)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.plot(out["year"], out["有数字化背景高管的公司占比(%)"], color="#1f4e79",
            lw=2.5, marker="o", ms=4, mfc="white", mec="#1f4e79", mew=1.4,
            label="有数字化背景高管的公司占比（%）")
    if out["数字化背景高管占全部高管比例(%)"].notna().any():
        ax.plot(out["year"], out["数字化背景高管占全部高管比例(%)"], color="#c07a12",
                lw=2.5, ls="--", marker="s", ms=4, mfc="white", mec="#c07a12", mew=1.4,
                label="数字化背景高管占全部高管比例（%）")
    ax.set_title("图 1　上市公司高管数字化背景的年度趋势（真实数据）", fontsize=14, pad=12)
    ax.set_xlabel("年份", fontsize=11)
    ax.set_ylabel("占比（%）", fontsize=11)
    ax.grid(alpha=0.25, ls="--", lw=0.7)
    ax.legend(loc="upper left", fontsize=10, framealpha=0.9)
    ax.tick_params(axis="x", rotation=45, labelsize=9)
    fig.text(0.99, 0.975, "齐玥 · 电商实验2401班　|　数据源：用户提供的真实数据",
             ha="right", va="top", fontsize=8, color="#6b7686")
    fig.tight_layout(rect=[0, 0.03, 1, 0.96])
    f_png = os.path.join(OUT, "图1_高管数字化背景趋势_真实数据.png")
    fig.savefig(f_png, facecolor="white")
    plt.close(fig)

    # 诊断
    lines = [
        "补数据诊断（真实数据，无示例/编造）",
        "=" * 50,
        "输入文件：%s" % args.input,
        "输入行数：%d，有效行数：%d（无效 has 值 %d 行，重复键 %d 行已按 has 取 max 去重）"
        % (n_raw, len(d), bad_has, dup),
        "覆盖公司数：%d，年份：%d–%d，共 %d 个年份"
        % (d["stkcd"].nunique(), int(d["year"].min()), int(d["year"].max()), len(out)),
        "是否含人数列（可算高管占比）：%s" % ("是" if has_num else "否，仅画公司占比一条线"),
        "并入主面板：%d 行中有 %d 行匹配到该变量（%.2f%%）"
        % (len(mg), int(hit.sum()), hit.mean() * 100),
        "",
        "输出：",
        "  " + os.path.basename(f_csv) + "　（三列汇总，可粘进 图1_高管数字化背景趋势.html）",
        "  " + os.path.basename(f_dta) + " / " + os.path.basename(f_pcsv) + "　（可跑回归的合并面板）",
        "  " + os.path.basename(f_png) + "　（正牌图 1 静态图）",
    ]
    with open(os.path.join(OUT, "补数据诊断.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
