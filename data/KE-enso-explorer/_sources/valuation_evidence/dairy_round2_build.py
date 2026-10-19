#!/usr/bin/env python3
"""Dairy round 2: in-milk cow, in-calf heifer, dairy herd average per head, dairy offtake price (2021 KES).

Offline. Reads only cache/ and existing evidence files. Every quoted figure is checked verbatim against its
cached source (the script exits if a quote is missing). Writes:
    dairy_round2_evidence.csv, dairy_round2_recommended.csv, sources_dairy_round2.csv

    /Users/pstewarda/miniforge3/bin/python dairy_round2_fetch.py    # network; caches sources
    /Users/pstewarda/miniforge3/bin/python dairy_round2_build.py    # offline
"""
import csv, hashlib, os, re, sys
import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
sys.path.insert(0, HERE)


def norm(s):
    return re.sub(r"\s+", " ", s.replace("­", "").replace("’", "'")).strip()


# ---------------------------------------------------------------------------------------------
# Deflators: KNBS CPI Kenya (Feb 2019 = 100); identical extraction and gates to livestock_gaps_build.py
# ---------------------------------------------------------------------------------------------
def annual_avgs(pdf, page0, caption, which=None):
    t = norm(fitz.open(os.path.join(C, pdf))[page0].get_text())
    assert caption in t, (pdf, caption)
    start = t.index(caption) if which is None else 0
    aa = [m.end() for m in re.finditer(r"Annual [Aa]verage", t[start:])]
    return [float(x) for x in re.findall(r"\d+\.\d+", t[start + aa[which or 0]:])[:5]]


def cpi_index():
    cpi21 = dict(zip(range(2016, 2021), annual_avgs("ES2021.pdf", 96, "Table 3.23: Consumer Price Indices Kenya, 2016-2020")))
    cpi22 = dict(zip(range(2017, 2022), annual_avgs("ES2022.pdf", 110, "Table 3.22: Consumer Price Indices Kenya")))
    cpi25 = dict(zip(range(2020, 2025), annual_avgs("ES2025.pdf", 128, "Table 3.22: Consumer Price Indices Kenya", 2)))
    for y in range(2017, 2021):
        assert abs(cpi21[y] - cpi22[y]) < 0.01, ("ES2021 vs ES2022", y)
    for y in (2020, 2021):
        assert abs(cpi22[y] - cpi25[y]) < 0.01, ("ES2022 vs ES2025", y)
    cpi = {**cpi21, **cpi22, **cpi25}
    assert cpi[2016] == 86.67 and cpi[2021] == 115.33, cpi
    return cpi


def cpi_factors():
    cpi = cpi_index()
    return {y: cpi[2021] / cpi[y] for y in cpi}


# ---------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------
import dairy_round2_text as T  # noqa: E402

ACCESSED = "2026-10-16"
REG = {}
with open(os.path.join(HERE, "source_registry.csv"), newline="") as f:
    for r in csv.DictReader(f):
        REG.setdefault(r["source_id"], r)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def need(sid, quote, page=None):
    if not T.has(sid, quote, page):
        sys.exit(f"QUOTE NOT FOUND in {sid} p{page}: {quote!r}")
    return quote


def fy_factor(F, y0):
    """Kenyan fiscal year y0/y0+1 (Jul-Jun): mean of the two calendar-year CPI factors."""
    return (F[y0] + F[y0 + 1]) / 2


F = cpi_factors()
CPI = cpi_index()
print("CPI factors to 2021:", {y: round(v, 4) for y, v in sorted(F.items())})


# ---------------------------------------------------------------------------------------------
# 1. Dated price observations (each quote checked verbatim in its cached source)
# ---------------------------------------------------------------------------------------------
EV = []


def ev(obs_id, date, county, cls, tier, basis, value, deflator, sid, page, quotes, use, note, low=None, high=None, dfl_label=""):
    for q in quotes:
        need(sid, q, page if page not in ("html", "") else None)
    v21 = round(value * deflator) if deflator else ""
    EV.append(dict(obs_id=obs_id, date=date, county=county, class_=cls, tier=tier, basis=basis, value=round(value),
                   value_low=low if low is not None else "", value_high=high if high is not None else "",
                   deflator=round(deflator, 4) if deflator else "", deflator_basis=dfl_label, value_2021=v21,
                   value_2021_low=round(low * deflator) if (low is not None and deflator) else "",
                   value_2021_high=round(high * deflator) if (high is not None and deflator) else "",
                   source_id=sid, page=page, quote=" | ".join(quotes), use=use, note=note))
    return v21


# --- county procurement and distribution schemes (official, dated) -------------------------
ev("busia_2021", "2021-03-29", "Busia", "in-calf heifer", "quality", "county procurement (Ward Development Fund)",
   2.6e6 / 26, F[2021], "kna_busia_malaba_heifers_2021", "html",
   ["March 29, 2021", "have received 26 in-calf heifers worth Sh2.6 million provided by the Ward Development Fund"],
   "central", "Sh2.6 million / 26 = 100,000 per in-calf heifer; Malaba Central ward, Teso North", dfl_label="CPI 2021")
ev("kisumu_2021", "2021-04-12", "Kisumu", "in-calf/in-milk dairy cow", "quality", "county procurement (ward development allocation)",
   6.75e6 / 45, F[2021], "kisumu_nyongo_more_dairy_cows", "html",
   ["Monday, 12 April 2021", "distribution of 45 dairy cows to small holder farmers over the weekend",
    "the Livestock directorate has spent Ksh 6.75M from the ward development allocation to purchase the dairy cows",
    "one of the distributed Friesian cows has already calved"],
   "central", "Ksh 6.75M / 45 = 150,000 per cow; FY2020/21 spend, published Apr 2021 (deflated as 2021)", dfl_label="CPI 2021")
ev("siaya_fy2019_20", "FY2019/20", "Siaya", "in-calf dairy cow", "quality", "county procurement (Auditor-General audit)",
   2448000 / 19, fy_factor(F, 2019), "oag_county_exec_2019_20_vol1", 381,
   ["an amount of Kshs.2,448,000 for supply and delivery of 19 dairy cows in calf to Yimbo East, Sigomere, North Ugenya ward during the year under review"],
   "central", "Kshs 2,448,000 / 19 = 128,842 per in-calf cow; section 809.4 of the Siaya County Executive audit (heading p377)",
   dfl_label="mean CPI factor 2019-2020 (fiscal year)")
ev("migori_fy2021_22", "2022-05-10", "Migori", "in-calf heifer", "quality", "county procurement (governor statement)",
   24e6 / 139, fy_factor(F, 2021), "kna_p69595", "html",
   ["KNA1 May 10, 2022", "Financial Year 2021/2022",
    "of 139 in-calf dairy heifers. 50 of the animals were funded by the County and the other 89 were funded through community projects. The Governor noted that the in-calf dairy animals have cost the County an amount of over Sh.24 million"],
   "central", "'over Sh.24 million' / 139 = at least 172,662 per in-calf heifer (a lower bound on the unit cost)",
   dfl_label="mean CPI factor 2021-2022 (fiscal year)")
ev("kisumu_2017", "2017-05", "Kisumu", "dairy cow", "quality", "county procurement (county records, Auditor-General query)",
   136900, F[2017], "citizen2019_kisumu_cow_purchase", "html",
   ["The county records reportedly show that each cow was bought at Ksh.136,900", "in May 2017"],
   "context", "27 cows bought FY2017/18; outside the 2019-2023 window, deflated with CPI 2017 for comparison", dfl_label="CPI 2017")
