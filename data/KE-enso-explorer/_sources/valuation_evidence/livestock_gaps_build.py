#!/usr/bin/env python3
"""Livestock price gaps, round 2: in-milk dairy cow / dairy herd average, and rural indigenous chicken (2021 KES/head).

Offline and deterministic. Reads only cached files under cache/ (plus county_zone_map.csv and knbs_farm_prices.csv),
checks every quoted figure against its cached source, and writes:

    livestock_gaps_recommended.csv   same layout as live_prices_recommended.csv
    sources_livestock_gaps.csv       source log (sha256 computed here)

Evidence rows, deflators and intermediate numbers are printed to stdout; livestock_gaps_research.md quotes them.

    /Users/pstewarda/miniforge3/bin/python livestock_gaps_fetch.py            # network, once
    /Users/pstewarda/miniforge3/bin/python livestock_gaps_ndma_chicken_scan.py  # optional, ~4 min, negative search
    /Users/pstewarda/miniforge3/bin/python livestock_gaps_build.py
"""
import csv
import hashlib
import html
import os
import re
import statistics as st
import sys

import fitz
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
ACCESSED = "2026-10-16"
PREV = "2026-10-15"


# ---------------------------------------------------------------------------------------------
# 1. Helpers: text extraction and quote checks
# ---------------------------------------------------------------------------------------------
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def norm(s):
    s = html.unescape(s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("‟", '"').replace("‚", "'")
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"[\s   ]+", " ", s).strip()


_tc = {}


def text_of(local, page=None):
    p = os.path.join(C, local)
    if (p, page) not in _tc:
        if p.endswith(".pdf"):
            d = fitz.open(p)
            t = d[page - 1].get_text() if page else "".join(pg.get_text() for pg in d)
        else:
            s = open(p, encoding="utf-8", errors="replace").read()
            s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", s)
            t = re.sub(r"<[^>]+>", " ", s)
        _tc[(p, page)] = norm(t)
    return _tc[(p, page)]


def check(local, quote, page=None):
    if norm(quote) not in text_of(local, page):
        sys.exit(f"QUOTE NOT FOUND in {local} p{page}: {quote!r}")
    return quote


def check_raw(local, needle):
    """For metadata (dates) that sit in attributes rather than in visible text."""
    if needle not in open(os.path.join(C, local), encoding="utf-8", errors="replace").read():
        sys.exit(f"RAW STRING NOT FOUND in {local}: {needle!r}")


# ---------------------------------------------------------------------------------------------
# 2. Deflators: KNBS CPI Kenya (Feb 2019 = 100), three editions with overlap gates
# ---------------------------------------------------------------------------------------------
def annual_avgs(pdf, page0, caption, which=None):
    """which=None: first 'Annual average' row after the caption; which=i: the i-th row on the page (ES2025 puts captions at the foot)."""
    t = norm(fitz.open(os.path.join(C, pdf))[page0].get_text())
    assert caption in t, (pdf, caption)
    start = t.index(caption) if which is None else 0
    aa = [m.end() for m in re.finditer(r"Annual [Aa]verage", t[start:])]
    return [float(x) for x in re.findall(r"\d+\.\d+", t[start + aa[which or 0]:])[:5]]


cpi21 = dict(zip(range(2016, 2021), annual_avgs("ES2021.pdf", 96, "Table 3.23: Consumer Price Indices Kenya, 2016-2020")))
cpi22 = dict(zip(range(2017, 2022), annual_avgs("ES2022.pdf", 110, "Table 3.22: Consumer Price Indices Kenya")))
cpi25 = dict(zip(range(2020, 2025), annual_avgs("ES2025.pdf", 128, "Table 3.22: Consumer Price Indices Kenya", 2)))
for y in range(2017, 2021):
    assert abs(cpi21[y] - cpi22[y]) < 0.01, ("ES2021 vs ES2022", y, cpi21[y], cpi22[y])
for y in (2020, 2021):
    assert abs(cpi22[y] - cpi25[y]) < 0.01, ("ES2022 vs ES2025", y)
CPI = {**cpi21, **cpi22, **cpi25}
assert CPI[2016] == 86.67 and CPI[2021] == 115.33, CPI


def D(y):
    return CPI[2021] / CPI[y]


print("CPI Kenya (Feb 2019=100):", {y: CPI[y] for y in sorted(CPI)})
print("CPI factors to 2021:", {y: round(D(y), 4) for y in sorted(CPI)})

# KNBS milk producer price (Economic Survey Table 7.4, via knbs_farm_prices.csv) - used only to bracket Menjo's data year
kfp = pd.read_csv(os.path.join(HERE, "knbs_farm_prices.csv"))
MILK = {int(r.year): r.value / 100 for r in kfp[(kfp.commodity == "milk") & (kfp.is_preferred == 1)].itertuples()}
print("KNBS milk producer price KSh/L:", {y: MILK[y] for y in sorted(MILK)})

# ---------------------------------------------------------------------------------------------
# 3. Sources
# ---------------------------------------------------------------------------------------------
SRC = []


def src(source_id, local, citation, url, doi="", pages="", used_for="", notes="", status="cached", accessed=ACCESSED, expect_sha=None):
    p = os.path.join(C, local) if local else None
    h = sha(p) if p and os.path.exists(p) else ""
    if expect_sha and h != expect_sha:
        sys.exit(f"SHA MISMATCH for reused {source_id}: {h} != {expect_sha}")
    SRC.append(dict(source_id=source_id, citation=citation, url=url, doi=doi, accessed_utc=accessed,
                    local_path=f"cache/{local}" if local else "", sha256=h, access_status=status,
                    pages_used=pages, used_for=used_for, notes=notes))
    return local


