"""Rice (paddy) 2021 triangulation -- reconciliation gates, MapSPAM county overlay, recommended table.

Reads rice_triangulation_evidence.csv (from rice_triangulation_extract.py; every number there is read
from a cached source). This script only combines those numbers; it types none. Each reconciliation is
an assertion: if a source changes, the build stops.

Writes
  rice_triangulation_gates.csv           -- each identity tested, with operands and result
  rice_mapspam2020_county.csv            -- MapSPAM 2020 v1r2 rice by IEBC county (cached extract input)
  rice_county_2021_recommended.csv       -- county, gaul1_code, paddy_t, basis, rule, source_ids
  sources_rice_triangulation.csv         -- provenance log (sha256 of every local file)

Run: /Users/pstewarda/miniforge3/bin/python rice_triangulation_build.py
"""
import csv, hashlib, json, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
EXPL = os.path.abspath(os.path.join(HERE, "..", ".."))
SPAM = "/Users/pstewarda/Documents/rprojects/common_data/hazards_prototype/Data/mapspam/2020V1r2_SSA"
ACCESSED = "2026-10-16"
FAO_BULK = "/Users/pstewarda/Documents/rprojects/common_data/hazards_prototype/Data/fao/Production_Crops_Livestock_E_Africa.csv"

EV = list(csv.DictReader(open(os.path.join(HERE, "rice_triangulation_evidence.csv"))))


def ev(sid, geo, metric, year):
    hits = [r for r in EV if r["source_id"] == sid and r["geography"] == geo and r["metric"] == metric
            and r["year"] == str(year)]
    if len(hits) != 1:
        raise SystemExit(f"evidence lookup {sid}|{geo}|{metric}|{year}: {len(hits)} hits")
    v = hits[0]["value"]
    return float(v) if v not in ("", None) else None


GATES = []


def gate(name, lhs, rhs, tol, note):
    ok = abs(lhs - rhs) <= tol
    GATES.append({"gate": name, "lhs": round(lhs, 3), "rhs": round(rhs, 3), "diff": round(lhs - rhs, 3),
                  "tolerance": tol, "pass": ok, "note": note})
    if not ok:
        raise SystemExit(f"GATE FAIL {name}: {lhs} vs {rhs}")


T69 = "production (T69 county)"
A69 = "area (T69 county)"
AFA = "afa_yearbook_2025"
NIA = "paddy production (NIA)"
SCHEME_COUNTY = {  # NIA scheme -> county (NRDS-2 p24 / AFA p94 narrative)
    "Mwea": "Kirinyaga", "Ahero": "Kisumu", "West Kano": "Kisumu", "South West Kano": "Kisumu",
    "North Kano": "Kisumu", "Bunyala": "Busia", "Bura": "Tana River", "Tana": "Tana River",
    "Lower Kuja": "Migori"}
COUNTIES = sorted({r["geography"] for r in EV if r["source_id"] == AFA and r["metric"] == T69}
                  - {"Kenya (T69 county sum)"})


def t69(c, y):
    return ev(AFA, c, T69, y) or 0.0