ev("kilifi_fy2018_19", "FY2018/19", "Kilifi", "in-calf heifer (+ semen)", "quality", "county procurement (Auditor-General audit)",
   18774460 / 81, fy_factor(F, 2018), "oag_county_exec_2018_19_vol1", 31,
   ["includes Kshs.18,774,460 for supply and delivery of eighty-one (81) in-calf heifers and 4,999 straws of bull semen"],
   "bound", "upper bound only: the contract includes 4,999 semen straws, cost not separable; heading 'County Executive of Kilifi' p27",
   dfl_label="mean CPI factor 2018-2019 (fiscal year)")
ev("kisumu_2022_ambiguous", "2022-02-17", "Kisumu", "dairy cow", "quality", "county distribution (press release)",
   16e6 / (37 + 18 + 12 + 38), F[2022], "kisumu_p10254", "html",
   ["Thursday, 17 February 2022",
    "Chemelil / Tamu Ward 37, Muhoroni/ Koru Ward 18, North Seme ward 12 with the latest batch of 38 cows distributed yesterday in South East Nyakach Ward at a cost of 16M"],
   "rejected", "ambiguous referent: 16M / 38 = 421,053 (implausible); 16M / 105 (all four wards this FY) = 152,381, consistent with Apr 2021. Not used.",
   dfl_label="CPI 2022")
ev("egm_2019", "2019-03-18", "Elgeyo Marakwet", "dairy heifer", "local", "county procurement (Equitable Development Act fund)",
   13e6 / (198 + 30 + 25 + 8), F[2019], "egm_dairy_cows_13m", "html",
   ["By Kevin March 18, 2019",
    "The dairy cows worth Ksh13 million purchased through the Equitable Development Act (EDA), have benefited farmers from Moiben Kuserwo in marakwet West Sub County who received 198 heifers, Sambirir in Marakwet East 30, Embobut 25 and Endo eight"],
   "central", "Ksh13 million / 261 heifers = 49,808; pregnancy status not stated", dfl_label="CPI 2019")
ev("egm_cidp_2018_22", "2018-2022 (plan)", "Elgeyo Marakwet", "dairy heifer", "local", "county budget line (CIDP 2018-22 ward project)",
   10e6 / 200, F[2020], "egm_toc512245982", "html", ["Purchaseh of dairy heifers 200 10,000,000 CG 2018-2022"],
   "context", "planned unit cost 50,000 (OCR-garbled HTML of the CIDP; Kapsowar ward); deflated at the plan mid-point 2020", dfl_label="CPI 2020 (plan mid-point)")
ev("egm_2023", "2023-11-09", "Elgeyo Marakwet", "dairy heifer/cow", "local", "county procurement (ward public-participation allocation)",
   6e6 / 120, F[2023], "fbmea_elgeyo_heifers", "html",
   ["Published November 9, 2023", "the County recently disbursed 120 heads of dairy cows to residents of Upper Sambirir Ward in Marakwet East",
    "who allocated Sh6 million towards the purchase of the cattle during a public participation forum"],
   "central", "Sh6 million / 120 = 50,000; secondary trade press (Food Business MEA)", dfl_label="CPI 2023")
ev("embu_2019", "2019-06-01", "Embu", "Friesian cow", "local", "ward scheme purchase (MCA, Ward Development Fund)",
   45000, F[2019], "std2019_wdf_500_dairy_cows", "html",
   ["By Joseph Muchiri | Jun. 1, 2019", "The first time MCA has already issued 18 Fresian cows to local women groups acquired at between Sh40,000 and Sh50,000"],
   "central", "Kirimari ward; 40,000-50,000, midpoint 45,000", low=40000, high=50000, dfl_label="CPI 2019")
ev("north_uyoma_2025", "2025-03-05", "Siaya", "dairy heifer", "local", "ward scheme purchase (ward development kitty)",
   10e6 / 190, None, "kna_north_uyoma_190_cows", "html",
   ["KNA3 March 5, 2025", "received 190 heifers funded by the area ward development kitty at a cost of Sh10 million"],
   "context", "52,632 nominal 2025; not deflated (no cached CPI for 2025); corroborates the ~50,000 local tier")
ev("migori_800_cumulative", "2022-08-18", "Migori", "grade dairy cattle", "local", "county programme (cumulative since 2014/15)",
   16e6 / 800, None, "star2022_migori_milk_shortage", "html",
   ["up to 800 grade dairy cattle have been distributed to farmers through this programme at a cost of more than Sh16 million"],
   "rejected", "20,000 per head is inconsistent with the same county's FY2021/22 172,662; cumulative, cost-shared and undated spending. Not used.")
ev("migori_2024_typo", "2024-06-15", "Migori", "in-calf heifers + Sahiwal bulls", "quality", "county distribution (press)",
   97e6 / 84, None, "kna_migori_highbreed_cattle", "html",
   ["KNA6 June 15, 2024", "received 84 high-breed cats from the devolved government worth over Sh97 million"],
   "rejected", "1.15 million per head is implausible (probable typo for Sh9.7 million); not used")

# --- farm-gate and breeder sales (news, dated) ----------------------------------------------
ev("nyeri_broker_2022", "2022-10-15", "Nyeri", "heifer (good quality)", "quality", "farm-gate purchase by a broker from farmers",
   135000, F[2022], "nation_maryanne_kinyua_broker", "html",
   ["Saturday, October 15, 2022",
    "Maryanne begins by identifying farmers willing to sell their heifers within Nyeri. She targets animals that go for between Sh120,000 and Sh150,000."],
   "central", "selected (good) animals; midpoint 135,000", low=120000, high=150000, dfl_label="CPI 2022")
ev("embu_breeder_2019_sale", "2019-11-27", "Embu", "heifer (breeder sale)", "quality", "farm-gate sale by a breeder-farmer",
   150000, F[2019], "std_njeru_calf_dairy", "html",
   ["Nov 27, 2019", "heifers to a farmer in Kirinyaga County and two in Nembure area of Embu County at Sh150,000 each"],
   "central", "realised sale price per heifer", dfl_label="CPI 2019")
ev("embu_breeder_2019_list", "2019-11-27", "Embu", "served heifer / mature cow", "quality", "breeder asking prices",
   140000, F[2019], "std_njeru_calf_dairy", "html",
   ["heifers go at between Sh130, 000 to Sh150, 000 depending on the pregnancy age but those that are mature costs between Sh180,000 to Sh200,000"],
   "context", "served heifers 130,000-150,000 (midpoint shown); mature cows 180,000-200,000", low=130000, high=150000, dfl_label="CPI 2019")
ev("kiambu_breeder_2024", "2024-07-24", "Kiambu", "cow, 6+ months pregnant / not pregnant", "quality", "breeder asking prices",
   150000, F[2024], "kna_kiambu_dairy_breeders", "html",
   ["KNA6 July 24, 2024", "A six- and above-month pregnant cows goes for Sh150,000 while one that", "s not pregnant sells at about Sh120,000"],
   "context", "pregnant 150,000 vs open 120,000 (ratio 0.80) - used only for the pregnant/open ratio", low=120000, high=150000, dfl_label="CPI 2024")
