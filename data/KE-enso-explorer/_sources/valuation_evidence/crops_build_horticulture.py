"""Build horticulture_county_2021.csv: county x commodity-group 2021 values for crops that the
KNBS NAPR county crop tables omit (fruits, vegetables incl. herbs/aromatics, macadamia) plus
county-attributable fisheries (KNBS SA2022 Table 8.4) and national-only rows (flowers, MAPs).

Every number is parsed from a cached source (no hand-typed values):
  cache/hcd_hvr_2022_svg.zip   AFA-HCD Horticulture Validated Report 2022 (Calameo SVG pages; positioned text)
  cache/afa_yearbook_2025.pdf  AFA Yearbook of Statistics 2025 (Table 34 macadamia value by county)
  cache/knbs_napr_2024.pdf     KNBS NAPR 2024 Table 5.1 macadamia (cross-check only)
  cache/knbs_napr_2025.pdf     KNBS NAPR 2025 Table 4.2 horticulture by category (national cross-check)
  cache/knbs_sa_2022.pdf       KNBS Statistical Abstract 2022 Table 8.4 fish landed (2021*)

Gates (printed, and written to crops_horticulture_gates.csv):
  H1  HVR Table 15 county sum (2021 value) vs HVR Table 16/Table 2 vegetable total.
  H2  HVR Table 71 county sum (2021 value) vs HVR Table 72 TOTAL row.
  H3  Yearbook Table 34 county rows sum vs its Total row.
  H4  SA2022 Table 8.4 section rows sum vs section Total rows.
  H5  county names all resolve to county_key.parquet.

Run: /Users/pstewarda/miniforge3/bin/python crops_build_horticulture.py
"""
import csv, html, os, re, zipfile

import fitz  # PyMuPDF
import pdfplumber
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))  # data/KE-enso-explorer
OUT = os.path.join(HERE, "horticulture_county_2021.csv")
GATES = os.path.join(HERE, "crops_horticulture_gates.csv")

# --------------------------------------------------------------------------------------------
# county key
key = pq.read_table(os.path.join(ROOT, "county_key.parquet")).to_pylist()
def norm(s):
    s = s.replace("’", "'").replace("�", "'")
    return re.sub(r"[^a-z]", "", s.lower())
KEY = {norm(r["county"]): (r["county"], int(r["gaul1_code"])) for r in key}
ALIAS = {"homabay": "homabay", "muranga": "muranga", "tharakanithi": "tharakanithi",
         "elgeyomarakwet": "elgeyomarakwet", "taitataveta": "taitataveta", "transnzoia": "transnzoia",
         "uasingishu": "uasingishu", "westpokot": "westpokot", "tanariver": "tanariver"}
def county(s):
    k = norm(s)
    k = ALIAS.get(k, k)
    if k not in KEY:
        raise KeyError(f"county not in key: {s!r}")
    return KEY[k]

def num(s):
    s = s.strip().replace(",", "")
    return float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else None

gates = []
rows = []

# --------------------------------------------------------------------------------------------
# 1. HVR 2022 (Calameo SVG pages). Text runs carry per-glyph dx; a dx > GAP marks a column break.
from crops_svgtable import svg_rows  # noqa: E402

def hvr_county_table(page, caption_pat, commodity, table_id, printed):
    """Rows: S/NO | COUNTY | AREA | QTY | VALUE (2021) | AREA | QTY | VALUE (2022) | PCT"""
    R = svg_rows(page)
    assert any(re.search(caption_pat, " ".join(r)) for r in R), (page, caption_pat)
    out = []
    for r in R:
        if len(r) == 9 and re.fullmatch(r"\d+", r[0]):
            vals = [num(v) for v in r[2:8]]
            if None in vals:
                continue
            name, code = county(r[1])
            for yr, (a, q, v) in ((2021, vals[0:3]), (2022, vals[3:6])):
                out.append(dict(county=name, gaul1_code=code, year=yr, commodity=commodity, area_ha=a,
                                quantity_t=q, value_kes=v, price_basis="farm-gate (AFA-HCD county reports)",
                                source_id="hcd_hvr_2022", table_id=table_id, pdf_page=page,
                                printed_page=printed, county_as_printed=r[1], allocation="observed",
                                in_county_sum=True, note=""))
    return out

def hvr_total(page, label_pat, col):
    for r in svg_rows(page):
        if r and re.fullmatch(label_pat, r[0]):
            return num(r[col])
    raise ValueError((page, label_pat))