def reconcile():
    for y in [2020, 2021, 2022, 2023, 2024]:
        s = sum(t69(c, y) for c in COUNTIES)
        gate(f"T69 county rows sum = T69 printed total, {y}", s, ev(AFA, "Kenya (T69 county sum)", T69, y), 0 if y == 2021 else 2,
             "AFA T69 internal consistency (exact for 2021; 1-t rounding tolerated in other years)")
    # T68 national MT = NIA all-scheme total of the PREVIOUS crop year (one-year lag) for 2019-2021
    for y, cy in [(2019, "2017/18"), (2020, "2018/19"), (2021, "2019/20")]:
        gate(f"AFA T68 MT {y} = NIA all schemes {cy} (ES2022/ES2021)",
             ev(AFA, "Kenya", "production (T68 national)", y),
             ev("knbs_es2022" if cy != "2017/18" else "knbs_es2021", "NIA scheme: All schemes", NIA, cy), 0,
             "T68 'national' 2019-2021 is the NIA scheme-only total, lagged one crop year")
        gate(f"AFA T68 area {y} = NIA all-scheme area {cy}",
             ev(AFA, "Kenya", "area (T68 national)", y),
             ev("knbs_es2022" if cy != "2017/18" else "knbs_es2023", "NIA scheme: All schemes",
                "area cropped (annual, all seasons)", cy), 0, "same lag on area")
    for y in [2022, 2023, 2024]:
        gate(f"AFA T68 MT {y} = T69 county total {y}", ev(AFA, "Kenya", "production (T68 national)", y),
             ev(AFA, "Kenya (T69 county sum)", T69, y), 0, "from 2022 T68 switches to the T69 county total")
    gate("T68 2021: MT = 90-kg bags x 0.09", ev(AFA, "Kenya", "production (T68 national, 90 kg bags)", 2021) * 0.09,
         ev(AFA, "Kenya", "production (T68 national)", 2021), 1, "bags row derived from MT")
    gate("T68 2021: value / MT = farm-gate 50-kg price x 20 (KES/t)",
         ev(AFA, "Kenya", "value of local production", 2021) * 1e9 / ev(AFA, "Kenya", "production (T68 national)", 2021),
         ev(AFA, "Kenya", "farm-gate price per 50 kg bag", 2021) * 20, 50,
         "T68 value = tonnage x farm-gate paddy price -> price and tonnage on same basis")
    # T69 2021 scheme counties == NIA 2020/21 (ES2022 vintage) scheme rows
    by_c = defaultdict(float)
    for s, c in SCHEME_COUNTY.items():
        by_c[c] += ev("knbs_es2022", f"NIA scheme: {s}", NIA, "2020/21")
    for c, v in sorted(by_c.items()):
        gate(f"T69 2021 {c} = sum NIA 2020/21 schemes (ES2022)", t69(c, 2021), v, 0,
             "AFA county 2021 = NIA crop year 2020/21")
    for c, cy, y in [("Kirinyaga", "2019/20", 2020), ("Kirinyaga", "2021/22", 2022), ("Kirinyaga", "2022/23", 2023),
                     ("Busia", "2021/22", 2022), ("Migori", "2022/23", 2023)]:
        s = [k for k, v in SCHEME_COUNTY.items() if v == c][0]
        gate(f"T69 {y} {c} = NIA {cy} {s} (ES2024)", t69(c, y), ev("knbs_es2024", f"NIA scheme: {s}", NIA, cy), 0,
             "year convention holds in other years")
    nia_2021 = ev("knbs_es2022", "NIA scheme: All schemes", NIA, "2020/21")
    gate("NIA 2020/21 scheme rows sum = printed total (ES2022)", sum(by_c.values()), nia_2021, 0, "")
    non = sum(t69(c, 2021) for c in COUNTIES if c not in by_c)
    gate("T69 2021 total = NIA 2020/21 total + non-NIA counties",
         nia_2021 + non, ev(AFA, "Kenya (T69 county sum)", T69, 2021), 0,
         f"non-NIA county returns = {non:.0f} t")
    gate("FAOSTAT 2021 production = NIA 2020/21 all schemes (ES2022)",
         ev("faostat_qcl_rice_ken_2026_05", "Kenya", "FAOSTAT Production", 2021), nia_2021, 0,
         "FAO = scheme-only, crop year (Y-1)/Y -> Y")
    gate("FAOSTAT 2021 area = NIA 2020/21 all-scheme area",
         ev("faostat_qcl_rice_ken_2026_05", "Kenya", "FAOSTAT Area harvested", 2021),
         ev("knbs_es2022", "NIA scheme: All schemes", "area cropped (annual, all seasons)", "2020/21"), 0, "")
    gate("FAOSTAT 2020 production = AFA T68 2021 national",
         ev("faostat_qcl_rice_ken_2026_05", "Kenya", "FAOSTAT Production", 2020),
         ev(AFA, "Kenya", "production (T68 national)", 2021), 0, "the 180,890 is FAO's 2020, i.e. NIA 2019/20")
    gate("NAPR25 T3.4 2021 = AFA T69 2021 total", ev("knbs_napr_2025", "Kenya", "production (NAPR T3.4)", 2021),
         ev(AFA, "Kenya (T69 county sum)", T69, 2021), 0, "KNBS reprints AFA/MoALD county total")
    # KNBS price = NIA gross value / NIA paddy tonnes (same crop year)
    kfp = [r for r in csv.DictReader(open(os.path.join(HERE, "knbs_farm_prices.csv")))
           if r["commodity"] == "rice_paddy" and r["year"] == "2021" and r["edition"] == "SA2024"]
    assert len(kfp) == 1
    gate("SA2024 T7.6 2021 price (knbs_farm_prices) = ES2022 NIA 2020/21 gross value / paddy",
         ev("knbs_es2022", "NIA scheme: All schemes", "gross value of paddy output", "2020/21") * 1e6 / nia_2021,
         float(kfp[0]["value_kes_per_t"]), 1, "SA2022-24 59,839 = 11,130 mn / 186,000 t")
    gate("SA2025 T7.6 2021 price = SA2025 T7.9 NIA 2020/21 gross value / paddy",
         ev("knbs_sa2025", "NIA scheme: All schemes", "gross value of paddy output", "2020/21") * 1e6
         / ev("knbs_sa2025", "NIA scheme: All schemes", NIA, "2020/21"),
         ev("knbs_sa2025", "Kenya", "average price rice paddy (Marketing Boards, Millers)", 2021), 1,
         "KNBS 'price' is a scheme-gate unit value of PADDY, crop year 2020/21")
    gate("SA2025 T7.6 2020 price = SA2025 T7.9 NIA 2019/20 gross value / paddy",
         ev("knbs_sa2025", "NIA scheme: All schemes", "gross value of paddy output", "2019/20") * 1e6
         / ev("knbs_sa2025", "NIA scheme: All schemes", NIA, "2019/20"),
         ev("knbs_sa2025", "Kenya", "average price rice paddy (Marketing Boards, Millers)", 2020), 1, "")
    gate("SA2025 T7.9 2020/21: Mwea+Ahero+Bunyala+WKano+Others = All",
         sum(ev("knbs_sa2025", f"NIA scheme: {g}", NIA, "2020/21") for g in
             ["Mwea", "Ahero", "Bunyala", "West Kano", "Others (NK, SWK, Bura, Tana, L.Kuja, ...)"]),
         ev("knbs_sa2025", "NIA scheme: All schemes", NIA, "2020/21"), 0, "revised vintage internally consistent")
    gate("SA2025 2020/21 revision = Ahero expansion only",
         ev("knbs_sa2025", "NIA scheme: All schemes", NIA, "2020/21") - nia_2021,
         ev("knbs_sa2025", "NIA scheme: Ahero", NIA, "2020/21") - ev("knbs_es2022", "NIA scheme: Ahero", NIA, "2020/21"),
         0, "the +8,907 t revision is entirely the 'Ahero expansion'")
    return nia_2021, non, by_c


