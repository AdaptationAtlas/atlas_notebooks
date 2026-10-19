#!/usr/bin/env python3
"""Reproducible build of the KNBS-NAPR county LIVESTOCK parquet (2023-24 edition).

Population annexes 15-26 (NAPR 2024, pp.129-140) give county head counts for
2021/2022/2023, one page per year per animal family. Rebuilt 2026-10-15
(napr_fix_2026-10-15.md, defect U2) - the previous build silently dropped
whole county-species rows:
  * it read the pages with a fixed ncells (6/6/5/8) where pages carry 6/7/6/8/7
    columns, so its column grid was mis-anchored on some pages;
  * it could not resolve 'T/Taveta' (Taita Taveta missing on the 2021/2022
    pages), and the current shared engine also misses '.iliʢ' (Kilifi in a
    broken font);
  * on pages where pdfplumber disagreed it kept a county only if the value was
    within +/-50% of the county's other years - that discarded real values
    (e.g. 2021 camels for Mandera 1,767,001, Garissa 714,304, Isiolo 307,011).

Now (napr_annex.county_annex): the column grid is anchored on each page's
printed TOTALS row (every column filled, numbers right-aligned), every printed
label resolves, and no value is filtered by plausibility. GATES (abort on FAIL):
  A. ADDITIVITY  every extracted column sums to the page's printed Totals row
                 (+/-0.5%). This proves no county row was lost or mis-binned.
  B. COMPLETENESS no unattributed numeric row on any page.
  C. NATIONAL    county sum per species-year vs the NAPR 2024 national tables
                 (T6.1-T6.4(b), knbs_napr_national_tables.parquet). Residuals are
                 written to napr_livestock_gate.csv and printed - never silently
                 passed. A residual is a KNBS source property (annex vs body
                 table), recorded as WARN, not hidden.
  D. SECOND ENGINE every served number also appears as a token in pdfplumber's
                 reading of the page (>= 0.99 required).
NO number is read or typed by a model.
"""
import sys, csv
import fitz, pdfplumber
import pyarrow as pa, pyarrow.parquet as pq

HERE = "/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/data/KE-enso-explorer"
sys.path.insert(0, HERE + "/_sources")
import napr_extract as NE
import napr_annex as NA

D = "/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/Ag Production Reports"
PDF24 = sys.argv[1] if len(sys.argv) > 1 else f"{D}/National-Agriculture-Production-Report-2024.pdf"
PARQUET = f"{HERE}/knbs_napr_livestock.parquet"
NATIONAL = f"{HERE}/knbs_napr_national_tables.parquet"      # build napr_build_national.py first
GATE_CSV = f"{HERE}/_sources/napr_livestock_gate.csv"
SRC = "National-Agriculture-Production-Report-2024.pdf"

NE.CANON = {NE.norm(r["county"]): (r["county"], r["gaul1_code"])
            for r in pq.read_table(f"{HERE}/county_key.parquet").to_pylist()}
doc, pl = fitz.open(PDF24), pdfplumber.open(PDF24)

# family: {year: (1-based page, ncells)}, {species: [col indices to sum]}
# column order read from each page's header (verified 2026-10-15):
#   Annex 15-17: Dairy, Beef | Wool, Hair | Dairy goats, Meat goats
#   Annex 18/20: Donkeys, Camels, Log, KTBH, Langstroth, Box hives
#   Annex 19   : Donkeys, Camels, Log, KTBH, Langstroth, Box, Cab hive  (7)
#   Annex 21-23: Pigs, Rabbits, Broilers, Layers, Indigenous, Dual-purpose
#   Annex 24/25: Turkeys, Ducks, Geese, Guinea fowl, Pigeons, Doves, Quails, Ostrich (8)
#   Annex 26   : Turkeys, Ducks, Geese, Guinea fowl, Pigeons, Doves, Quails (7)
FAMILIES = [
    dict(pages={2021: (129, 6), 2022: (130, 6), 2023: (131, 6)},
         species={"Cattle": [0, 1], "Sheep": [2, 3], "Goats": [4, 5]}),
    dict(pages={2021: (132, 6), 2022: (133, 7), 2023: (134, 6)},
         species={"Donkeys": [0], "Camels": [1]}),
    dict(pages={2021: (135, 6), 2022: (136, 6), 2023: (137, 6)},
         species={"Pigs": [0], "Rabbits": [1], "Broiler chicken": [2],
                  "Layer chicken": [3], "Indigenous chicken": [4]}),
    dict(pages={2021: (138, 8), 2022: (139, 8), 2023: (140, 7)},
         species={"Turkeys": [0], "Ducks": [1], "Geese": [2]}),
]
ADD_TOL = 0.005      # gate A: county sum within 0.5% of the printed Totals row
NATL_WARN = 0.01     # gate C: |residual| > 1% of national is reported as WARN


