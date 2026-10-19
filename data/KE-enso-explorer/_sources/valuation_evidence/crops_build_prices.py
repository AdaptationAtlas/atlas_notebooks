"""crop_price_evidence.csv + crop_price_recommended.csv (2021 KES per tonne, farm-gate).

Every value is parsed from a cached source or an in-repo dataset; nothing typed by hand except unit
conversions (bag weights are read from the row labels of the source table).

Sources (cache/ unless noted):
  afa_yearbook_2025.pdf        AFA Yearbook of Statistics 2025, "<crop> Production and Market Performance" tables
                               (average farm-gate and wholesale prices, total value, MT, 2019-2024); T36/T37 groundnuts
  hcd_hvr_2022_svg.zip         HCD Horticulture Validated Report 2022 T70 (vegetable) / T92 (fruit) farm-gate KES/kg
  moald_coffee_strategy_2024.pdf  MoALD Coffee Development & Marketing Strategy (Jan 2024): farmer average KES 86/kg cherry 2020/21
  standard_2026_nce_auction_6to1.html  The Standard (27 Aug 2026): industry benchmark 6 kg cherry : 1 kg clean coffee
  ktda_2022_bonus_ad.pdf       KTDA growers payment FY2021/22 vs FY2020/21 (AVERAGE/GRAND TOTAL row)
  knbs_napr_2025.pdf           T5.2.1(a) made tea and green leaf 2021 (conversion ratio)
  kamis_crops_2021.csv         KAMIS 2021 market records (crops_kamis_fetch.py)
  ../knbs_farm_prices.csv      KNBS ES Table 7.4 gross prices to farmers (in repo, built by build_knbs_prices.py)
  ../knbs_fx_kes_usd.csv       KNBS FX 2021
  ../../market_prices.parquet  FEWS NET FDW 2021 wholesale (in repo)
  ../../economic_valuation_prices.json  current default + method/FAO cross-checks (in repo)

Run: /Users/pstewarda/miniforge3/bin/python crops_build_prices.py
"""
import csv, json, os, re, statistics, zipfile, html
from collections import defaultdict

import fitz
import pdfplumber
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crops_svgtable import svg_rows
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EV = os.path.join(HERE, "crop_price_evidence.csv")
REC = os.path.join(HERE, "crop_price_recommended.csv")
ev = []

def add(crop, source_id, basis, value_kes_t, as_printed, unit, period, table, page, note="", tier=""):
    ev.append(dict(crop=crop, source_id=source_id, price_basis=basis, value_kes_per_t=round(value_kes_t, 2) if value_kes_t is not None else "",
                   value_as_printed=as_printed, unit_as_printed=unit, period=period, table_id=table, pdf_page=page, tier=tier, note=note))

def num(s):
    s = (s or "").replace(",", "").replace("*", "").strip()
    return float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else None

fx = {r["year"]: float(r["kes_per_usd"]) for r in csv.DictReader(open(os.path.join(HERE, "knbs_fx_kes_usd.csv")))
      } if "kes_per_usd" in open(os.path.join(HERE, "knbs_fx_kes_usd.csv")).readline() else None
if fx is None:
    rdr = list(csv.DictReader(open(os.path.join(HERE, "knbs_fx_kes_usd.csv"))))
    k = [c for c in rdr[0] if "kes" in c.lower() or "rate" in c.lower() or "value" in c.lower()][0]
    fx = {r["year"]: float(r[k]) for r in rdr}
FX21 = fx["2021"]

# ---------------------------------------------------------------------------------------------
# 1. AFA Yearbook 2025 market-performance tables
YB = {"Maize": 86, "Sorghum": 98, "Millet": 101, "Dry beans": 104, "Cowpeas": 107, "Green grams": 110,
      "Pigeon peas": 113, "Sweet potato": 115, "Cassava": 118, "Irish potato": 121}