veg = hvr_county_table(19, r"Table 15: County-wise production of Vegetables", "Vegetables (all: exotic, ALV, aromatic, Asian)",
                       "HVR2022 Table 15 County-wise production of Vegetables, 2021-2022", 17)
fru = hvr_county_table(51, r"Table 71: County-wise production of fruits", "Fruits (all)",
                       "HVR2022 Table 71 County-wise production of fruits, 2021-2022", 49)
rows += veg + fru

# National totals from HVR Table 2 (p11): TYPE | AREA | QTY | VALUE (2021) | AREA | QTY | VALUE (2022) | PCT
t2 = {}
for r in svg_rows(11):
    j = " ".join(r)
    m = re.match(r"(Fruits|ExoticVegetables|IndigenousVegetables\(ALV\)|AromaticPlants|AsianVegetables|TOTAL)\s*(.*)", r[0]) if r else None
    if r and r[0] in ("Fruits", "ExoticVegetables", "IndigenousVegetables(ALV)", "AromaticPlants", "AsianVegetables", "TOTAL") and len(r) >= 7:
        t2[r[0]] = [num(v) for v in r[1:7]]
# Table 2 rows may be one text run without column gaps; fall back to the comma-number pattern.
if len(t2) < 6:
    for r in svg_rows(11, gap=4.0):
        if r and r[0] in ("Fruits", "ExoticVegetables", "IndigenousVegetables(ALV)", "AromaticPlants", "AsianVegetables", "TOTAL") and len(r) >= 7:
            t2[r[0]] = [num(v) for v in r[1:7]]
veg_nat_2021 = sum(t2[k][2] for k in ("ExoticVegetables", "IndigenousVegetables(ALV)", "AromaticPlants", "AsianVegetables"))
fru_nat_2021 = t2["Fruits"][2]
fru_t72 = None
for r in svg_rows(52):
    if r and r[0] == "TOTAL":
        fru_t72 = num(r[3])
sv = sum(x["value_kes"] for x in veg if x["year"] == 2021)
sf = sum(x["value_kes"] for x in fru if x["year"] == 2021)
gates.append(dict(gate="H1", item="HVR T15 vegetables county sum 2021 vs T2 (exotic+ALV+aromatic+Asian)", model=sv, reference=veg_nat_2021, ratio=sv / veg_nat_2021,
                  n=len([x for x in veg if x["year"] == 2021]), note="T15 lists 41 counties (no Others row); absent: " + ", ".join(sorted({v[0] for v in KEY.values()} - {x["county"] for x in veg}))))
gates.append(dict(gate="H2", item="HVR T71 fruits county sum 2021 vs T72 TOTAL", model=sf, reference=fru_t72, ratio=sf / fru_t72,
                  n=len([x for x in fru if x["year"] == 2021]), note=f"T2 fruits 2021 = {fru_nat_2021:,.0f}; T71 lists 41 counties (no Others row); absent: " + ", ".join(sorted({v[0] for v in KEY.values()} - {x["county"] for x in fru}))))

for comm, tot, part, tid in (("Vegetables (all: exotic, ALV, aromatic, Asian)", veg_nat_2021, sv, "HVR2022 Table 2 minus Table 15 county sum"),
                             ("Fruits (all)", fru_t72, sf, "HVR2022 Table 72 TOTAL minus Table 71 county sum")):
    rows.append(dict(county="UNALLOCATED", gaul1_code="", year=2021, commodity=comm, area_ha="", quantity_t="", value_kes=tot - part,
                     price_basis="farm-gate (AFA-HCD)", source_id="hcd_hvr_2022", table_id=tid, pdf_page="11;19;51;52", printed_page="",
                     county_as_printed="", allocation="not_allocated", in_county_sum=False,
                     note="national total exceeds the published county table (41 counties listed, no Others row); residual not allocated"))

# Flowers, national only (HVR Table 1 p11: 'CutFlowers' value row, KSh billion, 2017-2022; export value).
for r in svg_rows(11):
    if r and r[0] == "CutFlowers":
        pass
flw = None
for r in svg_rows(11, gap=4.0):
    if r and r[0] == "CutFlowers":
        flw = [num(v) for v in r[1:]]
