"""Build 2021 live-animal price evidence (KES/head) for species the valuation engine values weakly.

Inputs (all cached under cache/; nothing fetched here):
  * cache/kamis_livestock_2019_2025.csv  - KAMIS per-head records (kamis_livestock_fetch.py)
  * literature / news pages cached as cache/<source_id>.<ext>
  * cache/ES2022.pdf, cache/ES2025.pdf  - KNBS CPI (Table 3.22) for deflators
  * knbs_farm_prices.csv                 - KNBS producer prices (beef, pig meat) for deflators
  * county_zone_map.csv                  - county -> zone
  * ndma/ndma_county_price_summary.csv   - independent same-county reference for the KAMIS gate

Outputs:
  sources_live_prices.csv, live_prices_evidence.csv, live_prices_recommended.csv,
  live_prices_kamis_summary.csv, live_prices_kamis_gate_ndma.csv

Every literature number is checked: the verbatim quote must occur in the cached source text
(whitespace/quote normalised) or the script stops. Rerun:
  /Users/pstewarda/miniforge3/bin/python live_prices_build.py
"""
import csv, hashlib, html, os, re, sys
import fitz
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
ACCESSED = "2026-10-15"

# --------------------------------------------------------------------------------------------
# 1. Source registry
# --------------------------------------------------------------------------------------------
SOURCES = [
    dict(source_id="kamis_livestock_2019_2025", local="kamis_livestock_2019_2025.csv",
         citation="Ministry of Agriculture and Livestock Development (MoALD). Kenya Agricultural Market Information System (KAMIS), market price search, products Cattle(140) Sheep(167) Goat(168) Donkey(169) Camel(186) Rabbit(187) Pigs(211), 2019-2025.",
         url="https://kamis.kilimo.go.ke/site/market_search?product[]=<id>&start=YYYY-01-01&end=YYYY-12-31&per_page=3000[&county[]=<name>]", doi="",
         pages_used="all records; raw HTML pages in cache/kamis_raw/", used_for="cattle (beef/dairy breeds), goat, sheep, donkey, pigs 2021 primary-market per-head prices",
         notes="Public, no login. 'Wholesale' column carries KES/Head. Livestock series start 2021-05-24 (no 2019-2020 rows). Grade 1-5 undefined on the site."),
    dict(source_id="kamis_about", local="kamis_about.html", citation="KAMIS. About page.",
         url="https://kamis.kilimo.go.ke/index.php/site/about", doi="", pages_used="html", used_for="KAMIS description", notes=""),
    dict(source_id="fao2022_poultry_business_models_kenya", local="fao2022_poultry_business_models_kenya.pdf",
         citation="FAO. 2022. Africa Sustainable Livestock 2050: Business models along the poultry value chain in Kenya - Evidence from Kiambu and Nairobi City Counties. Rome.",
         url="https://openknowledge.fao.org/server/api/core/bitstreams/030bd802-5e31-4957-9aaf-f790a6ecca81/content", doi="",
         pages_used="5, 16, 21, 23", used_for="broiler, ex-layer (spent hen), indigenous chicken live-bird prices, Oct-Dec 2020", notes="CC BY-NC-SA 3.0 IGO"),
    dict(source_id="omondi2022_poultry_thika_kisumu", local="omondi2022_poultry_thika_kisumu.html",
         citation="Omondi, S.O. 2022. Poultry value chain in two medium-sized cities in Kenya; insights from cluster theory. Frontiers in Veterinary Science 9:601299.",
         url="https://pmc.ncbi.nlm.nih.gov/articles/PMC9101465/", doi="10.3389/fvets.2022.601299",
         pages_used="Table 4", used_for="spent layer and indigenous bird prices, Thika and Kisumu, 2016 survey", notes="2016 prices; cross-check only"),
    dict(source_id="carder2019_donkey_hide", local="carder2019_donkey_hide.html",
         citation="Carder, G., Ingasia, O., Ngenoh, E., Theuri, S., Rono, D., Langat, P. 2019. The emerging trade in donkey hide: an opportunity or a threat for communities in Kenya? Agricultural Sciences 10(9).",
         url="https://www.scirp.org/html/2-3002533_95105.htm", doi="10.4236/as.2019.109087",
         pages_used="Methods; Results (household survey)", used_for="donkey purchase price, Aug 2018, 5 counties", notes=""),
    dict(source_id="star2020_donkey_prices", local="star2020_donkey_prices.html",
         citation="The Star (Kenya). 8 Sep 2020. Donkey prices up by Sh10,000 after ban on slaughter and meat export.",
         url="https://www.the-star.co.ke/news/2020-09-08-donkey-prices-up-by-sh10000-after-ban-on-slaughter-and-meat-export", doi="",
         pages_used="html", used_for="donkey price context around the 2020 slaughter ban", notes="press; figures attributed to a welfare-group chairman"),
    dict(source_id="kithuka2026_donkey_value_chain", local="kithuka2026_donkey_value_chain.html",
         citation="Kithuka, J.M., Wachira, T.M., Murungi, M.K., Onono, J.O. 2026. Understanding donkey value chain in Kenya: mapping, governance, challenges, and equity. Tropical Animal Health and Production 58:393.",
         url="https://pmc.ncbi.nlm.nih.gov/articles/PMC13346252/", doi="10.1007/s11250-026-05195-3",
         pages_used="Results: Donkey valuation; Fig. 3 caption", used_for="donkey price range (fieldwork year not stated; USD at KES 130)", notes="cross-check only"),
    dict(source_id="gichuyia2026_busia_pork", local="gichuyia2026_busia_pork.html",
         citation="Gichuyia, C.M., Thomas, L.F., Onono, J.O., Bor, N.K., Odinga, C.O., Fevre, E.M. 2026. A farm-to-fork assessment of risk-related food safety practices in a smallholder pork value chain in rural western Kenya. Frontiers in Sustainable Food Systems 10:1851633.",
         url="https://www.frontiersin.org/journals/sustainable-food-systems/articles/10.3389/fsufs.2026.1851633/full", doi="10.3389/fsufs.2026.1851633",
         pages_used="Table 2", used_for="price per live pig bought by Busia pork retailers from farms, 2018", notes=""),
    dict(source_id="standard2019_pig_farmers_choice", local="standard2019_pig_farmers_choice.html",
         citation="The Standard (FarmKenya). 14 Dec 2019. Yes, pig rearing has fat returns if you do it well.",
         url="https://www.standardmedia.co.ke/farmkenya/article/2001353201/yes-pig-rearing-has-fat-returns-if-you-do-it-well", doi="",
         pages_used="html", used_for="Farmers Choice contract price per kg dead weight (commercial pigs)", notes="single-farm press account"),
    dict(source_id="lukuyu2019_dairy_western_kenya", local="lukuyu2019_dairy_western_kenya.html",
         citation="Lukuyu, M.N., Gibson, J.P., Savage, D.B., Rao, E.J.O., Ndiwa, N., Duncan, A.J. 2019. Farmers' perceptions of dairy cattle breeds, breeding and feeding strategies: a case of smallholder dairy farmers in western Kenya. East African Agricultural and Forestry Journal 83:351.",
         url="https://pmc.ncbi.nlm.nih.gov/articles/PMC7099927/", doi="10.1080/00128325.2019.1659215",
         pages_used="Results (animal sourcing); Methods", used_for="dairy animal purchase cost by channel, 2011 survey", notes="2011 prices; context only, no deflator in cache for 2011"),
    dict(source_id="menjo2024_jagst_dairy_nandi_makueni", local="menjo2024_jagst_dairy_nandi_makueni.pdf",
         citation="Menjo, D.K., Bett, R.C., Malenje, E.M., Gicheha, M.G., Njonge, F.K. 2024. Economic analysis of smallholder dairy cattle farms: case study of Nandi and Makueni Counties in Kenya. Journal of Agriculture Science & Technology 23(5):1-21.",
         url="https://ojs.jkuat.ac.ke/index.php/JAGST/article/download/708/385/6098", doi="10.4314/jagst.v23i5.1",
         pages_used="10", used_for="in-calf heifer and male calf sale price", notes="data year not stated in paper (published 2024)"),
    dict(source_id="ES2022", local="ES2022.pdf", citation="KNBS. 2022. Economic Survey 2022. Table 3.22 Consumer Price Indices Kenya, 2017-2021.",
         url="https://www.knbs.or.ke/wp-content/uploads/2023/09/2022-Economic-Survey.pdf", doi="", pages_used="111 (printed 77)", used_for="CPI deflator 2017-2021", notes="already cached by README_evidence.md"),
    dict(source_id="ES2025", local="ES2025.pdf", citation="KNBS. 2025. Economic Survey 2025. Table 3.22 Consumer Price Indices Kenya, 2020-2024.",
         url="https://www.knbs.or.ke/wp-content/uploads/2025/05/2025-Economic-Survey.pdf", doi="", pages_used="129 (printed 89)", used_for="CPI deflator 2020-2024", notes="already cached by README_evidence.md"),
    dict(source_id="knbs_farm_prices", local="../knbs_farm_prices.csv", citation="KNBS Statistical Abstract 2025 Table 7.8 / Economic Survey Table 7.4 producer prices (extracted by build_knbs_prices.py).",
         url="", doi="", pages_used="SA2025 p222; ES2025 p232", used_for="beef and pig-meat producer-price deflators", notes="derived file in this directory"),
    dict(source_id="ndma_county_price_summary", local="../ndma/ndma_county_price_summary.csv", citation="NDMA county Drought Early Warning bulletins 2019-2021 (extracted by ndma/ndma_extract_prices.py).",
         url="https://knowledgeweb.ndma.go.ke/", doi="", pages_used="summary file", used_for="independent same-county reference for KAMIS gate", notes="licence unresolved; internal evidence only"),
]
BLOCKED = [
    dict(source_id="ngenoh_sciencedirect_ic2023", citation="Characterization of indigenous chicken production and related constraints: insights from smallholder households in rural Kenya. Scientific African (2023).",
         url="https://www.sciencedirect.com/science/article/pii/S2468227623001734", access_status="blocked", notes="HTTP 403 to scripted fetch; not used"),
    dict(source_id="onono_broiler_economics_rg", citation="Onono, J.O. Economics and welfare of broiler chicken from selected farms in Kenya (ResearchGate).",
         url="https://www.researchgate.net/publication/368408905", access_status="blocked", notes="ResearchGate; not fetched; search-snippet figures (327-390 KSh/bird) NOT used"),
]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def norm(s):
    s = html.unescape(s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"[\s   ]+", " ", s).strip()


