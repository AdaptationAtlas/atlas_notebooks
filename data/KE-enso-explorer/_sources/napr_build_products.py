#!/usr/bin/env python3
"""Reproducible build of the KNBS-NAPR county LIVESTOCK-PRODUCTS parquet
(Annex 27 of the NAPR 2024 edition, pp.141-156). Rebuilt 2026-10-15
(napr_fix_2026-10-15.md, defects U3/U4).

What the annex actually holds (read from the page headers + the printed Total
rows, gated against the national tables below):
  * p141 'Annex 27 ... for year 2021' - QUANTITY ONLY for Honey, Wax, Eggs,
    Hides, Skins. Its Total row equals NAPR T6.8 for 2021 (17,265,068 kg honey,
    240,854,186 trays eggs, ...). p142 is an exact duplicate of p141 (skipped).
  * pp143-149 headed '... for year 2021' and pp150-156 headed '... for year
    2022' - quantity / unit price / value triples, two products per page. Their
    printed Total rows equal the NATIONAL figures for 2022 and 2023 respectively
    (e.g. p143 milk 4,604,274,568 kg = T6.6 2022 4,604.3 M kg; beef 222,881,417
    kg = T6.7(a) 2022 222,881 t; p150 beef 237,907,405 = T6.7(a) 2023). The
    page headers are one year behind the data, so these rows are served under
    the reconciled year (YEAR_SHIFT) and keep the printed label in
    `year_printed`. Gate Y below re-proves this on every build.
  * No 2021 county milk / meat table exists in either edition (the 2025
    edition has no county livestock-product annex at all).

KNBS copy-paste on two pages: p144 (Wool / chevon) from Nandi downward and its
Total row repeat p143's Milk / Beef numbers; p149 (Hides / Skins) repeats p147
(Camel meat / Honey) in its lower rows and Total. Any county cell triple that
is identical to a triple printed EARLIER for another product is a copy and is
dropped; a Total row identical to an earlier page's Total is not used.

GATES (abort on FAIL):
  A. ADDITIVITY  quantity and value columns sum to the page's own printed Total
                 (+/-0.5%) wherever that Total is not a copy.
  B. COMPLETENESS no unattributed numeric row (one unlabelled Kilifi row per
                 2023 page is attributed only because Kilifi is the single
                 county otherwise absent from the page - checked on the render).
  Y. YEAR LABEL  for each product with a national reference, the annex total is
                 closer to the national figure for the reconciled year than for
                 the printed year.
  N. NATIONAL    county sum vs NAPR national tables per product-year: residual
                 reported in napr_products_gate.csv (WARN > 1%), never hidden.
Row flags (kept, not dropped): `suspect` + `suspect_reason` for
  value != quantity x unit price (> 2%), a county value >10x / <0.1x the same
  county's other year, or an identical triple printed for both years.
NO number is read or typed by a model.
"""
import sys, csv, collections
import fitz, pdfplumber
import pyarrow as pa, pyarrow.parquet as pq

HERE = "/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/data/KE-enso-explorer"
sys.path.insert(0, HERE + "/_sources")
import napr_extract as NE
import napr_annex as NA

D = "/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/Ag Production Reports"
PDF24 = sys.argv[1] if len(sys.argv) > 1 else f"{D}/National-Agriculture-Production-Report-2024.pdf"
PARQUET = f"{HERE}/knbs_napr_livestock_products.parquet"
NATIONAL = f"{HERE}/knbs_napr_national_tables.parquet"      # build napr_build_national.py first
GATE_CSV = f"{HERE}/_sources/napr_products_gate.csv"
SRC = "National-Agriculture-Production-Report-2024.pdf"

NE.CANON = {NE.norm(r["county"]): (r["county"], r["gaul1_code"])
            for r in pq.read_table(f"{HERE}/county_key.parquet").to_pylist()}
doc, pl = fitz.open(PDF24), pdfplumber.open(PDF24)