ev("machakos_elite_2021", "2021-05-18", "Machakos", "mature Friesian cow (show-winning herd)", "quality", "farmer statement",
   140000, F[2021], "weeffect_micro_insurance_dairy", "html",
   ["the cost of my mature cows", "ranges from Ksh 100,000 – 180,000/=", "the initial cost of my heifer was Ksh 70,000 /="],
   "context", "ASK show-winning herd: elite, not representative; heifer 70,000 is undated", low=100000, high=180000, dfl_label="CPI 2021")
ev("standard_2022_columnist", "2022-04-02", "national", "in-calf heifer, ~6 months pregnant", "quality", "vet columnist",
   100000, F[2022], "standard2022_heifers_kangethe", "html",
   ["An in-calf heifer at around six months of pregnancy can fetch between Sh100,000 to Sh250,000"],
   "bound", "reused from the previous round; lower end used as the previous high bound", low=100000, high=250000, dfl_label="CPI 2022")
ev("kitengela_2023_pastoral", "2023-11-07", "Kajiado", "heifer (pastoral/beef market)", "n/a", "livestock market spot check",
   70000, F[2023], "kna_livestock_prices_soar", "html",
   ["KNA6 November 7, 2023", "A heifer is retailing at between Sh 60,000-80,000 depending on their maturity and quality up from Sh 30,000-50,000"],
   "context", "post-drought restocking market, not dairy breed", low=60000, high=80000, dfl_label="CPI 2023")

# --- insurance and credit -------------------------------------------------------------------
ev("bd_ira_2024_illustration", "2025-09-02", "national", "high-yielding dairy cow", "quality", "insurance sum assured (illustrative)",
   150000, F[2024], "bd2025_ira_livestock_insurance", "html",
   ["Tuesday, September 02, 2025", "A high-yielding dairy cow valued at say Sh150,000 would be insured for that amount",
    "The dairy cattle farmers paid Sh156.17 million, giving them a cover worth Sh2.73 billion"],
   "context", "'say' = illustration, not data; IRA 2024 dairy cover total has no head count, so no per-head sum insured", dfl_label="CPI 2024")
ev("std_meru_2026_illustration", "2026-01-20", "Meru", "dairy animal", "quality", "insurance (illustrative)",
   200000, None, "std_meru_tharaka_dairy_insurance", "html",
   ["Jan 20, 2026", "If the value of an animal is Sh200, 000, you insure at four per cent of that"],
   "context", "illustration of a 4% premium; not a valuation")
ev("fpf_2024_pastoral_cow", "2024-03-06", "national (pastoral)", "cow (pastoral)", "n/a", "insurance workshop slide (IBLI/DRIVE)",
   75000, F[2024], "fpf_deep_dive_livestock_insurance", 15,
   ["Current cost of a cow in Kenya is around KES 75,000"], "context", "pastoral index-insurance context, not dairy", dfl_label="CPI 2024")
ev("juhudi_2013_loan", "2013-09-16", "national", "dairy cow (loan ceiling)", "local", "asset-finance loan ceiling",
   65000, None, "hwmia_juhudi_kilimo", "html",
   ["Sep 16, 2013", "Farmers can get a first loan of up to KSh 65,000 shillings (US$742) for a dairy cow."],
   "context", "2013, outside window; no cached 2013 CPI, not deflated")

# --- reused benchmarks -----------------------------------------------------------------------
ev("kdb_tool_heifer", "data year not stated (c. 2021-22)", "Nandi; Makueni", "in-calf heifer", "local", "KDB/KDPA P&L tool constant",
   60000, F[2021], "menjo2024_jagst_dairy_nandi_makueni", 10,
   ["Price per heifer 60,000.0 (0) 294 60,000.0 (0) 174 Price per bull calf 20,000.0 (0) 294 20,000.0 (0) 174"],
   "central", "reused; tool constant (SD 0), data year inferred from milk prices", dfl_label="treated as 2021")
ev("kdb_tool_bull_calf", "data year not stated (c. 2021-22)", "Nandi; Makueni", "bull calf", "n/a", "KDB/KDPA P&L tool constant",
   20000, F[2021], "menjo2024_jagst_dairy_nandi_makueni", 10,
   ["Price per heifer 60,000.0 (0) 294 60,000.0 (0) 174 Price per bull calf 20,000.0 (0) 294 20,000.0 (0) 174"],
   "central", "reused; calf class value", dfl_label="treated as 2021")


# ---------------------------------------------------------------------------------------------
# 2. KAMIS re-analysis (computed; summary rows enter the evidence table)
# ---------------------------------------------------------------------------------------------
import dairy_round2_kamis as K  # noqa: E402

KM = K.summarise(F, verbose="--quiet" not in sys.argv)
f21 = KM[("all", "2021", "Female")]
pf, pm, pc = KM[("pooled21", "Female")], KM[("pooled21", "Male")], KM[("pooled21", "Castrate")]
KAM = "kamis_livestock_2019_2025"


def kev(obs_id, cls, stat, v, n, note, use="central", date="2021-05..2023-12"):
    EV.append(dict(obs_id=obs_id, date=date, county="all KAMIS counties", class_=cls, tier="market",
                   basis=f"KAMIS primary-market wholesale per head, {stat}", value=round(v), value_low="", value_high="",
                   deflator="annual CPI", deflator_basis="CPI of each record's year", value_2021=round(v), value_2021_low="",
                   value_2021_high="", source_id=KAM, page="computed (dairy_round2_kamis.py)", quote=f"n={n}", use=use, note=note))


kev("kamis_female_p50", "dairy-breed female", "P50 2021-23 pooled", pf["p50"], pf["n"], "market dairy-breed female median: young stock and culls")
kev("kamis_female_p75", "dairy-breed female", "P75 2021-23 pooled", pf["p75"], pf["n"], "")
kev("kamis_female_p90", "dairy-breed female", "P90 2021-23 pooled", pf["p90"], pf["n"], "upper market tier; still below county procurement prices")
kev("kamis_female_p90_2021", "dairy-breed female", "P90 2021 nominal", f21["p90"], f21["n"], "2021 only (nominal = 2021 KES)", date="2021-05..2021-12")
kev("kamis_male_p50", "dairy-breed male", "P50 2021-23 pooled", pm["p50"], pm["n"], "growing males")
kev("kamis_male_p75", "dairy-breed male", "P75 2021-23 pooled", pm["p75"], pm["n"], "adult males (cross-check: castrate median)")
kev("kamis_castrate_p50", "dairy-breed castrate", "P50 2021-23 pooled", pc["p50"], pc["n"], "small n", use="context")

kd = K.load()
dd = kd[kd.classification.isin(K.DAIRY) & kd.year.isin(["2021", "2022", "2023"])].copy()
dd["p21"] = dd.p * dd.year.astype(int).map(F)
OFF = dict(n=len(dd), p25=dd.p21.quantile(.25), p50=dd.p21.median(), p75=dd.p21.quantile(.75))
kev("kamis_all_p50", "dairy-breed cattle, all sexes", "P50 2021-23 pooled", OFF["p50"], OFF["n"], "offtake (sale) price, central")
kev("kamis_all_p25", "dairy-breed cattle, all sexes", "P25 2021-23 pooled", OFF["p25"], OFF["n"], "offtake low")
kev("kamis_all_p75", "dairy-breed cattle, all sexes", "P75 2021-23 pooled", OFF["p75"], OFF["n"], "offtake high")
print("\nKAMIS offtake (all dairy-breed records 2021-23, 2021 KES):", {k: round(v) for k, v in OFF.items()})