reg = pd.read_csv(os.path.join(HERE, "source_registry.csv"), dtype=str)
REG = dict(zip(reg.source_id, reg.sha256))

# reused (sha checked against source_registry.csv)
KAMIS = src("kamis_livestock_2019_2025", "kamis_livestock_2019_2025.csv",
            "MoALD. Kenya Agricultural Market Information System (KAMIS), market price search, product Cattle (140), 2021-2022.",
            "https://kamis.kilimo.go.ke/site/market_search?product[]=140&start=YYYY-01-01&end=YYYY-12-31&per_page=3000&county[]=<name>",
            pages="Cattle rows, classification Friesian/Ayrshire/Guernsey/Jersey/Exotic, highland counties, 2021 (2022 for stability)",
            used_for="market price distribution of dairy-breed cattle by sex and grade; P75/P90 as in-milk-cow proxies",
            notes="reused from live_prices round; no age, parity or lactation field exists", accessed=PREV, expect_sha=REG["kamis_livestock_2019_2025"])
MENJO = src("menjo2024_jagst_dairy_nandi_makueni", "menjo2024_jagst_dairy_nandi_makueni.pdf",
            "Menjo, D.K., Bett, R.C., Malenje, E.M., Gicheha, M.G., Njonge, F.K. 2024. Economic analysis of smallholder dairy cattle farms: case study of Nandi and Makueni Counties in Kenya. JAGST 23(5):1-21.",
            "https://ojs.jkuat.ac.ke/index.php/JAGST/article/download/708/385/6098", doi="10.4314/jagst.v23i5.1",
            pages="5, 10 (Table 4)", used_for="in-calf heifer and bull-calf price; herd structure (Nandi, Makueni)",
            notes="prices are constants of the KDB/KDPA/State Dept. Livestock P&L tool (SD = 0), not observed transactions; data year not stated",
            accessed=PREV, expect_sha=REG["menjo2024_jagst_dairy_nandi_makueni"])
NGIGI = src("ngigi_2005_smallholder_dairy", "ngigi_2005_smallholder_dairy.pdf",
            "Ngigi M. 2005. The case of smallholder dairying in Eastern Africa. EPTD Discussion Paper 131. IFPRI.",
            "http://web.archive.org/web/2010id_/http://www.ifpri.org/sites/default/files/publications/eptdp131.pdf",
            pages="pdf 63 (printed 59, Table 6); pdf 96-97 (printed 92-93, Annex 2-3)",
            used_for="smallholder dairy herd structure (SDP survey); class price ratios cow:heifer:calf (Kiambu, Nyandarua budgets)",
            notes="c. 2000 data; used only for herd shares and price ratios, never for levels", accessed=PREV, expect_sha=REG["ngigi_2005_smallholder_dairy"])
FAO = src("fao2022_poultry_business_models_kenya", "fao2022_poultry_business_models_kenya.pdf",
          "FAO. 2022. Africa Sustainable Livestock 2050: Business models along the poultry value chain in Kenya - Evidence from Kiambu and Nairobi City Counties. Rome.",
          "https://openknowledge.fao.org/server/api/core/bitstreams/030bd802-5e31-4957-9aaf-f790a6ecca81/content",
          pages="5, 16, 21", used_for="kienyeji and ex-layer prices paid to farmers, Oct-Dec 2020", notes="CC BY-NC-SA 3.0 IGO; reused",
          accessed=PREV, expect_sha=REG["fao2022_poultry_business_models_kenya"])
OMONDI = src("omondi2022_poultry_thika_kisumu", "omondi2022_poultry_thika_kisumu.html",
             "Omondi, S.O. 2022. Poultry value chain in two medium-sized cities in Kenya; insights from cluster theory. Frontiers in Veterinary Science 9:601299.",
             "https://pmc.ncbi.nlm.nih.gov/articles/PMC9101465/", doi="10.3389/fvets.2022.601299", pages="Table 4",
             used_for="2016 producer prices of spent indigenous birds and spent layers, Thika and Kisumu (now CPI-deflated)",
             notes="reused; 2016 survey", accessed=PREV, expect_sha=REG["omondi2022_poultry_thika_kisumu"])
ES21 = src("knbs_es2021", "ES2021.pdf", "KNBS. 2021. Economic Survey 2021. Table 3.23 Consumer Price Indices Kenya, 2016-2020.",
           "https://www.knbs.or.ke/", pages="97 (printed 71)", used_for="CPI 2016 (deflate Omondi 2016 prices); overlap gate 2017-2020 vs ES2022",
           notes="registry id knbs_es2021", accessed=PREV, expect_sha=REG["knbs_es2021"])
ES22 = src("ES2022", "ES2022.pdf", "KNBS. 2022. Economic Survey 2022. Table 3.22 Consumer Price Indices Kenya, 2017-2021.",
           "https://www.knbs.or.ke/wp-content/uploads/2023/09/2022-Economic-Survey.pdf", pages="111 (printed 77)",
           used_for="CPI 2017-2021", accessed=PREV, expect_sha=REG["ES2022"])