YEAR_SHIFT = {2021: 2022, 2022: 2023}      # pp143-156: printed header year -> data year
# (product, printed year, 1-based page, triple index 0 = cols 0-2, 1 = cols 3-5)
TRIPLES = []
for py, base in ((2021, 143), (2022, 150)):
    for k, pair in enumerate([("Milk", "Beef"), ("Wool", "Goat meat"), ("Mutton", "Pork"),
                              ("Rabbit meat", "Poultry meat"), ("Camel meat", "Honey"),
                              ("Wax", "Eggs"), ("Hides", "Skins")]):
        TRIPLES += [(pair[0], py, base + k, 0), (pair[1], py, base + k, 1)]
QTY_ONLY = dict(page=141, year=2021, cols=["Honey", "Wax", "Eggs", "Hides", "Skins"])   # p142 = duplicate
UNIT = {"Eggs": "trays", "Hides": "number", "Skins": "number"}   # rest are kg
# product -> (national table item, metric) in knbs_napr_national_tables (edition 2024)
NATL = {"Milk": ("Milk", "production"), "Beef": ("Beef", "production"),
        "Goat meat": ("Goat meat", "production"), "Mutton": ("Mutton", "production"),
        "Pork": ("Pork", "production"), "Rabbit meat": ("Rabbit meat", "production"),
        "Poultry meat": ("Poultry meat", "production"), "Camel meat": ("Camel meat", "production"),
        "Honey": ("Honey", "production"), "Wax": ("Wax", "production"), "Eggs": ("Eggs", "production"),
        "Hides": ("Hides", "production"), "Skins": ("Skins", "production"), "Wool": ("Wool", "production")}
ADD_TOL, NATL_WARN = 0.005, 0.01

# national reference = the LATEST edition that prints the year (2025 revises
# e.g. 2023 milk 4,568.6 -> 5,242.1 M kg); edition recorded in the gate csv
natl, natl_ed = {}, {}
for r in sorted(pq.read_table(NATIONAL).to_pylist(), key=lambda r: r["edition"]):
    natl[(r["item"], r["metric"], r["year"])] = r["value_base"]
    natl_ed[(r["item"], r["metric"], r["year"])] = r["edition"]

fails, notes = [], []
# ---- read every page once ----------------------------------------------------
pages = {}
for pg in sorted({p for _, _, p, _ in TRIPLES} | {QTY_ONLY["page"], 142}):
    nc = 5 if pg in (141, 142) else 6
    a = NA.county_annex(doc, pg - 1, nc)
    a["eng2"] = NA.second_engine_presence(pl, pg - 1, a["counties"])
    if a["unattributed"]:
        fails.append(f"p{pg}: unattributed numeric rows {a['unattributed']}")
    if a["eng2"] < 0.99:
        fails.append(f"p{pg}: second-engine presence {a['eng2']:.3f} < 0.99")
    notes += [f"p{pg}: {n}" for n in a["notes"]]
    pages[pg] = a
if pages[141]["counties"] != pages[142]["counties"]:
    fails.append("p142 is no longer identical to p141 - review QTY_ONLY")

# ---- series: (product, printed year) -> {county: (q, p, v)} -----------------
series, page_of, total_of = {}, {}, {}
for product, py, pg, tri in TRIPLES:
    b = tri * 3
    s = {}
    for c, cells in pages[pg]["counties"].items():
        q, p, v = cells[b], cells[b + 1], cells[b + 2]
        if q is None and v is None:
            continue
        s[c] = (q, p, v)
    series[(product, py)] = s
    page_of[(product, py)] = pg
    t = pages[pg]["total"]
    total_of[(product, py)] = (t[b], t[b + 2]) if t else None

# ---- copy detection (KNBS copy-paste): earliest page wins --------------------
first_seen, copies, copy_src = {}, collections.defaultdict(set), {}
for key in sorted(series, key=lambda k: (page_of[k], [t[0] for t in TRIPLES if (t[0], t[1]) == k][0])):
    for c, trip in series[key].items():
        if trip[0] is None:
            continue
        sig = (c, trip)
        # a copy = the same county triple printed earlier for a DIFFERENT product
        # (the same product in both years is a carry-forward -> flagged, not dropped)
        if sig in first_seen and first_seen[sig][0] != key[0]:
            copies[key].add(c)
            copy_src[(key, c)] = first_seen[sig]
        else:
            first_seen.setdefault(sig, key)
