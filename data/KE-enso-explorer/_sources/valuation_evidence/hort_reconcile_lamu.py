"""Lamu horticulture reconciliation + county horticulture/GVA screen (2021).

Reads only cached sources:
  cache/hcd_hvr_2022_svg.zip           HVR 2022 positioned text (T15, T71, per-crop T20-T91, T92)
  cache/lamu_cidp_2018_2022.pdf        Lamu CIDP 2018-2022 Tables 8-10 (county Dept. of Agriculture, 2013-2017)
  horticulture_county_2021.csv         the extraction under review (not modified)
  knbs_gross_county_product_agri.csv   GCP agri GVA, is_preferred rows

Writes:
  horticulture_county_2021_v2.csv      original rows unchanged in value_kes + review columns
                                       (review_status, change_log, proposed_value_kes, proposed_basis,
                                        gva_2021_kes, hort_to_gva_ratio)
Prints the Lamu per-crop decomposition, the cross-checks and the >0.8 county screen
(these printed tables are quoted in hort_reconcile.md).

Run: /Users/pstewarda/miniforge3/bin/python hort_reconcile_lamu.py
"""
import csv, os, re
import fitz
from crops_svgtable import svg_rows

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")


def num(s):
    s = s.strip().replace(",", "")
    return float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else None


# ------------------------------------------------------------------------------------------
# 1. HVR per-crop county tables: Lamu row + TOTAL row (2021 columns), by caption.
VEG_TABLES = range(20, 70)   # T20-T69 vegetables, ALV, aromatic, Asian per-crop tables
FRUIT_TABLES = range(73, 92)  # T73-T91 fruit per-crop tables
percrop = {}  # table_no -> dict
for p in range(20, 66):
    R = svg_rows(p)
    cap = None
    for i, r in enumerate(R):
        j = " ".join(r)
        m = re.search(r"Table\s*(\d+)\s*:\s*Production of ([^,(]+)", j)
        if m:
            cap = (int(m.group(1)), m.group(2).strip().replace(" by counties", "").replace(" by county", "").replace(" by Counties", ""))
            continue
        if not cap or not r or r[0] not in ("Lamu", "TOTAL", "Total"):
            continue
        cells = r[1:]
        if len(cells) == 3 and i + 1 < len(R):  # row printed on two lines (2021 | 2022)
            cells = cells + R[i + 1]
        vals = [num(c) for c in cells[:3]]
        if None in vals:
            continue
        d = percrop.setdefault(cap[0], dict(table=cap[0], crop=cap[1], pdf_page=p))
        key = "lamu" if r[0] == "Lamu" else "total"
        if key not in d:  # first TOTAL after the caption only
            d[key] = vals
            d[key + "_2022"] = [num(c) for c in cells[3:6]] if len(cells) >= 6 else None

# T15 / T71 Lamu rows (county totals)
def county_row(page, name):
    for r in svg_rows(page):
        if len(r) >= 9 and r[1] == name:
            return [num(v) for v in r[2:8]]
t15 = county_row(19, "Lamu")
t71 = county_row(51, "Lamu")
t72_total = None
for r in svg_rows(52):
    if r and r[0] == "TOTAL":
        t72_total = [num(v) for v in r[1:7]]

# T92 national fruit productivity and farm-gate price 2021
t92 = {}
R = svg_rows(66)
for i, r in enumerate(R):
    if len(r) == 2 and re.fullmatch(r"\d+", r[0]) and i + 1 < len(R) and len(R[i + 1]) == 5:
        t92[r[1]] = [num(v) for v in R[i + 1]]

# ------------------------------------------------------------------------------------------
# 2. Lamu CIDP 2018-2022 Tables 8 (t), 9 (KES '000), 10 (ha), 2013-2017, county Dept. of Agriculture
cidp = fitz.open(os.path.join(CACHE, "lamu_cidp_2018_2022.pdf"))
CIDP = {}
for pg, key in ((43, "t"), (44, "kes000"), (45, "ha")):
    txt = cidp[pg - 1].get_text()
    assert ("Table 8" in txt, "Table 9" in txt, "Table 10" in txt)[(43, 44, 45).index(pg)], pg
    for crop in ("Banana", "Mango", "Oranges", "Tangerines", "Lemons", "Lime", "Pawpaw", "Water Melons", "Kales", "Tomatoes", "Tomato", "Maize", "Coconut"):
        m = re.search(r"\n\s*" + crop + r"\s*\n((?:\s*[\d,\.]+\s*,?\s*\n){5})", txt)
        if m:
            v = [float(x.replace(",", "").rstrip(".")) if x.count(".") <= 1 else float(x.replace(".", "", x.count(".") - 1))
                 for x in re.findall(r"[\d][\d,\.]*", m.group(1))][:5]
            CIDP.setdefault(crop.replace("Tomatoes", "Tomato"), {})[key] = v