ES25 = src("ES2025", "ES2025.pdf", "KNBS. 2025. Economic Survey 2025. Table 3.22 Consumer Price Indices Kenya, 2020-2024.",
           "https://www.knbs.or.ke/wp-content/uploads/2025/05/2025-Economic-Survey.pdf", pages="129 (printed 89)",
           used_for="CPI 2022-2023", accessed=PREV, expect_sha=REG["ES2025"])
SRC.append(dict(source_id="knbs_farm_prices", citation="KNBS Economic Survey Table 7.4 average gross commodity prices to farmers, milk (extracted by build_knbs_prices.py).",
                url="", doi="", accessed_utc=PREV, local_path="knbs_farm_prices.csv", sha256=sha(os.path.join(HERE, "knbs_farm_prices.csv")),
                access_status="cached", pages_used="milk rows, is_preferred=1", used_for="bracket the data year of Menjo's milk prices (context only)",
                notes="derived file in this directory"))

# new (fetched by livestock_gaps_fetch.py)
STD22 = src("standard2022_heifers_kangethe", "standard2022_heifers_kangethe.html",
            "Kang'ethe, P. 2 Apr 2022. The art of raising healthy heifers for sale. The Standard (FarmKenya / Smart Harvest).",
            "https://standardmedia.co.ke/farmkenya/article/2001442064/the-art-of-raising-healthy-heifers-for-sale",
            pages="html", used_for="in-calf heifer (6 months pregnant) sale price range, high bound",
            notes="veterinary columnist; commercial heifer-rearing context, upper market")
STAR22 = src("star2022_kalro_indigenous_chicken", "star2022_kalro_indigenous_chicken.html",
             "The Star (Kenya), Star Farmer. 23 May 2022. Demand for indigenous chicken up due to increased production.",
             "https://the-star.co.ke/news/star-farmer/2022-05-23-demand-for-indigenous-chicken-up-due-to-increased-production",
             pages="html", used_for="KALRO (Naivasha) sale prices of spent improved-indigenous hens and cocks, day-old and month-old chicks",
             notes="government institution; prices stated as subsidised")
KNA19 = src("kna2019_nakuru_poultry_crossroads", "kna2019_nakuru_poultry_crossroads.html",
            "Kenya News Agency. 30 Apr 2019. Poultry farmers' at a crossroads.",
            "https://www.kenyanews.go.ke/poultry-farmers-at-a-crossroads/", pages="html",
            used_for="farmer-reported sale price of (improved) indigenous chicken, Nakuru, 2019", notes="government news agency; farmers' statement")
KNA23 = src("kna2023_indigenous_poultry_farmer", "kna2023_indigenous_poultry_farmer.html",
            "Kenya News Agency. 27 Jul 2023. Farmer advocates for indigenous poultry farming.",
            "https://www.kenyanews.go.ke/farmer-advocates-for-indigenous-poultry-farming/", pages="html",
            used_for="single farmer's hen and cockerel sale prices, 2023 (cross-check)", notes="single farm; Plymouth Rock / Rhode Island Red stock")
AGC20 = src("agcenture2020_kienyeji_costs", "agcenture2020_kienyeji_costs.html",
            "Agcenture. 9 Oct 2020 (modified 16 May 2026). Cost of rearing 100 Kienyeji chicken in Kenya.",
            "https://www.agcenture.com/2020/10/09/improved-kienyeji-chicken-farming/", pages="html",
            used_for="improved-kienyeji rooster and hen price (cross-check)",
            notes="advisory blog; page modified 2026 so the 2020 date of the figure is not guaranteed; lowest weight")
OGALI = src("ogali2022_jvmah_machakos_busia", "ogali2022_jvmah_machakos_busia.html",
            "Ogali, I., Mungube, E., Muleke, C., Githinji, J., Achieno, T., Mutungi, L. et al. 2022. Household characteristics influencing management of indigenous chicken: a case study of Machakos and Busia Counties in Kenya. Journal of Veterinary Medicine and Animal Health 14(4):91.",
            "https://academicjournals.org/journal/JVMAH/article-full-text/2BFE4EC70120", doi="10.5897/JVMAH2022.1014", pages="Abstract; Results (Flock structure and dynamics)",
            used_for="rural flock composition Aug 2020-Jul 2021 (chicks+growers share) to check the flock-average adjustment")
MUJ = src("mujyambere2022_psj_local_chickens_ea", "mujyambere2022_psj_local_chickens_ea.xml",
          "Mujyambere, V., Adomako, K., Olympio, S.O., Ntawubizi, M., Nyinawamwiza, L., Mahoro, J., Conroy, A. 2022. Local chickens in East African region: their production and potential. Poultry Science 101:101547.",
          "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8633685/fullTextXML", doi="10.1016/j.psj.2021.101547", pages="section 'The Size and Structure of the Indigenous Chicken Flock'",
          used_for="Kenya indigenous flock ratio cock:hens:pullets:cockerels:chicks", notes="Europe PMC full-text XML (PMC8633685), CC BY-NC-ND")
BETT = src("bett2011_lrrd_ic_hedonic", "bett2011_lrrd_ic_hedonic.html",
           "Bett, H.K., Peters, K.J., Bokelmann, W. 2011. Hedonic price analysis to guide in breeding and production of indigenous chicken in Kenya. Livestock Research for Rural Development 23(6), Article 142.",
           "https://www.lrrd.org/lrrd23/6/bett23142.htm", pages="Table 2",
           used_for="ratio of primary/local to secondary and terminal market live-IC price per kg (rural discount)",
           notes="pre-2011 levels never used; ratio only")

