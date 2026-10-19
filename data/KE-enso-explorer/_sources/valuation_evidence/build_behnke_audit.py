#!/usr/bin/env python3
"""Adversarial audit of every Behnke & Muthami (2011, IGAD LPI WP 03-11) coefficient used by the KE-ENSO valuation
engine, against (1) the primary source Behnke cites and (2) independent Kenya evidence.

Model: goat_milk_evidence.md (Field 1985 35.1 ml/d transcribed by Behnke as 0.351 L/d).

Every number below is parsed from a cached source (cache/<source_id>.<pdf|html>) or from a repo data file built
from a cached source; a regex that fails raises, so a changed source cannot silently change a verdict.
Outputs (this directory):
  behnke_audit.csv          one row per coefficient (verdict, corrected value, recommended default + range)
  sources_behnke_audit.csv  provenance ledger (sha256 of every local file; blocked / paywalled / not_found logged)
  behnke_audit_numbers.csv  every intermediate number the verdicts rest on (id, value, source_id, page, quote)
Run:  /Users/pstewarda/miniforge3/bin/python build_behnke_audit.py
"""
import csv, hashlib, html, re, subprocess
from pathlib import Path
import fitz

H = Path(__file__).resolve().parent
C = H / "cache"
REPO = H.parents[3]                       # atlas_nb-KE-enso
KE = H.parent.parent                      # data/KE-enso-explorer
ONEDRIVE_SA2013 = Path("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/"
                       "D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/Statistical Abstract/"
                       "2013-Statistical-Abstract.pdf")
ACCESSED = "2026-10-15"
N = []                                    # ledger of intermediate numbers


def ws(s):
    return re.sub(r"\s+", " ", s)


def pdf(name, page):                      # 1-based PDF page index
    return ws(fitz.open(C / name)[page - 1].get_text())


def htm(name):
    t = (C / name).read_text(encoding="latin-1")
    return ws(html.unescape(re.sub(r"<[^>]+>", " ", t)))


def grab(pat, text, what):
    m = re.search(pat, text)
    if not m:
        raise SystemExit(f"PARSE FAIL [{what}]: /{pat}/")
    return m


def num(s):
    return float(s.replace(",", ""))


def rec(nid, value, source_id, page, quote):
    N.append(dict(id=nid, value=value, source_id=source_id, page=page, quote=quote[:300]))
    return value


# ---------------------------------------------------------------------------------------------------------
# 0. Behnke & Muthami 2011 — the values as printed
# ---------------------------------------------------------------------------------------------------------
B = "behnke_2011_livestock_kenya.pdf"
p15, p16, p17, p18, p19, p20, p24 = (pdf(B, i) for i in (15, 16, 17, 18, 19, 20, 24))
p43, p44, p46 = pdf(B, 43), pdf(B, 44), pdf(B, 46)
p42 = pdf(B, 42)
m = grab(r"This report uses (\d+) litres per annum", p15, "B highland"); bh = rec("B_highland", num(m[1]), "behnke_2011_livestock_kenya", "p15", m[0])
m = grab(r"Ngigi \(2005\) at (\d+) lit/cow with (\d+)% of herd", p15, "B ngigi"); rec("B_ngigi_lit_cow", num(m[1]), "behnke_2011_livestock_kenya", "p15", m[0])
m = grab(r"Natl survey 2000 (\d+) (\d+) litres per cow ([\d.]+) litres/day ([\d,]+) litres", p42, "B annex ngigi")
rec("B_annex_ngigi", m[0], "behnke_2011_livestock_kenya", "p42 Annex II", m[0])
m = grab(r"Kiambu Zero grazing [\d.]+ milking herd per hh (\d+) (\d+) litres per milking cow ([\d,]+)", p42, "B kiambu")
b_kiambu = rec("B_annex_kiambu_l_cow", num(m[2]), "behnke_2011_livestock_kenya", "p42 Annex II", m[0])
m = grab(r"four research sites in this study is ([\d.]+) lit/head", p15, "B semiarid"); bs = rec("B_semiarid", num(m[1]), "behnke_2011_livestock_kenya", "p15", m[0])
m = grab(r"Rege et al\. 2001 at (\d+) lit/cow and ([\d.]+)% of herd lactating", p15, "B rege means")
rec("B_semiarid_means", m[0], "behnke_2011_livestock_kenya", "p15", m[0])
B_rege = {}
for site, pat in [("Makueni", r"Makueni Zebu – sm\. Scale (\d+) (\d+) \((\.\d+)\) (\d+) ([\d,]+)"),
                  ("Kitui", r"Kitui Zebu – sm\. Scale (\d+) (\d+) \((\.\d+)\) (\d+) ([\d,]+)"),
                  ("Taita Taveta", r"Taita Tavitu Zebu – lg\. scale (\d+) (\d+) \((\.\d+)\) (\d+) ([\d,]+)"),
                  ("Kajiado", r"Kajiado Zebu – lg\. scale (\d+) (\d+) \((\.\d+)\) (\d+) ([\d,]+) Rege")]:
    m = grab(pat, p43, "B rege " + site)
    B_rege[site] = dict(cows=num(m[1]), lact=num(m[2]), ratio=num(m[3]), yld=num(m[4]), per100=num(m[5]))
    rec(f"B_annex_rege_{site}", m[0], "behnke_2011_livestock_kenya", "p43 Annex II", m[0])
m = grab(r"Kajiado Zebu – lg\. scale (\d+) (\d+) \((\.\d+)\) (\d+) ([\d,]+) Bekure", p43, "B bekure row")
rec("B_annex_bekure", m[0], "behnke_2011_livestock_kenya", "p43 Annex II", m[0])
m = grab(r"at (\d+) lit \(McPeak and Doss 2004\) and (\d+) lit \(McCabe 1987\)", p15, "B arid"); ba = rec("B_arid", num(m[1]), "behnke_2011_livestock_kenya", "p15", m[0]); rec("B_arid_alt_mccabe", num(m[2]), "behnke_2011_livestock_kenya", "p15", m[0])
m = grab(r"Gabbra pastoral (\d+) per TLU \(mean all species dry and milking\) (\d+) \(assumes 59 litres/yr/head of cattle\)", p44, "B mcpeak annex")
rec("B_annex_mcpeak", m[0], "behnke_2011_livestock_kenya", "p44 Annex II", m[0])
m = grab(r"Turkana Pastoral (\d+) ([\d.]+) (\d+) (\d+) McCabe", p44, "B mccabe")
mc_cows, mc_lact, mc_yld, mc_100 = (num(m[i]) for i in (1, 2, 3, 4))
rec("B_annex_mccabe_cattle", m[0], "behnke_2011_livestock_kenya", "p44 Annex II", m[0])
m = grab(r"Isiolo at (\d+) lit per head, and McCabe \(1987\) measured Turkana camel milk at (\d+) lit", p16, "B camel"); bc = rec("B_camel", num(m[1]), "behnke_2011_livestock_kenya", "p16", m[0])
m = grab(r"with (\d+)% of herd lactating and (\d+) lts/lactating camel/year", p17, "B camel parts"); rec("B_camel_parts", m[0], "behnke_2011_livestock_kenya", "p17", m[0])
m = grab(r"Isiolo, Kenya 34% of herd lactating ([\d.]+) lts/day pp 35 (\d+)lts/lac/yr ([\d,]+)", p46, "B annex musinga"); rec("B_annex_musinga", m[0], "behnke_2011_livestock_kenya", "p46 Annex III", m[0])
# Annex III Kenyan camel rows -> per head of herd
camel_k = {}
for k, pat in [("Aloo n.d. (Rendille)", r"1\.66 litres/day \*365 (\d+) litres/she camel/yr measured ([\d,]+) Aloo"),
               ("Simpkin 1998 (Rendille)", r"1\.9 litres/day \* 365 = (\d+) litres/lac\./yr ([\d,]+) Simpkin"),
               ("Hulsebusch 1994 (Ol Maisor)", r"1\.28 litres/day \* 365 = (\d+) lts/yr ([\d,]+) Hulsebusch"),
               ("Musinga 2008 (Isiolo)", r"(547)lts/lac/yr ([\d,]+) measured Musinga"),
               ("Bollig 1992 (Pokot)", r"(600) litres assumed ([\d,]+) Bollig"),
               ("Sato 1997 (Rendille)", r"= (602) ([\d,]+) Sato"),
               ("McCabe 1987 (Turkana)", r"Turkana Pastoral 22 (1095) ([\d,]+) McCabe")]:
    mm = grab(pat, p46, "B annexIII " + k)
    camel_k[k] = num(mm[2]) / 100
    rec("B_annexIII_" + k.split()[0], camel_k[k], "behnke_2011_livestock_kenya", "p46 Annex III", mm[0])
