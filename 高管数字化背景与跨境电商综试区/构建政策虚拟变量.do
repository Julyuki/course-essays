* ============================================================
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