# negative / blocked / screened
for row in [
    ("ndma_county_bulletins_2019_2021", "NDMA county Drought Early Warning bulletins 2019-2021 (810 cached PDFs).", "https://knowledgeweb.ndma.go.ke/", "",
     "cached", "all pages", "negative search for chicken prices (livestock_gaps_ndma_chicken_scan.py)",
     "local_path ndma/pdf_cache/; 191 of 810 PDFs mention chicken/poultry (disease, projects), 0 contain a chicken price"),
    ("ngenoh_sciencedirect_ic2023", "Characterization of indigenous chicken production and related constraints: insights from smallholder households in rural Kenya. Scientific African (2023).",
     "https://www.sciencedirect.com/science/article/pii/S2468227623001734", "", "blocked", "", "not used", "HTTP 403 in the previous round; not re-tried"),
    ("academia_ic_productivity_western_kenya", "Indigenous Chicken Productivity and associated Farm-level attributes in the Western parts of Kenya (academia.edu).",
     "https://www.academia.edu/48987117/", "", "blocked", "", "not used", "HTTP 403"),
    ("kalro_chicken_breeds_pdf", "KALRO. KALRO chicken breeds (NAVCDP leaflet).", "https://kalro.org/navcdp/docs/livestock/KALRO%20CHICKEN%20BREEDS.pdf", "",
     "not_found", "", "not used", "HTTP 404"),
    ("nation2007_heifers_nod", "Daily Nation. 15 Nov 2007. Heifers getting the nod ahead of bulls.", "https://nation.africa/kenya/business/996-593280-n88gsrz/index.html", "",
     "blocked", "", "not used", "HTTP 403; 2007, outside window anyway"),
    ("cheruiyot2025_kabianga_ic_thesis", "Cheruiyot, J.K. 2025. Participatory analysis of livelihood determinants, indigenous chicken productivity and innovations in rural communities of Kericho County. PhD thesis, University of Kabianga.",
     "https://ir-library.kabianga.ac.ke/bitstreams/c5cbc7c5-edf5-4dd8-b573-adb445de0b2c/download", "", "not_found", "", "screened, not used",
     "fetched 282 pp and text-searched: no KSh per-bird price; not cached"),
    ("ku2017_ic_gross_margin", "Economic analysis of indigenous chicken production (Int. J. Agric. Ext. Rural Dev. 5(5):564-570, 2017).",
     "https://ir-library.ku.ac.ke/bitstream/handle/123456789/23159/", "", "not_found", "", "screened, not used",
     "gross margins per 100 birds only (2015 survey), no per-bird price; not cached"),
    ("usda_gain_ke2024_0006_0013", "USDA FAS GAIN KE2024-0006 Assessment of Kenya's dairy and beef sectors; KE2024-0013 Overview of the Kenya dairy industry.",
     "https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Overview+of+the+Kenya+Dairy+Industry_Nairobi_Kenya_KE2024-0013.pdf", "",
     "not_found", "", "screened, not used", "no heifer or cow price; not cached"),
    ("wur_3r_kenya_brief001", "3R Kenya Project Practice Brief 001: Calculating on-farm cost of milk production in Kenya (WUR).", "https://edepot.wur.nl/459982", "",
     "not_found", "", "screened, not used", "no animal price; not cached"),
    ("europepmc_ke_poultry_dairy_search", "Europe PMC open-access full-text search (indigenous chicken / dairy cow AND Kenya AND KES, 2019-2026): PMC9674904, PMC9790384, PMC9214528, PMC10019603, PMC11466540.",
     "https://www.ebi.ac.uk/europepmc/webservices/rest/search", "", "not_found", "", "screened, not used",
     "full texts grepped for KES/KSh amounts: no per-bird or per-cow price (Busia live-bird-market paper gives trader income only)"),
    ("farmbizafrica_local_chicken", "FarmBiz Africa. Discover hidden treasure in local chicken (undated).", "https://farmbizafrica.com/discover-hidden-treasure-in-local-chicken/", "",
     "not_found", "", "not used", "undated page attributing a cockerel/hen price to KALRO; no date, so not cached or cited"),
]:
    sid, cit, url, doi, status, pages, used, notes = row
    SRC.append(dict(source_id=sid, citation=cit, url=url, doi=doi, accessed_utc=ACCESSED,
                    local_path="ndma/pdf_cache/" if sid.startswith("ndma") else "", sha256="", access_status=status,
                    pages_used=pages, used_for=used, notes=notes))