m = grab(r"offtake estimate of (\d+)% based on recent research \(McPeak et al\. 2011 in press\)", p18, "B asal offtake"); b_asal = rec("B_offtake_cattle_asal", num(m[1]), "behnke_2011_livestock_kenya", "p18", m[0])
m = grab(r"estimated at ([\d.]+)% per annum \(Bebe n\.d\.\)", p18, "B highland offtake"); b_hl = rec("B_offtake_cattle_highland", num(m[1]), "behnke_2011_livestock_kenya", "p18", m[0])
m = grab(r"Agriconsortium \(2003\) estimated an offtake of \.(\d) million head of camels in 2003, or an annual offtake rate of ([\d.]+)%", p19, "B camel offtake")
b_cam_off = rec("B_offtake_camel", num(m[2]), "behnke_2011_livestock_kenya", "p19", m[0])
cam_implied_pop = rec("B_camel_offtake_implied_population_M", round(num(m[1]) / 10 / (num(m[2]) / 100), 1), "derived",
                      "p19", "0.9 M head offtake / 1.7 % = implied camel population (M head); Kenya had ~0.9-3 M camels")
m = grab(r"McCabe documented camel offtake rates ranging from ([\d.]+)% to ([\d.]+)%", p19, "B camel turkana"); rec("B_offtake_camel_turkana", m[0], "behnke_2011_livestock_kenya", "p19", m[0])
m = grab(r"Agriconsortium estimated ([\d.]+) million head of offtake for shoats in 2003, at an offtake rate ([\d.]+)%/year for sheep and ([\d.]+)%/year for goats", p20, "B shoat")
b_sheep, b_goat = rec("B_offtake_sheep", num(m[2]), "behnke_2011_livestock_kenya", "p20", m[0]), num(m[3])
shoat_implied = rec("B_shoat_offtake_implied_flock_M", round(num(m[1]) / ((num(m[2]) + num(m[3])) / 200), 1), "derived", "p20",
                    "4.2 M offtake / mean(13.2,13.7)% = implied 2003 shoat population (M)")
m = grab(r"assumed that the mean value of livestock as capital is (\d+)% of their mean sale value", p24, "B capital"); b_cap = rec("B_capital_share", num(m[1]), "behnke_2011_livestock_kenya", "p24", m[0])
m = grab(r"2008 ([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+) 2009 ([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+) 2010", p19, "B table2")
P08 = dict(cattle=num(m[1]), goat=num(m[2]), sheep=num(m[3]), camel=num(m[4]))
P09 = dict(cattle=num(m[5]), goat=num(m[6]), sheep=num(m[7]), camel=num(m[8]))
rec("B_table2_2008_2009", m[0], "behnke_2011_livestock_kenya", "p19 Table 2", m[0])
m = grab(r"Source: National Livestock Information System, Ministry of Livestock Development Notes: Estimated average sale prices exclude dairy cows and immature animals", p19, "B table2 src")
rec("B_table2_source", m[0], "behnke_2011_livestock_kenya", "p19 Table 2", m[0])

# ---------------------------------------------------------------------------------------------------------
# 1. Highland cattle milk: Ngigi 2005 (IFPRI EPTD DP 131)
# ---------------------------------------------------------------------------------------------------------
NG = "ngigi_2005_smallholder_dairy.pdf"
t = pdf(NG, 63)
m = grab(r"Bulls Cows Heifers Male calves Heifer calves Total ([\d.]+)\([\d.]+\) ([\d.]+)\([\d.]+\) ([\d.]+)\([\d.]+\) ([\d.]+)\([\d.]+\) ([\d.]+)\([\d.]+\) ([\d.]+)\([\d.]+\)", t, "ngigi herd")
ng_cows, ng_tot = num(m[2]), num(m[6])
rec("ngigi_T6_herd", m[0], "ngigi_2005_smallholder_dairy", "printed p59 Table 6", m[0])
m = grab(r"Milk harvest lts/day\* ([\d.]+) \([\d.]+\) Milk consumption lts/day\* ([\d.]+) \([\d.]+\) Milk marketed lts/day\* ([\d.]+)", t, "ngigi milk")
ng_harv, ng_cons, ng_mkt = num(m[1]), num(m[2]), num(m[3])
rec("ngigi_T6_milk", m[0], "ngigi_2005_smallholder_dairy", "printed p59 Table 6", m[0])
t = pdf(NG, 74)
m = grab(r"Annual average yield per cow \(liters\) ([\d.]+) ([\d.]+)", t, "ngigi T18")
ng_kiambu, ng_nyand = num(m[1]), num(m[2])
rec("ngigi_T18", m[0], "ngigi_2005_smallholder_dairy", "printed p70 Table 18", m[0])
assert not any("1733" in pdf(NG, i) and "lit" in pdf(NG, i).lower() and i < 92 for i in range(1, 92)), "1733 found in Ngigi body"
ng_share = rec("ngigi_cow_share", round(ng_cows / ng_tot, 4), "derived", "Table 6", "cows / total dairy herd")
ng_l_cow = rec("ngigi_l_per_cow_yr", round(ng_harv * 365 / ng_cows, 1), "derived", "Table 6", "milk harvest L/hh/day x 365 / cows per hh")
ng_l_head = rec("ngigi_l_per_head_yr_harvest", round(ng_harv * 365 / ng_tot, 1), "derived", "Table 6", "milk harvest x 365 / dairy herd per hh")
ng_l_head_hu = rec("ngigi_l_per_head_yr_human", round((ng_cons + ng_mkt) * 365 / ng_tot, 1), "derived", "Table 6", "(consumed + marketed) x 365 / dairy herd per hh")

# Dairy Master Plan 2010 Table 24 (2010 row) — independent
DM = "mold_2010_dairy_master_plan.pdf"
t = pdf(DM, 94)
dmp = {}
for k, pat in [("dairy", r"Dairy cattle -+ 2010 ([\d,]+) ([\d,]+) (\d+) ([\d.]+)"),
               ("zebu", r"Zebu cattle -+ 2010 ([\d,]+) ([\d,]+) (\d+) ([\d.]+)"),
               ("camel", r"Camels -+ 2010 ([\d,]+) ([\d,]+) (\d+) ([\d.]+)"),
               ("dairy_goat", r"Dairy goats -+ 2010 ([\d,]+) ([\d,]+) (\d+) ([\d.]+)")]:
    mm = grab(pat, t, "DMP " + k)
    pop, lac, yl = num(mm[1]), num(mm[2]), num(mm[3])
    dmp[k] = dict(pop=pop, lact=lac, yld=yl, per_head=round(lac * yl / pop, 1), lact_share=round(lac / pop, 3))
    rec(f"dmp_T24_{k}_per_head", dmp[k]["per_head"], "mold_2010_dairy_master_plan", "printed p75 Table 24", mm[0])
m = grab(r"dairy herd accounting for (\d+)% of the milk produced", pdf(DM, 93), "DMP 80%")
dmp_share = rec("dmp_dairy_share_of_milk", num(m[1]) / 100, "mold_2010_dairy_master_plan", "printed p74", m[0])

# Official national cattle milk & dairy herd (KNBS NAPR = FAOSTAT 2021); FAOSTAT snapshot csv (repo)
FAO = KE / "_sources" / "valuation_snapshots" / "fao_qcl_KEN_livestock.csv"
fao = {}
for r in csv.DictReader(open(FAO)):
    fao[(r["Item"], r["Element"], int(r["year"]))] = float(r["value"])
napr = subprocess.run(["duckdb", "-csv", "-noheader", "-c",
                       f"select item, metric, value from '{KE / 'knbs_napr_national_tables.parquet'}' where year=2021 and edition=2024"],
                      capture_output=True, text=True, check=True).stdout
NP = {(a, b): float(c) for a, b, c in csv.reader(napr.splitlines())}
milk21_ML = rec("napr_2021_milk_ML", NP[("Milk", "production")], "knbs_napr_2024", "national table", "Milk production 2021 (million litres)")
dairy21 = rec("napr_2021_dairy_herd", NP[("Cattle (dairy)", "population")], "knbs_napr_2024", "T6.1", "Cattle (dairy) population 2021")
cattle21 = rec("napr_2021_cattle", NP[("Cattle", "population")], "knbs_napr_2024", "T6.1", "Cattle population 2021")
assert abs(fao[("Raw milk of cattle", "Milk Animals", 2021)] - dairy21) < 1, "FAO milk animals != NAPR dairy herd"
rec("fao_2021_cattle_milk_per_milk_animal_kg", fao[("Raw milk of cattle", "Yield/Carcass Weight", 2021)], "faostat_qcl_ken", "QCL 2021", "Raw milk of cattle yield kg/An (milk animals = NAPR dairy herd)")
off_per_dairy = rec("official_milk_per_dairy_head_L", round(milk21_ML * 1e6 / dairy21, 1), "derived", "", "NAPR 2021 milk / NAPR dairy herd (all milk attributed to dairy herd: upper bound)")
off_dairy80 = rec("official_milk_x_dmp80_per_dairy_head_L", round(milk21_ML * 1e6 * dmp_share / dairy21, 1), "derived", "", "NAPR 2021 milk x DMP 80% dairy share / dairy herd")
off_zebu20 = rec("official_milk_x_dmp20_per_nondairy_head_L", round(milk21_ML * 1e6 * (1 - dmp_share) / (cattle21 - dairy21), 1), "derived", "", "NAPR 2021 milk x 20% / non-dairy cattle")

