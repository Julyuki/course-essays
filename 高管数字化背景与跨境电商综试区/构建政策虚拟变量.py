# -*- coding: utf-8 -*-
"""
跨境电商综合试验区 -> 政策虚拟变量 (DID) 构建脚本

数据来源：国务院批复原文（中国政府网 www.gov.cn），共 8 批，
截至 2026-12-02 未检索到第九批批复。

产出：
  01_批次汇总.csv
  02_综试区地区名单.csv
  03_批复地区_年份_DID.csv
  04_地级行政区_年份_DID.csv      <- 与公司面板合并用这个
  跨境电商综试区_政策虚拟变量.xlsx
  构建政策虚拟变量.do             <- Stata 合并示例
  高管数字化背景_年度汇总_模板.csv  <- 折线图数据模板（示例值，需替换）
  chart_data.json                <- 供 HTML 图表内嵌

口径说明见同目录 HTML 页面与 README 段落。
"""
import csv
import json
import os
import zipfile
from xml.sax.saxutils import escape

OUT = os.path.dirname(os.path.abspath(__file__))
YEARS = list(range(2000, 2026))

# ---------------------------------------------------------------------------
# 1. 八批国务院批复名单（地区=省份）
# ---------------------------------------------------------------------------
BATCH_TEXT = {
    1: """
杭州市=浙江省
""",
    2: """
天津市=天津市
上海市=上海市
重庆市=重庆市
合肥市=安徽省
郑州市=河南省
广州市=广东省
成都市=四川省
大连市=辽宁省
宁波市=浙江省
青岛市=山东省
深圳市=广东省
苏州市=江苏省
""",
    3: """
北京市=北京市
呼和浩特市=内蒙古自治区
沈阳市=辽宁省
长春市=吉林省
哈尔滨市=黑龙江省
南京市=江苏省
南昌市=江西省
武汉市=湖北省
长沙市=湖南省
南宁市=广西壮族自治区
海口市=海南省
贵阳市=贵州省
昆明市=云南省
西安市=陕西省
兰州市=甘肃省
厦门市=福建省
唐山市=河北省
无锡市=江苏省
威海市=山东省
珠海市=广东省
东莞市=广东省
义乌市=浙江省
""",
    4: """
石家庄市=河北省
太原市=山西省
赤峰市=内蒙古自治区
抚顺市=辽宁省
珲春市=吉林省
绥芬河市=黑龙江省
徐州市=江苏省
南通市=江苏省
温州市=浙江省
绍兴市=浙江省
芜湖市=安徽省
福州市=福建省
泉州市=福建省
赣州市=江西省
济南市=山东省
烟台市=山东省
洛阳市=河南省
黄石市=湖北省
岳阳市=湖南省
汕头市=广东省
佛山市=广东省
泸州市=四川省
海东市=青海省
银川市=宁夏回族自治区
""",
    5: """
雄安新区=河北省
大同市=山西省
满洲里市=内蒙古自治区
营口市=辽宁省
盘锦市=辽宁省
吉林市=吉林省
黑河市=黑龙江省
常州市=江苏省
连云港市=江苏省
淮安市=江苏省
盐城市=江苏省
宿迁市=江苏省
湖州市=浙江省
嘉兴市=浙江省
衢州市=浙江省
台州市=浙江省
丽水市=浙江省
安庆市=安徽省
漳州市=福建省
莆田市=福建省
龙岩市=福建省
九江市=江西省
东营市=山东省
潍坊市=山东省
临沂市=山东省
南阳市=河南省
宜昌市=湖北省
湘潭市=湖南省
郴州市=湖南省
梅州市=广东省
惠州市=广东省
中山市=广东省
江门市=广东省
湛江市=广东省
茂名市=广东省
肇庆市=广东省
崇左市=广西壮族自治区
三亚市=海南省
德阳市=四川省
绵阳市=四川省
遵义市=贵州省
德宏傣族景颇族自治州=云南省
延安市=陕西省
天水市=甘肃省
西宁市=青海省
乌鲁木齐市=新疆维吾尔自治区
""",
    6: """
鄂尔多斯市=内蒙古自治区
扬州市=江苏省
镇江市=江苏省
泰州市=江苏省
金华市=浙江省
舟山市=浙江省
马鞍山市=安徽省
宣城市=安徽省
景德镇市=江西省
上饶市=江西省
淄博市=山东省
日照市=山东省
襄阳市=湖北省
韶关市=广东省
汕尾市=广东省
河源市=广东省
阳江市=广东省
清远市=广东省
潮州市=广东省
揭阳市=广东省
云浮市=广东省
南充市=四川省
眉山市=四川省
红河哈尼族彝族自治州=云南省
宝鸡市=陕西省
喀什地区=新疆维吾尔自治区
阿拉山口市=新疆维吾尔自治区
""",
    7: """
廊坊市=河北省
沧州市=河北省
运城市=山西省
包头市=内蒙古自治区
鞍山市=辽宁省
延吉市=吉林省
同江市=黑龙江省
蚌埠市=安徽省
南平市=福建省
宁德市=福建省
萍乡市=江西省
新余市=江西省
宜春市=江西省
吉安市=江西省
枣庄市=山东省
济宁市=山东省
泰安市=山东省
德州市=山东省
聊城市=山东省
滨州市=山东省
菏泽市=山东省
焦作市=河南省
许昌市=河南省
衡阳市=湖南省
株洲市=湖南省
柳州市=广西壮族自治区
贺州市=广西壮族自治区
宜宾市=四川省
达州市=四川省
铜仁市=贵州省
大理白族自治州=云南省
拉萨市=西藏自治区
伊犁哈萨克自治州=新疆维吾尔自治区
""",
    8: """
秦皇岛市=河北省
保定市=河北省
二连浩特市=内蒙古自治区
丹东市=辽宁省
滁州市=安徽省
三明市=福建省
开封市=河南省
新乡市=河南省
鄂州市=湖北省
邵阳市=湖南省
梧州市=广西壮族自治区
北海市=广西壮族自治区
防城港市=广西壮族自治区
广安市=四川省
博尔塔拉蒙古自治州=新疆维吾尔自治区
海南全岛=海南省
""",
}