# KNBS also printed the NATIONAL total inside a county row on the corrupted
# pages (p144 Tharaka Nithi wool/chevon, p149 Nandi hides/skins): a county cell
# equal (within 0.01%) to the national figure for that product-year is dropped.
natl_in_row = collections.defaultdict(set)
for key, s in series.items():
    it, met = NATL[key[0]]
    n = natl.get((it, met, YEAR_SHIFT[key[1]]))
    for c, trip in s.items():
        if n and trip[0] is not None and c not in copies[key] and abs(trip[0] - n) <= 1e-4 * n:
            natl_in_row[key].add(c)
            notes.append(f"{key[0]} printed {key[1]} p{page_of[key]}: {c} carries the national total -> dropped")
seen_tot = {}
copy_total = set()
for key in sorted(total_of, key=lambda k: page_of[k]):
    t = total_of[key]
    if t is None:
        continue
    if t in seen_tot and seen_tot[t] != key and page_of[seen_tot[t]] != page_of[key]:
        copy_total.add(key)
    else:
        seen_tot.setdefault(t, key)

# a copied triple is DROPPED only on a corrupted page (its Total row is itself
# a copy, so nothing printed vouches for the cell). On a page with a genuine
# Total the cell is part of KNBS's own total (e.g. Kitui 2023 camel meat = Kitui
# 2022 honey): kept and flagged suspect.
kept_copies = {}
for key in list(copies):
    if key not in copy_total:
        for c in copies[key]:
            kept_copies[(key, c)] = copy_src[(key, c)]
        copies[key] = set()

# ---- gates A / N / Y -----------------------------------------------------------
gate = []
for key in sorted(series, key=lambda k: (k[1], page_of[k])):
    product, py = key
    yr = YEAR_SHIFT[py]
    s = {c: t for c, t in series[key].items() if c not in copies[key] and c not in natl_in_row[key]}
    qs = sum(t[0] for t in s.values() if t[0] is not None)
    vs = sum(t[2] for t in s.values() if t[2] is not None)
    tot = None if key in copy_total else total_of[key]
    addq = addv = None
    if tot:
        addq = round(100 * qs / tot[0], 3) if tot[0] else None
        addv = round(100 * vs / tot[1], 3) if tot[1] else None
        for nm, val in (("quantity", addq), ("value", addv)):
            if val is None or abs(val - 100) > 100 * ADD_TOL:
                fails.append(f"A: {product} printed {py} p{page_of[key]} {nm} additivity {val}%")
    ref = tot[0] if tot else qs
    it, met = NATL[product]
    n_shift, n_print = natl.get((it, met, yr)), natl.get((it, met, py))
    r_shift = (ref - n_shift) / n_shift if n_shift else None
    r_print = (ref - n_print) / n_print if n_print else None
    yok = None
    if key in copy_total:
        pass    # corrupted page: no trustworthy total -> year label follows its annex block
    elif r_shift is not None and r_print is not None:
        yok = abs(r_shift) < abs(r_print)
        if not yok:
            fails.append(f"Y: {product} printed {py}: total {ref:,.0f} closer to national {py} "
                         f"({100 * r_print:.1f}%) than {yr} ({100 * r_shift:.1f}%)")
    res = (qs - n_shift) if n_shift else None
    gate.append({"product": product, "year_printed": py, "year": yr, "pdf_page": page_of[key],
                 "n_counties": len(s), "copy_cells_dropped": len(copies[key]),
                 "annex_total_qty": (tot[0] if tot else None),
                 "total_row": ("copy of earlier page - not used" if key in copy_total else
                               "printed" if tot else "none"),
                 "county_sum_qty": qs, "county_sum_value": vs, "gateA_add_qty_pct": addq,
                 "gateA_add_value_pct": addv, "national_qty_reconciled_year": n_shift,
                 "resid_pct_reconciled_year": (round(100 * r_shift, 2) if r_shift is not None else None),
                 "national_qty_printed_year": n_print,
                 "resid_pct_printed_year": (round(100 * r_print, 2) if r_print is not None else None),
                 "national_edition": natl_ed.get((it, met, yr)),
                 "gateY": ("PASS" if yok else "FAIL" if yok is False else
                           "n/a (corrupted page)" if key in copy_total else "NO-REF"),
                 "gateN_county_sum_vs_national": (None if res is None else
                                                  "agree" if abs(res) <= NATL_WARN * n_shift else "WARN")})