# ---------------------------------------------------------------------------------------------
# 4. DAIRY
# ---------------------------------------------------------------------------------------------
print("\n=== DAIRY ===")
k = pd.read_csv(os.path.join(C, KAMIS), dtype=str)
k["p"] = pd.to_numeric(k.wholesale_kes, errors="coerce")
k["year"] = k.date.str[:4]
k = k[(k.county != "test") & (k.wholesale_unit == "Head") & k.p.notna()]
k = k.drop_duplicates(subset=["market", "commodity", "classification", "grade", "sex", "wholesale", "supply_volume", "county", "date"])
k = k[(k.commodity == "Cattle") & k.p.between(3000, 300000)]  # same band as live_prices_build.py
z = pd.read_csv(os.path.join(HERE, "county_zone_map.csv"))
z["key"] = z.county.str.lower().str.replace("'", "").str.replace(" ", "-")
k["key"] = k.county.str.lower().str.replace("'", "")
k = k.merge(z[["key", "zone"]], on="key", how="left")
dairy = k[k.classification.isin(["Friesian", "Ayrshire", "Guernsey", "Jersey", "Exotic"]) & (k.zone == "highland-high-potential")]
KD = {}
for y in ("2021", "2022"):
    for sex in ("Female", "Male"):
        s = dairy[(dairy.year == y) & (dairy.sex == sex)].p
        KD[(y, sex)] = dict(n=len(s), p10=s.quantile(.1), p25=s.quantile(.25), p50=s.median(), p75=s.quantile(.75), p90=s.quantile(.9), mean=s.mean())
        print(f"KAMIS highland dairy-breed {sex:6s} {y}: " + ", ".join(f"{a}={b:,.0f}" for a, b in KD[(y, sex)].items()))
f21 = dairy[(dairy.year == "2021") & (dairy.sex == "Female")]
print("2021 females by grade:", f21.groupby("grade").p.agg(["size", "median"]).to_dict("index"))
F21, M21 = KD[("2021", "Female")], KD[("2021", "Male")]
assert F21["p50"] == 35000 and M21["p50"] == 35000, "KAMIS gate: female and male dairy-breed medians expected equal in 2021"

# Menjo 2024: KDB P&L template constants and herd structure
check(MENJO, "In both counties, a male calf was sold at Ksh. 20000, while an in-calf heifer was sold at Ksh. 60000.", 10)
check(MENJO, "Price per heifer 60,000.0 (0) 294 60,000.0 (0) 174 Price per bull calf 20,000.0 (0) 294 20,000.0 (0) 174", 10)
check(MENJO, "Price per litre of milk 38.0 (0) 417 50.0 (0) 186", 10)
check(MENJO, "county based dairy data gathering and monitoring harmonized Profit and Loss (P&L) tool developed by the Kenya Dairy Board (KDB)", 5)
HEIFER_TPL, CALF_TPL = 60000, 20000
# Table 4: mean (conditional on N responding) and N; farms = N of 'Total number of dairy cows'
T4 = {"Nandi": dict(farms=437, lact=(2.5, 431), dry=(1.7, 301), ich=(1.5, 129), yrl=(1.5, 107), wean=(1.6, 94), calf=(1.9, 294)),
      "Makueni": dict(farms=300, lact=(2.0, 253), dry=(1.8, 168), ich=(1.5, 74), yrl=(1.6, 67), wean=(1.6, 117), calf=(1.8, 174))}
check(MENJO, "Lactating cows 2.5 (1.6) 431 2.0 (1.5) 253 Dry cows 1.7 (1.0) 301 1.8 (1.3) 168 In-calf heifers 1.5 (0.9) 129 1.5 (0.8) 74 "
             "Yearlings 1.5 (0.7) 107 1.6 (0.7) 67 Weaners 1.6 (0.8) 94 1.6 (1.0) 117 Calves 1.9 (1.0) 294 1.8 (1.2) 174", 10)
check(MENJO, "Total number of dairy cows 5.0 (3.4) 437 4.6 (4.2) 300", 10)
print(f"Menjo milk price Nandi 38 / Makueni 50 KSh/L vs KNBS national 2020 {MILK[2020]:.1f}, 2021 {MILK[2021]:.1f}, 2022 {MILK[2022]:.1f}, 2023 {MILK[2023]:.1f}")

# Ngigi 2005: herd structure (SDP survey) and Kiambu budget class prices
check(NGIGI, "Bulls Cows Heifers Male calves Heifer calves Total 0.23(0.67) 1.86(2.82) 0.96(1.75) 0.22(0.66) 0.30(0.75) 3.58(4.96)", 63)
check(NGIGI, "Cull cows Head 0.04 18000 720.00 Heifer Head 0.08 20,000 1,600.00 Female calf Head 0.2 11,000 2,200.00 Male calf Head 0.32 3000 960.00", 96)
check(NGIGI, "Livestock (1.45 cows, head) 35,702.00", 96)
check(NGIGI, "Cull cows Head 0.40 13555.00 5,435.56 Heifer Head 0.23 7400.00", 97)
check(NGIGI, "Livestock (2.6 cows) 35,705.00", 97)
r_kiambu = (35702 / 1.45) / 20000
r_nyand = (35705 / 2.6) / 7400
print(f"Ngigi capital value per cow / heifer sale price: Kiambu {r_kiambu:.2f}, Nyandarua {r_nyand:.2f}")

# Standard 2022 high bound
check(STD22, "An in-calf heifer at around six months of pregnancy can fetch between Sh100,000 to Sh250,000 making a good business case.")
check(STD22, "Apr 02, 2022")
STD_LO = 100000 * D(2022)

COW = dict(central=HEIFER_TPL, low=F21["p75"], high=STD_LO)
print(f"in-milk cow 2021: central {COW['central']:,.0f} (KDB-tool in-calf heifer; = KAMIS P90 {F21['p90']:,.0f}); "
      f"low {COW['low']:,.0f} (KAMIS P75); high {COW['high']:,.0f} (Standard 2022 lower bound x CPI {D(2022):.4f})")

YOUNG = F21["p50"]   # yearling / unbred heifer / bull: KAMIS dairy-breed median (same for both sexes)
CALF = CALF_TPL      # calves and weaners: KDB-tool bull-calf price