BATCH_META = {
    1: dict(year=2015, approve="2015-03-07", publish="2015-03-12", doc="国函〔2015〕44号",
           title="同意设立中国（杭州）跨境电子商务综合试验区"),
    2: dict(year=2016, approve="2016-01-12", publish="2016-01-15", doc="国函〔2016〕17号",
           title="同意在天津等12个城市设立跨境电子商务综合试验区"),
    3: dict(year=2018, approve="2018-07-24", publish="2018-08-07", doc="国函〔2018〕93号",
           title="同意在北京等22个城市设立跨境电子商务综合试验区"),
    4: dict(year=2019, approve="2019-12-15", publish="2019-12-24", doc="国函〔2019〕137号",
           title="同意在石家庄等24个城市设立跨境电子商务综合试验区"),
    5: dict(year=2020, approve="2020-04-27", publish="2020-05-06", doc="国函〔2020〕47号",
           title="同意在雄安新区等46个城市和地区设立跨境电子商务综合试验区"),
    6: dict(year=2022, approve="2022-01-22", publish="2022-02-08", doc="国函〔2022〕8号",
           title="同意在鄂尔多斯等27个城市和地区设立跨境电子商务综合试验区"),
    7: dict(year=2022, approve="2022-11-14", publish="2022-11-24", doc="国函〔2022〕126号",
           title="同意在廊坊等33个城市和地区设立跨境电子商务综合试验区"),
    8: dict(year=2025, approve="2025-04-22", publish="2025-04-25", doc="国函〔2025〕40号",
           title="同意在海南全岛和秦皇岛等15个城市（地区）设立跨境电子商务综合试验区"),
}

SOURCE_URLS = {
    1: "https://www.gov.cn/gongbao/content/2015/content_2838169.htm",
    2: "https://www.gov.cn/gongbao/content/2016/content_5036277.htm",
    3: "https://www.gov.cn/gongbao/content/2018/content_5313925.htm",
    4: "https://www.gov.cn/zhengce/zhengceku/2019-12/24/content_5463598.htm",
    5: "https://www.gov.cn/gongbao/content/2020/content_5512540.htm",
    6: "https://www.gov.cn/gongbao/content/2022/content_5675951.htm",
    7: "https://www.gov.cn/zhengce/zhengceku/2022-11/24/content_5728554.htm",
    8: "https://www.gov.cn/zhengce/content/202504/content_7020994.htm",
}