pdf = pdfplumber.open(os.path.join(CACHE, "afa_yearbook_2025.pdf"))
yb_fg = {}; yb_wh = {}
for crop, p in YB.items():
    tb = [t for t in pdf.pages[p - 1].extract_tables() if t and t[0][0] == "Year"][0]
    yrs = tb[0]; j = yrs.index("2021")
    cap = re.search(r"Table \d+: [^\n]*Market Performance[^\n]*", pdf.pages[p - 1].extract_text()).group(0)
    rows = {(r[0] or "").replace("\n", " "): r for r in tb}
    def find(pat):
        ks = [k for k in rows if re.search(pat, k, re.I)]
        return rows[ks[0]] if ks else None, (ks[0] if ks else None)
    fg, fgl = find(r"Average Farm ?gate")
    wh, whl = find(r"Average Wholesale")
    tv, _ = find(r"Total Value")
    mt, _ = find(r"^MT")
    def per_t(label, v):
        m = re.search(r"(\d+)\s*kg", label, re.I)
        if m:
            return v / float(m.group(1)) * 1000, f"KES per {m.group(1)} kg bag"
        if re.search(r"per\s*Kg", label, re.I):
            return v * 1000, "KES per kg"
        raise ValueError(label)
    v = num(fg[j]); vt, u = per_t(fgl, v)
    implied = num(tv[j]) * 1e9 / num(mt[j]) if tv and mt else None
    note = f"implied total value / MT 2021 = {implied:,.0f} KES/t (ratio {vt / implied:.3f})" if implied else ""
    if crop == "Sweet potato":
        note += "; this table also prints a 'Price (KES)' row offset by one year; the 'Average Farm gate (98 kg bag)' row is used because it agrees with total value / MT"
    add(crop, "afa_yearbook_2025", "farm-gate (SDCDAR via AFA)", vt, fg[j], u, "2021", cap, p, note, tier="farmgate")
    yb_fg[crop] = vt
    if wh and num(wh[j]):
        wt, wu = per_t(whl, num(wh[j]))
        add(crop, "afa_yearbook_2025", "wholesale (SDCDAR via AFA)", wt, wh[j], wu, "2021", cap, p, "upper bound for farm-gate", tier="wholesale")
        yb_wh[crop] = wt

# Groundnuts: implied unit value = T37 value 2021 / T36 production 2021 (national totals)
t36 = [t for t in pdf.pages[55].extract_tables() if t and t[0][0] == "County"][0]
t37 = [t for t in pdf.pages[56].extract_tables() if t and t[0][0] == "County"][0]
j36 = t36[1].index("2021", 7); j37 = t37[1].index("2021")
gq = num(t36[-1][j36]); gv = num(t37[-1][j37])
assert t36[-1][0] == "Total" and t37[-1][0] == "Total"
add("Groundnut", "afa_yearbook_2025", "farm-gate value / production (AFA-NOCD)", gv * 1e6 / gq, f"{t37[-1][j37]} KES mn / {t36[-1][j36]} MT",
    "KES mn; MT", "2021", "Yearbook 2025 Table 37 Value of Groundnuts / Table 36 production (Total rows)", "56-57", tier="farmgate")
yb_fg["Groundnut"] = gv * 1e6 / gq

# ---------------------------------------------------------------------------------------------
# 2. KNBS ES Table 7.4 (preferred 2021) from the in-repo extract
for r in csv.DictReader(open(os.path.join(HERE, "knbs_farm_prices.csv"))):
    if r["year"] == "2021" and r["is_preferred"] == "1" and r["commodity"] in ("maize", "coffee", "tea"):
        crop = {"maize": "Maize", "coffee": "Coffee", "tea": "Tea (made tea equivalent)"}[r["commodity"]]
        add(crop, r["edition"].lower(), "KNBS gross price to farmers (" + r["price_basis"] + ")", float(r["value_kes_per_t"]), r["value"], r["unit"], "2021",
            f"{r['edition']} {r['table_id']}", r["pdf_page"], tier="gross")

# ---------------------------------------------------------------------------------------------
# 3. Coffee
d = fitz.open(os.path.join(CACHE, "moald_coffee_strategy_2024.pdf"))
t19 = d[18].get_text()
m = re.search(r"national\s+average of KES\s*(\d+)/kg of clean cherry in\s+(\d{4}/\d{4})", re.sub(r"\s+", " ", t19))
cherry = float(m.group(1)); cyear = m.group(2)
s = open(os.path.join(CACHE, "standard_2026_nce_auction_6to1.html"), encoding="utf-8", errors="replace").read()
st = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>", "", s))))
r61 = float(re.search(r"industry benchmark of (\d+) kg of cherry to 1 kg of clean coffee", st).group(1))
add("Coffee", "moald_coffee_strategy_2024", "net farmer payment per kg cherry x cherry:clean benchmark", cherry * r61 * 1000,
    f"KES {cherry:g}/kg cherry ({cyear}); {r61:g} kg cherry : 1 kg clean", "KES/kg cherry", cyear,
    "Coffee Development & Marketing Strategy (MoALD, Jan 2024) s.1/strategic objectives (p6, p19); ratio from The Standard 2026-08-27 (NCE report)", "6;19",
    "net of cooperative/miller/marketing deductions; 2020/21 coffee year (Oct-Sep)", tier="net_farmer")