# quantity-only 2021 page
qo = pages[QTY_ONLY["page"]]
for j, product in enumerate(QTY_ONLY["cols"]):
    qs = sum(c[j] for c in qo["counties"].values() if c[j] is not None)
    t = qo["total"][j] if qo["total"] else None
    add = round(100 * qs / t, 3) if t else None
    if add is None or abs(add - 100) > 100 * ADD_TOL:
        fails.append(f"A: {product} 2021 p141 additivity {add}%")
    it, met = NATL[product]
    n = natl.get((it, met, 2021))
    r = (qs - n) / n if n else None
    gate.append({"product": product, "year_printed": 2021, "year": 2021, "pdf_page": 141,
                 "n_counties": sum(1 for c in qo["counties"].values() if c[j] is not None),
                 "copy_cells_dropped": 0, "annex_total_qty": t, "total_row": "printed",
                 "county_sum_qty": qs, "county_sum_value": None, "gateA_add_qty_pct": add,
                 "gateA_add_value_pct": None, "national_qty_reconciled_year": n,
                 "resid_pct_reconciled_year": (round(100 * r, 2) if r is not None else None),
                 "national_qty_printed_year": n, "resid_pct_printed_year": (round(100 * r, 2) if r is not None else None),
                 "national_edition": natl_ed.get((it, met, 2021)), "gateY": "n/a (year as printed)",
                 "gateN_county_sum_vs_national": (None if r is None else "agree" if abs(r) <= NATL_WARN else "WARN")})

# ---- rows + suspect flags ------------------------------------------------------
rows = []
for (product, py), s in series.items():
    yr = YEAR_SHIFT[py]
    for c, (q, p, v) in s.items():
        if c in copies[(product, py)] or c in natl_in_row[(product, py)]:
            continue
        if q is None:
            continue
        rows.append({"product": product, "county": c, "gaul1_code": NE.CANON[NE.norm(c)][1], "year": yr,
                     "year_printed": py, "quantity": float(q), "unit": UNIT.get(product, "kg"),
                     "unit_price_ksh": (float(p) if p is not None else None),
                     "value_ksh": (float(v) if v is not None else None),
                     "source_file": SRC, "pdf_page": page_of[(product, py)],
                     "reasons": ([f"identical to the {kept_copies[((product, py), c)][0]} triple printed for "
                                  f"{YEAR_SHIFT[kept_copies[((product, py), c)][1]]} (possible KNBS copy error; "
                                  f"included in the printed Total)"] if ((product, py), c) in kept_copies else []) +
                                ([f"p{page_of[(product, py)]} partly corrupted by KNBS copy-paste "
                                  f"(lower rows + Total repeat an earlier page); upper rows kept"]
                                 if (product, py) in copy_total else [])})
for c, cells in qo["counties"].items():
    for j, product in enumerate(QTY_ONLY["cols"]):
        if cells[j] is None:
            continue
        rows.append({"product": product, "county": c, "gaul1_code": NE.CANON[NE.norm(c)][1], "year": 2021,
                     "year_printed": 2021, "quantity": float(cells[j]), "unit": UNIT.get(product, "kg"),
                     "unit_price_ksh": None, "value_ksh": None, "source_file": SRC,
                     "pdf_page": QTY_ONLY["page"], "reasons": []})
by = collections.defaultdict(dict)
for r in rows:
    by[(r["product"], r["county"])][r["year"]] = r