# ---------------------------------------------------------------------------------------------
# 3. Herd structure (shares of dairy head)
# ---------------------------------------------------------------------------------------------
TIER2 = "moalf2020_tier2_dairy_inventory"
row = need(TIER2, "2021 634,221 283,646 94,486 164,863 368,311 969,835 606,562 118,770 241,689 589,698 357,234 223,424 53,071 90,753 221,429", 14)
nums = [int(x.replace(",", "")) for x in row.split()[1:]]
SYS = {s: dict(zip(["cows", "heifers", "adult_males", "growing_males", "calves"], nums[i * 5:(i + 1) * 5]))
       for i, s in enumerate(["intensive", "semi_intensive", "extensive"])}
need(TIER2, "Table 12: Proportions of cows giving birth and heifers pregnant", 19)
need(TIER2, "2020 0.77 0.2 0.62 0.2 0.62 0.2 2022 0.78 0.2 0.62 0.2 0.62 0.2", 20)   # the row printed '2022' follows 2020: read as 2021
HEIFER_PREG = 0.2
need(TIER2, "Inventory of GHG emissions from dairy cattle in Kenya 1995-2021 October 2020", 1)
need(TIER2, "From 2018 to 2021, herd structure was estimated using linear extrapolation of the trend from 2015-2017", 11)
nat = {c: sum(SYS[s][c] for s in SYS) for c in SYS["intensive"]}
NTOT = sum(nat.values())
assert NTOT == 5017992, NTOT   # Table 4 prints 5,017,991 (rounding)
need(TIER2, "2021 5,017,991", 11)
W_INT_COWS = SYS["intensive"]["cows"] / nat["cows"]
print("\nTier 2 2021 national head:", nat, "total", NTOT, "| intensive share of cows", round(W_INT_COWS, 4))

KU = "ku2014_herd_western_kenya"
need(KU, "Male calves 107 26.8 1.12 0.36 1 3 120 12.1 Female calves 132 33 1.14 0.37 1 3 150 15 Immature bulls 40 10 1.23 0.57 1 3 49 4.9 Heifers 1-2 yrs 148 37 1.15 0.46 1 4 169 17 Steers 6 1.5 1.13 0.52 1 2 8 0.8 Bulls 18 4.5 1.17 0.71 1 1 18 1.8 Lactating cows 291 72.6 1.24 0.50 1 3 362 36.4 Dry cows 106 26.7 1.12 0.33 1 2 119 12.0", 4)
HH = "ilri2024_herd_health_baseline_endline"
need(HH, "in Kakamega was 5.1 (S.D 3.7) with lacta", 5)
need(HH, "in Nyandarua the average herd size was 5.2 (SD 2.8) of which 44.24% were lacta", 5)
need(HH, "in Uasin Gishu the average herd size was 6.2 (SD 4.0) with 34.18% of them lacta", 5)

# shares: cows (all adult females), heifers, adult males, growing males, calves (head counts -> shares)
STRUCT = {
    "Tier2_2021_national": nat,
    "Tier2_2021_intensive": SYS["intensive"],
    "Tier2_2021_semi_intensive": SYS["semi_intensive"],
    "Tier2_2021_extensive": SYS["extensive"],
    # Wanjala & Njehia 2014 (survey Jul-Oct 2013, western Kenya, 995 animals): lactating+dry cows; heifers 1-2 y; bulls+steers; immature bulls; calves
    "Wanjala2014_western": dict(cows=362 + 119, heifers=169, adult_males=18 + 8, growing_males=49, calves=120 + 150),
    # Ngigi 2005 Table 6 (SDP, c. 2000): bulls 0.23, cows 1.86, heifers 0.96, male calves 0.22, heifer calves 0.30 (per farm)
    "Ngigi2005_SDP": dict(cows=1.86, heifers=0.96, adult_males=0.23, growing_males=0.0, calves=0.22 + 0.30),
}
for k_, v in STRUCT.items():
    s = sum(v.values())
    print(f"herd shares {k_:28s} " + " ".join(f"{c}={v[c] / s:.3f}" for c in v))
need("ngigi_2005_smallholder_dairy", "Bulls Cows Heifers Male calves Heifer calves Total 0.23(0.67) 1.86(2.82) 0.96(1.75) 0.22(0.66) 0.30(0.75) 3.58(4.96)", 63)

# ---------------------------------------------------------------------------------------------
# 4. Recommendation
# ---------------------------------------------------------------------------------------------
import statistics as st  # noqa: E402

E = {r["obs_id"]: r for r in EV}
QUALITY = ["busia_2021", "kisumu_2021", "siaya_fy2019_20", "migori_fy2021_22", "nyeri_broker_2022", "embu_breeder_2019_sale"]
LOCAL = ["egm_2019", "egm_2023", "embu_2019", "kdb_tool_heifer", "kamis_female_p90_2021"]
qv = sorted(E[i]["value_2021"] for i in QUALITY)
lv = sorted(E[i]["value_2021"] for i in LOCAL)
A = dict(c=st.median(qv), lo=min(qv), hi=max(qv))
B = dict(c=st.median(lv), lo=min(lv), hi=max(lv))
print("\nquality tier (2021 KES):", qv, {k: round(v) for k, v in A.items()})
print("local tier   (2021 KES):", lv, {k: round(v) for k, v in B.items()})
w = W_INT_COWS
COW = dict(c=w * A["c"] + (1 - w) * B["c"], lo=B["c"], hi=w * A["hi"] + (1 - w) * B["hi"])
print("in-milk cow, national mix (w = intensive share of cows %.4f):" % w, {k: round(v) for k, v in COW.items()})

OPEN_HEIFER = pf["p50"]        # KAMIS dairy-breed female median, 2021 KES (young stock)
ADULT_M = pm["p75"]            # KAMIS dairy-breed male P75 (cross-check castrate median)
GROW_M = pm["p50"]             # KAMIS dairy-breed male median
CALF = E["kdb_tool_bull_calf"]["value_2021"]
print(f"class values: open heifer {OPEN_HEIFER:,.0f}, adult male {ADULT_M:,.0f} (castrate median {pc['p50']:,.0f}), growing male {GROW_M:,.0f}, calf {CALF:,.0f}")


def herd_avg(cow, shares):
    s = sum(shares.values())
    vals = dict(cows=cow, heifers=HEIFER_PREG * cow + (1 - HEIFER_PREG) * OPEN_HEIFER,
                adult_males=ADULT_M, growing_males=GROW_M, calves=CALF)
    return sum(shares[c] / s * vals[c] for c in vals)


HERD = {}
for name, shares in STRUCT.items():
    HERD[name] = {k: herd_avg(COW[k], shares) for k in ("c", "lo", "hi")}
    print(f"herd average {name:28s} central {HERD[name]['c']:,.0f} low {HERD[name]['lo']:,.0f} high {HERD[name]['hi']:,.0f}")
H = dict(c=HERD["Tier2_2021_national"]["c"], lo=min(v["lo"] for v in HERD.values()), hi=max(v["hi"] for v in HERD.values()))
print("herd average recommended:", {k: round(v) for k, v in H.items()})


def r100(x):
    return int(round(x / 100.0) * 100)