# 县级市 / 新区 / 特殊地区 -> 归并到的地级行政区（便于与公司注册地城市匹配）
PREF_MAP = {
    "义乌市": "金华市",
    "珲春市": "延边朝鲜族自治州",
    "绥芬河市": "牡丹江市",
    "满洲里市": "呼伦贝尔市",
    "二连浩特市": "锡林郭勒盟",
    "延吉市": "延边朝鲜族自治州",
    "同江市": "佳木斯市",
    "雄安新区": "保定市",
    "阿拉山口市": "博尔塔拉蒙古自治州",
    "喀什地区": "喀什地区",
    "德宏傣族景颇族自治州": "德宏傣族景颇族自治州",
    "红河哈尼族彝族自治州": "红河哈尼族彝族自治州",
    "大理白族自治州": "大理白族自治州",
    "伊犁哈萨克自治州": "伊犁哈萨克自治州",
    "博尔塔拉蒙古自治州": "博尔塔拉蒙古自治州",
}

# 海南全岛覆盖的市县（国函〔2025〕40号批复附件口径）
HAINAN_UNITS = [
    "海口市", "三亚市", "儋州市", "三沙市",
    "五指山市", "文昌市", "琼海市", "万宁市", "东方市",
    "定安县", "屯昌县", "澄迈县", "临高县",
    "白沙黎族自治县", "昌江黎族自治县", "乐东黎族自治县",
    "陵水黎族自治县", "保亭黎族苗族自治县", "琼中黎族苗族自治县",
]

# 2025 年第八批同时撤销的 3 个城市级综试区
REVOKED = {"海口市": 2025, "三亚市": 2025, "阿拉山口市": 2025}


def parse_batch(no):
    out = []
    for line in BATCH_TEXT[no].strip().splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        name, prov = line.split("=", 1)
        out.append((name.strip(), prov.strip()))
    return out


def short_key(name):
    """用于与公司面板『所属城市』匹配的短键：普通地级市去掉末尾的『市』，
    自治州/地区/盟/县等保留全称，避免截断民族自治地方名称。"""
    if name.endswith("市") and not any(k in name for k in ("自治州", "地区", "新区", "盟")):
        return name[:-1]
    return name


# ---------------------------------------------------------------------------
# 2. 生成地区名单
# ---------------------------------------------------------------------------
regions = []
for no in sorted(BATCH_META):
    meta = BATCH_META[no]
    for name, prov in parse_batch(no):
        pref = PREF_MAP.get(name, name)
        regions.append(dict(
            批复地区=name, 所属省份=prov, 批次=no, 设立年份=meta["year"],
            批复日期=meta["approve"], 公开日期=meta["publish"],
            批复文号=meta["doc"], 归并地级行政区=("海南省（全省覆盖）" if name == "海南全岛" else pref),
            匹配短键=("海南省" if name == "海南全岛" else short_key(pref)),
            撤销年份=REVOKED.get(name, ""),
            备注=("2025年撤销市级综试区，改由全省/自治州覆盖，DID 处理状态连续" if name in REVOKED else
                  ("全省覆盖，含%d个市县" % len(HAINAN_UNITS) if name == "海南全岛" else "")),
            来源=SOURCE_URLS[no],
        ))

print("批复地区总数：", len(regions))
for no in sorted(BATCH_META):
    print("  第%d批 %d年：%d 个" % (no, BATCH_META[no]["year"],
                                  sum(1 for r in regions if r["批次"] == no)))


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("  ->", os.path.basename(path), len(rows), "行")


# 01 批次汇总
write_csv(os.path.join(OUT, "01_批次汇总.csv"),
          ["批次", "设立年份", "批复日期(成文)", "公开日期", "批复文号", "批复标题", "本批地区数", "数据来源"],
          [[no, BATCH_META[no]["year"], BATCH_META[no]["approve"], BATCH_META[no]["publish"],
            BATCH_META[no]["doc"], BATCH_META[no]["title"],
            sum(1 for r in regions if r["批次"] == no), SOURCE_URLS[no]]
           for no in sorted(BATCH_META)])