for r in rows:
    q, p, v = r["quantity"], r["unit_price_ksh"], r["value_ksh"]
    ident_bad = p is not None and v is not None and abs(q * p - v) > max(2, 0.02 * v)
    if ident_bad:
        r["reasons"].append("value != quantity x unit price (as printed)")
    pr_note = ("printed by KNBS; no price/value on this page" if p is None or v is None else
               "printed by KNBS" if ident_bad else "printed by KNBS; value = qty x price holds")
    others = {oy: o for oy, o in by[(r["product"], r["county"])].items() if oy != r["year"]}
    ratios = {oy: q / o["quantity"] for oy, o in others.items() if o["quantity"] and q}
    # odd-one-out: this county's quantity is <0.1x EVERY other year's printed
    # quantity, or (with >= 2 other years) >10x every one of them. With only one
    # other year the LOWER of the pair is flagged (the observed failure mode is
    # an under-entry, e.g. Garissa 2022 milk 997,850 kg vs 217,070,432 kg).
    if ratios and all(x < 0.1 for x in ratios.values()):
        r["reasons"].append("quantity <0.1x the same county's other year(s): " +
                            ", ".join(f"{oy} {x:.3g}x" for oy, x in sorted(ratios.items())) +
                             f" ({pr_note})")
    elif len(ratios) >= 2 and all(x > 10 for x in ratios.values()):
        r["reasons"].append("quantity >10x the same county's other years: " +
                            ", ".join(f"{oy} {x:.3g}x" for oy, x in sorted(ratios.items())) + f" ({pr_note})")
    for oy, o in others.items():
        if (q, p, v) == (o["quantity"], o["unit_price_ksh"], o["value_ksh"]) and p is not None:
            r["reasons"].append(f"identical to the {oy} row (possible carry-forward)")
out = []
for r in rows:
    reasons = r.pop("reasons")
    r["suspect"] = bool(reasons)
    r["suspect_reason"] = "; ".join(reasons) if reasons else None
    out.append(r)
out.sort(key=lambda r: (r["product"], r["year"], r["county"]))

with open(GATE_CSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(gate[0].keys()))
    w.writeheader(); w.writerows(gate)
print(f"{'product':12} {'yr':4} {'pr':4} {'pg':>3} {'n':>2} {'cp':>2} {'county_qty':>15} {'national':>15} "
      f"{'res%':>7} {'res%pr':>7} {'addQ':>7} Y")
for g in gate:
    f = lambda x: float("nan") if x is None else x
    print(f"{g['product']:12} {g['year']} {g['year_printed']} {g['pdf_page']:3} {g['n_counties']:2} "
          f"{g['copy_cells_dropped']:2} {g['county_sum_qty']:15,.0f} {f(g['national_qty_reconciled_year']):15,.0f} "
          f"{f(g['resid_pct_reconciled_year']):7.2f} {f(g['resid_pct_printed_year']):7.2f} "
          f"{f(g['gateA_add_qty_pct']):7.2f} {g['gateY']}  {g['total_row'] if g['total_row'] != 'printed' else ''}")
print("copy cells dropped:", {f"{k[0]} {k[1]}": len(v) for k, v in copies.items() if v})
print("national-total-in-county-row dropped:", {f"{k[0]} {k[1]}": sorted(v) for k, v in natl_in_row.items() if v})
for n_ in notes:
    print("  note:", n_)
print("suspect rows:", sum(r["suspect"] for r in out))
if fails:
    print("GATE FAILED - parquet NOT written:")
    for x in fails:
        print("  ", x)
    sys.exit(1)

schema = pa.schema([("product", pa.string()), ("county", pa.string()), ("gaul1_code", pa.float64()),
                    ("year", pa.int32()), ("year_printed", pa.int32()), ("quantity", pa.float64()),
                    ("unit", pa.string()), ("unit_price_ksh", pa.float64()), ("value_ksh", pa.float64()),
                    ("source_file", pa.string()), ("pdf_page", pa.int32()),
                    ("suspect", pa.bool_()), ("suspect_reason", pa.string())])
pq.write_table(pa.Table.from_pylist(out, schema=schema), PARQUET)
print(f"products parquet rows: {len(out)}")