SRC_PRICE = ";".join(dict.fromkeys(E[i]["source_id"] for i in QUALITY + LOCAL))
REC = [
    dict(species="cattle", system_zone="dairy, in-milk crossbred/exotic cow (per cow, national smallholder mix)",
         recommended_2021_kes=r100(COW["c"]), low=r100(COW["lo"]), high=r100(COW["hi"]),
         basis="replacement value of a productive dairy female, two-tier mix",
         rationale=(f"Evidence strength: moderate for the two tier levels, weak for the mix. Quality tier (certified/selected in-calf animals): median of six dated 2019-2022 "
                    f"transactions = {A['c']:,.0f} (range {A['lo']:,.0f}-{A['hi']:,.0f}): Busia Mar 2021 100,000; Kisumu Apr 2021 150,000; Siaya FY2019/20 128,842 (Auditor-General); "
                    f"Migori FY2021/22 >=172,662; Nyeri broker Oct 2022 120,000-150,000; Embu breeder Nov 2019 150,000; all CPI-deflated. Local tier (ward-scheme crossbreds, market P90): "
                    f"median {B['c']:,.0f} (range {B['lo']:,.0f}-{B['hi']:,.0f}): Elgeyo Marakwet 2019 49,808 and 2023 50,000; Embu 2019 Friesian cows 40,000-50,000; KDB P&L tool 60,000; "
                    f"KAMIS 2021 dairy-breed female P90 60,000. Mix weight = intensive (zero-grazing) share of national dairy cows, SDL Tier 2 inventory 2021 = {w:.3f} (an assumption: "
                    f"quality-grade share = zero-grazing share). Low = local tier only; high = weight x quality-tier max + rest x local-tier max."),
         source_ids=SRC_PRICE + ";" + TIER2 + ";knbs_es2021;ES2022;ES2025"),
    dict(species="cattle", system_zone="dairy, in-calf heifer (per head, national smallholder mix)",
         recommended_2021_kes=r100(COW["c"]), low=r100(COW["lo"]), high=r100(COW["hi"]),
         basis="replacement value of an in-calf heifer, two-tier mix",
         rationale=("Evidence strength: moderate. Four of the six quality-tier observations are explicitly in-calf heifers or in-calf cows (Busia, Siaya, Migori, Kisumu with a cow already calved); "
                    "the KDB tool and the ward schemes price heifers. Priced equal to the in-milk cow: a Kiambu breeder (Jul 2024) quotes 150,000 for a cow 6+ months pregnant vs 120,000 open, "
                    "and Ngigi 2005 budgets value cows above heifers, so cow = in-calf heifer is a compromise, not a measured equality."),
         source_ids=SRC_PRICE + ";kna_kiambu_dairy_breeders;ngigi_2005_smallholder_dairy;" + TIER2),
    dict(species="cattle", system_zone="dairy herd average (per dairy head, all classes, national)",
         recommended_2021_kes=r100(H["c"]), low=r100(H["lo"]), high=r100(H["hi"]),
         basis="herd-weighted stock value per dairy head",
         rationale=(f"Evidence strength: moderate (structure official; class values partly market proxies). Shares from SDL Tier 2 inventory 2021 national head counts: "
                    f"cows {nat['cows'] / NTOT:.3f}, heifers {nat['heifers'] / NTOT:.3f}, adult males {nat['adult_males'] / NTOT:.3f}, growing males {nat['growing_males'] / NTOT:.3f}, "
                    f"calves {nat['calves'] / NTOT:.3f} (2018-21 shares are extrapolated from 2015-17). Class values: cow {COW['c']:,.0f}; heifer = {HEIFER_PREG:.0%} pregnant (Tier 2 Table 12) x cow "
                    f"+ rest x KAMIS dairy-breed female median {OPEN_HEIFER:,.0f}; adult male = KAMIS dairy-breed male P75 {ADULT_M:,.0f} (castrate median {pc['p50']:,.0f}); growing male = KAMIS male "
                    f"median {GROW_M:,.0f}; calf = KDB-tool bull calf {CALF:,.0f}. Low/high = cow low/high and the min/max across Tier 2 systems, Wanjala & Njehia 2014 (western Kenya, 2013) "
                    f"and Ngigi 2005 structures."),
         source_ids=TIER2 + ";" + KU + ";ngigi_2005_smallholder_dairy;" + KAM + ";menjo2024_jagst_dairy_nandi_makueni;" + SRC_PRICE),
    dict(species="cattle", system_zone="dairy offtake (sale) price per head, primary market, all dairy-breed classes",
         recommended_2021_kes=r100(OFF["p50"]), low=r100(OFF["p25"]), high=r100(OFF["p75"]),
         basis="primary-market wholesale per head (KAMIS)",
         rationale=(f"Evidence strength: moderate (n={OFF['n']} de-duplicated KAMIS dairy-breed records, May 2021-Dec 2023, each CPI-deflated by its year). Median {OFF['p50']:,.0f}, "
                    f"P25 {OFF['p25']:,.0f}, P75 {OFF['p75']:,.0f}. Sold animals are mostly young stock, males and culls: the female and male upper tails match and fewer than 2.5 % of "
                    f"female records reach 80,000. KAMIS has almost no records from Kiambu, Nyandarua, Nyeri or Murang'a (the core zero-grazing counties)."),
         source_ids=KAM + ";knbs_es2021;ES2022;ES2025"),
    dict(species="cattle", system_zone="dairy cow, quality tier (certified/selected in-calf; optional county override)",
         recommended_2021_kes=r100(A["c"]), low=r100(A["lo"]), high=r100(A["hi"]),
         basis="procurement / farm-gate price of quality in-calf dairy females",
         rationale="Evidence strength: moderate to strong (six dated transactions, four official). Use where a county's herd is known to be high-grade; it is the cost of buying in a good in-calf animal.",
         source_ids=";".join(dict.fromkeys(E[i]["source_id"] for i in QUALITY)) + ";knbs_es2021;ES2022;ES2025"),
    dict(species="cattle", system_zone="dairy cow, local tier (ward-scheme crossbred; optional county override)",
         recommended_2021_kes=r100(B["c"]), low=r100(B["lo"]), high=r100(B["hi"]),
         basis="county ward-scheme purchase price / market upper tier",
         rationale="Evidence strength: moderate (three dated county purchases, the KDB tool constant, KAMIS P90). Use for semi-intensive and extensive dairy counties if the engine differentiates.",
         source_ids=";".join(dict.fromkeys(E[i]["source_id"] for i in LOCAL)) + ";knbs_es2021;ES2022;ES2025"),
]

# ---------------------------------------------------------------------------------------------
# 5. Source log
# ---------------------------------------------------------------------------------------------
FETCHLOG = {}
for line in open(os.path.join(C, "dairy_round2_fetch_log.tsv")):
    p = line.rstrip("\n").split("\t")
    if len(p) >= 6 and p[2] == "200":
        FETCHLOG[p[1]] = dict(via=p[4], url=p[5], stamp=p[0])