# ---------------------------------------------------------------------------------------------------------
# 2. Semi-arid cattle milk: Rege et al. 2001 (ILRI/KARI), Table 8 + Table 9
# ---------------------------------------------------------------------------------------------------------
RG = "rege_2001_zebu_cattle_kenya.pdf"
t8, t9 = pdf(RG, 46), pdf(RG, 48)
sites = ["Makueni", "Kitui", "Taita Taveta", "Kajiado"]
mf = [num(x) for x in grab(r"Females: [\d. ]+ Mature \(>3 years\) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", t8, "rege T8").groups()]
rec("rege_T8_mature_females", mf, "rege_2001_zebu_cattle_kenya", "printed p34 Table 8", "Mature (>3 years) " + " ".join(map(str, mf)))
lx = [num(x) for x in grab(r"Lactation milk yields Extracted kg ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", t9, "rege lac").groups()]
ax = [num(x) for x in grab(r"Annual milk yields' Extracted kg ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", t9, "rege ann").groups()]
be = [num(x) for x in grab(r"Breeding efficiency2 % ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", t9, "rege be").groups()]
ci = [num(x) for x in grab(r"Calving interval months ([\d.]+) ± [\d.]+ ([\d.]+) ± [\d.]+ ([\d.]+) ± [\d.]+ ([\d.]+) ±", t9, "rege ci").groups()]
off = [num(x) for x in grab(r"Animal offtake no\. ([\d.]+) ± [\d.]+ ([\d.]+) ±[\d.]+ ([\d.]+) ± [\d.]+ ([\d.]+) ±", t9, "rege off").groups()]
hs = [num(x) for x in grab(r"Average herd size \(numbers\) -([\d.]+) -([\d.]+) -([\d.]+) -([\d.]+)", t8, "rege hs").groups()]
for nm, v in [("lact_extracted_kg", lx), ("annual_extracted_kg", ax), ("breeding_eff_pct", be), ("calving_int_mo", ci)]:
    rec("rege_T9_" + nm, v, "rege_2001_zebu_cattle_kenya", "printed p36 Table 9", nm + " " + " ".join(map(str, v)))
assert "Extracted" in t9 and "extracted (adjusted)" in pdf(RG, 49), "Rege extracted definition"
rege_def = grab(r"The milked out amount is the sum of the extracted lactation milk yield and the amount of milk consumed by the calf", pdf(RG, 49), "rege def")[0]
rec("rege_extracted_definition", "extracted = human offtake", "rege_2001_zebu_cattle_kenya", "printed p37", rege_def)
# (a) Behnke's own construction reproduced
beh_prod = [B_rege[s]["lact"] / 100 * B_rege[s]["yld"] for s in sites]
mean_of_products = rec("behnke_semiarid_mean_of_site_products", round(sum(beh_prod) / 4, 2), "derived", "p43", "mean_i(lact%_i x yield_i)")
product_of_means = rec("behnke_semiarid_product_of_means", round(sum(B_rege[s]["lact"] for s in sites) / 4 / 100 * sum(B_rege[s]["yld"] for s in sites) / 4, 2), "derived", "p15", "mean(lact%) x mean(yield)")
# Behnke's lactating ratios vs Rege breeding efficiency
ratio_check = {s: (B_rege[s]["ratio"], round(be[i] / 100, 2)) for i, s in enumerate(sites)}
rec("behnke_ratio_vs_rege_breeding_eff", ratio_check, "derived", "p43 vs Rege T9", "Behnke (lactating/cows) vs Rege breeding efficiency")
# (b) Rege's own annual extracted yield x mature-female share (no ratio assumption)
rege_head_kg = [ax[i] * mf[i] / 100 for i in range(4)]
rege_head_L = rec("rege_annual_extracted_per_head_L", round(sum(rege_head_kg) / 4 / 1.03, 1), "derived", "T8 x T9",
                  "mean_i(annual extracted kg_i x mature-female share_i) / 1.03 kg/L")
rec("rege_per_site_L", [round(x / 1.03, 1) for x in rege_head_kg], "derived", "T8 x T9", "per site")
rege_offtake = rec("rege_offtake_no_over_herd", [round(off[i] / hs[i], 3) for i in range(4)], "derived", "T8 x T9",
                   "animal offtake no. / average herd size (period not stated in Rege; treat with caution)")

# Bekure 1991 Kajiado (independent semi-arid pastoral)
BK = "bekure_1991_maasai_herding.pdf"
t = pdf(BK, 112)
m = grab(r"Calving percentage (\d+) (\d+) (\d+) (\d+) .*?Milk offtake \(kg/lactating \(low per year\) (\d+) (\d+) (\d+) (\d+)", t, "bekure T7.13")
bk_calv, bk_milk = num(m[4]) / 100, num(m[8])
rec("bekure_T7_13", m[0][:200], "bekure_1991_maasai_herding", "printed p92 Table 7.13", m[0])
t = pdf(BK, 103)
m = grab(r"Cows >4 ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", t, "bekure cows"); bk_cows = num(m[4]) / 100
rec("bekure_T7_1_cows", m[0], "bekure_1991_maasai_herding", "printed p83 Table 7.1", m[0])
bk_head = rec("bekure_milk_per_head_L", round(bk_cows * bk_calv * bk_milk / 1.03, 1), "derived", "T7.1 x T7.13",
              "cow share x calving % x milk offtake kg per lactating cow-yr / 1.03 (Semenye potential offtake)")
m = grab(r"Thus the total lactation yield over the 90 days was (\d+) litres or ([\d.]+) litres a day, of which (\d+)% was taken off for human consumption", pdf(BK, 109), "bekure 40%")
rec("bekure_human_share", num(m[3]), "bekure_1991_maasai_herding", "printed p89", m[0])

# ---------------------------------------------------------------------------------------------------------
# 3. Arid cattle milk: McPeak & Doss (Doss & McPeak 2005 EGC DP 906 = working-paper version of AJAE 2006)
# ---------------------------------------------------------------------------------------------------------
MD = "doss_2005_egc906_household_milk.pdf"
t = pdf(MD, 29)
m = grab(r"Milk Production \(liters per day\) ([\d.]+) [\d.]+ ([\d.]+) [\d.]+ Herd size in TLU ([\d.]+) [\d.]+ ([\d.]+)", t, "mcpeak T1")
ch_milk, du_milk, ch_tlu, du_tlu = (num(m[i]) for i in (1, 2, 3, 4))
rec("doss_T1", m[0], "doss_2005_egc906_household_milk", "printed p28 Table 1", m[0])
fn = pdf(MD, 40)
rec("doss_fn10", grab(r"10 This is the milk produced for human consumption\.", fn, "fn10")[0], "doss_2005_egc906_household_milk", "printed p39 fn10", "10 This is the milk produced for human consumption.")
tlu_def = grab(r"One livestock unit = 10 sheep or goats = 1 head of cattle = 0\.7 camels", fn, "tlu")[0]
rec("doss_fn12", tlu_def, "doss_2005_egc906_household_milk", "printed p39 fn12", tlu_def)
ch_tl = ch_milk * 365 / ch_tlu; du_tl = du_milk * 365 / du_tlu
mcp_59 = rec("mcpeak_mean_L_per_TLU", round((ch_tl + du_tl) / 2, 1), "derived", "Table 1",
             f"mean(Chalbi {ch_tl:.1f}, Dukana {du_tl:.1f}) L/TLU/yr — all species")
t = pdf(MD, 11)
m = grab(r"Median milk production per day10 in the Chalbi area was ([\d.]+) liters per household per day, (\d+)% of which came from camels, (\d+)% from cattle, and (\d+)% from sheep and goats\. In Dukana the corresponding figure are ([\d.]+) liters per household per day, (\d+)% from camels, (\d+)% from cattle", t, "mcpeak medians")
rec("doss_medians_species", m[0], "doss_2005_egc906_household_milk", "printed p10", m[0])
m2 = grab(r"The median herd size per species in Chalbi was: (\d+) camels, (\d+) cattle, and (\d+) sheep and goats\. In Dukana the corresponding figures are: (\d+) camels, (\d+) cattle, and (\d+) sheep", t, "mcpeak herd")
rec("doss_medians_herd", m2[0], "doss_2005_egc906_household_milk", "printed p10", m2[0])
ch_cat = num(m[1]) * num(m[3]) / 100 * 365 / num(m2[2]); du_cat = num(m[5]) * num(m[7]) / 100 * 365 / num(m2[5])
mcp_cat = rec("mcpeak_cattle_specific_L_per_head", [round(ch_cat, 1), round(du_cat, 1)], "derived", "p10",
              "median L/hh/day x cattle share x 365 / median cattle (Chalbi, Dukana) — ratio of medians, indicative only")