def herd_avg(structure, cow, ich):
    tot = sum(n for n, _ in structure.values())
    val = sum(n * {"cow": cow, "ich": ich, "young": YOUNG, "calf": CALF}[c] for n, c in structure.values())
    return val / tot, tot


STRUCT = {}
STRUCT["Ngigi 2005 (SDP survey)"] = {"bulls": (0.23, "young"), "cows": (1.86, "cow"), "heifers": (0.96, "young"),
                                     "male calves": (0.22, "calf"), "heifer calves": (0.30, "calf")}
for cty, t in T4.items():
    u = {c: v[0] * v[1] / t["farms"] for c, v in t.items() if c != "farms"}  # assumes non-responding farms hold 0
    STRUCT[f"Menjo 2024 {cty}"] = {"cows (lactating+dry)": (u["lact"] + u["dry"], "cow"), "in-calf heifers": (u["ich"], "ich"),
                                   "yearlings": (u["yrl"], "young"), "weaners+calves": (u["wean"] + u["calf"], "calf")}
HA = {}
for name, s in STRUCT.items():
    tot = sum(n for n, _ in s.values())
    cow_share = sum(n for n, c in s.values() if c == "cow") / tot
    HA[name] = {b: herd_avg(s, COW[b], COW[b] if b != "low" else COW["low"])[0] for b in ("central", "low", "high")}
    print(f"herd {name}: head={tot:.2f} cow share={cow_share:.2f} " + ", ".join(f"{a}={b:,.0f}" for a, b in HA[name].items()))
herd_central = st.median([h["central"] for h in HA.values()])
herd_low = min(h["low"] for h in HA.values())
herd_high = max(h["high"] for h in HA.values())
print(f"dairy herd average per head: central {herd_central:,.0f} low {herd_low:,.0f} high {herd_high:,.0f}")

# ---------------------------------------------------------------------------------------------
# 5. INDIGENOUS CHICKEN
# ---------------------------------------------------------------------------------------------
print("\n=== INDIGENOUS CHICKEN ===")
check(FAO, "conducted a study between October and December 2020", 5)
check(FAO, "Prices of ex-layers rage from KES 350 to KES 450, the mfalme variety are sold at about KES 500 per bird, while the kienyeji chicken goes for around KES 800.", 21)
check(FAO, "Indigenous birds attract higher prices, ranging from KES 900 to KES 1 000 per bird depending on the weight.", 21)
check(OMONDI, "Spent birds 808 (289.9) 527 (207.3)")
check(OMONDI, "Spent birds 317 (43.7) 488 (112.5)")
check(OMONDI, "Source: Author's survey, 2016")
check(STAR22, "We also sell mature hens that are out of the economic-laying cycle at Sh500 and cocks at Sh700.")
check(STAR22, "He says one-day old chicks sell at Sh100 each and one-month old chicks go for Sh250.")
check(STAR22, "they are subsidised because this is a government institution")
check(KNA19, "Farmers say indigenous chicken matures within five months and sells at between sh.800 and sh.1000.")
check_raw(KNA19, "2019-04-30")
check(KNA23, "For the birds, I sell between Sh. 800 for a hen and Sh. 1,000 for a cockerel, respectively")
check_raw(KNA23, "2023-07-27")
check(AGC20, "The price of a mature Improved kienyeji chicken is KES 800 and KES 600 per rooster and hen, respectively.")
check_raw(AGC20, '"datePublished":"2020-10-09')
check(BETT, "Primary/Local markets (KES/Kg) Secondary Markets (KES/Kg) Tertiary/terminal markets (KES/Kg) Minimum 80 100 150 Maximum 400 500 550 Average price 183 210 244")
check(OGALI, "The study was conducted in 225 indigenous chicken keeping households between August 2020 and July 2021 in Machakos and Busia Counties.")
check(OGALI, "Chicks and growers made up two thirds (69.1%) of the flock.")
check(MUJ, "1:4:4:3:6 (in Kenya)")
check(MUJ, "cock: hens: pullets: cockerels: chicks")

r_local_sec, r_local_term = 183 / 210, 183 / 244
ANCH = [  # (label, source, year, as reported, 2021 value, rural?)
    ("FAO 2020 traders pay farmers (supply mainly Bomet)", "fao2022", 2020, "800", 800 * D(2020)),
    ("FAO 2020 Nairobi trader sale x Bett local/terminal", "fao2022+bett2011", 2020, "900-1000 x 0.75", 950 * D(2020) * r_local_term),
    ("Omondi Kisumu 2016 spent indigenous birds, producer", "omondi2022", 2016, "527", 527 * D(2016)),
    ("KALRO 2022 spent hens/cocks mean (subsidised)", "star2022", 2022, "500 | 700", 600 * D(2022)),
    ("KNA 2019 Nakuru farmers, mature improved IC", "kna2019", 2019, "800-1000", 900 * D(2019)),
    ("Agcenture 2020 improved kienyeji hen/rooster mean", "agcenture2020", 2020, "600 | 800", 700 * D(2020)),
    ("KNA 2023 single farmer hen/cockerel mean", "kna2023", 2023, "800 | 1000", 900 * D(2023)),
]
for a in ANCH:
    print(f"  {a[0]:55s} {a[1]:18s} {a[2]} {a[3]:>16s} -> {a[4]:7.0f}")