_text_cache = {}


def text_of(local, page=None):
    p = os.path.join(C, local)
    key = (p, page)
    if key in _text_cache:
        return _text_cache[key]
    if p.endswith(".pdf"):
        d = fitz.open(p)
        t = d[page - 1].get_text() if page else "".join(pg.get_text() for pg in d)
    else:
        s = open(p, encoding="utf-8", errors="replace").read()
        s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", s)
        t = re.sub(r"<[^>]+>", " ", s)
    _text_cache[key] = norm(t)
    return _text_cache[key]


def check_quote(local, quote, page=None):
    if norm(quote) not in text_of(local, page):
        sys.exit(f"QUOTE NOT FOUND in {local} p{page}: {quote!r}")


# --------------------------------------------------------------------------------------------
# 2. Deflators (deterministic extraction)
# --------------------------------------------------------------------------------------------
def cpi_kenya():
    out = {}
    t = fitz.open(os.path.join(C, "ES2022.pdf"))[110].get_text()
    blk = t[t.index("Table 3.22: Consumer Price Indices Kenya"):]
    nums = re.findall(r"[\d.]+", blk[blk.index("Annual Average"):])[:5]
    out.update(dict(zip(range(2017, 2022), map(float, nums))))
    t = fitz.open(os.path.join(C, "ES2025.pdf"))[128].get_text()
    # page holds Tables 3.20, 3.21, 3.22 (captions at foot); the third 'Annual Average' row is Table 3.22
    aa = [m.end() for m in re.finditer(r"Annual Average", t)]
    assert len(aa) == 3 and "Table 3.22: Consumer Price Indices Kenya" in t
    nums = re.findall(r"[\d.]+", t[aa[2]:])[:5]
    v25 = dict(zip(range(2020, 2025), map(float, nums)))
    for y in (2020, 2021):  # gate: overlapping years agree across editions
        assert abs(v25[y] - out[y]) < 0.01, (y, v25[y], out[y])
    out.update(v25)
    return out


