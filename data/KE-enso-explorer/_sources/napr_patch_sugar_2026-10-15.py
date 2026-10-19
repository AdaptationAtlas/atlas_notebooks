#!/usr/bin/env python3
# SUPERSEDED 2026-10-16: a full napr_build.py rebuild now produces these rows natively and
# reproduces the live parquet (napr_fix_2026-10-15.md, section 2026-10-16). Kept for the record;
# do not re-run.
"""Targeted, gated patch of knbs_napr_county_production.parquet for defect U1
(napr_fix_2026-10-15.md). Idempotent.

Why a patch and not a full napr_build.py rebuild: on 2026-10-15 a rebuild of the
unchanged napr_build.py did NOT reproduce the live parquet (3,425 vs 3,442 rows;
Coconut/Lint/Finger millet/... differ, Sesame gains rows) - the engine has drifted
since the live build. Rebuilding would silently change 13 other crops. This patch
touches only the sugar rows and re-derives them with the SAME engine calls the
updated napr_build.py registry makes, so a future clean rebuild agrees with it.

  1. The rows served as "Sugarcane" come from NAPR 2024 Table 4.3 "Sugar Made by
     County" (p47) and NAPR 2025 Table 5.3.3 "Sugar Production by County" (p99):
     sugar, not cane. GATE: both captions are found on those pages and the live
     rows equal a fresh extraction of those tables cell-for-cell. Then they are
     relabelled "Sugar (made)".
  2. County CANE exists in NAPR 2024 Annex 12 "Comparative performance of the
     sugar industry by county, 2019-2023" (p126, rotated): area under cane, area
     harvested, cane deliveries, sugar production. GATES: dual-engine agreement
     >= 0.98; every one of the 20 columns sums to the printed Total row (100%);
     the annex's sugar columns equal the Table 4.3 county values; the annex cane
     Total equals national Table 4.2 cane deliveries (knbs_napr_national_tables).
     Served as crop "Sugarcane": area_ha = area under cane, production_t = cane
     deliveries, value_ksh = null (no county cane price is printed).
  NAPR 2025 prints cane by FACTORY (T5.3.1) and nationally (T5.3.2) only, so there
  is no 2024 county cane row.
No number is read or typed by a model.
"""
import sys, re
import fitz, pdfplumber
import pyarrow as pa, pyarrow.parquet as pq

HERE = "/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/data/KE-enso-explorer"
sys.path.insert(0, HERE + "/_sources")
import napr_extract as NE

D = "/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/Ag Production Reports"
PDF = {"2024": f"{D}/National-Agriculture-Production-Report-2024.pdf",
       "2025": f"{D}/National-Agriculture-Production-Report-2025.pdf"}
PARQUET = f"{HERE}/knbs_napr_county_production.parquet"
NATIONAL = f"{HERE}/knbs_napr_national_tables.parquet"
NE.CANON = {NE.norm(r["county"]): (r["county"], r["gaul1_code"])
            for r in pq.read_table(f"{HERE}/county_key.parquet").to_pylist()}
DOC = {e: (fitz.open(p), pdfplumber.open(p), p.rsplit("/", 1)[1]) for e, p in PDF.items()}
Y24, Y25, YC = [2019, 2020, 2021, 2022, 2023], [2020, 2021, 2022, 2023, 2024], [2019, 2020, 2021, 2022, 2023]
fails = []


def parse(edition, pages, layout, rotated):
    doc, pl, src = DOC[edition]
    spec = dict(crop="x", category="crop", edition=edition, src=src, pages=pages, rotated=rotated,
                ncells=len(layout), layout=layout)
    return NE.parse_table(doc, pl, spec)


def caption(edition, page, pattern):
    txt = re.sub(r"\s+", " ", DOC[edition][0][page - 1].get_text("text"))
    return re.search(pattern, txt) is not None


# ---- 1. the "Sugarcane" rows are sugar ----------------------------------------
if not caption("2024", 47, r"Table 4\.3: Sugar Made by County"):
    fails.append("p47 (2024 ed): caption 'Table 4.3: Sugar Made by County' not found")
if not caption("2025", 99, r"Table 5\.3\.3: Sugar Production by County"):
    fails.append("p99 (2025 ed): caption 'Table 5.3.3: Sugar Production by County' not found")