yb_coffee = {}
pg = pdf.pages[23]
txt = pg.extract_text()
for yr in ("2020/21", "2021/22"):
    mm = re.search(re.escape(yr) + r"\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)\s+([\d,\.]+)", txt)
    vals = [num(v) for v in mm.groups()]
    # Weight auction, direct, value auction, direct, avg price auction, direct, total weight, total value, total avg price (USD/50kg)
    for k, lab in ((4, "auction"), (5, "direct sales"), (8, "combined")):
        add("Coffee", "afa_yearbook_2025", f"clean coffee sale price ({lab}), USD/50kg x KNBS 2021 FX", vals[k] / 50 * 1000 * FX21, f"USD {vals[k]}",
            "USD per 50 kg clean", yr, "Yearbook 2025 Table 6 Auctions and Direct Sales Volumes and Value 2014/15-2023/24", 24,
            f"FX {FX21} KES/USD (2021); gross of all deductions", tier="gross")
        yb_coffee[(yr, lab)] = vals[k] / 50 * 1000 * FX21

# ---------------------------------------------------------------------------------------------
# 4. Tea
kt = fitz.open(os.path.join(CACHE, "ktda_2022_bonus_ad.pdf"))[0].get_text()
g = re.search(r"AVERAGE/GRAND TOTAL\s+([\d,]+)\s+([\d,]+)\s+[-\d%]+\s+([\d\.]+)\s+([\d\.]+)", kt)
p22, p21 = float(g.group(3)), float(g.group(4))
add("Tea (green leaf)", "ktda_2022_bonus", "KTDA smallholder total payment per kg green leaf", p21 * 1000, g.group(4), "KES/kg GL", "FY2020/21 (Jul-Jun)",
    "KTDA Tea growers payment June 2022 FY, AVERAGE/GRAND TOTAL row", 1, tier="net_farmer")
add("Tea (green leaf)", "ktda_2022_bonus", "KTDA smallholder total payment per kg green leaf", p22 * 1000, g.group(3), "KES/kg GL", "FY2021/22 (Jul-Jun)",
    "KTDA Tea growers payment June 2022 FY, AVERAGE/GRAND TOTAL row", 1, tier="net_farmer")
n25 = fitz.open(os.path.join(CACHE, "knbs_napr_2025.pdf"))
ta = n25[86].get_text(); tc = n25[88].get_text()
made21 = float(re.search(r"Total\s+[\d,\.]+\s+([\d,\.]+)", ta).group(1).replace(",", ""))
gl21 = float(re.search(r"Grand Total\s+[\d,\.]+\s+([\d,\.]+)", tc).group(1).replace(",", ""))
ratio = gl21 / made21
es_tea = [e for e in ev if e["crop"].startswith("Tea (made")][0]["value_kes_per_t"]
add("Tea (green leaf)", "knbs_es2025+knbs_napr_2025", "KNBS black-tea gross price / green-leaf:made-tea ratio", es_tea / ratio,
    f"{es_tea:,.0f} KES/t made / {ratio:.3f}", "KES/t green leaf equivalent", "2021",
    "ES2025 T7.4 tea + NAPR2025 T5.2.1(a) made tea 2021 and T5.2.1(c) green leaf 2021 (p87, p89)", "87;89",
    f"made tea {made21:,.0f} kg; green leaf {gl21:,.0f} kg; gross of factory processing", tier="gross")
tea_pts = (p21 * 1000, p22 * 1000)

# ---------------------------------------------------------------------------------------------
# 5. FEWS NET 2021 wholesale medians (in-repo market_prices.parquet)
FEWS = {"Maize Grain (White)": ("Maize", 90), "Beans (Rosecoco)": ("Dry beans", 90), "Cowpeas (Red)": ("Cowpeas", 90),
        "Gram (Green)": ("Green grams", 90), "Cassava": ("Cassava", 99)}