# McCabe 1987 annex arithmetic (primary blocked)
mc_check = rec("behnke_mccabe_cattle_arith", round(mc_lact / 100 * mc_yld, 2), "derived", "p44", "12.72% x 635")

# ---------------------------------------------------------------------------------------------------------
# 4. Camel milk
# ---------------------------------------------------------------------------------------------------------
TK = "thiakunu_2024_camel_herd_structure.pdf"
t = pdf(TK, 6)
m = grab(r"Herd size (\d+) [\d-]+ (\d+) [\d-]+ (\d+) [\d-]+ No milking camels (\d+) [\d-]+ (\d+) [\d-]+ (\d+) [\d-]+ Percentage of milking camels (\d+) [\d-]+ (\d+) [\d-]+ (\d+)", t, "thiakunu T3")
rec("thiakunu_T3_milking_pct", m[0], "thiakunu_2024_camel_herd_structure", "p6 Table 3", m[0])
tk_hs_is, tk_hs_ma = num(m[1]), num(m[2]); tk_pct = (num(m[7]), num(m[8]), num(m[9]))
m = grab(r"In Isiolo, only 7 % of the households produce less than 10 liters per herd per day in the wet season while in Marsabit, 53% produce less than 10 liters per herd per day", pdf(TK, 10), "thiakunu yields")
rec("thiakunu_herd_milk_bands", m[0], "thiakunu_2024_camel_herd_structure", "p10", m[0])
tk_is = rec("thiakunu_isiolo_L_per_head_indicative", round(15 * 365 / tk_hs_is, 0), "derived", "p1/p10",
            "~15 L/herd/day (abstract: >20 wet, >10 dry) x 365 / 52 head — banded data, indicative")
tk_ma = rec("thiakunu_marsabit_L_per_head_upper", round(10 * 365 / tk_hs_ma, 0), "derived", "p1/p10", "<10 L/herd/day x 365 / 45 head — upper bound")
fao_camel = rec("fao_2021_camel_milk_L_per_head", round(fao[("Raw milk of camel", "Milk Animals", 2021)] * fao[("Raw milk of camel", "Yield/Carcass Weight", 2021)] / 1.03 / fao[("Camels", "Stocks", 2021)], 1),
                "faostat_qcl_ken", "QCL 2021", "milk animals x kg/animal / 1.03 / camel stocks")
camel_k_mean = rec("behnke_annexIII_kenya_mean", round(sum(camel_k.values()) / len(camel_k), 1), "derived", "p46", "mean of 7 Kenyan per-head rows (L/head of herd)")

# ---------------------------------------------------------------------------------------------------------
# 5. Offtake
# ---------------------------------------------------------------------------------------------------------
BB = htm("bebe_2008_dairy_replacements.html")
assert "7.9" not in BB, "7.9 appears in Bebe 2008 — re-check"
rec("bebe_7.9_present", False, "bebe_2008_dairy_replacements", "whole text", "string '7.9' not found anywhere in the cited LRRD 20(2) paper")
m = grab(r"Herd composition Heifer-calves ([\d.]+) ([\d.]+) ([\d.]+) Heifers ([\d.]+) ([\d.]+) ([\d.]+) Cows ([\d.]+) ([\d.]+) ([\d.]+) .*?Selling Heifer-calves ([\d.]+) ([\d.]+) ([\d.]+) Heifers ([\d.]+) ([\d.]+) ([\d.]+) Cows ([\d.]+) ([\d.]+) ([\d.]+) Buying Heifer-calves ([\d.]+) ([\d.]+) ([\d.]+) Heifers ([\d.]+) ([\d.]+) ([\d.]+) Cows ([\d.]+) ([\d.]+) ([\d.]+)", BB, "bebe T2")
g = [num(x) for x in m.groups()]
rec("bebe_T2", m[0][:300], "bebe_2008_dairy_replacements", "Table 2", m[0])
fem_net = []
for j in range(3):                         # free, semi-zero, zero
    comp = (g[0 + j], g[3 + j], g[6 + j]); sell = (g[9 + j], g[12 + j], g[15 + j]); buy = (g[18 + j], g[21 + j], g[24 + j])
    fem_net.append(round(sum(c * (s - b) for c, s, b in zip(comp, sell, buy)), 4))
bebe_fem = rec("bebe_female_net_sales_share_of_herd", fem_net, "derived", "Table 2", "sum_class(share x (sell - buy)) for free/semi-zero/zero grazing; males not reported")

t = pdf(BK, 128)
m = grab(r"Rate \(% of total holdings\) (\d+) (\d+) (\d+) (\d+)", t, "bekure 8.4"); rec("bekure_T8_4_gross_offtake", m[0], "bekure_1991_maasai_herding", "printed p108 Table 8.4", m[0])
t = pdf(BK, 129)
m = grab(r"Cattle Value change \(%\) .*? Net voluntary offtake \(%\) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) Smallstock .*? Net voluntary offtake \(%\) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)", t, "bekure 8.6")
bk_net_cattle = [num(m[i]) for i in range(1, 7)]; bk_net_ss = [num(m[i]) for i in range(7, 13)]
rec("bekure_T8_6_net_voluntary", m[0][:300], "bekure_1991_maasai_herding", "printed p109 Table 8.6", m[0])
t = pdf(BK, 155)
m = grab(r"Poor (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) Medium (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) Rich (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)", t, "bekure 10.7")
rec("bekure_T10_7_longterm_sales_offtake_no", [num(m[5]), num(m[11]), num(m[17])], "bekure_1991_maasai_herding", "printed p135 Table 10.7", m[0])

slaughter = {}
for sp, item, stock in [("cattle", "Meat of cattle with the bone, fresh or chilled", "Cattle"), ("goat", "Meat of goat, fresh or chilled", "Goats"),
                        ("sheep", "Meat of sheep, fresh or chilled", "Sheep"), ("camel", "Meat of camels, fresh or chilled", "Camels")]:
    r = [fao[(item, "Producing Animals/Slaughtered", y)] / fao[(stock, "Stocks", y)] for y in range(2019, 2024)]
    slaughter[sp] = [round(100 * x, 1) for x in r]
    rec(f"fao_slaughter_over_stock_{sp}_2019_23_pct", slaughter[sp], "faostat_qcl_ken", "QCL 2019-2023", "slaughtered / stocks (FAO = NAPR for 2021)")
KU = htm("kuria_2016_camel_cost_revenue.html")
m = grab(r"The overall camel offtake in Isiolo was about (\d+)%, much higher than (\d+)% reported earlier for general livestock among pastoral communities by \(McPeak and Little 2006", KU, "kuria offtake")
rec("kuria_isiolo_camel_offtake", m[0], "kuria_2016_camel_cost_revenue", "Discussion", m[0])

# ---------------------------------------------------------------------------------------------------------
# 6. Capital value share & 2009 prices
# ---------------------------------------------------------------------------------------------------------
t = pdf(BK, 103)
shares = {}
for k, pat in [("m_calf", r"Males \(years\) Poor Medium Rich Mean Calves 0-1 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"),
               ("m_young", r"Young steers 1-2 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"), ("m_imm", r"lmmature steers 2-4 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"),
               ("m_mat", r"Mature steers >4 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"), ("bull", r"Bulls >4 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"),
               ("f_calf", r"Females Calves 0-1 [\d.]+ [\d.]+ \d+ ([\d.]+)"), ("heifer", r"Heiters 1-4 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)"),
               ("cow", r"Cows >4 [\d.]+ [\d.]+ [\d.]+ ([\d.]+)")]:
    shares[k] = num(grab(pat, t, "bk share " + k)[1]) / 100
t = pdf(BK, 141)
m = grab(r"All breeds Male (\d+) \d+ (\d+) \d+ \d+ \d+ Castrate (\d+) \d+ (\d+) \d+ \d+ \d+ Female (\d+) \d+ (\d+) \d+ \d+ \d+ Mean price (\d+) (\d+) (\d+)", t, "bk prices")
pr = dict(imm_m=num(m[1]), mat_m=num(m[2]), imm_c=num(m[3]), mat_c=num(m[4]), imm_f=num(m[5]), mat_f=num(m[6]), mean_imm=num(m[7]), mean_mat=num(m[8]), mean_all=num(m[9]))
rec("bekure_T9_6_prices", m[0], "bekure_1991_maasai_herding", "printed p121 Table 9.6", m[0])
herd_val = (shares["m_calf"] * pr["imm_m"] + (shares["m_young"] + shares["m_imm"]) * pr["imm_c"] + shares["m_mat"] * pr["mat_c"]
            + shares["bull"] * pr["mat_m"] + (shares["f_calf"] + shares["heifer"]) * pr["imm_f"] + shares["cow"] * pr["mat_f"]) / sum(shares.values())