print(f"  context (peri-urban): Omondi Thika 2016 808 -> {808 * D(2016):.0f}; FAO Kiambu producer 800-1200 -> {1000 * D(2020):.0f}; prior default 849")
vals = [a[4] for a in ANCH]
ic_central = round(st.median(vals), -1)
ic_low = round(600 * D(2022), -1)          # KALRO spent-bird mean
ic_high = round(900 * D(2019), -1)         # KNA 2019 farmers' mid
print(f"rural mature IC: median of anchors {st.median(vals):.0f} -> {ic_central:.0f}; low {ic_low:.0f}; high {ic_high:.0f}; "
      f"ratio to peri-urban 849 = {ic_central / 849:.2f} (Bett local/secondary {r_local_sec:.2f}, local/terminal {r_local_term:.2f})")

# flock average
ratio = dict(cock=1, hen=4, pullet=4, cockerel=3, chick=6)
n = sum(ratio.values())
sh_adult, sh_grower, sh_chick = (ratio["cock"] + ratio["hen"]) / n, (ratio["pullet"] + ratio["cockerel"]) / n, ratio["chick"] / n
print(f"flock shares (Mujyambere Kenya 1:4:4:3:6): adult {sh_adult:.3f} grower {sh_grower:.3f} chick {sh_chick:.3f}; "
      f"chicks+growers {sh_grower + sh_chick:.3f} vs Ogali 2020-21 0.691")
chick_lo, chick_hi = 100 * D(2022), 250 * D(2022)
chick_c = (chick_lo + chick_hi) / 2


def flock(adult, chick):
    grower = (chick_hi + adult) / 2   # assumption: grower midway between a month-old chick and an adult
    return sh_adult * adult + sh_grower * grower + sh_chick * chick, grower


fl_c, gr_c = flock(ic_central, chick_c)
fl_lo, _ = flock(ic_low, chick_lo)
fl_hi, _ = flock(ic_high, chick_hi)
print(f"chick value {chick_lo:.0f}-{chick_hi:.0f} (central {chick_c:.0f}); grower central {gr_c:.0f}; "
      f"flock average per bird central {fl_c:.0f} low {fl_lo:.0f} high {fl_hi:.0f}; flock/adult = {fl_c / ic_central:.2f}")

# spent layer cross-check (Omondi 2016 now deflatable)
lay = [400 * D(2020), 317 * D(2016), 488 * D(2016)]
print(f"spent layer: FAO {lay[0]:.0f}, Omondi Thika {lay[1]:.0f}, Kisumu {lay[2]:.0f}; median {st.median(lay):.0f}")