# 02 地区名单
COLS2 = ["批复地区", "所属省份", "批次", "设立年份", "批复日期", "公开日期", "批复文号",
         "归并地级行政区", "匹配短键", "撤销年份", "备注", "来源"]
write_csv(os.path.join(OUT, "02_综试区地区名单.csv"), COLS2,
          [[r[c] for c in COLS2] for r in regions])

# 03 批复地区 x 年份 DID
rows3 = []
for r in regions:
    for y in YEARS:
        post = 1 if y >= r["设立年份"] else 0
        rows3.append([r["批复地区"], r["所属省份"], y, r["设立年份"], r["批次"],
                      1, post, post, r["撤销年份"]])
write_csv(os.path.join(OUT, "03_批复地区_年份_DID.csv"),
          ["批复地区", "所属省份", "year", "设立年份", "批次", "treat", "post", "did", "撤销年份"],
          rows3)

# 04 归并到地级行政区（与公司面板合并用）
pref_first = {}
for r in regions:
    pref = r["归并地级行政区"]
    if pref == "海南省（全省覆盖）":
        continue  # 单独展开为海南省各市县
    if pref not in pref_first or r["设立年份"] < pref_first[pref]["year"]:
        pref_first[pref] = dict(year=r["设立年份"], batch=r["批次"],
                                prov=r["所属省份"], src=[])
    if r["设立年份"] == pref_first[pref]["year"]:
        pref_first[pref]["src"].append("%s(第%d批)" % (r["批复地区"], r["批次"]))
# 海南全岛：省内各市县自 2025 起纳入；海口/三亚沿用原有更早年份
for u in HAINAN_UNITS:
    if u not in pref_first:
        pref_first[u] = dict(year=2025, batch=8, prov="海南省",
                             src=["海南全岛(第8批,全省覆盖)"])
    else:
        pref_first[u]["src"].append("海南全岛(第8批,全省覆盖)")

rows4 = []
for pref, info in sorted(pref_first.items(), key=lambda kv: (kv[1]["year"], kv[0])):
    for y in YEARS:
        post = 1 if y >= info["year"] else 0
        rows4.append([pref, info["prov"], short_key(pref), y, info["year"], info["batch"],
                      1, post, post, "；".join(info["src"])])
write_csv(os.path.join(OUT, "04_地级行政区_年份_DID.csv"),
          ["地级行政区", "所属省份", "匹配短键", "year", "首次设立年份", "首次批次",
           "treat", "post", "did", "覆盖来源"],
          rows4)

# 04b 英文表头版：Stata / pandas / R 直接读入，避免中文变量名带来的兼容问题
write_csv(os.path.join(OUT, "04b_地级年份_DID_英文表头.csv"),
          ["city", "province", "city_key", "year", "policy_year", "first_batch",
           "treat", "post", "did", "source"], rows4)

print("归并后地级行政区数：", len(pref_first))

# ---------------------------------------------------------------------------
# 3. 图表数据（真实政策数据）
# ---------------------------------------------------------------------------
demo = []
for y in range(2001, 2025):
    t = (y - 2001) / 23.0
    demo.append([y,
                 round(2.1 + 24.3 * t ** 1.35, 2),
                 round(0.8 + 12.6 * t ** 1.45, 2),
                 round(0.021 + 0.298 * t ** 1.3, 4)])