CACHED = [  # source_id, citation, pages_used, used_for, notes
    ("kna_busia_malaba_heifers_2021", "Kenya News Agency. 29 Mar 2021. Busia county offers heifers to Malaba farmers.", "html", "in-calf heifer unit cost (busia_2021)", "same article also cached as kna_p44889"),
    ("kna_p44889", "Kenya News Agency. 29 Mar 2021 (?p=44889). Busia county offers heifers to Malaba farmers.", "html", "duplicate", "duplicate copy of kna_busia_malaba_heifers_2021; not cited separately"),
    ("kisumu_nyongo_more_dairy_cows", "County Government of Kisumu. 12 Apr 2021. Excitement as Nyong'o gives farmers more dairy cows.", "html", "dairy cow unit cost (kisumu_2021)", "same article also cached as kisumu_p8589"),
    ("kisumu_p8589", "County Government of Kisumu. 12 Apr 2021 (?p=8589). Excitement as Nyong'o gives farmers more dairy cows.", "html", "duplicate", "duplicate copy of kisumu_nyongo_more_dairy_cows"),
    ("kisumu_p10254", "County Government of Kisumu. 17 Feb 2022 (?p=10254). Cow distribution, South East Nyakach and other wards.", "html", "rejected (ambiguous total)", "16M referent ambiguous"),
    ("kisumu_p10513_incalf_2022", "County Government of Kisumu. 23 Mar 2022. Local farmers from Kisumu North West Ward receive dairy cows.", "html", "screened", "11 in-calf cows; no cost given"),
    ("kisumu_tender_dairy_cows_2021", "County Government of Kisumu. 2021. Tender CGK/IDEAS/LVST/2021/011 Supply and delivery of dairy cows (EU IDEAS).", "html", "context", "tender security KES 56,000; no award price published on the page"),
    ("kisumu_tender_9028", "County Government of Kisumu. Tender notice (?p=9028).", "html", "screened", "no animal price"),
    ("citizen2019_kisumu_cow_purchase", "Obiero, A. 29 Mar 2019. Kisumu County defends Ksh.3.7M cow purchase. Citizen Digital.", "html", "context (kisumu_2017)", "fetched via Wayback; 2017 purchase"),
    ("oag_county_exec_2018_19_vol1", "Office of the Auditor-General. Report of the Auditor-General for the County Governments for the year 2018/2019, Volume I - County Executives.", "27, 31", "bound (kilifi_fy2018_19)", "heifers bundled with semen"),
    ("oag_county_exec_2019_20_vol1", "Office of the Auditor-General. Report of the Auditor-General for the County Governments for the year 2019/2020, Volume I - County Executives.", "377, 381", "in-calf cow unit cost (siaya_fy2019_20)", ""),
    ("oag_county_exec_2020_21_vol1", "Office of the Auditor-General. Report of the Auditor-General for the County Governments for the year 2020/2021, Volume I - County Executives.", "all (text search)", "screened", "no heifer/dairy-cow hit"),
    ("oag_county_exec_2022_23_vol1", "Office of the Auditor-General. Auditor-General's report on the County Governments 2022/2023, Volume 1 - County Executives.", "all (text search)", "screened", "no heifer/dairy-cow hit"),
    ("kna_p69595", "Kenya News Agency. 10 May 2022 (?p=69595). Migori launches 6th phase of cattle-upgrade programme.", "html", "in-calf heifer unit cost (migori_fy2021_22)", "fetched via Wayback"),
    ("egm_dairy_cows_13m", "County Government of Elgeyo Marakwet. 18 Mar 2019. County distributes dairy cows worth Ksh 13 million.", "html", "heifer unit cost (egm_2019)", ""),
    ("egm_toc512245982", "County Government of Elgeyo Marakwet. CIDP 2018-2022 (HTML export), ward project tables.", "html", "context (planned unit cost)", "OCR-garbled export"),
    ("fbmea_elgeyo_heifers", "Food Business Middle East & Africa. 9 Nov 2023. Elgeyo Marakwet distributes heifers to boost milk production.", "html", "unit cost (egm_2023)", "secondary trade press"),
    ("kna_county_60_heifers", "Kenya News Agency. 27 May 2023. Major boost for dairy farmers as the county gives 60 heifers (Elgeyo Marakwet).", "html", "screened", "no cost"),
    ("kna_p96001", "Kenya News Agency. 27 May 2023 (?p=96001). Same article as kna_county_60_heifers.", "html", "duplicate", "no cost"),
    ("std2019_wdf_500_dairy_cows", "Muchiri, J. 1 Jun 2019. Ward Development Fund money set aside for 500 dairy cows. The Standard.", "html (free lead only)", "cow unit cost (embu_2019)", "rest of article paywalled"),
    ("kna_north_uyoma_190_cows", "Kenya News Agency. 5 Mar 2025. North Uyoma residents receive 190 cows valued at Sh10 million.", "html", "context", "2025; not deflated"),
    ("star2022_migori_milk_shortage", "The Star. 18 Aug 2022. Migori faces acute milk shortage.", "html", "rejected", "cumulative programme cost"),
    ("kna_migori_highbreed_cattle", "Kenya News Agency. 15 Jun 2024. Migori County Government distributes high-breed cattle to farmers.", "html", "rejected", "implausible total"),
    ("kna_migori_dream_dairy_beef", "Kenya News Agency. Migori County's dream to upgrade dairy, beef production comes true.", "html", "screened", "repeats the Sh97 million figure"),
    ("kna_p53181", "Kenya News Agency. Jul 2021 (?p=53181). Migori dairy distribution (Suna West, 25 heifers).", "html", "screened", "no unit cost"),
    ("kna_p119021", "Kenya News Agency. 14 Mar 2024 (?p=119021).", "html", "screened", "no dairy price"),
    ("kna_p89526", "Kenya News Agency. 23 Feb 2023 (?p=89526).", "html", "screened", "AI budget only"),
    ("kna_p50752", "Kenya News Agency. 4 Jun 2021. Kwale County donates high breed cattle to farmers.", "html", "screened", "no cost"),
    ("kna_kwale_dairy_cows", "Kenya News Agency. 10 Jun 2020. Kwale county government distributes dairy cows to small scale farmers.", "html", "screened", "no cost"),
    ("kna_keiyo_heifers", "Kenya News Agency. Keiyo residents receive heifers from the county government.", "html", "screened", "no cost in archived copy"),
    ("kna_migori_highbreed_cattle_dup", "", "", "", ""),
    ("star2020_obado_cows_bulls", "The Star. 8 Jun 2020. Obado gives out cows and bulls.", "html", "screened", "no unit cost"),
    ("star2023_kakamega_dairy_programme", "The Star. 10 Jan 2023. Kakamega farmers benefit from county dairy programme.", "html", "screened", "no unit cost"),
    ("std2022_migori_free_cows", "The Standard. 2022. Capitalise on free cows plan, Migori farmers urged.", "html", "screened", "paywalled after lead; no cost"),
    ("std_cow_for_loan", "The Standard (FarmKenya). 30 Nov 2020. 'Cow for loan' deal helps farmers get top dairy breeds.", "html", "screened", "deposit Sh2,000 only"),
    ("nyandarua_heifer_project", "County Government of Nyandarua. Nyandarua County Heifer Project (?p=11610).", "html", "screened", "no cost"),
    ("busia_county_dairy_heifers_project", "County Government of Busia. County dairy heifers project page.", "html", "screened", "no cost"),
    ("busia_agriculture_directorate", "County Government of Busia. Livestock directorate achievements.", "html", "screened", "heifer counts and milk value only"),
    ("asdsp_nyeri_newsletter128", "ASDSP II. 2023. Nyeri County Weekly Newsletter Issue 128.", "all", "screened", "no animal price"),
    ("kna_lari_sh8m_milk", "Kenya News Agency. 25 Jul 2022. Sh8 million boost to milk production in Lari.", "html", "screened", "no animal price"),
    ("nation_maryanne_kinyua_broker", "Daily Nation (Seeds of Gold). 15 Oct 2022. Maryanne Kinyua, the cattle broker with a difference.", "html", "farm-gate heifer price (nyeri_broker_2022)", "fetched via Wayback"),
    ("std_njeru_calf_dairy", "The Standard (FarmKenya). 27 Nov 2019. Njeru's calf birthed successful dairy venture.", "html", "breeder heifer sale price (embu_breeder_2019)", ""),
    ("kna_kiambu_dairy_breeders", "Kenya News Agency. 24 Jul 2024. Dairy cow breeders in Kiambu attract customers from neighbouring counties.", "html", "pregnant/open price ratio", ""),
    ("weeffect_micro_insurance_dairy", "We Effect. 18 May 2021. Micro insurance: shielding dairy farmers from enterprise risks.", "html", "context (elite herd)", ""),
    ("kna_livestock_prices_soar", "Kenya News Agency. 7 Nov 2023. Livestock prices soar as supply diminishes.", "html", "context (pastoral heifer)", ""),
    ("bd2025_ira_livestock_insurance", "Business Daily. 2 Sep 2025. Kenyans insure food crops, dogs, horses for Sh36.7bn.", "html", "context (insurance)", "IRA 2024 aggregates; no head count"),
    ("std_meru_tharaka_dairy_insurance", "The Standard (Smart Harvest). 20 Jan 2026. Dairy farmers in Meru and Tharaka Nithi counties embrace insurance.", "html", "context", "illustrative value only"),
    ("fpf_deep_dive_livestock_insurance", "Global Shield / Financial Protection Forum. 6 Mar 2024. Session 9: Deep dive into livestock insurance (DRF for agriculture workshop).", "10, 15", "context", "pastoral cow price slide"),
    ("bd_rising_returns_livestock_insurance", "Business Daily. 22 Dec 2015. Rising returns boost farmers' uptake of livestock insurance.", "html", "screened", "aggregates only, 2015"),
    ("star2019_insurers_livestock_policies", "The Star. 12 Jul 2019. Insurers urged to customise livestock policies.", "html", "screened", "no per-cow value"),
    ("hwmia_juhudi_kilimo", "How we made it in Africa. 16 Sep 2013. Juhudi Kilimo couples loans with training for smallholder farmers in Kenya.", "html", "context (loan ceiling)", "2013"),
    ("pri2017_kenya_banks_farmers_kwft", "PRI The World. Kenya banks farmers (story first published 2009).", "html", "screened", "cow at 20,000 in a 2009 story; outside window"),
    ("bioinvest_milk_prosperity", "BIO Invest. Milk is the foundation of our prosperity.", "html", "screened", "cookie wall; no figures"),
    ("kcb_dairy_loan", "KCB Bank Kenya. Dairy loan product page (accessed 2026).", "html", "screened", "loan range 50,000-2,000,000; no per-cow figure"),
    ("moalf2020_tier2_dairy_inventory", "State Department for Livestock (MoALFC). Oct 2020 [covers 1995-2021]. Inventory of GHG emissions from dairy cattle in Kenya 1995-2021.", "1, 10-14, 19-20", "national herd structure by system 2021; heifers pregnant", "2018-21 structure extrapolated from 2015-17"),
    ("ku2014_herd_western_kenya", "Wanjala, S.P.O., Njehia, K.B. 2014. Herd characteristics on smallholder dairy farms in Western Kenya. J. Anim. Sci. Adv. 4(8):996-1003.", "4 (Table 1)", "herd structure (western Kenya, 2013)", ""),
    ("ilri2024_herd_health_baseline_endline", "Ochieng, L., Jumba, H., Njehu, A., Njamba, H., Rao, E.J.O., Okoth, E. 2024. Dairy cattle herd health management baseline and endline study report, Kenya. ILRI.", "5", "lactating share (Kakamega, Nyandarua, Uasin Gishu)", "CC BY 4.0; survey year not stated"),
    ("ilri2021_rr79_genomic_assay_demand", "ILRI. 2021. Potential farmer demand for a dairy genomic assay technology. ILRI Research Report 79.", "all", "screened", "WTP for assay only; no animal prices"),
    ("ilri2025_dairy_farmers_handbook", "ILRI. 2025. Handbook for Kenyan dairy farmers.", "all", "screened", "no animal prices"),
    ("ilri2017_avcd_dairy_vca", "ILRI. 2017. Feed the Future AVCD dairy value chain analysis.", "all", "screened", "bull service fees only"),
    ("ilri2020_covid_dairy_kenya", "Odhong', C. et al. Oct 2020. The impact of COVID-19 on low-emission dairy development in Kenya.", "all", "screened", "no animal prices"),
    ("ilri2018_led_fodder_cba", "ILRI/UNIQUE. 2018. Cost-benefit analysis of fodder production as a low emissions development strategy for the Kenyan dairy sector.", "all", "screened", "no animal prices"),
    ("snv_kmdp2_evaluation", "SNV. KMDP II final evaluation report.", "all", "screened", "no animal prices"),
    ("snv_kmdp_value_chain_interventions", "SNV. KMDP smallholder dairy value chain interventions.", "all", "screened", "no animal prices"),
    ("kimeli2020_upei_phd_calf_housing", "Kimeli, P. 2020. PhD dissertation summary, University of Prince Edward Island (calf housing, Kenyan smallholder dairy).", "1", "screened", "summary only; no price"),
    ("kna_cost_milk_production_3pc", "Kenya News Agency. Cost of milk production improves by 3pc (KDB/Tegemeo 2021 study).", "html", "screened", "no animal value"),
    ("nation_dairy_loss_making_4430722", "Daily Nation. 12 Nov 2023. Why dairy farming is a loss-making venture.", "html", "screened", "livestock sales aggregate only"),
    ("nuru_kenya_2022_dairy_report", "Ray Marshall Center. Nuru Kenya 2022 dairy report (landing page).", "html", "screened", "landing page; no figures"),
]
CACHED = [c for c in CACHED if c[1]]
REUSED = [
    ("kamis_livestock_2019_2025", "re-analysed: dairy-breed distribution by sex, county, month, market, grade; offtake; class values"),
    ("menjo2024_jagst_dairy_nandi_makueni", "KDB P&L tool heifer 60,000 and bull calf 20,000"),
    ("ngigi_2005_smallholder_dairy", "herd structure (sensitivity)"),
    ("standard2022_heifers_kangethe", "bound / context"),
    ("knbs_es2021", "CPI 2016-2020"), ("ES2022", "CPI 2017-2021"), ("ES2025", "CPI 2020-2024"),
]
NOT_FOUND = [  # source_id, target, status, notes
    ("vihiga_heifer_project", "https://dev.vihiga.go.ke/projects/departments/department-of-agriculture-livestock-fisheries/supply-and-delivery-of-breeding-stock-incalf-heifer", "not_found", "JS shell returning Next.js 404 fallback; deleted from cache"),
    ("kna_p127280", "https://www.kenyanews.go.ke/?p=127280", "not_found", "404 live and Wayback"),
    ("kippra_kakamega_adp_2020_21", "https://repository.kippra.or.ke/items/7f590412-396f-4a6f-a772-700c7dd953aa/full", "not_found", "Kakamega ADP 2020/21; 404"),
    ("kna_2022_05_page61", "https://www.kenyanews.go.ke/2022/05/page/61", "not_found", "archive page 404"),
    ("kna_2021_page885_vihiga", "https://www.kenyanews.go.ke/2021/page/885", "not_found", "'Dairy farming in Vihiga receives Sh3.7 million boost'; archive page 404"),
    ("nation_insure_your_animals_964282", "https://nation.africa/kenya/business/seeds-of-gold/it-pays-to-insure-your-animals-964282", "not_found", "404 live and Wayback"),
    ("coops_fair_insurance", "https://coopseurope-com.alwaysdata.net/development/node/3348", "not_found", "404"),
    ("upei_islandarchives_calf_housing", "https://scholar2.islandarchives.ca/islandora/object/ir%3A23958", "blocked", "connection refused"),
    ("tegemeo_kdb_cost_of_milk_2021_2024", "Tegemeo/KDB cost of milk production study reports 2021, 2024", "not_found", "no public PDF located (kilimo.go.ke ?p=1527 404; 2024 launch page has no link)"),
    ("sdcp_ifad_2017_microdata", "https://microdata.fao.org/index.php/catalog/2284", "not_found", "SDCP impact survey 2017: variable list has cattle counts but no cattle value/price; not downloaded"),
    ("migose_bebe_2018_pmc6156752", "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6156752/fullTextXML", "not_found", "screened full text: no cow values; not cached"),
    ("siele2024_kabianga_bomet", "https://ir-library.kabianga.ac.ke/items/a59903a8-7145-4d96-b9c9-6e7fcfba435f", "not_found", "Chepalungu profitability: gross margins and milk price, no animal value (abstract screened)"),
]
SEARCHES = [  # (target, outcome)
    ("county in-calf heifer distribution 2019-2022 (KNA, county sites; Nyandarua, Nyeri, Kiambu, Bomet, Nandi, Kericho, Uasin Gishu, Meru, Kakamega, Bungoma, Homa Bay, Siaya, Nakuru, Busia, Kisumu, Migori, Elgeyo Marakwet, Kwale)", "hits: Busia 2021, Kisumu 2021/2022, Migori 2022, Elgeyo Marakwet 2019/2023, Embu 2019, Siaya 2025; no priced hit for Nyandarua, Nyeri, Kiambu, Bomet, Nandi, Kericho, Uasin Gishu, Meru"),
    ("county tender notices / IFMIS / tender awards for in-calf heifers", "Kisumu 2021 tender (no award price); Vihiga project page dead; no award notices with prices"),
    ("Auditor-General county reports 2018/19-2022/23", "two priced hits (Kilifi 2018/19 bundled with semen; Siaya 2019/20)"),
    ("county budgets / CIDP / ADP", "Elgeyo Marakwet CIDP unit cost 50,000; Kakamega ADP 2020/21 404"),
    ("insurance sums insured per dairy cow (KLIP, APA, UAP, Jubilee, CIC, ACRE, IRA)", "only illustrative values (BD 2025 'say Sh150,000', Standard 2026 'Sh200,000'); IRA 2024 dairy cover Sh2.73bn without head count; KLIP is pastoral TLU-based; 2010 Kilimo Salama 40,000 (out of window, not cached)"),
    ("credit / asset finance per cow (Juhudi Kilimo, Equity, KCB, KWFT)", "Juhudi 2013 loan ceiling 65,000; KCB range only; KWFT 120,000 per-cow claim not found in a cached source"),
    ("academic: Bebe, Lukuyu, Kibiego, Odero-Waitituh, Migose, Omore, Baltenweck, Staal; CGSpace discovery API; Egerton/UoN/JKUAT/KU/Kabianga repositories", "no 2019-2023 survey reporting a dairy cow or heifer price found; herd structure: Wanjala & Njehia 2014, ILRI 2024"),
    ("development programmes: SNV KMDP, Land O'Lakes KDDP, Heifer EADD, TechnoServe, Send a Cow, IFAD SDCP, Dairy Genetics East Africa", "no animal price in cached reports; SDCP microdata lacks cattle value"),
    ("KDB / State Department for Livestock", "Tier 2 GHG inventory (herd structure); KDB cost-of-milk reports not public"),
    ("ASK show auctions, KLBO, Ayrshire society", "no dated 2019-2023 auction price found (search results: 2024 show valuations, Irish/UK auctions)"),
    ("news (Business Daily, Nation, Standard, Star, Farmers Review Africa, KNA)", "dated hits: Nation Oct 2022 Nyeri broker; Standard Nov 2019 Embu breeder; KNA Jul 2024 Kiambu breeder"),
]