# The CutFlowers value row is printed without column gaps ("82.20113.20104.10107.50110.80104.25"); split on 2-decimal tokens.
if not flw or None in flw or len(flw) != 6:
    raw = [" ".join(r) for r in svg_rows(11) if r and r[0] == "CutFlowers"][0]
    flw = [float(v) for v in re.findall(r"\d+\.\d{2}", raw.split("|")[-1] if "|" in raw else raw.replace("CutFlowers", ""))]
assert len(flw) == 6, flw
rows.append(dict(county="NATIONAL", gaul1_code="", year=2021, commodity="Cut flowers", area_ha="", quantity_t="",
                 value_kes=flw[4] * 1e9, price_basis="export value (FOB); no county split published",
                 source_id="hcd_hvr_2022", table_id="HVR2022 Table 1 Trend of horticulture performance (CutFlowers value, KSh billion)",
                 pdf_page=11, printed_page=9, county_as_printed="", allocation="national_only", in_county_sum=False,
                 note="Producing counties named (Nakuru/Naivasha main; Laikipia, Nairobi, Kajiado, Kericho, Nyandarua, Nyeri, Kiambu, Murang'a, Meru, Machakos) in AFA Yearbook 2025 p128 and NAPR 2025 p55, but no county values."))

# NAPR 2025 Table 4.2 (p56) national horticulture 2021 by category (cross-check rows, national_only)
d = fitz.open(os.path.join(CACHE, "knbs_napr_2025.pdf"))
t = d[55].get_text()
assert "Table 4.2: Production of Horticulture by Category" in t
seg = t[t.find("2021"):t.find("2022", t.find("2021") + 4)]
vals = [float(v.replace(",", "")) for v in re.findall(r"\d[\d,]*\.\d+|\d{1,3}(?:,\d{3})+", seg)]
# order: flowers(area,prod,value), fruits(a,p,v), veg(a,p,v), MAPs(a,p,v), total(a,p,v)
assert len(vals) == 15, vals
for i, cat in enumerate(["Flowers", "Fruits", "Vegetables", "MAPs (herbs & spices)", "Total horticulture"]):
    rows.append(dict(county="NATIONAL", gaul1_code="", year=2021, commodity=f"NAPR2025 {cat}", area_ha=vals[3 * i],
                     quantity_t=vals[3 * i + 1], value_kes=vals[3 * i + 2], price_basis="AFA value (mixed: farm-gate domestic; flowers export)",
                     source_id="knbs_napr_2025", table_id="NAPR2025 Table 4.2 Production of Horticulture by Category, 2019-2024",
                     pdf_page=56, printed_page=32, county_as_printed="", allocation="national_only", in_county_sum=False,
                     note="cross-check only; HVR 2022 county tables are the county basis"))

nap = {r["commodity"]: r["value_kes"] for r in rows if r["commodity"].startswith("NAPR2025")}
gates.append(dict(gate="H6", item="HVR T72 fruits 2021 vs NAPR2025 T4.2 fruits 2021 (independent edition)", model=fru_t72, reference=nap["NAPR2025 Fruits"],
                  ratio=fru_t72 / nap["NAPR2025 Fruits"], n="", note="report"))
gates.append(dict(gate="H6", item="HVR T2 vegetables+aromatics 2021 vs NAPR2025 T4.2 vegetables+MAPs 2021", model=veg_nat_2021,
                  reference=nap["NAPR2025 Vegetables"] + nap["NAPR2025 MAPs (herbs & spices)"],
                  ratio=veg_nat_2021 / (nap["NAPR2025 Vegetables"] + nap["NAPR2025 MAPs (herbs & spices)"]), n="", note="report"))
gates.append(dict(gate="H6", item="HVR T1 cut flowers 2021 vs NAPR2025 T4.2 flowers 2021", model=flw[4] * 1e9, reference=nap["NAPR2025 Flowers"],
                  ratio=flw[4] * 1e9 / nap["NAPR2025 Flowers"], n="", note="report; both national only"))