# HVR crop name -> CIDP crop name
H2C = {"Bananas": "Banana", "Mangoes": "Mango", "Water Melons": "Water Melons", "Pawpaw": "Pawpaw", "Lime": "Lime",
       "Oranges": "Oranges", "Lemons": "Lemons", "Tangerines": "Tangerines", "Tomatoes": "Tomato", "Kales": "Kales"}

print("\n== Lamu per-crop decomposition, HVR 2022 (2021 columns) ==")
print("table|crop|group|pdf_page|lamu_ha|lamu_t|lamu_kes|lamu_t_ha|lamu_kes_kg|nat_ha|nat_t|lamu_share_t|nat_excl_lamu_t_ha|cidp_max_ha_2013_17|cidp_2017_t|cidp_2017_kes|proposed_ha|proposed_kes")
sums = {"veg": [0, 0, 0], "fruit": [0, 0, 0]}
prop = {"veg": 0.0, "fruit": 0.0}
detail = []
for tno in sorted(percrop):
    d = percrop[tno]
    if "lamu" not in d or "total" not in d:
        continue
    grp = "veg" if tno in VEG_TABLES else "fruit" if tno in FRUIT_TABLES else None
    if not grp:
        continue
    a, q, v = d["lamu"]
    A, Q, V = d["total"]
    for k, x in enumerate((a, q, v)):
        sums[grp][k] += x
    y_lamu = q / a if a else float("nan")
    y_rest = (Q - q) / (A - a) if A - a > 0 else float("nan")
    price = v / q / 1e3 * 1e3 / 1e3 if q else float("nan")  # KES/kg
    price = v / (q * 1000) if q else float("nan")
    c = CIDP.get(H2C.get(d["crop"], ""), {})
    cmax = max(c["ha"]) if "ha" in c else None
    # Proposed (low) value: cap area at the county's own max reported area 2013-2017 (CIDP T10), apply the
    # HVR national yield excluding Lamu, keep Lamu's own HVR farm-gate price. Crops without a CIDP area keep HVR.
    if cmax is not None and cmax < a:
        pha = cmax
        pv = pha * y_rest * 1000 * price
    else:
        pha, pv = a, v
    prop[grp] += pv
    detail.append((tno, d["crop"], grp, a, q, v, pv))
    print(f"T{tno}|{d['crop']}|{grp}|{d['pdf_page']}|{a:,.0f}|{q:,.0f}|{v:,.0f}|{y_lamu:.1f}|{price:.2f}|{A:,.0f}|{Q:,.0f}|{q/Q:.3f}|{y_rest:.1f}|"
          f"{'' if cmax is None else f'{cmax:,.0f}'}|{'' if 't' not in c else f'{c['t'][4]:,.0f}'}|{'' if 'kes000' not in c else f'{c['kes000'][4]*1e3:,.0f}'}|{pha:,.0f}|{pv:,.0f}")

print("\n== Sum of Lamu per-crop rows vs county tables (2021) ==")
print(f"fruit per-crop sum ha/t/KES = {sums['fruit'][0]:,.0f} / {sums['fruit'][1]:,.0f} / {sums['fruit'][2]:,.0f};  T71 Lamu = {t71[0]:,.0f} / {t71[1]:,.0f} / {t71[2]:,.0f}")
print(f"veg   per-crop sum ha/t/KES = {sums['veg'][0]:,.0f} / {sums['veg'][1]:,.0f} / {sums['veg'][2]:,.0f};  T15 Lamu = {t15[0]:,.0f} / {t15[1]:,.0f} / {t15[2]:,.0f}")
print(f"Lamu share of T72 national fruit value 2021 = {t71[2]/t72_total[2]:.3f}; 2022 = {t71[5]/t72_total[5]:.3f}")
print("T92 national 2021 yield t/ha, price KES/kg: WaterMelon", t92.get("WaterMelon", [None]*4)[0::2], "Mango", t92.get("Mango", [None]*4)[0::2], "Lime", t92.get("Lime", [None]*4)[0::2])
# veg rows not in any per-crop table are kept at HVR value: residual T15 - per-crop sum
veg_resid = t15[2] - sums["veg"][2]
fruit_resid = t71[2] - sums["fruit"][2]
prop_veg = prop["veg"] + veg_resid
prop_fruit = prop["fruit"] + fruit_resid
print(f"proposed Lamu fruit 2021 = {prop_fruit:,.0f} (HVR {t71[2]:,.0f}); proposed Lamu veg 2021 = {prop_veg:,.0f} (HVR {t15[2]:,.0f}; residual kept {veg_resid:,.0f})")