# ---------------------------------------------------------------------------------------------
# 6. Outputs
# ---------------------------------------------------------------------------------------------
R = lambda x: float(round(x, -2)) if x >= 5000 else float(round(x, -1))  # noqa: E731
rec = [
    dict(species="cattle", system_zone="dairy, in-milk crossbred/exotic cow (per cow, highland smallholder)",
         recommended_2021_kes=R(COW["central"]), low=R(COW["low"]), high=R(COW["high"]),
         basis="farm-gate replacement value of a productive dairy female",
         rationale=(f"KES 60,000 is the in-calf-heifer price fixed in the KDB/KDPA/State Dept. Livestock dairy P&L tool used by Menjo et al. 2024 "
                    f"(Nandi and Makueni, SD = 0, data year not stated; its milk prices 38/50 KSh/L sit between KNBS 2021 {MILK[2021]:.0f} and 2022 {MILK[2022]:.1f}). "
                    f"It equals the KAMIS 2021 P90 of highland dairy-breed females ({F21['p90']:,.0f}, n={F21['n']}). An in-calf heifer is used as the cow value: "
                    f"Ngigi 2005 budgets put capital value per cow at {r_kiambu:.2f}-{r_nyand:.2f}x the heifer sale price, so this is conservative. "
                    f"Low = KAMIS P75 {F21['p75']:,.0f}; high = Standard (Apr 2022) lower bound for a 6-month-pregnant heifer, 100,000 x CPI {D(2022):.3f}."),
         source_ids="menjo2024_jagst_dairy_nandi_makueni;kamis_livestock_2019_2025;ngigi_2005_smallholder_dairy;standard2022_heifers_kangethe;ES2025;knbs_farm_prices"),
    dict(species="cattle", system_zone="dairy herd average (per dairy head, all classes, highland smallholder)",
         recommended_2021_kes=R(herd_central), low=R(herd_low), high=R(herd_high),
         basis="herd-weighted stock value per dairy head",
         rationale=(f"Class values: cow {COW['central']:,.0f}; in-calf heifer {HEIFER_TPL:,.0f}; yearling/unbred heifer/bull {YOUNG:,.0f} "
                    f"(KAMIS 2021 highland dairy-breed median, identical for females and males, i.e. market young-stock value); calf/weaner {CALF:,.0f} "
                    f"(KDB-tool bull-calf price). Weighted by three herd structures: Ngigi 2005 SDP (cows 52 %) -> {HA['Ngigi 2005 (SDP survey)']['central']:,.0f}; "
                    f"Menjo Nandi -> {HA['Menjo 2024 Nandi']['central']:,.0f}; Menjo Makueni -> {HA['Menjo 2024 Makueni']['central']:,.0f}; median taken. "
                    "Low/high swap the cow and in-calf-heifer value for the low/high in-milk-cow bound and take the min/max across structures."),
         source_ids="menjo2024_jagst_dairy_nandi_makueni;kamis_livestock_2019_2025;ngigi_2005_smallholder_dairy;standard2022_heifers_kangethe;ES2025"),
    dict(species="chicken_indigenous", system_zone="rural smallholder free-range (kienyeji), mature bird",
         recommended_2021_kes=R(ic_central), low=R(ic_low), high=R(ic_high), basis="farm-gate (rural)",
         rationale=(f"Median of seven 2021-deflated anchors ({', '.join(f'{v:.0f}' for v in sorted(vals))}): FAO 2020 traders paying farmers (Bomet supply), "
                    f"FAO Nairobi trader price x Bett 2011 local/terminal market ratio {r_local_term:.2f}, Omondi Kisumu 2016 x CPI {D(2016):.3f}, KALRO 2022 spent-bird sale, "
                    "KNA 2019 Nakuru farmers, Agcenture 2020, KNA 2023 farmer. "
                    f"Rural/peri-urban = {ic_central / 849:.2f}, matching Bett's local/secondary market ratio {r_local_sec:.2f}. "
                    f"Low = KALRO subsidised spent-bird mean 600 x CPI {D(2022):.3f}; high = KNA 2019 farmers' mid 900 x CPI {D(2019):.3f}. No rural survey with a per-bird price for 2019-2022 was found."),
         source_ids="fao2022_poultry_business_models_kenya;bett2011_lrrd_ic_hedonic;omondi2022_poultry_thika_kisumu;star2022_kalro_indigenous_chicken;kna2019_nakuru_poultry_crossroads;agcenture2020_kienyeji_costs;kna2023_indigenous_poultry_farmer;knbs_es2021;ES2022;ES2025"),
    dict(species="chicken_indigenous", system_zone="rural smallholder free-range (kienyeji), flock average per bird (chicks+growers+adults)",
         recommended_2021_kes=R(fl_c), low=R(fl_lo), high=R(fl_hi), basis="farm-gate (rural), flock-weighted",
         rationale=(f"Kenya flock ratio cock:hen:pullet:cockerel:chick 1:4:4:3:6 (Mujyambere et al. 2022) -> adults {sh_adult:.0%}, growers {sh_grower:.0%}, chicks {sh_chick:.0%}; "
                    f"chicks+growers {sh_grower + sh_chick:.0%} vs 69.1 % in Machakos/Busia Aug 2020-Jul 2021 (Ogali et al. 2022). "
                    f"Chick {chick_lo:.0f}-{chick_hi:.0f} (KALRO 2022 day-old 100 / month-old 250 x CPI); grower = midpoint of month-old chick and adult (assumption). "
                    f"Flock/adult = {fl_c / ic_central:.2f}. Use this value only where the engine counts all birds (census heads include chicks)."),
         source_ids="mujyambere2022_psj_local_chickens_ea;ogali2022_jvmah_machakos_busia;star2022_kalro_indigenous_chicken;ES2025"),
    dict(species="chicken_indigenous", system_zone="peri-urban (Kiambu/Nairobi supply chain), mature bird",
         recommended_2021_kes=849.0, low=R(527 * D(2016)), high=R(1200 * D(2020)), basis="farm-gate (peri-urban)",
         rationale=(f"Unchanged central from live_prices round (FAO 2020 800 x CPI {D(2020):.3f}). Low now deflated: Omondi Kisumu 2016 527 x CPI {D(2016):.3f}; "
                    f"high = FAO Kiambu producer 1,200 x CPI. Omondi Thika 2016 808 x CPI = {808 * D(2016):.0f} supports the central."),
         source_ids="fao2022_poultry_business_models_kenya;omondi2022_poultry_thika_kisumu;knbs_es2021;ES2022"),
    dict(species="chicken_layer", system_zone="commercial layer (value as spent hen)",
         recommended_2021_kes=R(st.median(lay)), low=R(min(lay)), high=R(max(lay)), basis="farm-gate",
         rationale=(f"FAO 2020 ex-layers 350-450 (mid x CPI = {lay[0]:.0f}); Omondi 2016 spent layers Thika 317 / Kisumu 488 x CPI {D(2016):.3f} = {lay[1]:.0f} / {lay[2]:.0f}. "
                    "Median of the three; cull value only, an in-lay hen is worth more to the farm. No rural layer price found."),
         source_ids="fao2022_poultry_business_models_kenya;omondi2022_poultry_thika_kisumu;knbs_es2021;ES2025"),
]
with open(os.path.join(HERE, "livestock_gaps_recommended.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["species", "system_zone", "recommended_2021_kes", "low", "high", "basis", "rationale", "source_ids"])
    w.writeheader()
    w.writerows(rec)
with open(os.path.join(HERE, "sources_livestock_gaps.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status",
                                       "pages_used", "used_for", "notes"])
    w.writeheader()
    w.writerows(SRC)
# every source id cited in a recommendation must be logged as cached
logged = {s["source_id"]: s["access_status"] for s in SRC}
for r in rec:
    for sid in r["source_ids"].split(";"):
        assert logged.get(sid) == "cached", (sid, logged.get(sid))
print("\nwrote livestock_gaps_recommended.csv, sources_livestock_gaps.csv")
for r in rec:
    print(f"  {r['species']:20s} {r['system_zone'][:70]:70s} {r['recommended_2021_kes']:>8,.0f} [{r['low']:,.0f} - {r['high']:,.0f}]")