# --------------------------------------------------------------------------------------------
# 2. Macadamia 2021 by county: AFA Yearbook 2025 Table 34 (p53). NAPR 2024 Table 5.1 used as cross-check.
pdf = pdfplumber.open(os.path.join(CACHE, "afa_yearbook_2025.pdf"))
pg = pdf.pages[52]
assert "Table 34: Value of Macadamia" in pg.extract_text()
mac = []
# Table 34 starts on p53 (header 'Values (KES) millions'; 2021 = column 3) and continues on p54 without a header.
t34 = [tb for tb in pg.extract_tables() if tb and (tb[0][1] or "").startswith("Values")]
assert len(t34) == 1
cont = pdf.pages[53].extract_tables()[0]
assert cont[-1][0] == "Total"
assert t34[0][1][3] == "2021"
mac_total = mac_others = None
for r in t34[0][2:] + cont:
    name = (r[0] or "").replace("\n", " ").strip()
    v = num(r[3] or "")
    if name == "Total":
        mac_total = v; continue
    if name == "Others":
        mac_others = v; continue
    name = re.sub(r"Murang.*", "Murang'a", name).replace("Marak- wet", "Marakwet")
    cn, code = county(name)
    mac.append(dict(county=cn, gaul1_code=code, year=2021, commodity="Macadamia (nuts in shell)", area_ha="", quantity_t="",
                    value_kes=v * 1e6, price_basis="farm-gate value of nuts in shell (AFA-NOCD)", source_id="afa_yearbook_2025",
                    table_id="AFA Yearbook 2025 Table 34 Value of Macadamia from 2019-2024 (KES million)", pdf_page="53-54", printed_page="53-54",
                    county_as_printed=r[0], allocation="observed", in_county_sum=True, note=""))
sm = sum(x["value_kes"] for x in mac) / 1e6
gates.append(dict(gate="H3", item="Yearbook T34 macadamia 2021 county rows + Others vs Total (KES mn)", model=sm + mac_others, reference=mac_total,
                  ratio=(sm + mac_others) / mac_total, n=len(mac), note="Others row not allocated"))
rows += mac

# NAPR 2024 Table 5.1 cross-check (text layer; value block = last 5 numbers per county line)
d24 = fitz.open(os.path.join(CACHE, "knbs_napr_2024.pdf"))
t = d24[81].get_text()
assert "Table 5.1: Area under Macadamia" in t
napr_mac = {}
for m in re.finditer(r"(Murang.a|Meru|Embu|Kiambu|Kirinyaga|Nyeri)\s*\n((?:\s*[\d,\.]+\s*\n?){15})", t):
    nums = re.findall(r"[\d,]+\.\d+|[\d,]+", m.group(2))
    if len(nums) >= 15:
        napr_mac[m.group(1)] = float(nums[12].replace(",", ""))  # value column for 2021 (3rd of last 5)
for x in mac:
    k = x["county"].replace("'", "'")
    for nk, nv in napr_mac.items():
        if norm(nk) == norm(x["county"]):
            x["note"] = f"NAPR2024 T5.1 p82 prints {nv:,.1f} KES mn for 2021 (yearbook {x['value_kes']/1e6:,.1f}); editions disagree"

# --------------------------------------------------------------------------------------------
# 3. Fisheries 2021*: KNBS SA2022 Table 8.4 (pp281-283), value KSh '000. Only rows attributable to one county.
dsa = fitz.open(os.path.join(CACHE, "knbs_sa_2022.pdf"))
txt = "\n".join(dsa[i].get_text() for i in (280, 281, 282))
assert "Table 8.4: Quantity and Value of Fish Landed" in txt
NUM = re.compile(r"(?<![\d.])\.\.(?![\d.])|\d[\d,]*(?:\.\d+)?")  # ".." = data not available
def clean(lab):
    return re.sub(r"\s+", " ", re.sub(r"-\\s\*\\n\\s\*|\\s\*\\n\??\\s\*|\\s\*\\n\\s\*", lambda m: "" if m.group().startswith("-") else " ", lab)).strip()

def row_after(label_re, start=0):
    m = re.compile(label_re, re.S).search(txt, start)
    if not m:
        raise ValueError(label_re)
    nums = []
    for tok in NUM.finditer(txt, m.end()):
        g = tok.group()
        nums.append(0.0 if g == ".." else float(g.replace(",", "")))
        if len(nums) == 14:
            break
    return nums, m.end()