CPI = cpi_kenya()
kfp = pd.read_csv(os.path.join(HERE, "knbs_farm_prices.csv"))
sa = kfp[(kfp.edition == "SA2025") & (kfp.table_id == "Table 7.8")]
BEEF = {int(r.year): float(r.value) for r in sa[sa.commodity_as_printed == "Beef"].itertuples()}
PIG = {int(r.year): float(r.value) for r in sa[sa.commodity_as_printed == "Pig Meat"].itertuples()}
assert BEEF[2021] == 448.4 and PIG[2021] == 245.5


def defl(kind, y):
    s = {"cpi": CPI, "beef": BEEF, "pig": PIG}[kind]
    return s[2021] / s[y]


# --------------------------------------------------------------------------------------------
# 3. KAMIS 2021 aggregation
# --------------------------------------------------------------------------------------------
k = pd.read_csv(os.path.join(C, "kamis_livestock_2019_2025.csv"), dtype=str)
k["p"] = pd.to_numeric(k.wholesale_kes, errors="coerce")
k["year"] = k.date.str[:4]
k = k[(k.county != "test") & (k.wholesale_unit == "Head") & k.p.notna()].copy()
key_cols = ["market", "commodity", "classification", "grade", "sex", "wholesale", "supply_volume", "county", "date"]
n0 = len(k)
k = k.drop_duplicates(subset=key_cols)
n_dup = n0 - len(k)
BAND = {"Cattle": (3000, 300000), "Goat": (500, 40000), "Sheep": (500, 40000), "Donkey": (1000, 100000),
        "Camel": (10000, 300000), "Pigs": (500, 100000), "Rabbit": (50, 5000)}