SRC = []
for sid, cit, pages, used, notes in CACHED:
    p = T.path(sid)
    fl = FETCHLOG.get(sid, {})
    SRC.append(dict(source_id=sid, citation=cit, url=fl.get("url", ""), doi="", accessed_utc=ACCESSED,
                    local_path=os.path.relpath(p, HERE), sha256=sha(p), access_status="cached", pages_used=pages,
                    used_for=used, notes=(notes + ("; fetched via Wayback Machine id_ copy" if fl.get("via") == "wayback" else "")).strip("; ")))
for sid, used in REUSED:
    r = REG.get(sid, {})
    lp = r.get("resolved_path") or os.path.join(HERE, r.get("local_path", "").replace("data/KE-enso-explorer/_sources/valuation_evidence/", ""))
    assert os.path.exists(lp) and sha(lp) == r["sha256"], ("reused source changed since registry", sid, lp)
    SRC.append(dict(source_id=sid, citation=r.get("citation", ""), url=r.get("url", ""), doi=r.get("doi", ""), accessed_utc=r.get("accessed_utc", ""),
                    local_path="", sha256=r.get("sha256", ""), access_status="reused", pages_used="", used_for=used, notes="see source_registry.csv"))
for sid, url, status, notes in NOT_FOUND:
    SRC.append(dict(source_id=sid, citation="", url=url, doi="", accessed_utc=ACCESSED, local_path="", sha256="", access_status=status,
                    pages_used="", used_for="not used", notes=notes))