t43, _ = parse("2024", [46], [("production", y) for y in Y24], False)
t533, _ = parse("2025", [98], [("production", y) for y in Y25], False)
sugar = {}
for r in t43:                      # rebase as napr_build: 2025 edition wins
    sugar[(r["county"], r["year"])] = (r["value"], r["source_file"], r["pdf_page"])
for r in t533:
    sugar[(r["county"], r["year"])] = (r["value"], r["source_file"], r["pdf_page"])

live = pq.read_table(PARQUET).to_pylist()
schema = pq.read_schema(PARQUET)
already = any(r["crop"] == "Sugar (made)" for r in live)
old = [r for r in live if r["crop"] == ("Sugar (made)" if already else "Sugarcane")
       and r["pdf_page"] in (47, 99)]
got = {(r["county"], r["year"]): (r["production_t"], r["source_file"], r["pdf_page"]) for r in old}
if got != sugar:
    diff = sorted(set(got.items()) ^ set(sugar.items()))[:6]
    fails.append(f"live sugar rows != fresh T4.3/T5.3.3 extraction: {diff}")

# ---- 2. county cane from Annex 12 -----------------------------------------------
lay = [(m, y) for m in ("area", "harvested", "production", "sugar") for y in YC]
a12, rep = parse("2024", [125], lay, True)
if not caption("2024", 126, r"Annex 12: Comparative performance of the sugar industry by county"):
    fails.append("p126: Annex 12 caption not found")
if rep["dual_engine"] < 0.98 or rep["dual_shared"] < 5:
    fails.append(f"Annex 12 dual-engine {rep['dual_engine']} on {rep['dual_shared']} counties")
bad = {k: v for k, v in rep["additivity"].items() if v is None or abs(v - 100) > 0.05}
if bad or len(rep["additivity"]) != 20:
    fails.append(f"Annex 12 additivity not 100% on all 20 columns: {bad}")
if rep["missed"]:
    fails.append(f"Annex 12 unattributed rows: {rep['missed']}")
a = {}
for r in a12:
    a.setdefault((r["county"], r["year"]), {})[r["metric"]] = r["value"]
t43v = {(r["county"], r["year"]): r["value"] for r in t43}
mism = [(k, v.get("sugar"), t43v.get(k)) for k, v in a.items() if v.get("sugar") != t43v.get(k)]
mism += [(k, None, v) for k, v in t43v.items() if k not in a]
if mism:
    fails.append(f"Annex 12 sugar != Table 4.3: {mism[:6]}")
natl = {r["year"]: r["value"] for r in pq.read_table(NATIONAL).to_pylist()
        if r["table_id"] == "T4.2" and r["metric"] == "cane deliveries (production)"}
for y in YC:
    s = sum(v.get("production", 0) or 0 for (c, yy), v in a.items() if yy == y)
    if natl.get(y) is None or abs(s - natl[y]) > 1:
        fails.append(f"Annex 12 cane {y}: county sum {s:,.0f} vs T4.2 national {natl.get(y)}")

if fails:
    print("GATE FAILED - parquet NOT written:")
    for f in fails:
        print("  ", f)
    sys.exit(1)

out = []
for r in live:
    if r["crop"] == "Sugarcane" and r["pdf_page"] == 126:
        continue                                   # idempotent: rebuilt below
    if r["crop"] == "Sugarcane" and r["pdf_page"] in (47, 99):
        r = dict(r, crop="Sugar (made)")
    out.append(r)
src24 = DOC["2024"][2]
for (c, y), v in sorted(a.items()):
    if v.get("area") is None and v.get("production") is None:
        continue
    out.append({"crop": "Sugarcane", "county": c, "gaul1_code": NE.CANON[NE.norm(c)][1], "year": y,
                "area_ha": v.get("area"), "production_t": v.get("production"), "value_ksh": None,
                "source_file": src24, "pdf_page": 126, "dual_ok": True})
out.sort(key=lambda r: (r["crop"], r["county"], r["year"]))
pq.write_table(pa.Table.from_pylist(out, schema=schema), PARQUET)
n_cane = sum(r["crop"] == "Sugarcane" for r in out)
n_sug = sum(r["crop"] == "Sugar (made)" for r in out)
print(f"county production rows: {len(live)} -> {len(out)};  Sugar (made) {n_sug} rows, Sugarcane (cane) {n_cane} rows")
print(f"Annex 12: dual {rep['dual_engine']} on {rep['dual_shared']} counties; additivity 100% x20; "
      f"sugar == T4.3; cane totals == T4.2 {[natl[y] for y in YC]}")