k["in_band"] = [BAND[c][0] <= p <= BAND[c][1] for c, p in zip(k.commodity, k.p)]
zmap = pd.read_csv(os.path.join(HERE, "county_zone_map.csv"))
zmap["key"] = zmap.county.str.lower().str.replace("'", "").str.replace(" ", "-")
k["key"] = k.county.str.lower().str.replace("'", "")
k = k.merge(zmap[["key", "zone", "county"]].rename(columns={"county": "county_std"}), on="key", how="left")
assert k.zone.notna().all(), k[k.zone.isna()].county.unique()
DAIRY = {"Friesian", "Ayrshire", "Guernsey", "Jersey", "Exotic"}
LOCAL = {"Zebu", "Boran", "Sahiwal", "Somali spotted", "Mixed"}


def breed_group(r):
    if r.commodity != "Cattle":
        return "all"
    c = (r.classification or "").strip()
    return "dairy_breed" if c in DAIRY else "local_or_cross" if c in LOCAL else "unclassified"


k["breed_group"] = [breed_group(r) for r in k.itertuples()]
k21 = k[(k.year == "2021") & k.in_band]
n_out = int(((k.year == "2021") & ~k.in_band).sum())


def summarise(df, label, min_n=10):
    cm = df.groupby("county_std").p.agg(["median", "size"]).reset_index()
    cm = cm[cm["size"] >= min_n]
    return dict(label=label, n_records=len(df), n_counties=len(cm),
                median_records=df.p.median(), q25_records=df.p.quantile(.25), q75_records=df.p.quantile(.75),
                mean_records=df.p.mean(),
                median_of_county_medians=cm["median"].median() if len(cm) else None,
                q25_county_medians=cm["median"].quantile(.25) if len(cm) else None,
                q75_county_medians=cm["median"].quantile(.75) if len(cm) else None,
                share_bulk_20210524=(df.date == "2021-05-24").mean(),
                median_excl_bulk=df[df.date != "2021-05-24"].p.median())


rows = []
for (sp, zone, bg, sex), g in k21.groupby(["commodity", "zone", "breed_group", "sex"]):
    rows.append(dict(species=sp, zone=zone, breed_group=bg, sex=sex, **summarise(g, "z")))
for (sp, zone, bg), g in k21.groupby(["commodity", "zone", "breed_group"]):
    rows.append(dict(species=sp, zone=zone, breed_group=bg, sex="all", **summarise(g, "z")))
for (sp, bg), g in k21.groupby(["commodity", "breed_group"]):
    rows.append(dict(species=sp, zone="national", breed_group=bg, sex="all", **summarise(g, "z")))
summ = pd.DataFrame(rows).drop(columns="label").sort_values(["species", "zone", "breed_group", "sex"])
summ.to_csv(os.path.join(HERE, "live_prices_kamis_summary.csv"), index=False, float_format="%.1f")

# 2022 deflated to 2021 by the KNBS beef producer price (stability report, cattle/goat/sheep)
k22 = k[(k.year == "2022") & k.in_band]
stab = {}
for sp in ["Cattle", "Goat", "Sheep", "Donkey"]:
    for zone in ["highland-high-potential", "semi-arid", "arid"]:
        a = k21[(k21.commodity == sp) & (k21.zone == zone)].p.median()
        b = k22[(k22.commodity == sp) & (k22.zone == zone)].p.median()
        stab[(sp, zone)] = (a, b, b * defl("beef", 2022) if b == b else None)

# Gate: KAMIS 2021 county median vs NDMA 2021 county median (independent source, same county & year)
nd = pd.read_csv(os.path.join(HERE, "ndma", "ndma_county_price_summary.csv"))
gate = []
for sp, item in [("Cattle", "cattle"), ("Goat", "goat"), ("Sheep", "sheep")]:
    km = k21[k21.commodity == sp].groupby("county_std").p.agg(kmed="median", kn="size").reset_index()
    m = km.merge(nd[nd.item == item][["county", "median_2021", "n_months_2021"]], left_on="county_std", right_on="county")
    for r in m.itertuples():
        if r.median_2021 == r.median_2021 and r.kn >= 10:
            gate.append(dict(species=sp, county=r.county_std, kamis_median_2021=r.kmed, kamis_n=r.kn,
                             ndma_median_2021=r.median_2021, ndma_n_months=r.n_months_2021,
                             ratio_kamis_over_ndma=r.kmed / r.median_2021))
gate = pd.DataFrame(gate)
gate.to_csv(os.path.join(HERE, "live_prices_kamis_gate_ndma.csv"), index=False, float_format="%.3f")


def S(sp, zone, bg="all", sex="all"):
    r = summ[(summ.species == sp) & (summ.zone == zone) & (summ.breed_group == bg) & (summ.sex == sex)]
    assert len(r) == 1, (sp, zone, bg, sex)
    return r.iloc[0]


# --------------------------------------------------------------------------------------------
# 4. Evidence rows
# --------------------------------------------------------------------------------------------
EV = []