mp = pq.read_table(os.path.join(ROOT, "market_prices.parquet")).to_pylist()
acc = defaultdict(list)
for r in mp:
    if r["year"] == 2021 and r["price_type"] == "Wholesale" and r["product"] in FEWS:
        acc[r["product"]].append((r["value_kes"], r["unit"], r["market"]))
for prod, xs in acc.items():
    crop, kg = FEWS[prod]
    units = {u for _, u, _ in xs}
    assert units == {f"{kg}_kg"}, units
    med = statistics.median(v for v, _, _ in xs)
    add(crop, "fewsnet_fdw_market_prices", "wholesale market (FEWS NET FDW)", med / kg * 1000, f"median {med:g}", f"KES per {kg} kg",
        "2021 (monthly obs)", "market_prices.parquet (FEWS NET FDW marketpricefacts)", "",
        f"n={len(xs)} obs, {len({m for _, _, m in xs})} markets", tier="wholesale")

# ---------------------------------------------------------------------------------------------
# 6. KAMIS 2021 (if fetched)
KAMIS = {"Dry maize": "Maize", "Red sorghum": "Sorghum", "White sorghum": "Sorghum", "Green grams": "Green grams",
         "Beans red haricot (wairimu)": "Dry beans", "Beans (yellow-green)": "Dry beans", "Beans rosecoco": "Dry beans",
         "Beans (mwitemania)": "Dry beans", "Beans (mwezi moja)": "Dry beans", "Beans (canadian wonder)": "Dry beans",
         "Beans rosecoco (nyayo)": "Dry beans", "Mixed beans": "Dry beans", "Beans (yellow)": "Dry beans",
         "Red irish potato": "Irish potato", "White irish potatoes": "Irish potato", "Sweet potatoes": "Sweet potato",
         "Cassava fresh": "Cassava", "Cassava chips (dry)": "Cassava chips (dry)", "Pigeon peas": "Pigeon peas", "Cowpeas": "Cowpeas",
         "Finger millet": "Millet", "Pearl rush millet": "Millet", "Ground nuts": "Groundnut", "Tea": "Tea", "Coffee": "Coffee"}
KPID = {"1": "Dry maize", "2": "Red sorghum", "56": "White sorghum", "10": "Green grams", "29": "Beans red haricot (wairimu)", "30": "Beans (yellow-green)",
        "64": "Beans rosecoco", "65": "Beans (mwitemania)", "66": "Beans (mwezi moja)", "67": "Beans (canadian wonder)", "183": "Beans rosecoco (nyayo)",
        "246": "Mixed beans", "269": "Beans (yellow)", "57": "Red irish potato", "163": "White irish potatoes", "59": "Sweet potatoes", "162": "Cassava fresh",
        "164": "Cassava chips (dry)", "188": "Pigeon peas", "189": "Cowpeas", "54": "Finger millet", "51": "Pearl rush millet", "12": "Ground nuts",
        "218": "Tea", "219": "Coffee"}  # product ids as queried in crops_kamis_fetch.py