FRESH = [  # label regex, county, note
    (r"Lake\s*\n?\s*Victoria", None, "Lake Victoria: shared by Busia, Siaya, Kisumu, Homa Bay, Migori; no county split"),
    (r"Lake Tur-\s*\n\s*kana", "Turkana", "Lake Turkana: landings mostly Turkana side; Marsabit shore not split"),
    (r"Lake\s*\n\s*Naivasha", "Nakuru", "Lake Naivasha commercial"),
    (r"Lake Bar-\s*\n\s*ingo", "Baringo", ""),
    (r"Lake Jipe", "Taita Taveta", ""),
    (r"Lake\s*\n\s*Kanyaboli", "Siaya", ""),
    (r"Lake Ken-\s*\n\s*yatta", "Lamu", "Lake Kenyatta (Mpeketoni)"),
    (r"Tana River\s*\n\s*Dams", None, "Tana River dams (Masinga/Kiambere etc.): multi-county, not split"),
    (r"Tana River\s*\n\s*Delta", "Tana River", ""),
    (r"Aquacul-\s*\n\s*ture/fish", None, "Aquaculture: national total only in this table"),
    (r"Turkwel\s*\n\s*Dam", None, "Turkwel Dam: Turkana/West Pokot border, not split"),
    (r"Riverline", None, "Riverine: multi-county"),
    (r"Small\s*\n\s*Dams", None, "Small dams: multi-county"),
]
fish = []
for lab, cn, note in FRESH:
    nums, _ = row_after(lab)
    v2021 = nums[13] * 1e3
    fish.append((lab, cn, v2021, note))
marine_secs = {}
for sec in ("Marine Fish by County", "Crustaceans by County", "Molluscs by County"):
    i = txt.find(sec)
    assert i >= 0, sec
    tot = 0
    for cty in ("Lamu", "Tana River", "Kilifi", "Mombasa", "Kwale"):
        nums, end = row_after(re.escape(cty), i)
        fish.append((f"{sec}: {cty}", cty, nums[13] * 1e3, sec))
        tot += nums[13] * 1e3
        i = end
    tnums, _ = row_after(r"Total", i)
    marine_secs[sec] = (tot, tnums[13] * 1e3)
    gates.append(dict(gate="H4", item=f"SA2022 T8.4 {sec} county rows vs Total (2021*, KSh)", model=tot, reference=tnums[13] * 1e3,
                      ratio=tot / (tnums[13] * 1e3), n=5, note=""))
ind, _ = row_after(r"Marine\s*\n?\s*Industrial")
fish.append(("Marine Industrial", None, ind[13] * 1e3, "industrial marine: not split"))
gt, _ = row_after(r"Grand\s*\n?\s*Total")
fish_total = gt[13] * 1e3
sfish = sum(v for _, _, v, _ in fish)
gates.append(dict(gate="H4", item="SA2022 T8.4 all rows 2021* vs Grand Total (KSh)", model=sfish, reference=fish_total, ratio=sfish / fish_total, n=len(fish), note=""))
agg = {}
for lab, cn, v, note in fish:
    if cn:
        agg.setdefault(cn, 0.0)
        agg[cn] += v
    else:
        rows.append(dict(county="UNALLOCATED", gaul1_code="", year=2021, commodity=f"Fish landed: {clean(lab)}", area_ha="", quantity_t="",
                         value_kes=v, price_basis="landed value (Kenya Fisheries Service)", source_id="knbs_sa_2022",
                         table_id="SA2022 Table 8.4 Quantity and Value of Fish Landed, 2015-2021 (2021 provisional)", pdf_page="281-283", printed_page="",
                         county_as_printed="", allocation="not_allocated", in_county_sum=False, note=note))
for cn, v in sorted(agg.items()):
    name, code = county(cn)
    rows.append(dict(county=name, gaul1_code=code, year=2021, commodity="Fish landed (county-attributable water bodies)", area_ha="", quantity_t="",
                     value_kes=v, price_basis="landed value (Kenya Fisheries Service)", source_id="knbs_sa_2022",
                     table_id="SA2022 Table 8.4 Quantity and Value of Fish Landed, 2015-2021 (2021 provisional)", pdf_page="281-283", printed_page="",
                     county_as_printed=cn, allocation="water_body_to_county", in_county_sum=True,
                     note="sum of " + "; ".join(clean(l) for l, c, _, _ in fish if c == cn)))

gates.append(dict(gate="H5", item="county names resolved to county_key", model=len({r['county'] for r in rows if r['gaul1_code'] != ''}), reference=47, ratio="", n="", note="all names resolved (KeyError otherwise)"))

cols = ["county", "gaul1_code", "year", "commodity", "area_ha", "quantity_t", "value_kes", "price_basis", "allocation", "in_county_sum",
        "source_id", "table_id", "pdf_page", "printed_page", "county_as_printed", "note"]
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
with open(GATES, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["gate", "item", "model", "reference", "ratio", "n", "note"])
    w.writeheader()
    w.writerows(gates)
for g in gates:
    print(g)
print("rows", len(rows), "->", OUT)