cap_all = rec("bekure_herdavg_over_mean_market_price", round(herd_val / pr["mean_all"], 3), "derived", "T7.1 x T9.6", "herd-average value / mean price of all cattle traded at Emali")
cap_mat = rec("bekure_herdavg_over_mean_mature_price", round(herd_val / pr["mean_mat"], 3), "derived", "T7.1 x T9.6", "herd-average value / mean price of mature cattle traded (cows at cull-cow price: lower bound)")
camel_ratio = [r for r in csv.DictReader(open(H / "camel_herd_value_ratio.csv")) if r["county"] == "Total"][0]
cam_cap = rec("camel_herdavg_over_mature_male", float(camel_ratio["herd_avg_to_mature_male"]), "kuria_2016_camel_cost_revenue+thiakunu_2024_camel_herd_structure", "camel_herd_value_ratio.csv", "Kuria 2016 T1 class prices x Thiakunu 2024 T3 class shares")

sa = {int(r["year"]): r for r in csv.DictReader(open(H / "knbs_sa2013_producer_meat_milk_prices.csv"))}
beef09 = float(sa[2009]["beef_3rd_grade_ksh_kg"]); beef08 = float(sa[2008]["beef_3rd_grade_ksh_kg"])
carc_impl = rec("implied_carcass_kg_2009", round(P09["cattle"] / beef09, 0), "derived", "Behnke T2 / SA2013 T64", "Behnke 2009 cattle price / KNBS beef 3rd-grade producer price 2009")
fao_carc = [fao[("Meat of cattle with the bone, fresh or chilled", "Yield/Carcass Weight", y)] for y in range(2019, 2024)]
rec("fao_cattle_carcass_kg_2019_23", fao_carc, "faostat_qcl_ken", "QCL", "kg/animal")
ch = {k: round(100 * (P09[k] / P08[k] - 1), 1) for k in P09}
rec("behnke_T2_change_2008_2009_pct", ch, "derived", "p19 Table 2", "2009 vs 2008, a drought year")
rec("beef_price_change_2008_2009_pct", round(100 * (beef09 / beef08 - 1), 1), "knbs_sa2013_t64", "Table 64", "KNBS beef producer price 2009 vs 2008")
nd = {r["item"]: [] for r in csv.DictReader(open(H / "ndma" / "ndma_county_price_summary.csv"))}
for r in csv.DictReader(open(H / "ndma" / "ndma_county_price_summary.csv")):
    if r["median_2021"]:
        nd[r["item"]].append(float(r["median_2021"]))
med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
ndm = {k: med(nd[k]) for k in ("cattle", "goat", "sheep", "camel")}
rec("ndma_2021_asal_median_prices", ndm, "derived_ndma_county_price_summary", "ndma_county_price_summary.csv", "median of county 2021 medians")
rec("ratio_sheep_goat", {"behnke2009": round(P09["sheep"] / P09["goat"], 3), "ndma2021": round(ndm["sheep"] / ndm["goat"], 3)}, "derived", "", "")
rec("ratio_camel_cattle", {"behnke2009": round(P09["camel"] / P09["cattle"], 3), "ndma2021": round(ndm["camel"] / ndm["cattle"], 3)}, "derived", "", "")
farm = [r for r in csv.DictReader(open(H / "knbs_farm_prices.csv")) if r["commodity"].startswith("beef") and r["year"] == "2021" and r["is_preferred"] == "1"]
beef21 = float(farm[0]["value"]) / 100
idx = rec("beef_index_2009_2021", round(beef21 / beef09, 3), "derived", "ES T7.4 / SA2013 T64", "as used by build_valuation_matrix.R")
rec("behnke2009_indexed_vs_ndma2021", {k: round(P09[k] * idx / ndm[k], 2) for k in ndm}, "derived", "", "Behnke 2009 x beef index / NDMA 2021 ASAL median")

# ---------------------------------------------------------------------------------------------------------
# 7. National gate: zone coefficients x herd vs official national milk (2021)
# ---------------------------------------------------------------------------------------------------------
kp = subprocess.run(["duckdb", "-csv", "-noheader", "-c",
                     f"with k as (select * from read_csv_auto('{H / 'kphc2019_livestock_county.csv'}')), "
                     f"z as (select county, zone from read_csv_auto('{H / 'county_zone_map.csv'}')) "
                     "select z.zone, k.species, sum(head) from k join z using(county) group by all"],
                    capture_output=True, text=True, check=True).stdout
K = {(a, b): float(c) for a, b, c in csv.reader(kp.splitlines())}
zn = {"arid": "arid", "semi-arid": "semi-arid", "highland": "highland-high-potential"}
nond = {z: K[(zn[z], "indigenous_cattle")] + K[(zn[z], "exotic_cattle_beef")] for z in zn}
tot_nd = sum(nond.values())
nd21 = {z: (cattle21 - dairy21) * nond[z] / tot_nd for z in zn}      # NAPR non-dairy herd, KPHC zone shares


def nat(dairy_c, semi_c, arid_c):
    return (dairy21 * dairy_c + nd21["arid"] * arid_c + (nd21["semi-arid"] + nd21["highland"]) * semi_c) / 1e6


gate_beh = rec("gate_cattle_milk_behnke_ML", round(nat(bh, bs, ba), 0), "derived", "", "NAPR 2021 dairy x900 + non-dairy (KPHC zone shares) x zone coef; highland zebu on semi-arid")
gate_rec = rec("gate_cattle_milk_recommended_ML", round(nat(800, 100, 55), 0), "derived", "", "same with recommended 800/100/55")
rec("gate_official_milk_ML", milk21_ML, "knbs_napr_2024", "", "NAPR 2021 = FAOSTAT")
cam21 = fao[("Camels", "Stocks", 2021)]
rec("gate_camel_milk_ratio_to_fao", {"behnke186": round(cam21 * bc / (fao_camel * cam21), 2), "rec180": round(180 / fao_camel, 2)}, "derived", "", "")