kp = os.path.join(CACHE, "kamis_crops_2021.csv")
if os.path.exists(kp):
    kacc = defaultdict(lambda: defaultdict(list)); units = defaultdict(set)
    for r in csv.DictReader(open(kp, encoding="utf-8")):
        crop = KAMIS.get(KPID.get(r["product_id"], ""))
        if not crop:
            continue
        for kind in ("wholesale", "retail"):
            v, u = r[f"{kind}_kes"], r[f"{kind}_unit"]
            if v and u:
                units[(crop, kind)].add(u)
                if u.lower() in ("kg", "kgs"):
                    kacc[crop][kind].append(float(v))
    for crop, d2 in kacc.items():
        for kind, xs in d2.items():
            if len(xs) < 20:
                continue
            xs.sort()
            q1, med, q3 = xs[len(xs) // 4], statistics.median(xs), xs[3 * len(xs) // 4]
            add(crop, "kamis_2021", f"{kind} market (KAMIS)", med * 1000, f"median {med:g} (IQR {q1:g}-{q3:g})", "KES/kg", "2021",
                "KAMIS market_search 2021 (crops_kamis_fetch.py)", "", f"n={len(xs)} kg-priced obs; other units seen: {sorted({x for x in units[(crop, kind)] if x.lower() not in ('kg', 'kgs')})}",
                tier=kind)

# ---------------------------------------------------------------------------------------------
# 7. Current defaults and method/FAO cross-checks (in-repo json)
P = json.load(open(os.path.join(ROOT, "economic_valuation_prices.json")))["crops"]
for crop in ["Maize", "Dry beans", "Cowpeas", "Green grams", "Sorghum", "Irish potato", "Sweet potato", "Cassava", "Pigeon peas", "Millet",
             "Groundnut", "Coffee", "Tea (green leaf)"]:
    c = P[crop]
    add(crop, "economic_valuation_prices.json", f"CURRENT DEFAULT ({c['status']})", c["price_kes"], "", "KES/t", "", c["source"] or "", "", tier="current")
    if c["crosscheck"].get("fao_producer_price_kes_t"):
        add(crop, "economic_valuation_prices.json", "FAOSTAT producer price (2019-2023 median USD/t x 2021 FX)", c["crosscheck"]["fao_producer_price_kes_t"],
            "", "KES/t", "2019-2023", "crosscheck.fao_producer_price_kes_t", "", tier="fao",
            note="FAOSTAT tea = made/processed tea basis, not green leaf" if crop.startswith("Tea") else "")

# ---------------------------------------------------------------------------------------------
# 8. Horticulture farm-gate prices (HVR T70, T92) - evidence for the horticulture value basis
TEXT = re.compile(r"<text([^>]*)>(.*?)</text>", re.S)
Z = zipfile.ZipFile(os.path.join(CACHE, "hcd_hvr_2022_svg.zip"))
def runs(page):
    s = Z.read(f"p{page:03d}.svg").decode("utf-8", "replace")
    out = []
    for attrs, body in TEXT.findall(s):
        m = re.search(r'matrix\([^ ]+ [^ ]+ [^ ]+ [^ ]+ ([-\d\.]+) ([-\d\.]+)\)', attrs)
        out.append((float(m.group(2)), float(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", body))))
    return sorted(out)
for page, tid in ((50, "HVR2022 Table 70 Productivity and Farm Gate prices for top 10 Vegetables"),
                  (66, "HVR2022 Table 92 Fruits productivity and farm gate prices, 2021-2022")):
    R = svg_rows(page)
    for i, r in enumerate(R):
        if page == 50 and len(r) >= 6 and re.fullmatch(r"\d+", r[-6] if len(r) >= 6 else ""):
            name, vals = r[-5], r[-4:]
        elif page == 66 and len(r) == 2 and re.fullmatch(r"\d+", r[0]) and i + 1 < len(R) and len(R[i + 1]) == 5:
            name, vals = r[1], R[i + 1][:4]
        else:
            continue
        add(f"Horticulture: {name}", "hcd_hvr_2022", "farm-gate (AFA-HCD)", float(vals[2]) * 1000, vals[2], "KES/kg", "2021", tid, page,
            f"2022: {vals[3]} KES/kg", tier="farmgate")

with open(EV, "w", newline="", encoding="utf-8") as f:
    cols = ["crop", "tier", "price_basis", "value_kes_per_t", "value_as_printed", "unit_as_printed", "period", "source_id", "table_id", "pdf_page", "note"]
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for e in ev:
        w.writerow({c: e[c] for c in cols})

# ---------------------------------------------------------------------------------------------
# Recommended
rec = []
def r_(crop, default, low, high, basis, src, rationale):
    cur = P[crop]["price_kes"] if crop in P else None
    rec.append(dict(crop=crop, default_kes_t=round(default), low_kes_t=round(low), high_kes_t=round(high), current_default_kes_t=round(cur) if cur else "",
                    change_vs_current=f"{default / cur - 1:+.1%}" if cur else "", basis=basis, source=src, rationale=rationale))
fao = lambda c: P[c]["crosscheck"].get("fao_producer_price_kes_t")
for crop in ["Maize", "Dry beans", "Cowpeas", "Green grams", "Sorghum", "Millet", "Pigeon peas", "Irish potato", "Sweet potato", "Cassava", "Groundnut"]:
    fg = yb_fg[crop]
    cands = [fg] + ([fao(crop)] if fao(crop) else [])
    if crop == "Maize":
        es = [e for e in ev if e["crop"] == "Maize" and e["tier"] == "gross"][0]["value_kes_per_t"]
        r_(crop, fg, min(cands), max(es, yb_wh[crop]), "farm-gate, 2021, national average",
           "AFA Yearbook 2025 Table 62 (p86); high = max(KNBS ES2025 T7.4 gross price to farmers, AFA wholesale 2021)",
           "AFA farm-gate 2,600/90 kg agrees with AFA total value / MT; ES 30,027 includes NCPB/miller purchases (formal channel)")
        continue
    high = yb_wh.get(crop, max(cands))
    src = f"AFA Yearbook 2025 ({[e for e in ev if e['crop'] == crop and e['tier'] == 'farmgate'][0]['table_id'].split(':')[0]}, p{YB.get(crop, '56-57')})"
    r_(crop, fg, min(cands), max(high, fg), "farm-gate, 2021, national average", src + ("; high = AFA average wholesale 2021" if crop in yb_wh else "; high = max(FAO, AFA)"),
       "one source basis for all staples (SDCDAR/AFA farm-gate, same table as national production); low = min(AFA, FAOSTAT producer price)")
# Coffee: net farmer receipts per t clean
net = [e for e in ev if e["crop"] == "Coffee" and e["tier"] == "net_farmer"][0]["value_kes_per_t"]
es_c = [e for e in ev if e["crop"] == "Coffee" and e["source_id"].startswith("es")][0]["value_kes_per_t"]
r_("Coffee", net, min(net, fao("Coffee")), es_c, "net farmer receipts per t clean coffee (2020/21 cherry payment x 6:1)",
   "MoALD Coffee Development & Marketing Strategy 2024 (KES 86/kg cherry 2020/21) x The Standard NCE 6:1 benchmark; high = KNBS ES2025 T7.4 gross; low = FAOSTAT producer price",
   "KNBS 658,649 is the gross sale price (≈ auction USD 281/50kg 2020/21 x FX); farmers receive ~78% after milling/marketing/society costs")
# Tea: keep the KTDA pin (mean of two FYs) as default
r_("Tea (green leaf)", (tea_pts[0] + tea_pts[1]) / 2, tea_pts[0], [e for e in ev if e["crop"] == "Tea (green leaf)" and e["tier"] == "gross"][0]["value_kes_per_t"],
   "KTDA smallholder total payment per kg green leaf, mean FY2020/21 & FY2021/22 (spans calendar 2021)",
   "KTDA 2022 growers payment ad (AVERAGE/GRAND TOTAL row); high = KNBS black-tea gross / NAPR green:made ratio",
   "both FY values now read from the cached KTDA PDF; estates' leaf valued at the smallholder rate (conservative)")
with open(REC, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rec[0])); w.writeheader(); w.writerows(rec)
for r in rec:
    print(r["crop"], r["default_kes_t"], r["low_kes_t"], r["high_kes_t"], r["current_default_kes_t"], r["change_vs_current"])
print(len(ev), "evidence rows")

# ---------------------------------------------------------------------------------------------
# Impact on the 2021 national crop flow (current quantities x recommended default), printed + appended as columns
base = pq.read_table(os.path.join(ROOT, "economic_valuation_baseline.parquet")).to_pylist()
qty = defaultdict(float)
for b in base:
    if b["year"] == 2021 and b["in_totals"] and b["sector"] == "crop":
        qty[b["commodity"]] += b["quantity"] or 0.0
for r in rec:
    q = qty.get(r["crop"], 0.0)
    r["qty_2021_t_in_flow"] = round(q)
    r["flow_current_kes_bn"] = round(q * (r["current_default_kes_t"] or 0) / 1e9, 2)
    r["flow_recommended_kes_bn"] = round(q * r["default_kes_t"] / 1e9, 2)
with open(REC, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rec[0])); w.writeheader(); w.writerows(rec)
dc = sum(r["flow_current_kes_bn"] for r in rec); dr = sum(r["flow_recommended_kes_bn"] for r in rec)
print(f"flow of these crops 2021: current {dc:,.1f} bn -> recommended {dr:,.1f} bn ({dr - dc:+,.1f})")