def ev(species, system, region, year, price_as_reported, unit, basis, deflator, p2021, sid, page, quote, conf, check=True):
    src = next(s for s in SOURCES if s["source_id"] == sid)
    if check and quote:
        pg = int(page) if (src["local"].endswith(".pdf") and str(page).isdigit()) else None
        check_quote(src["local"], quote, pg)
    EV.append(dict(species=species, system=system, county_or_region=region, year=year, price_as_reported=price_as_reported,
                   unit=unit, basis=basis, deflator_used=deflator,
                   price_2021_kes=None if p2021 is None else round(p2021), source_id=sid, page=page, verbatim_quote=quote,
                   confidence=conf))


KQ = "computed from KAMIS records (see live_prices_kamis_summary.csv); query: product id, 2021-01-01..2021-12-31, by county"
for sp, zone, bg, sex, system in [
    ("Cattle", "highland-high-potential", "local_or_cross", "all", "highland non-dairy (zebu/Boran/Sahiwal/mixed)"),
    ("Cattle", "highland-high-potential", "local_or_cross", "Male", "highland non-dairy, males"),
    ("Cattle", "highland-high-potential", "local_or_cross", "Female", "highland non-dairy, females"),
    ("Cattle", "highland-high-potential", "unclassified", "all", "highland, breed unrecorded/'Other'"),
    ("Cattle", "highland-high-potential", "dairy_breed", "Female", "highland dairy breeds (Friesian/Ayrshire/Guernsey/Exotic), females"),
    ("Cattle", "highland-high-potential", "dairy_breed", "Male", "highland dairy breeds, males"),
    ("Cattle", "semi-arid", "dairy_breed", "Female", "semi-arid dairy breeds, females"),
    ("Cattle", "semi-arid", "local_or_cross", "all", "semi-arid non-dairy"),
    ("Cattle", "arid", "local_or_cross", "all", "arid non-dairy"),
    ("Goat", "highland-high-potential", "all", "all", "highland goats"),
    ("Sheep", "highland-high-potential", "all", "all", "highland sheep"),
    ("Goat", "semi-arid", "all", "all", "semi-arid goats"),
    ("Sheep", "semi-arid", "all", "all", "semi-arid sheep"),
    ("Donkey", "national", "all", "all", "all donkeys"),
    ("Donkey", "highland-high-potential", "all", "all", "highland donkeys"),
    ("Donkey", "semi-arid", "all", "all", "semi-arid donkeys"),
    ("Donkey", "arid", "all", "all", "arid donkeys"),
    ("Pigs", "national", "all", "all", "all pigs"),
]:
    r = S(sp, zone, bg, sex)
    v = r.median_of_county_medians if r.n_counties >= 3 else r.median_records
    conf = "high" if r.n_counties >= 8 and r.n_records >= 300 else "medium" if r.n_counties >= 3 and r.n_records >= 50 else "low"
    ev(sp.lower(), system, zone, 2021, f"{v:.0f}", "KES/head", "primary/secondary livestock market (KAMIS 'wholesale')", "none (2021)",
       v, "kamis_livestock_2019_2025", "n/a",
       f"{KQ}; n_records={r.n_records}, n_counties(>=10 rec)={r.n_counties}, record median={r.median_records:.0f}, record IQR={r.q25_records:.0f}-{r.q75_records:.0f}, "
       f"county-median IQR={r.q25_county_medians if r.q25_county_medians == r.q25_county_medians else float('nan'):.0f}-{r.q75_county_medians if r.q75_county_medians == r.q75_county_medians else float('nan'):.0f}",
       conf, check=False)

# Poultry - FAO 2022 (fieldwork Oct-Dec 2020), CPI 2020->2021
F = "fao2022_poultry_business_models_kenya"
check_quote(SOURCES[2]["local"], "conducted a study between October and December 2020", 5)
d20 = defl("cpi", 2020)
ev("chicken_broiler", "commercial broiler, farm gate", "Kiambu/Nairobi", 2020, "330-400", "KES/bird", "farm-gate", f"CPI 2021/2020={d20:.4f}", 365 * d20, F, 16,
   "The price for broilers ranges from KES 330 to KES 400 per bird depending on the buyer. Consumers who buy at the farm gate pay KES 400, while traders pay KES 330 to 350 per bird.", "medium")
ev("chicken_broiler", "commercial broiler, trader purchase from farm", "Kiambu/Nairobi", 2020, "340", "KES/bird", "farm-gate", f"CPI 2021/2020={d20:.4f}", 340 * d20, F, 23,
   "The trader buys broilers from farmers at KES 340 and sells each bird at KES 370.", "medium")
ev("chicken_layer", "ex-layer (spent hen), price paid to farmers", "Kiambu/Thika/Muranga/Kajiado supply", 2020, "350-450", "KES/bird", "farm-gate", f"CPI 2021/2020={d20:.4f}", 400 * d20, F, 21,
   "Prices of ex-layers rage from KES 350 to KES 450, the mfalme variety are sold at about KES 500 per bird, while the kienyeji chicken goes for around KES 800.", "medium")