with open(H / "behnke_audit_numbers.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "value", "source_id", "page", "quote"]); w.writeheader(); w.writerows(N)

# ---------------------------------------------------------------------------------------------------------
# 8. Audit table
# ---------------------------------------------------------------------------------------------------------
A = []


def row(**k):
    A.append(k)


row(coefficient="cattle_milk_highland_dairy_L_per_head", behnke_value=bh, behnke_page="p15; p42 Annex II",
    primary_source_id="ngigi_2005_smallholder_dairy",
    primary_value_as_reported=f"milk harvest {ng_harv} L/household/day; dairy herd {ng_tot} head of which {ng_cows} cows",
    primary_page_table="printed p59 (PDF p63) Table 6",
    verbatim_quote="Size and structure of dairy herd (head)* ... Cows 1.86(2.82) ... Total 3.58(4.96) Milk harvest lts/day* 8.83 (5.30) Milk consumption lts/day* 1.84 (1.30) Milk marketed lts/day* 6.61 (3.60)",
    verdict="CONFIRMED (arithmetic) with mislabelled units",
    corrected_value=ng_l_head_hu,
    independent_evidence_ids="mold_2010_dairy_master_plan; knbs_napr_2024; faostat_qcl_ken",
    recommended_default=800, range_low=650, range_high=950,
    notes=(f"1,733 does not appear in Ngigi: it is 8.83 L/HOUSEHOLD/day x365 / 1.86 cows = {ng_l_cow} L per cow (dry cows included); "
           f"x 52 % (=1.86/3.58) = {ng_l_head} L/head. Behnke Annex II labels 8.83 as 'litres/day' per cow (it is per household). "
           f"'Milk harvest' includes milk not consumed or sold; human use (1.84+6.61) gives {ng_l_head_hu}. Annex II Kiambu 2,515 L/cow is "
           f"a transcription error: Ngigi Table 18 prints {ng_kiambu} (not used in the coefficient). Independent: Dairy Master Plan 2010 "
           f"T24 = {dmp['dairy']['per_head']} L/head of dairy herd (45 % lactating x 1,800 L); official 2021 milk / NAPR dairy herd = "
           f"{off_per_dairy} (upper bound, all cattle milk) or {off_dairy80} at DMP's 80 % dairy share. Coefficient is per head of a DAIRY "
           "household herd (SDP 1999-2000), consistent with engine use on the NAPR dairy herd only."))
row(coefficient="cattle_milk_semi_arid_L_per_head", behnke_value=bs, behnke_page="p15; p43 Annex II", primary_source_id="rege_2001_zebu_cattle_kenya",
    primary_value_as_reported=f"extracted lactation yield kg {lx}; annual extracted kg {ax}; mature females % {mf}; breeding efficiency % {be}",
    primary_page_table="printed p34 Table 8; p36 Table 9 (PDF p46, p48)",
    verbatim_quote="Lactation milk yields Extracted kg 464.52 410.40 276.74 362.85 ... Annual milk yields' Extracted kg 380.07 298.99 181.61 316.40",
    verdict="CONFIRMED (minor errors)", corrected_value=rege_head_L,
    independent_evidence_ids="bekure_1991_maasai_herding; mold_2010_dairy_master_plan; knbs_napr_2024",
    recommended_default=100, range_low=50, range_high=130,
    notes=(f"Yields are kg not L (3 % difference). Behnke's '% lactating' = mature females x Rege breeding efficiency, except Taita Taveta "
           f"where Behnke uses .66 against Rege's 49.15 % (untraceable). 108.67 = mean(lact%) 28.75 x rounded mean yield 378 (unrounded {product_of_means}); "
           f"the mean of site products is {mean_of_products}; formula uses 108. Rebuilt from Rege's own annual extracted yield x mature-female "
           f"share: {rege_head_L} L/head. Independent: Bekure 1991 Kajiado {bk_head} L/head (potential offtake; rich herds milk less); "
           f"DMP 2010 zebu {dmp['zebu']['per_head']} L/head national (20 % lactating x 250 L); official 2021 milk x 20 % / non-dairy herd = "
           f"{off_zebu20}. Rege sites are agro-pastoral, milk-oriented; 108 is the top of the range for a zone-wide coefficient."))
row(coefficient="cattle_milk_arid_L_per_head", behnke_value=ba, behnke_page="p15; p44 Annex II", primary_source_id="doss_2005_egc906_household_milk (working-paper version of mcpeak_2006_ajae, blocked)",
    primary_value_as_reported=f"Chalbi {ch_milk} L/hh/day, {ch_tlu} TLU; Dukana {du_milk} L/hh/day, {du_tlu} TLU (means)",
    primary_page_table="printed p28 Table 1; p10; fn 10, 12",
    verbatim_quote="Milk Production (liters per day) 5.21 4.41 3.71 2.19 Herd size in TLU 42.67 31.13 18.66 6.84",
    verdict="CONFIRMED (arithmetic) / WEAK (species basis)", corrected_value=mcp_59,
    independent_evidence_ids="mold_2010_dairy_master_plan; bekure_1991_maasai_herding",
    recommended_default=55, range_low=35, range_high=80,
    notes=(f"59 = mean of Chalbi {ch_tl:.1f} and Dukana {du_tl:.1f} L per TLU per year (milk for human consumption, fn 10), i.e. per TLU of ALL "
           f"species (1 TLU = 1 cattle = 0.7 camels = 10 shoats), not per head of cattle. Cattle gave only 5 % (Chalbi) / 26 % (Dukana) of "
           f"median household milk; a cattle-specific ratio from the same paper's medians is {mcp_cat} L per head of cattle (indicative). "
           f"McCabe 1987 (81 L) blocked; Behnke's annex arithmetic 12.72 % x 635 = {mc_check} checks. DMP 2010 zebu {dmp['zebu']['per_head']} L/head. "
           "1993-97 Gabra data include drought years. Annex VI formula uses 58."))
row(coefficient="camel_milk_L_per_head", behnke_value=bc, behnke_page="p16-17; p46 Annex III", primary_source_id="musinga_2008_camel_milk_industry",
    primary_value_as_reported="not obtained (34 % lactating x 1.5 L/day x 365 = 547 L, per Behnke's annex)", primary_page_table="pp35 (per Behnke)",
    verbatim_quote="(Behnke p46) Isiolo, Kenya 34% of herd lactating 1.5 lts/day pp 35 547lts/lac/yr 18,598 measured Musinga et al. 2008",
    verdict="WEAK (primary not found; arithmetic checks)", corrected_value="",
    independent_evidence_ids="thiakunu_2024_camel_herd_structure; faostat_qcl_ken; mold_2010_dairy_master_plan",
    recommended_default=180, range_low=100, range_high=250,
    notes=(f"Arithmetic 0.34 x 547 = 186 checks. Primary unobtainable (ebpdn link dead; Wayback holds only a 301). Behnke Annex III Kenyan "
           f"rows average {camel_k_mean} L/head (range {min(camel_k.values()):.0f}-{max(camel_k.values()):.0f}). Thiakunu 2024: milking camels "
           f"{tk_pct[0]:.0f} % of herd Isiolo, {tk_pct[1]:.0f} % Marsabit (Musinga's 34 % is high); banded herd yields imply ~{tk_is:.0f} L/head "
           f"Isiolo and <{tk_ma:.0f} Marsabit (indicative). FAOSTAT 2021 implies {fao_camel} L/head (flag not in snapshot); DMP 2010 "
           f"{dmp['camel']['per_head']} L/head on a 1.13 M camel stock that is a third of the census. Engine national camel milk at 186 = "
           f"{round(bc / fao_camel, 2)}x FAOSTAT."))
row(coefficient="camel_milk_L_per_head_alt", behnke_value=241, behnke_page="p16; p46", primary_source_id="mccabe_1987_drought_recovery",
    primary_value_as_reported="not obtained (blocked)", primary_page_table="", verbatim_quote="(Behnke p46) Turkana Pastoral 22 1095 24,090 McCabe 1987",
    verdict="WEAK (primary blocked; arithmetic checks)", corrected_value="", independent_evidence_ids="faostat_qcl_ken",
    recommended_default="", range_low="", range_high="", notes="22 % x 1,095 = 240.9 checks. Upper end of Kenyan evidence; use as range ceiling only.")
row(coefficient="cattle_offtake_asal_pct", behnke_value=b_asal, behnke_page="p18", primary_source_id="mcpeak_2012_risk_social_change",
    primary_value_as_reported="not obtained (paywalled book)", primary_page_table="", verbatim_quote="(Behnke p18) we will in this report use for ASAL cattle an offtake estimate of 15% based on recent research (McPeak et al. 2011 in press)",
    verdict="WEAK (primary paywalled; plausible upper-middle)", corrected_value="",
    independent_evidence_ids="bekure_1991_maasai_herding; faostat_qcl_ken; rege_2001_zebu_cattle_kenya; kuria_2016_camel_cost_revenue",
    recommended_default=12, range_low=7, range_high=18,
    notes=(f"Bekure Kajiado 1981-83: net voluntary cattle offtake {bk_net_cattle} % (Olkarkar poor/med/rich, Mbirikani drought poor/med/rich); "
           f"long-term simulated sales offtake 12 % poor/medium, 5 % rich herds (Table 10.7). FAO/NAPR national cattle slaughter / stock "
           f"2019-23 = {slaughter['cattle']} % (includes imported animals, excludes live exports). Rege 2001 offtake / herd {rege_offtake} "
           "(period unstated). Kuria 2016 quotes McPeak & Little 2006 at 4 % for pastoral livestock in general (secondary). Behnke cites "
           "Fratkin 8-26 % and McCabe 3.6-12.2 % (not verified). Behnke's 15 % combined with 7.9 % highland gives 12.8 % national, above "
           "the 2020-23 official slaughter ratio."))
row(coefficient="cattle_offtake_highland_net_pct", behnke_value=b_hl, behnke_page="p18", primary_source_id="bebe_2008_dairy_replacements",
    primary_value_as_reported="7.9 not present in the cited paper", primary_page_table="Table 2",
    verbatim_quote="Selling ... Heifers 0.07 0.09 0.15 Cows 0.08 0.11 0.14 Buying ... Heifers 0.05 0.07 0.12 Cows 0.02 0.04 0.09",
    verdict="NOT TRACEABLE (WEAK)", corrected_value="",
    independent_evidence_ids="faostat_qcl_ken", recommended_default=8, range_low=5, range_high=12,
    notes=(f"Behnke cites 'Bebe n.d.' = LRRD 20(2) 2008 (URL in Behnke's reference list). The string 7.9 does not occur in it. Its Table 2 "
           f"gives female net sales (sell - buy, weighted by class share) of {bebe_fem} of the herd for free / semi-zero / zero grazing; male "
           "exits are not reported, so a net rate of ~4 % (females) + male disposals is consistent with ~8 % but 7.9 is not derivable. Bebe et "
           "al. 2003 (LPS 82:211) may hold it: paywalled."))
row(coefficient="camel_offtake_pct", behnke_value=b_cam_off, behnke_page="p19", primary_source_id="agriconsortium_2003_livestock_marketing",
    primary_value_as_reported="not obtained (not found online)", primary_page_table="",
    verbatim_quote="(Behnke p19) Agriconsortium (2003) estimated an offtake of .9 million head of camels in 2003, or an annual offtake rate of 1.7% per annum",
    verdict="ERROR (internally inconsistent) / WEAK", corrected_value="",
    independent_evidence_ids="faostat_qcl_ken; kuria_2016_camel_cost_revenue", recommended_default=4, range_low=2, range_high=8,
    notes=(f"0.9 M head of offtake at 1.7 % implies {cam_implied_pop} M camels; Kenya had ~1-3 M. The sentence is garbled (0.9 M is probably "
           f"the stock), so 1.7 % cannot be checked against its own source. The ENGINE does not use 1.7 %: it uses mean(5.1, 7.5) = 6.3 % "
           f"(McCabe Turkana drought cycle; primary blocked). FAO/NAPR camel slaughter / stock 2019-23 = {slaughter['camel']} % (domestic "
           "slaughter only; live exports to Somalia/Gulf not counted). Kuria 2016: ~15 % in commercialised Isiolo 2014 (upper bound)."))
row(coefficient="goat_offtake_pct", behnke_value=b_goat, behnke_page="p20", primary_source_id="agriconsortium_2003_livestock_marketing",
    primary_value_as_reported="not obtained", primary_page_table="", verbatim_quote="(Behnke p20) at an offtake rate 13.2%/year for sheep and 13.7%/year for goats ... Agriconsortium does not provide evidence for its offtake estimates",
    verdict="WEAK (primary not found; independent higher)", corrected_value="",
    independent_evidence_ids="faostat_qcl_ken; bekure_1991_maasai_herding", recommended_default=16, range_low=10, range_high=20,
    notes=(f"FAO/NAPR goat slaughter / stock 2019-23 = {slaughter['goat']} %. Bekure Kajiado net voluntary smallstock offtake {bk_net_ss} %. "
           f"Behnke's 4.2 M shoat offtake at ~13.5 % implies {shoat_implied} M shoats in 2003 (FAO-era stocks ~20-22 M; consistent). "
           "13.7 % is conservative against the official slaughter ratio."))
row(coefficient="sheep_offtake_pct", behnke_value=b_sheep, behnke_page="p20", primary_source_id="agriconsortium_2003_livestock_marketing",
    primary_value_as_reported="not obtained", primary_page_table="", verbatim_quote="(Behnke p20) 13.2%/year for sheep",
    verdict="WEAK (primary not found; independent agrees)", corrected_value="", independent_evidence_ids="faostat_qcl_ken; bekure_1991_maasai_herding",
    recommended_default=14, range_low=10, range_high=18, notes=f"FAO/NAPR sheep slaughter / stock 2019-23 = {slaughter['sheep']} %.")
row(coefficient="capital_value_share_of_sale_price_pct", behnke_value=b_cap, behnke_page="p24", primary_source_id="none (Behnke assumption)",
    primary_value_as_reported="no source cited", primary_page_table="",
    verbatim_quote="We have no data on the relationship between the average producer prices that owners receive for livestock when they sell them relative to the average value of the animals that remain behind in their herds. For the purposes of this calculation, we have assumed that the mean value of livestock as capital is 75% of their mean sale value.",
    verdict="WEAK (assumption) / CONFIRMED by independent check for cattle", corrected_value="",
    independent_evidence_ids="bekure_1991_maasai_herding; kuria_2016_camel_cost_revenue; thiakunu_2024_camel_herd_structure",
    recommended_default=75, range_low=65, range_high=85,
    notes=(f"Cattle, Kajiado 1981-84: herd-average value (Table 7.1 structure x Table 9.6 class prices) / mean price of all cattle traded = "
           f"{cap_all}; / mean price of mature cattle = {cap_mat} (cows at cull-cow price, so both are lower bounds). Behnke's NLIS price excludes "
           f"immature animals, so the {cap_mat}-{cap_all} bracket contains 0.75. Camels: herd average = {cam_cap} x mature-male price "
           "(Kuria x Thiakunu), so 0.75 would understate camel stock value; the engine already replaces it for camels."))
for sp in ("cattle", "goat", "sheep", "camel"):
    row(coefficient=f"live_sale_price_2009_{sp}_KSh", behnke_value=P09[sp], behnke_page="p19 Table 2", primary_source_id="mold_nlis_2009_prices",
        primary_value_as_reported="not obtained (NLIS/MoLD series not published online)", primary_page_table="",
        verbatim_quote="Source: National Livestock Information System, Ministry of Livestock Development. Notes: Estimated average sale prices exclude dairy cows and immature animals.",
        verdict="WEAK (primary not found)", corrected_value="",
        independent_evidence_ids="knbs_sa2013_t64; ndma_county_bulletins_2019_2021; faostat_qcl_ken",
        recommended_default="", range_low="", range_high="",
        notes=(f"2008->2009 change {ch[sp]} % in a drought year (KNBS beef producer price +{round(100 * (beef09 / beef08 - 1), 1)} %). "
               + (f"Cattle: 24,057 / KNBS beef 3rd grade 2009 {beef09} KSh/kg = {carc_impl:.0f} kg carcass, vs FAO {fao_carc[0]:.0f}-{fao_carc[-1]:.0f} kg: "
                  "a terminal-market slaughter animal, above an average herd animal. " if sp == "cattle" else "")
               + (f"Camel 2009 jump +{ch['camel']} % is implausible in the 2009 drought; camel/cattle ratio 1.60 vs NDMA 2021 ASAL {round(ndm['camel'] / ndm['cattle'], 2)}. " if sp == "camel" else "")
               + (f"Sheep/goat ratio 0.825 vs NDMA 2021 ASAL {round(ndm['sheep'] / ndm['goat'], 3)}. " if sp == "sheep" else "")
               + f"Engine indexes this by KNBS beef price ({idx}x) for highland counties: result is {round(P09[sp] * idx / ndm[sp], 2)}x the NDMA 2021 ASAL median."))
row(coefficient="goat_milk_asal_L_per_head (prior audit)", behnke_value=51.2, behnke_page="p17; p47 Annex IV", primary_source_id="field_1985_rendille_smallstock",
    primary_value_as_reported="35.1 ml/adult female/day", primary_page_table="Table 3", verbatim_quote="see goat_milk_evidence.md",
    verdict="ERROR (10x)", corrected_value=5.12, independent_evidence_ids="faostat_qcl_ken", recommended_default=6, range_low=3, range_high=15,
    notes="Already corrected in the engine (field1985_smallstock_milk.csv). Listed for completeness.")

cols = ["coefficient", "behnke_value", "behnke_page", "primary_source_id", "primary_value_as_reported", "primary_page_table", "verbatim_quote",
        "verdict", "corrected_value", "independent_evidence_ids", "recommended_default", "range_low", "range_high", "notes"]
with open(H / "behnke_audit.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(A)

# ---------------------------------------------------------------------------------------------------------
# 9. Source ledger
# ---------------------------------------------------------------------------------------------------------
def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


S = [
    ("behnke_2011_livestock_kenya", "Behnke R. & Muthami D. 2011. The contribution of livestock to the Kenyan economy. IGAD LPI Working Paper 03-11. IGAD Livestock Policy Initiative.", "https://cgspace.cgiar.org/items/0a642a3f-f5d3-4b44-be69-d96983bb584d", "", C / "behnke_2011_livestock_kenya.pdf", "cached", "15-20, 24, 42-47", "coefficients as printed", "copy of cache/Behnke_Muthami_2011.pdf"),
    ("ngigi_2005_smallholder_dairy", "Ngigi M. 2005. The case of smallholder dairying in Eastern Africa. EPTD Discussion Paper 131. IFPRI, Washington DC.", "http://web.archive.org/web/2010id_/http://www.ifpri.org/sites/default/files/publications/eptdp131.pdf", "", C / "ngigi_2005_smallholder_dairy.pdf", "cached", "printed 59 (Table 6), 70 (Table 18)", "highland 900 L/head", "AgEconSearch copy (ageconsearch.umn.edu/record/59246) behind a WAF challenge; IFPRI original via Wayback"),
    ("rege_2001_zebu_cattle_kenya", "Rege J.E.O., Kahi A.K., Okomo-Adhiambo M., Mwacharo J., Hanotte O. 2001. Zebu cattle of Kenya: uses, performance, farmer preferences, measures of genetic diversity and options for improved use. Animal Genetic Resources Research 1. ILRI, Nairobi.", "https://cgspace.cgiar.org/bitstreams/67160718-d56f-45f2-88ad-9cd688236f72/download", "", C / "rege_2001_zebu_cattle_kenya.pdf", "cached", "printed 34-37 (Tables 8, 9)", "semi-arid 108.67 L/head; offtake", "hdl 10568/4196"),
    ("doss_2005_egc906_household_milk", "Doss C.R. & McPeak J.G. 2005. Are household production decisions cooperative? Evidence on pastoral migration and milk sales from northern Kenya. Yale Economic Growth Center Discussion Paper 906.", "http://web.archive.org/web/2015id_/http://ageconsearch.umn.edu/bitstream/28460/1/dp050906.pdf", "", C / "doss_2005_egc906_household_milk.pdf", "cached", "printed 10, 28 (Table 1), 39 (fn 10, 12)", "arid 59 L/head", "working-paper version of the AJAE 2006 article Behnke cites as 'McPeak and Doss 2004'; same data set"),
    ("mcpeak_2006_ajae", "McPeak J. & Doss C. 2006. Are household production decisions cooperative? Evidence on pastoral migration and milk sales from northern Kenya. American Journal of Agricultural Economics 88(3): 525-541.", "https://ideas.repec.org/a/oup/ajagec/v88y2006i3p525-541.html", "10.1111/j.1467-8276.2006.00877.x", "", "blocked", "", "arid 59 L/head", "publisher paywall; surface.syr.edu returned an HTML page, not the PDF. Used doss_2005_egc906_household_milk instead"),
    ("mccabe_1987_drought_recovery", "McCabe J.T. 1987. Drought and recovery: livestock dynamics among the Ngisonyoka Turkana of Kenya. Human Ecology 15(4): 371-389.", "https://link.springer.com/article/10.1007/BF00887997", "10.1007/BF00887997", "", "blocked", "", "arid alt 81; camel alt 241; offtake ranges", "Springer 'Client Challenge' bot wall on article and PDF URLs. Only Behnke's annex arithmetic checked"),
    ("musinga_2008_camel_milk_industry", "Musinga M., Kimenye D. & Kivolonzi P. 2008. The camel milk industry in Kenya. Resource Mobilization Center / SNV, Nairobi.", "http://www.ebpdn.org/download/download.php?table=resources&id=2337", "", "", "not_found", "", "camel 186 L/head", "URL dead; Wayback CDX holds only a 301 redirect; no other copy found"),
    ("mcpeak_2012_risk_social_change", "McPeak J.G., Little P.D. & Doss C.R. 2012. Risk and Social Change in an African Rural Economy: Livelihoods in Pastoralist Communities. Routledge.", "https://www.routledge.com/9780415615983", "", "", "paywalled", "", "ASAL cattle offtake 15 %", "book; no open copy"),
    ("bebe_2008_dairy_replacements", "Bebe B.O. 2008. Assessing potential for producing dairy replacements under increasing intensification of smallholder dairy systems in the Kenya highlands. Livestock Research for Rural Development 20(2) #24.", "http://www.lrrd.org/lrrd20/2/bebe20024.htm", "", C / "bebe_2008_dairy_replacements.html", "cached", "Table 2", "highland offtake 7.9 %", "the URL Behnke gives for 'Bebe n.d.'; 7.9 not present"),
    ("bebe_2003_cattle_population_dynamics", "Bebe B.O., Udo H.M.J., Rowlands G.J. & Thorpe W. 2003. Smallholder dairy systems in the Kenya highlands: cattle population dynamics under increasing intensification. Livestock Production Science 82: 211-221.", "https://doi.org/10.1016/S0301-6226(03)00013-7", "10.1016/S0301-6226(03)00013-7", "", "paywalled", "", "highland offtake 7.9 % (possible true source)", "Elsevier; CGSpace record 10568/1574 has no bitstream"),
    ("agriconsortium_2003_livestock_marketing", "Agriconsortium 2003. Livestock and Livestock Products Production and Marketing System in Kenya: Final Report. European Commission, Nairobi.", "", "", "", "not_found", "", "camel 1.7 %, goat 13.7 %, sheep 13.2 % offtake", "no online copy found"),
    ("mold_nlis_2009_prices", "Ministry of Livestock Development, National Livestock Information System: national average livestock sale prices 2004-2010 (as reproduced in Behnke & Muthami 2011 Table 2).", "", "", "", "not_found", "", "2009 sale prices", "not published online; KNBS Statistical Abstracts 2010-2012 on disk are image-only scans and SA2013 has no live-animal price table"),
    ("reliefweb_alrmp_2009_bulletins", "ALRMP district drought monthly bulletins, Nov-Dec 2009 (Garissa, Moyale, Meru North, Lamu) on ReliefWeb.", "https://reliefweb.int/report/kenya/garissa-district-drought-monthly-bulletin-november-2009", "", "", "blocked", "", "2009 district live-animal prices", "ReliefWeb returns 403 to scripted and WebFetch requests; API requires an approved appname. No numbers used"),
    ("bekure_1991_maasai_herding", "Bekure S., de Leeuw P.N., Grandin B.E. & Neate P.J.H. (eds) 1991. Maasai herding: an analysis of the livestock production system of Maasai pastoralists in eastern Kajiado District, Kenya. ILCA Systems Study 4. ILCA, Addis Ababa.", "https://cgspace.cgiar.org/bitstreams/24e540d3-7cd9-41ab-8c7b-c4782d2fbfec/download", "", C / "bekure_1991_maasai_herding.pdf", "cached", "printed 83, 89, 92, 108-109, 121, 135", "semi-arid milk; offtake; capital share", "hdl 10568/4202"),
    ("mold_2010_dairy_master_plan", "Republic of Kenya, Ministry of Livestock Development 2010. Kenya National Dairy Master Plan, Vol. I: Situational analysis.", "https://kilimo.go.ke/wp-content/uploads/2024/10/DMP-VOL-I-SITUATIONAL-ANALYSIS.pdf", "", C / "mold_2010_dairy_master_plan.pdf", "cached", "printed 8 (Table 2), 74-75 (Table 24)", "dairy, zebu, camel milk per head", ""),
    ("thiakunu_2024_camel_herd_structure", "Thiakunu F.K., Njehia B.K., Nguhiu P.N. & Arimi J.M. 2024. Camel herd structure and performance in Isiolo and Marsabit Counties, Kenya. Journal of Agricultural Science 16(1): 75-89.", "https://ir-library.ku.ac.ke/bitstreams/9e28ccf7-3b89-4a8b-a37a-2bb30ef051e8/download", "10.5539/jas.v16n1p75", C / "thiakunu_2024_camel_herd_structure.pdf", "cached", "p1, p6 (Table 3), p10", "camel lactating share; herd yields; capital ratio", "copy of cache/thiakunu2024_jas_camel_herd_structure.pdf"),
    ("kuria_2016_camel_cost_revenue", "Kuria S.G. et al. 2016. Cost of production, marketing and revenue generation from Somali camel breed in Isiolo and Marsabit counties of northern Kenya. Livestock Research for Rural Development 28(12) #229.", "https://lrrd.org/lrrd28/12/kuri28229.html", "", C / "kuria_2016_camel_cost_revenue.html", "cached", "Table 1; Discussion", "camel offtake; camel class prices", "copy of cache/kuria2016_lrrd28229.html"),
    ("field_1985_rendille_smallstock", "Field C.R. 1985. The importance to Rendille subsistence pastoralists of sheep and goats in northern Kenya. In Wilson R.T. & Bourzat D. (eds) Small Ruminants in African Agriculture. ILCA, Addis Ababa.", "https://www.fao.org/4/x5464b/x5464b12.htm", "", C / "field_1985_rendille_smallstock.html", "cached", "Table 3", "goat milk (prior audit)", "copy of cache/field1985_fao_x5464b12.htm"),
    ("faostat_qcl_ken", "FAOSTAT Crops and livestock products (QCL), Kenya, livestock items 2019-2023 (repo snapshot).", "https://www.fao.org/faostat/en/#data/QCL", "", KE / "_sources" / "valuation_snapshots" / "fao_qcl_KEN_livestock.csv", "cached", "", "national milk, slaughter and stock ratios", "snapshot built elsewhere in repo; flags not included. 2021 cattle milk animals = NAPR dairy herd exactly"),
    ("derived_knbs_napr_national_tables", "Derived: KNBS NAPR national livestock tables extracted to a repo parquet (derived from knbs_napr_2024 / knbs_napr_2025).", "", "", KE / "knbs_napr_national_tables.parquet", "cached", "T6.1 and milk table, 2021", "official milk, dairy herd, cattle stock", "built by _sources/napr_build_national.py"),
    ("knbs_sa2013_t64", "KNBS Statistical Abstract 2013, Table 64: price to producers for meat and whole milk 2003-2012.", "", "", ONEDRIVE_SA2013, "cached", "PDF p134 Table 64", "2009 beef producer price (price coherence, index)", "OneDrive copy; extracted to knbs_sa2013_producer_meat_milk_prices.csv"),
    ("derived_ndma_county_price_summary", "Derived: county median livestock prices extracted from NDMA bulletins 2019-2021 (derived from ndma_county_bulletins_2019_2021).", "https://www.ndma.go.ke", "", H / "ndma" / "ndma_county_price_summary.csv", "cached", "", "2021 ASAL price ratios", "built by ndma/ndma_extract_prices.py from cached bulletins"),
    ("kphc_2019_vol4_t224", "KNBS 2019 Kenya Population and Housing Census Vol. IV Table 2.24 (livestock by county), repo extract.", "", "", H / "kphc2019_livestock_county.csv", "cached", "Table 2.24", "zone shares of non-dairy cattle for national gate", "built by kphc2019_extract_table224.py"),
]
with open(H / "sources_behnke_audit.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status", "pages_used", "used_for", "notes"])
    for sid, cit, url, doi, lp, st, pg, use, note in S:
        rel = ""
        if lp:
            lp = Path(lp)
            try:
                rel = str(lp.relative_to(REPO))
            except ValueError:
                rel = str(lp)
        w.writerow([sid, cit, url, doi, ACCESSED, rel, sha(lp) if lp else "", st, pg, use, note])

print(f"rows={len(A)} sources={len(S)} numbers={len(N)}")
for n in N:
    if n["source_id"] == "derived" or n["id"].startswith("gate"):
        print(f"  {n['id']}: {n['value']}")