# ---------------------------------------------------------------- MapSPAM county overlay
def topo_polys():
    from shapely.geometry import Polygon, MultiPolygon
    t = json.load(open(os.path.join(EXPL, "ken_adm1_iebc_simple.topojson")))
    sx, sy = t["transform"]["scale"]; tx, ty = t["transform"]["translate"]
    arcs = []
    for a in t["arcs"]:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        pts = []
        for i in idx:
            seg = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(seg if not pts else seg[1:])
        return pts
    out = {}
    for g in t["objects"]["ken_adm1"]["geometries"]:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        geom = MultiPolygon([Polygon(ring(p[0]), [ring(h) for h in p[1:]]) for p in polys]).buffer(0)
        out[(g["properties"]["admin1_name"], g["properties"]["gaul1_code"])] = geom
    return out


def mapspam():
    from shapely.geometry import Point
    from shapely.strtree import STRtree
    files = {"prod_all_t": ("spam2020V1r2_SSA_Prod/spam2020V1r2_SSA_P_TA.csv", "rice_a"),
             "prod_irrig_t": ("spam2020V1r2_SSA_Prod/spam2020V1r2_SSA_P_TI.csv", "rice_i"),
             "physarea_all_ha": ("spam2020V1r2_SSA_PhysArea/spam2020V1r2_SSA_A_TA.csv", "rice_a")}
    ext = os.path.join(C, "mapspam_2020_v1r2_rice_ken.csv")
    cells = {}
    for key, (fn, col) in files.items():
        with open(os.path.join(SPAM, fn)) as f:
            r = csv.DictReader(f)
            for x in r:
                if x["iso3"] == "KEN" and float(x[col]) > 0:
                    c = cells.setdefault(x["cell5m"], {"cell5m": x["cell5m"], "x": x["x"], "y": x["y"],
                                                       "name_adm1": x["name_adm1"], "name_adm2": x["name_adm2"],
                                                       "year_data": x["year_data"]})
                    c[key] = float(x[col])
    rows = sorted(cells.values(), key=lambda d: int(d["cell5m"]))
    with open(ext, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["cell5m", "x", "y", "name_adm1", "name_adm2", "year_data"] + list(files))
        w.writeheader()
        for d in rows:
            w.writerow({k: d.get(k, 0.0) for k in w.fieldnames})
    polys = topo_polys()
    keys = list(polys); tree = STRtree([polys[k] for k in keys])
    agg = defaultdict(lambda: defaultdict(float)); unmatched = defaultdict(float)
    for d in rows:
        p = Point(float(d["x"]), float(d["y"]))
        hit = [keys[i] for i in tree.query(p) if polys[keys[i]].contains(p)]
        if not hit:  # lakeshore / border cell centroids: nearest county
            hit = [keys[tree.nearest(p)]]
            unmatched["cells"] += 1; unmatched["prod_all_t"] += d.get("prod_all_t", 0.0)
        for k in files:
            agg[hit[0]][k] += d.get(k, 0.0)
    tot = {k: sum(a[k] for a in agg.values()) for k in files}
    out = []
    for (name, gaul), a in sorted(agg.items(), key=lambda kv: -kv[1]["prod_all_t"]):
        out.append({"county": name, "gaul1_code": gaul, **{k: round(a[k], 1) for k in files},
                    "share_prod_all": round(a["prod_all_t"] / tot["prod_all_t"], 4)})
    with open(os.path.join(HERE, "rice_mapspam2020_county.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    print(f"MapSPAM: {len(rows)} cells, totals {tot}, nearest-assigned {dict(unmatched)}")
    return out, tot


# ---------------------------------------------------------------- recommended table
def recommend(nia_2021, by_c):
    import pyarrow.parquet as pq
    ck = pq.read_table(os.path.join(EXPL, "county_key.parquet")).to_pandas()
    norm = lambda s: str(s).lower().replace("-", " ").replace("'", "").replace("’", "").strip()
    gaul = {norm(r.county): int(r.gaul1_code) for _, r in ck.iterrows()}
    rows = []
    for c in COUNTIES:
        v = ev(AFA, c, T69, 2021)
        if not v:
            continue
        if c in by_c:
            rule = ("NIA scheme returns crop year 2020/21 (ES2022-24 / SA2024 vintage), = AFA T69 2021; "
                    "schemes: " + "+".join(s for s, cc in SCHEME_COUNTY.items() if cc == c))
            sids = "afa_yearbook_2025;knbs_es2022;knbs_sa2024;knbs_napr_2025"
        else:
            rule = "MoALD county return as printed in AFA T69 2021 (non-NIA; no independent check available)"
            sids = "afa_yearbook_2025;knbs_napr_2025"
        if c == "Bungoma":
            rule += "; MISSING from afa_production.parquet/afa_rice.parquet (area row only) - add"
        rows.append({"county": c, "gaul1_code": gaul.get(norm(c)), "paddy_t": v,
                     "basis": "paddy (rough rice), crop year 2020/21 harvests reported as 2021", "rule": rule,
                     "source_ids": sids})
    if any(r["gaul1_code"] is None for r in rows):
        raise SystemExit(f"gaul miss: {[r['county'] for r in rows if r['gaul1_code'] is None]}")
    total = sum(r["paddy_t"] for r in rows)
    gate("recommended county sum = AFA T69 / NAPR25 T3.4 2021 national", total,
         ev("knbs_napr_2025", "Kenya", "production (NAPR T3.4)", 2021), 0, "recommended national total")
    with open(os.path.join(HERE, "rice_county_2021_recommended.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(sorted(rows, key=lambda r: -r["paddy_t"]))
    return rows, total


# ---------------------------------------------------------------- provenance log
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sources():
    KN = ("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/"
          "D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS")
    S = [  # source_id, citation, url, doi, local file for sha (None if not hashed), status, pages, used_for, notes
        ("afa_yearbook_2025", "Agriculture and Food Authority (2025). AFA Yearbook of Statistics 2025.", "", "",
         os.path.join(C, "afa_yearbook_2025.pdf"), "reused", "p94 5.4 text; p95 T68; p95-96 T69",
         "T68 national series, T69 county table 2020-2024, farm-gate price, value", "Existing registry id."),
        ("afa_county_returns_raw", "AFA raw county extract (afa_production.parquet).", "", "",
         os.path.join(EXPL, "afa_production.parquet"), "reused", "Crop=Rice, Year=2021 rows",
         "check of served afa_rice input vs T69", "Bungoma 2021 has an Area row but no Production row."),
        ("knbs_es2021", "KNBS (2021). Economic Survey 2021.", "https://www.knbs.or.ke/", "", os.path.join(C, "ES2021.pdf"),
         "reused", "p168 para 7.22; p169 Table 7.18", "NIA scheme paddy 2015/16-2019/20", "Existing registry id."),
        ("knbs_es2022", "KNBS (2022). Economic Survey 2022.", "https://www.knbs.or.ke/", "", os.path.join(C, "ES2022.pdf"),
         "reused", "p197 para 7.22; p198 Table 7.18", "NIA scheme paddy 2016/17-2020/21 (first print of 2020/21)", ""),
        ("knbs_es2023", "KNBS (2023). Economic Survey 2023.", "https://www.knbs.or.ke/", "", os.path.join(C, "ES2023.pdf"),
         "reused", "p205 para 7.22-7.23; p206 Table 7.18", "NIA scheme paddy 2017/18-2021/22", ""),
        ("knbs_es2024", "KNBS (2024). Economic Survey 2024.", "https://www.knbs.or.ke/", "", os.path.join(C, "ES2024.pdf"),
         "reused", "p219 para 7.18; p220 Table 7.15", "NIA scheme paddy 2018/19-2022/23", ""),
        ("knbs_es2025", "KNBS (2025). Economic Survey 2025.", "https://www.knbs.or.ke/", "", os.path.join(C, "ES2025.pdf"),
         "reused", "p239 para 7.18 and Table 7.15", "NIA scheme paddy 2019/20-2023/24 (revised Ahero)", ""),
        ("knbs_sa2024", "KNBS (2024). Statistical Abstract 2024.", "https://www.knbs.or.ke/", "",
         os.path.join(C, "knbs_sa2024.pdf"), "cached", "p218 Table 7.12 Irrigation Schemes",
         "NIA scheme edition trace (2020/21 = 186,000)", "Copied from project OneDrive KNBS folder (2024-Statistical-Abstract1.pdf)."),
        ("knbs_sa2025", "KNBS (2025). Statistical Abstract 2025.", "https://www.knbs.or.ke/", "",
         os.path.join(KN, "Statistical Abstract", "2025-Statistical-Abstract.pdf"), "reused",
         "p220 T7.5; p221 T7.6; p223-224 T7.9", "paddy price derivation, marketed paddy, revised NIA 2020/21", "OneDrive copy."),
        ("knbs_napr_2024", "KNBS (2024). National Agriculture Production Report 2024.", "https://www.knbs.or.ke/", "",
         os.path.join(C, "knbs_napr_2024.pdf"), "reused", "p29-30 3.3 + Table 3.6", "Mwea paddy by season", ""),
        ("knbs_napr_2025", "KNBS (2025). National Agriculture Production Report 2025.", "https://www.knbs.or.ke/", "",
         os.path.join(C, "knbs_napr_2025.pdf"), "reused", "p35-36 3.1.3, Tables 3.4-3.5", "national rice table = AFA T69", ""),
        ("faostat_qcl_rice_ken_2026_05", "FAO (2026). FAOSTAT QCL bulk download, Africa (flagged file), Kenya item 27 'Rice' rows.",
         "https://www.fao.org/faostat/en/#data/QCL", "", os.path.join(C, "faostat_qcl_rice_ken_2026_05.csv"), "cached",
         "Area harvested, Yield, Production 2017-2024 (+flags)", "national paddy cross-check",
         "Extract (3 rows) of common_data/hazards_prototype/Data/fao/Production_Crops_Livestock_E_Africa.csv (flagged bulk, sha256 " + sha(FAO_BULK) + "); NOFLAG twin = registry faostat_qcl_2026_05."),
        ("mapspam_2020_v1r2", "IFPRI (2024). MapSPAM 2020 v1r2, Sub-Saharan Africa (production TA/TI and physical area TA).",
         "https://doi.org/10.7910/DVN/SWPENT", "10.7910/DVN/SWPENT", os.path.join(C, "mapspam_2020_v1r2_rice_ken.csv"),
         "reused", "Kenya rice cells (rice_a, rice_i)", "spatial distribution check",
         "Existing registry id; cached KEN rice-cell extract cache/mapspam_2020_v1r2_rice_ken.csv; year_data 2004-2017, adm1 = old provinces."),
        ("moalf_nrds2_2019_2030", "MoALF&C (2020). National Rice Development Strategy-2 (2019-2030).",
         "https://kilimo.go.ke/wp-content/uploads/2025/09/National-Rice-Development-Strategy-2019-2030.pdf", "",
         os.path.join(C, "moalf_nrds2_2019_2030.pdf"), "cached", "p24 s2.1; p27 s3.4; p47 T6.1; p50 T6.2",
         "2018 baseline by ecology, milling ratio 65 %, rice counties", "2021 figures in NRDS-2 are targets, not actuals."),
        ("usda_gain_ke2021_0007", "USDA FAS (2021). Kenya Grain and Feed Annual, KE2021-0007, 12 Apr 2021.",
         "https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Grain%20and%20Feed%20Annual_Nairobi_Kenya_03-15-2021",
         "", os.path.join(C, "usda_gain_ke2021_0007.pdf"), "cached", "p7 Table 4 PSD", "milled/rough PSD 2019/20-2021/22", ""),
        ("usda_gain_ke2022_0002", "USDA FAS (2022). Kenya Grain and Feed Annual, KE2022-0002.",
         "https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Grain%20and%20Feed%20Annual_Nairobi_Kenya_KE2022-0002",
         "", os.path.join(C, "usda_gain_ke2022_0002.pdf"), "cached", "p11 Table 6 PSD", "milled/rough PSD 2020/21-2022/23", ""),
        ("usda_gain_ke2023_0002", "USDA FAS (2023). Kenya Grain and Feed Annual, KE2023-0002.",
         "https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Grain%20and%20Feed%20Annual_Nairobi_Kenya_KE2023-0002",
         "", os.path.join(C, "usda_gain_ke2023_0002.pdf"), "cached", "p13 Table 5 PSD", "milled/rough PSD 2021/22-2023/24", ""),
        ("knbs_farm_prices", "KNBS SA Table 7.6 producer prices (build_knbs_prices.py).", "", "", None, "reused",
         "rice_paddy 2021 SA2022-24 = 59,839", "price-basis identity", "Existing derived id."),
        ("nia_annual_reports", "National Irrigation Authority annual reports / scheme production pages.",
         "https://www.nia.or.ke/", "", None, "blocked", "", "not used",
         "nia.or.ke did not respond (curl status 000, 2026-10-16); NIA figures used via KNBS ES/SA tables sourced to NIA."),
        ("mrgm_kntc_deliveries_2021", "Mwea Rice Growers Multipurpose / KNTC paddy deliveries 2021.", "", "", None,
         "not_found", "", "not used", "Web search found no 2021 delivery figure; only 2020 KNTC Sh85/kg items (already in registry) and 2026 news."),
        ("usda_psd_online", "USDA FAS PSD Online, Kenya milled rice.", "https://apps.fas.usda.gov/psdonline/", "", None,
         "not_found", "", "not used", "Not fetched separately; USDA official columns are printed in the GAIN PSD tables."),
    ]
    out = []
    for sid, cit, url, doi, path, status, pages, used, notes in S:
        reg = status == "reused"
        out.append({"source_id": sid, "citation": cit, "url": url, "doi": doi, "accessed_utc": ACCESSED,
                    "local_path": "" if reg else (os.path.relpath(path, HERE) if path and path.startswith(HERE) else (path or "")),
                    "sha256": sha(path) if path and os.path.exists(path) else "", "access_status": status,
                    "pages_used": pages, "used_for": used,
                    "notes": notes + ((" local: " + (os.path.relpath(path, HERE) if path.startswith(HERE) else path))
                                      if reg and path else "")})
    with open(os.path.join(HERE, "sources_rice_triangulation.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)


def main():
    nia_2021, non, by_c = reconcile()
    spam, tot = mapspam()
    rows, total = recommend(nia_2021, by_c)
    with open(os.path.join(HERE, "rice_triangulation_gates.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(GATES[0]))
        w.writeheader(); w.writerows(GATES)
    sources()
    print(f"gates passed: {len(GATES)}; NIA 2020/21 = {nia_2021:.0f}; non-NIA = {non:.0f}; "
          f"recommended 2021 = {total:.0f} t paddy over {len(rows)} counties")


if __name__ == "__main__":
    main()