ev("chicken_indigenous", "kienyeji, price paid to farmers by traders", "supply mainly Bomet", 2020, "800", "KES/bird", "farm-gate", f"CPI 2021/2020={d20:.4f}", 800 * d20, F, 21,
   "Prices of ex-layers rage from KES 350 to KES 450, the mfalme variety are sold at about KES 500 per bird, while the kienyeji chicken goes for around KES 800.", "medium")
ev("chicken_indigenous", "indigenous birds, producer sale", "Kiambu", 2020, "800-1200", "KES/bird", "farm-gate", f"CPI 2021/2020={d20:.4f}", 1000 * d20, F, 16,
   "Indigenous birds attract higher prices, ranging from KES 800 to KES 1 200 depending on the weight.", "medium")
ev("chicken_indigenous", "indigenous birds, trader sale (Nairobi market)", "Nairobi", 2020, "900-1000", "KES/bird", "secondary/terminal", f"CPI 2021/2020={d20:.4f}", 950 * d20, F, 21,
   "Indigenous birds attract higher prices, ranging from KES 900 to KES 1 000 per bird depending on the weight.", "medium")
ev("chicken_layer", "ex-layer, trader sale", "Nairobi", 2020, "400-480", "KES/bird", "secondary/terminal", f"CPI 2021/2020={d20:.4f}", 440 * d20, F, 21,
   "The prices for ex-layers range from KES 400 to KES 480.", "medium")
O = "omondi2022_poultry_thika_kisumu"
check_quote(SOURCES[3]["local"], "Source: Author's survey, 2016")
ev("chicken_layer", "spent layer, producer sale", "Thika | Kisumu", 2016, "317 | 488", "KES/bird", "farm-gate", "none (no 2016 CPI in cache; 2017 base)", None, O, "Table 4",
   "Spent birds 317 (43.7) 488 (112.5)", "low")
ev("chicken_indigenous", "indigenous 'spent birds', producer sale", "Thika | Kisumu", 2016, "808 | 527", "KES/bird", "farm-gate", "none (no 2016 CPI in cache)", None, O, "Table 4",
   "Spent birds 808 (289.9) 527 (207.3)", "low")

# Donkeys
D = "carder2019_donkey_hide"
check_quote(SOURCES[4]["local"], "conducted between 13 August and 24 August 2018 in five counties in Kenya; these were Kitui, Narok, Nyandarua, Kirinyaga and Bungoma")
d18 = defl("cpi", 2018)
ev("donkey", "household purchase price", "Kitui, Narok, Nyandarua, Kirinyaga, Bungoma", 2018, "10000 (range 1000-20000)", "KES/head", "farm-gate / local purchase",
   f"CPI 2021/2018={d18:.4f}", 10000 * d18, D, "Results",
   "Across all five counties, the median purchase price of a donkey was 10,000 KES (98 USD; range 1000 - 20,000 KES).", "medium")
ev("donkey", "household purchase price by county", "Kitui;Narok;Nyandarua;Kirinyaga;Bungoma", 2018, "10500;13000;9500;9500;10500", "KES/head", "farm-gate / local purchase",
   f"CPI 2021/2018={d18:.4f}", None, D, "Results",
   "The median purchase price (KES) at each county was as follows: Kitu, 10,500; Narok, 13,000; Nyandarua, 9500; Kirinyaga, 9500 and Bungoma, 10,500.", "medium")
ev("donkey", "pre-ban vs post-ban (Feb 2020) sale price", "national (press)", 2020, "7000-10000 -> 20000-25000", "KES/head", "unspecified", "none", None,
   "star2020_donkey_prices", "html",
   "Before the ban, a donkey was sold at Sh7,000-Sh10,000 but this has gone up to a high of Sh20,000-Sh25,000", "low")
ev("donkey", "adult draught/breeding donkeys", "Bungoma, Kitui, Nairobi, Kiambu, Narok, Turkana, Nakuru", "n.s. (pub. 2026)", "USD 76.92-230.76 (=KES 10,000-30,000 at 130)",
   "USD/head", "unspecified", "none (year not stated)", None, "kithuka2026_donkey_value_chain", "Results: Donkey valuation",
   "adult donkeys intended for draught power and breeding purposes were sold at prices ranging from USD 76.92 to 230.76", "low")

# Pigs
G = "gichuyia2026_busia_pork"
check_quote(SOURCES[7]["local"], "prices are quoted in Kenya shillings in 2018")
check_quote(SOURCES[7]["local"], "Average dressed weight per pig (Kg) 25.7 (25.2-26.3)")
dp18 = defl("pig", 2018)
ev("pig", "smallholder free-range, live pig bought by retailers", "Busia", 2018, "4316 (95% CI 4231-4401)", "KES/head", "farm-gate (retailer purchase)",
   f"KNBS pig-meat producer price 2021/2018={dp18:.4f}", 4316 * dp18, G, "Table 2", "Average price per pig (Ksh) 4,316 (4231-4,401)", "medium")