for i, (tgt, out) in enumerate(SEARCHES, 1):
    SRC.append(dict(source_id=f"search_{i:02d}", citation=f"Search target: {tgt}", url="", doi="", accessed_utc=ACCESSED, local_path="", sha256="",
                    access_status="not_found" if out.startswith("no ") else "cached", pages_used="" if out.startswith("no ") else "hits logged as separate rows", used_for="search log", notes=out))

# ---------------------------------------------------------------------------------------------
# 6. Write
# ---------------------------------------------------------------------------------------------
def write(name, rows, cols):
    with open(os.path.join(HERE, name), "w", newline="") as f:
        w_ = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w_.writeheader()
        w_.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


for r in EV:
    r["class"] = r.pop("class_")
write("dairy_round2_evidence.csv", EV, ["obs_id", "date", "county", "class", "tier", "basis", "value", "value_low", "value_high", "deflator",
                                        "deflator_basis", "value_2021", "value_2021_low", "value_2021_high", "source_id", "page", "quote", "use", "note"])
write("dairy_round2_recommended.csv", REC, ["species", "system_zone", "recommended_2021_kes", "low", "high", "basis", "rationale", "source_ids"])
write("sources_dairy_round2.csv", SRC, ["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status",
                                        "pages_used", "used_for", "notes"])
# every cited source_id must be logged
logged = {s["source_id"] for s in SRC}
for r in EV + REC:
    for s in (r.get("source_id") or r.get("source_ids", "")).split(";"):
        assert s in logged, ("unlogged source", s)
print("source-id gate: every cited id is logged")