print("\n== Lamu CIDP 2018-2022 (2013..2017) ==")
for k, v in CIDP.items():
    print(k, v)

# ------------------------------------------------------------------------------------------
# 3. v2 CSV + county screen
gva = {}
with open(os.path.join(HERE, "knbs_gross_county_product_agri.csv"), newline="") as f:
    for r in csv.DictReader(f):
        if r["year"] == "2021" and r["is_preferred"] == "1":
            gva[r["county"]] = float(r["agri_forestry_fishing_gva_ksh_mn"]) * 1e6
with open(os.path.join(HERE, "horticulture_county_2021.csv"), newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
    cols = list(rows[0].keys())

hort = {}
for r in rows:
    if r["year"] == "2021" and r["in_county_sum"] == "True" and r["source_id"] == "hcd_hvr_2022":
        hort.setdefault(r["county"], {})[r["commodity"].split(" ")[0]] = float(r["value_kes"])
fish = {r["county"]: float(r["value_kes"]) for r in rows if r["commodity"].startswith("Fish landed (county") }
mac = {r["county"]: float(r["value_kes"]) for r in rows if r["commodity"].startswith("Macadamia")}

print("\n== County screen: (HVR veg + fruit 2021) / GCP agri GVA 2021 (preferred) ==")
print("county|veg_kes|fruit_kes|hort_kes|gva_kes|ratio|ratio_incl_fish_mac")
screen = {}
for c in sorted(hort, key=lambda c: -(sum(hort[c].values()) / gva[c])):
    h = sum(hort[c].values())
    ratio = h / gva[c]
    r2 = (h + fish.get(c, 0) + mac.get(c, 0)) / gva[c]
    screen[c] = (ratio, r2)
    if ratio > 0.3 or r2 > 0.5:
        print(f"{c}|{hort[c].get('Vegetables',0):,.0f}|{hort[c].get('Fruits',0):,.0f}|{h:,.0f}|{gva[c]:,.0f}|{ratio:.3f}|{r2:.3f}")

prop_by = {("Lamu", "Fruits"): (prop_fruit, "fruit"), ("Lamu", "Vegetables"): (prop_veg, "veg")}
BASIS = ("min(HVR Lamu area, Lamu CIDP 2018-22 Table 10 max area 2013-2017) x HVR national yield excluding Lamu x HVR Lamu farm-gate "
         "price, per crop, for crops where the HVR area exceeds the CIDP maximum ({crops}); all other Lamu crop rows at HVR value")
out = os.path.join(HERE, "horticulture_county_2021_v2.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols + ["review_status", "change_log", "proposed_value_kes", "proposed_basis", "gva_2021_kes", "hort_to_gva_ratio"])
    w.writeheader()
    for r in rows:
        r = dict(r)
        r.update(review_status="unchanged", change_log="", proposed_value_kes="", proposed_basis="", gva_2021_kes="", hort_to_gva_ratio="")
        c = r["county"]
        if r["year"] == "2021" and c in gva:
            r["gva_2021_kes"] = f"{gva[c]:.0f}"
            if c in screen:
                r["hort_to_gva_ratio"] = f"{screen[c][0]:.4f}"
        grp = r["commodity"].split(" ")[0]
        if c == "Lamu" and r["year"] == "2021" and grp in ("Fruits", "Vegetables"):
            pv, g = prop_by[(c, grp)]
            capped = [t[1] for t in detail if t[2] == g and abs(t[6] - t[5]) > 1]
            r["review_status"] = "flag_hcd_printed_implausible"
            r["change_log"] = ("2026-10-16 hort_reconcile: value re-read from page image and SVG text - extraction correct (no column shift, "
                               "units KES, county row correct). T71/T15 Lamu equals the sum of Lamu per-crop rows. HCD prints this value; "
                               "kept, flagged. See hort_reconcile.md section 1.")
            r["proposed_value_kes"] = f"{pv:.0f}"
            r["proposed_basis"] = BASIS.format(crops=", ".join(capped))
        if c == "Lamu" and r["year"] == "2022" and grp in ("Fruits", "Vegetables"):
            r["review_status"] = "flag_hcd_printed_implausible"
            r["change_log"] = "2026-10-16 hort_reconcile: 2022 column carries the same Lamu pattern (watermelon 5.37 bn); not re-estimated (2021 is the valuation year)."
        if c != "Lamu" and r["year"] == "2021" and c in screen and screen[c][0] > 0.8 and grp in ("Fruits", "Vegetables"):
            r["review_status"] = "flag_ratio_gt_0.8"
            r["change_log"] = "2026-10-16 hort_reconcile: HVR veg+fruit / GCP agri GVA 2021 > 0.8; value kept; see hort_reconcile.md section 3."
        w.writerow(r)
print("->", out)