def headline(cells, idxs):
    """sum of sub-columns; a dash sub-column counts as 0, but at least one must
    be present (else the animal is genuinely unreported -> None)."""
    vals = [cells[i] for i in idxs if i < len(cells) and cells[i] is not None]
    return sum(vals) if vals else None


natl = {(r["item"], r["year"]): r["value"] for r in pq.read_table(NATIONAL).to_pylist()
        if r["edition"] == 2024 and r["metric"] == "population"}

rows, gate, fails = [], [], []
for fam in FAMILIES:
    for yr, (page, nc) in fam["pages"].items():
        ann = NA.county_annex(doc, page - 1, nc)
        cty, tot = ann["counties"], ann["total"]
        eng2 = NA.second_engine_presence(pl, page - 1, cty)
        if ann["unattributed"]:
            fails.append(f"p{page}: unattributed numeric rows {ann['unattributed']}")
        if tot is None:
            fails.append(f"p{page}: no printed Totals row")
        if eng2 < 0.99:
            fails.append(f"p{page}: second-engine presence {eng2:.3f} < 0.99")
        for sp, idxs in fam["species"].items():
            s, n_c = 0.0, 0
            for c, cells in cty.items():
                h = headline(cells, idxs)
                if h is None:
                    continue
                s += h; n_c += 1
                rows.append({"species": sp, "county": c, "gaul1_code": NE.CANON[NE.norm(c)][1],
                             "year": yr, "head": float(h), "source_file": SRC, "pdf_page": page})
            t = sum(tot[i] for i in idxs) if tot else None
            add_ok = t is not None and abs(s - t) <= ADD_TOL * t
            n = natl.get((sp, yr))
            res = (s - n) if n is not None else None
            natl_status = ("NO-REF" if n is None else
                           "agree" if abs(res) <= NATL_WARN * n else "WARN")
            gate.append({"species": sp, "year": yr, "pdf_page": page, "n_counties": n_c,
                         "county_sum": s, "annex_total": t,
                         "additivity_pct": (round(100 * s / t, 3) if t else None),
                         "gateA_additivity": "PASS" if add_ok else "FAIL",
                         "national_napr2024": n, "residual_vs_national": res,
                         "residual_pct": (round(100 * res / n, 2) if n else None),
                         "gateC_national": natl_status, "second_engine": round(eng2, 3),
                         "notes": "; ".join(ann["notes"])})
            if not add_ok:
                fails.append(f"{sp} {yr} p{page}: county sum {s:,.0f} vs printed Totals {t}")

with open(GATE_CSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(gate[0].keys()))
    w.writeheader(); w.writerows(gate)

print(f"{'species':20} {'yr':4} {'pg':>3} {'n':>2} {'county_sum':>12} {'annex_tot':>12} {'national':>12} {'resid%':>7}  C")
for g in gate:
    print(f"{g['species']:20} {g['year']} {g['pdf_page']:3} {g['n_counties']:2} {g['county_sum']:12,.0f} "
          f"{(g['annex_total'] or 0):12,.0f} {(g['national_napr2024'] or 0):12,.0f} "
          f"{(g['residual_pct'] if g['residual_pct'] is not None else float('nan')):7.2f}  {g['gateC_national']}")
if fails:
    print("GATE FAILED - parquet NOT written:")
    for x in fails:
        print("  ", x)
    sys.exit(1)

schema = pa.schema([("species", pa.string()), ("county", pa.string()), ("gaul1_code", pa.float64()),
                    ("year", pa.int32()), ("head", pa.float64()),
                    ("source_file", pa.string()), ("pdf_page", pa.int32())])
rows.sort(key=lambda r: (r["species"], r["year"], r["county"]))
pq.write_table(pa.Table.from_pylist(rows, schema=schema), PARQUET)
print(f"livestock parquet rows: {len(rows)}  (gates A/B/D PASS; gate C residuals in {GATE_CSV.rsplit('/', 1)[1]})")