ev("pig", "smallholder, carcass-equivalent check", "Busia dressed weight x national price", 2021, f"25.7 kg x {PIG[2021]}", "KES/head", "producer (carcass)",
   "none (2021 price)", 25.7 * PIG[2021], "knbs_farm_prices", "SA2025 Table 7.8 p222",
   "", "low", check=False)
ev("pig", "commercial contract (Farmers Choice)", "Kiambu (single farm)", 2019, "147", "KES/kg dead weight", "processor (contract)", "n/a", None,
   "standard2019_pig_farmers_choice", "html", "at Sh147 per kilo of dead weight", "low")

# Dairy
L = "lukuyu2019_dairy_western_kenya"
check_quote(SOURCES[9]["local"], "survey was conducted during the months of March and April 2011")
ev("cattle_dairy", "dairy animal purchase cost by channel", "western Kenya", 2011, "16000 local; 25000 outside locality; 55500 large-scale farms (up to 100000)", "KES/head", "farm/market purchase",
   "none (2011; no deflator cached)", None, L, "Results",
   "The average cost of animals was KES 16 000 in the local markets and in neighbouring farms, KES 25 000 in markets outside the locality and KES 55 500 (but could be up to KES 100 000) from large-scale commercial dairy farms.", "low")
ev("cattle_dairy", "in-calf heifer; male calf", "Nandi, Makueni", "n.s. (pub. 2024)", "60000; 20000", "KES/head", "farm-gate", "none (year not stated)", None,
   "menjo2024_jagst_dairy_nandi_makueni", 10, "In both counties, a male calf was sold at Ksh. 20000, while an in-calf heifer was sold at Ksh. 60000.", "low")

evdf = pd.DataFrame(EV)
evdf.to_csv(os.path.join(HERE, "live_prices_evidence.csv"), index=False)

# --------------------------------------------------------------------------------------------
# 5. Recommended values
# --------------------------------------------------------------------------------------------
REC = []
GATE_RATIO = float(gate.ratio_kamis_over_ndma.median())  # KAMIS / NDMA, same county, 2021


def k_lo(r):
    """Low bound for a KAMIS-based value: the lower of the county-median Q1 and the median scaled down by the
    KAMIS-over-NDMA gate ratio (NDMA = primary-market 'medium-sized' animal, the farm-gate end of the range)."""
    return min(r.q25_county_medians, r.median_of_county_medians / GATE_RATIO)


def k_hi(r):
    """High bound: the higher of the county-median Q3 and the record mean (a herd value is a mean, not a median)."""
    return max(r.q75_county_medians, r.mean_records)


LOHI = "Low = min(county-median Q1, median / KAMIS-over-NDMA ratio {:.2f}); high = max(county-median Q3, record mean)."


def rec(species, system, v, lo, hi, basis, rationale, sids):
    REC.append(dict(species=species, system_zone=system, recommended_2021_kes=round(v, -1) if v >= 1000 else round(v),
                    low=round(lo, -1) if lo >= 1000 else round(lo), high=round(hi, -1) if hi >= 1000 else round(hi),
                    basis=basis, rationale=rationale, source_ids=";".join(sids)))


r = S("Cattle", "highland-high-potential", "local_or_cross")
rec("cattle", "highland non-dairy (zebu/crosses)", r.median_of_county_medians, k_lo(r), k_hi(r),
    "primary/secondary market, per head, all ages/sexes as traded",
    f"KAMIS 2021 median of {r.n_counties} highland county medians ({r.n_records} records). Replaces Behnke-2009 x beef-index 69,108, which is "
    f"{69108 / r.median_of_county_medians:.1f}x the observed 2021 market median. " + LOHI.format(GATE_RATIO),
    ["kamis_livestock_2019_2025"])
r = S("Cattle", "highland-high-potential", "dairy_breed", "Female")
rd = S("Cattle", "national", "dairy_breed")
rec("cattle", "dairy (exotic/crossbred females, highland)", r.median_of_county_medians, r.q25_records, 60000,
    "primary/secondary market, females of dairy breeds as traded; high = farm-gate in-calf heifer",
    f"KAMIS 2021 Friesian/Ayrshire/Guernsey/Exotic females in highland counties: median of {r.n_counties} county medians ({r.n_records} records). "
    "Market-traded dairy females include culls and young stock, so this is a floor for an in-milk cow; high bound = in-calf heifer KES 60,000 "
    "(Menjo et al. 2024, year not stated). Low = record 25th percentile.",
    ["kamis_livestock_2019_2025", "menjo2024_jagst_dairy_nandi_makueni"])
for sp, lab in [("Goat", "goat"), ("Sheep", "sheep")]:
    r = S(sp, "highland-high-potential")
    cur = 5699.39 if sp == "Goat" else 4699.7
    rec(lab, "highland", r.median_of_county_medians, k_lo(r), k_hi(r), "primary/secondary market, per head",
        f"KAMIS 2021 median of {r.n_counties} highland county medians ({r.n_records} records); current Behnke-indexed {cur:,.0f} is "
        f"{cur / r.median_of_county_medians:.2f}x this. " + LOHI.format(GATE_RATIO), ["kamis_livestock_2019_2025"])