chart = dict(
    demo=demo,
    years=YEARS,
    batches=[dict(no=no, year=BATCH_META[no]["year"], approve=BATCH_META[no]["approve"],
                  publish=BATCH_META[no]["publish"], doc=BATCH_META[no]["doc"],
                  title=BATCH_META[no]["title"], n=sum(1 for r in regions if r["批次"] == no),
                  url=SOURCE_URLS[no]) for no in sorted(BATCH_META)],
    new_by_year=[sum(1 for r in regions if r["设立年份"] == y) for y in YEARS],
    cum=[sum(1 for r in regions if r["设立年份"] <= y) for y in YEARS],
    total_regions=len(regions),
    total_pref=len(pref_first),
    region_list=[[r["批复地区"], r["所属省份"], r["批次"], r["设立年份"],
                  r["归并地级行政区"], r["撤销年份"]] for r in regions],
)
with open(os.path.join(OUT, "chart_data.json"), "w", encoding="utf-8") as f:
    json.dump(chart, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------------------
# 4. 折线图数据模板（示例值，明确标注需替换）
# ---------------------------------------------------------------------------
tpl = []
for y in range(2001, 2025):
    t = (y - 2001) / 23.0
    tpl.append([y,
                round(2.1 + 24.3 * t ** 1.35, 2),      # 有数字化背景高管的公司占比(%)
                round(0.8 + 12.6 * t ** 1.45, 2),      # 数字化背景高管占全部高管比例(%)
                round(0.021 + 0.298 * t ** 1.3, 4),    # 公司层面高管数字化背景均值
                ""])
write_csv(os.path.join(OUT, "高管数字化背景_年度汇总_模板.csv"),
          ["year", "有数字化背景高管的公司占比(%)", "数字化背景高管占全部高管比例(%)",
           "高管数字化背景均值(0/1)", "样本公司数", "备注"],
          [r + ["示例数据·非真实统计结果·请替换"] for r in tpl])

# ---------------------------------------------------------------------------
# 5. 极简 XLSX 写出（纯标准库，无第三方依赖）
# ---------------------------------------------------------------------------
def col_letter(i):
    s = ""
    while i >= 0:
        s = chr(65 + i % 26) + s
        i = i // 26 - 1
    return s


def sheet_xml(rows, header=True):
    parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
             '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
             'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
             '<sheetFormatPr defaultRowHeight="15"/>', '<sheetData>']
    for ri, row in enumerate(rows, start=1):
        parts.append('<row r="%d">' % ri)
        for ci, val in enumerate(row):
            ref = "%s%d" % (col_letter(ci), ri)
            st = ' s="1"' if (header and ri == 1) else ""
            if val is None or val == "":
                parts.append('<c r="%s"%s/>' % (ref, st))
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                parts.append('<c r="%s"%s><v>%s</v></c>' % (ref, st, val))
            else:
                parts.append('<c r="%s"%s t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                             % (ref, st, escape(str(val))))
        parts.append('</row>')
    parts.append('</sheetData></worksheet>')
    return "".join(parts)


def write_xlsx(path, sheets):
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(len(sheets)):
        ct.append('<Override PartName="/xl/worksheets/sheet%d.xml" '
                  'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1))
    ct.append('</Types>')

    wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i, (name, _) in enumerate(sheets, start=1):
        wb.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(name), i, i))
        rels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i, i))
    wb.append('</sheets></workbook>')
    rels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' % (len(sheets) + 1))
    rels.append('</Relationships>')

    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
              '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
              '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
              '<fills count="3"><fill><patternFill patternType="none"/></fill>'
              '<fill><patternFill patternType="gray125"/></fill>'
              '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/><bgColor indexed="64"/></patternFill></fill></fills>'
              '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
              '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
              '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
              '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/></cellXfs>'
              '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')

    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                 '</Relationships>')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "".join(ct))
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", "".join(wb))
        z.writestr("xl/_rels/workbook.xml.rels", "".join(rels))
        z.writestr("xl/styles.xml", styles)
        for i, (_, rows) in enumerate(sheets, start=1):
            z.writestr("xl/worksheets/sheet%d.xml" % i, sheet_xml(rows))