r = S("Donkey", "national")
rec("donkey", "all zones", r.median_of_county_medians, min(k_lo(r), 9500 * d18), max(k_hi(r), 13000 * d18),
    "primary market / household purchase",
    f"KAMIS 2021 median of {r.n_counties} county medians ({r.n_records} records), corroborated by Carder et al. 2019 (Aug 2018 median 10,000 KES "
    f"x CPI {d18:.3f} = {10000 * d18:,.0f}). " + LOHI.format(GATE_RATIO) + " Both widened to the Carder county-median range 9,500-13,000 x CPI.",
    ["kamis_livestock_2019_2025", "carder2019_donkey_hide", "ES2022"])
rec("chicken_indigenous", "smallholder free-range (kienyeji), mature bird", 800 * d20, 527, 1200 * d20, "farm-gate",
    f"FAO 2022 (Oct-Dec 2020): traders pay farmers ~KES 800/bird (x CPI {d20:.3f}). Low = Kisumu 2016 producer price 527 (Omondi 2022, not deflated); "
    "high = upper Kiambu producer price 1,200 x CPI. Peri-urban supply chain; rural prices likely lower.",
    ["fao2022_poultry_business_models_kenya", "omondi2022_poultry_thika_kisumu", "ES2022", "ES2025"])
rec("chicken_layer", "commercial layer (value as spent hen)", 400 * d20, 350 * d20, 450 * d20, "farm-gate",
    f"FAO 2022: ex-layers bought from farmers at KES 350-450 (midpoint 400 x CPI {d20:.3f}). This is the cull value; an in-lay hen is worth more to the farm.",
    ["fao2022_poultry_business_models_kenya", "ES2025"])
rec("chicken_broiler", "commercial broiler, market-ready", 340 * d20, 330 * d20, 400 * d20, "farm-gate",
    f"FAO 2022: trader buys at KES 340; farm-gate range 330-400 (x CPI {d20:.3f}). A standing flock averages younger, lighter birds; treat as an upper bound for stock value.",
    ["fao2022_poultry_business_models_kenya", "ES2025"])
rec("pig", "smallholder (western Kenya, free-range/semi-intensive)", 4316 * dp18, 4231 * dp18, 25.7 * PIG[2021], "farm-gate (retailer purchase)",
    f"Gichuyia et al. 2026, Busia 2018 mean KES 4,316/pig x KNBS pig-meat producer index {dp18:.3f}. High = 25.7 kg dressed weight x KNBS 2021 producer pig-meat price {PIG[2021]}/kg. "
    "Commercial (Farmers Choice) pigs are heavier and worth more; no cached per-head 2021 figure.",
    ["gichuyia2026_busia_pork", "knbs_farm_prices"])
pd.DataFrame(REC).to_csv(os.path.join(HERE, "live_prices_recommended.csv"), index=False)

# --------------------------------------------------------------------------------------------
# 6. Source log
# --------------------------------------------------------------------------------------------
with open(os.path.join(HERE, "sources_live_prices.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status",
                                      "pages_used", "used_for", "notes"])
    w.writeheader()
    for s in SOURCES:
        p = os.path.normpath(os.path.join(C, s["local"]))
        w.writerow(dict(source_id=s["source_id"], citation=s["citation"], url=s["url"], doi=s["doi"], accessed_utc=ACCESSED,
                        local_path=os.path.relpath(p, HERE), sha256=sha(p), access_status="cached", pages_used=s["pages_used"],
                        used_for=s["used_for"], notes=s["notes"]))
    for b in BLOCKED:
        w.writerow(dict(source_id=b["source_id"], citation=b["citation"], url=b["url"], doi="", accessed_utc=ACCESSED, local_path="",
                        sha256="", access_status=b["access_status"], pages_used="", used_for="not used", notes=b["notes"]))

# --------------------------------------------------------------------------------------------
# 7. Console report
# --------------------------------------------------------------------------------------------
print("CPI", CPI)
print(f"KAMIS: exact duplicates dropped={n_dup}; 2021 out-of-band dropped={n_out}; 2021 records used={len(k21)}")
print("stability 2021 vs 2022 (2022 deflated by beef index):")
for kk, v in stab.items():
    print("  ", kk, [None if x is None else round(x) for x in v])
print("NDMA gate: n pairs", len(gate), "ratio median", round(gate.ratio_kamis_over_ndma.median(), 3),
      "share within 0.5-2x", round(((gate.ratio_kamis_over_ndma >= .5) & (gate.ratio_kamis_over_ndma <= 2)).mean(), 3))
print(gate.groupby("species").ratio_kamis_over_ndma.describe().round(2))
print(pd.DataFrame(REC)[["species", "system_zone", "recommended_2021_kes", "low", "high"]].to_string())