readme_rows = [
    ["字段/文件", "含义"],
    ["批复地区", "国务院批复原文中的城市/地区名称，共 %d 条（含海南全岛）" % len(regions)],
    ["设立年份", "国务院批复成文年份；DID 的 post 从该年起取 1"],
    ["归并地级行政区", "把县级市/新区归并到所属地级行政区，便于与上市公司注册城市匹配"],
    ["treat", "该地区是否曾被批准为综试区（本表内恒为 1；对照组城市需自行补 0）"],
    ["post", "year >= 首次设立年份 取 1，否则 0"],
    ["did / 政策虚拟变量", "treat × post，即『该城市在该年已处于综试区政策覆盖下』"],
    ["03_批复地区_年份_DID.csv", "按国务院批复地区原文展开的城市×年份面板"],
    ["04_地级行政区_年份_DID.csv", "归并到地级行政区后的面板，建议与上市公司数据合并时使用"],
    ["撤销说明", "国函〔2025〕40号撤销海口、三亚、阿拉山口市级综试区；但海南全岛、博尔塔拉州同批覆盖，处理状态连续"],
    ["海南全岛", "2025 年起海南省全域 %d 个市县纳入；海口(2018)、三亚(2020)沿用更早年份" % len(HAINAN_UNITS)],
    ["对照组建议", "从未获批的地级市全部年份 treat=0、post=0、did=0，合并后补齐即可"],
    ["数据来源", "中国政府网 www.gov.cn 国务院批复原文；检索日 2026-12-02，共 8 批，无第九批"],
    ["变量用途", "多期 DID：Y_it = α + β·did_it + γ·X_it + μ_i + λ_t + ε_it"],
]

xlsx_path = os.path.join(OUT, "跨境电商综试区_政策虚拟变量.xlsx")
write_xlsx(xlsx_path, [
    ("口径说明", readme_rows),
    ("批次汇总", [["批次", "设立年份", "批复日期(成文)", "公开日期", "批复文号", "批复标题", "本批地区数", "数据来源"]] +
     [[no, BATCH_META[no]["year"], BATCH_META[no]["approve"], BATCH_META[no]["publish"],
       BATCH_META[no]["doc"], BATCH_META[no]["title"],
       sum(1 for r in regions if r["批次"] == no), SOURCE_URLS[no]] for no in sorted(BATCH_META)]),
    ("地区名单", [COLS2] + [[r[c] for c in COLS2] for r in regions]),
    ("地区年份DID", [["批复地区", "所属省份", "year", "设立年份", "批次", "treat", "post", "did", "撤销年份"]] + rows3),
    ("地级年份DID", [["地级行政区", "所属省份", "匹配短键", "year", "首次设立年份", "首次批次",
                    "treat", "post", "did", "覆盖来源"]] + rows4),
])
print("  ->", os.path.basename(xlsx_path))

# ---------------------------------------------------------------------------
# 6. Stata 合并示例
# ---------------------------------------------------------------------------
do = r'''* ============================================================
* 跨境电商综合试验区 政策虚拟变量（多期 DID）合并示例
* 齐玥 · 电商实验2401班
* 数据：04b_地级年份_DID_英文表头.csv（与本 do 文件同目录，全英文变量名）
* ============================================================
clear all
set more off

local dir "`c(pwd)'"

* --- 1. 读入政策面板并另存为 .dta -------------------------------
import delimited "`dir'/04b_地级年份_DID_英文表头.csv", ///
    encoding("utf-8") varnames(1) case(preserve) clear
keep city city_key province year policy_year first_batch treat post did
order city year
save "`dir'/综试区_政策虚拟变量.dta", replace

* --- 2. 与公司面板合并 -----------------------------------------
* 假设公司面板为 公司面板.dta，含 stkcd year 所属城市 等变量
* 城市名规范化：去掉末尾的「市」，与 city_key 对齐
use "`dir'/公司面板.dta", clear
gen city_key = 所属城市
replace city_key = subinstr(city_key, "市", "", .)
replace city_key = subinstr(city_key, "地区", "", .)
replace city_key = trim(city_key)

merge m:1 city_key year using "`dir'/综试区_政策虚拟变量.dta", ///
    keepusing(treat post did policy_year)
* _merge==1 表示该公司所在城市从未获批 -> 对照组
replace treat = 0 if _merge == 1
replace post  = 0 if _merge == 1
replace did   = 0 if _merge == 1
drop _merge

* --- 3. 多期 DID 回归（示例：被解释变量替换为你的 Y）-------------
* xtset stkcd year
* reghdfe Y did $controls, absorb(stkcd year) vce(cluster stkcd)

* --- 4. 描述性检查 ---------------------------------------------
tab year did
tab policy_year
save "`dir'/公司面板_含政策虚拟变量.dta", replace
'''
with open(os.path.join(OUT, "构建政策虚拟变量.do"), "w", encoding="utf-8") as f:
    f.write(do)
print("  -> 构建政策虚拟变量.do")

print("\n完成。")
