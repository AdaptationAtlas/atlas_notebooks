"""Tidy KPHC 2019 Table 2.24 (raw wide extract) into long county and sub-county tables,
join gaul1_code from county_key.parquet, and run the additivity gates.

Gates (exact integer arithmetic, residual = parts - total):
  G1 sum(sub-county) == county row, per county x species
  G2 sum(county)     == KENYA row, per species
Residuals are reported, never forced to zero.

Usage: python kphc2019_build_tables.py <valuation_evidence_dir> <county_key.parquet>
"""
import csv
import os
import re
import sys
from collections import defaultdict

import pyarrow.parquet as pq

D = sys.argv[1]
KEY = sys.argv[2]
SRC_FILE = "2019-Kenya-population-and-Housing-Census-Volume-4-Distribution-of-Population-by-Socio-Economic-Characteristics.pdf"
TABLE = "KPHC 2019 Vol IV Table 2.24"
UNITS = {
    "farming_households": "households",
    "beehives": "hives",
    "fish_ponds": "ponds",
    "fish_cages": "cages",
}


def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())


def main():
    raw = list(csv.DictReader(open(os.path.join(D, "kphc2019_table224_raw.csv"))))
    species = [c for c in raw[0] if c not in ("pdf_page", "y", "level", "label", "x0")]
    key = pq.read_table(KEY).to_pylist()
    keymap = {norm(r["county"]): (r["county"], int(r["gaul1_code"])) for r in key}

    county_rows, sub_rows, nat = [], [], None
    cur = None
    for r in raw:
        if r["level"] == "national":
            nat = r
            continue
        if r["level"] == "county":
            k = norm(r["label"])
            if k not in keymap:
                raise SystemExit(f"county name not in county_key: {r['label']}")
            cur = (r["label"], *keymap[k])
            county_rows.append((cur, r))
        else:
            if cur is None:
                raise SystemExit("sub-county before first county")
            sub_rows.append((cur, r))
    if len(county_rows) != 47 or len({c[0][2] for c in county_rows}) != 47:
        raise SystemExit("expected 47 distinct counties")

    def long(rows, path, with_sub):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            hdr = ["county", "county_kphc_label", "gaul1_code"]
            if with_sub:
                hdr += ["subcounty", "subcounty_kphc_label"]
            w.writerow(hdr + ["species", "unit", "head", "pdf_page", "source_file", "source_table"])
            for (clab, cname, g), r in rows:
                for s in species:
                    row = [cname, clab, g]
                    if with_sub:
                        row += [r["label"].title(), r["label"]]
                    w.writerow(row + [s, UNITS.get(s, "head"), int(r[s]), int(r["pdf_page"]), SRC_FILE, TABLE])

    long(county_rows, os.path.join(D, "kphc2019_livestock_county.csv"), False)
    long(sub_rows, os.path.join(D, "kphc2019_livestock_subcounty.csv"), True)

    # Gates
    g1 = []
    for (clab, cname, g), r in county_rows:
        subs = [sr for (c, sr) in sub_rows if c[2] == g]
        for s in species:
            tot = int(r[s])
            parts = sum(int(sr[s]) for sr in subs)
            g1.append((cname, g, len(subs), s, parts, tot, parts - tot))
    g2 = []
    for s in species:
        parts = sum(int(r[s]) for (_, r) in county_rows)
        g2.append(("KENYA", s, parts, int(nat[s]), parts - int(nat[s])))
    with open(os.path.join(D, "kphc2019_gates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gate", "county", "gaul1_code", "n_subcounties", "species", "sum_parts", "table_total", "residual"])
        for c, g, n, s, p, t, res in g1:
            w.writerow(["G1_subcounty_to_county", c, g, n, s, p, t, res])
        for c, s, p, t, res in g2:
            w.writerow(["G2_county_to_national", c, "", 47, s, p, t, res])
    bad1 = [x for x in g1 if x[6] != 0]
    bad2 = [x for x in g2 if x[4] != 0]
    print(f"counties {len(county_rows)}, sub-counties {len(sub_rows)}, species cols {len(species)}")
    print(f"G1 sub-county->county: {len(g1)} checks, {len(bad1)} non-zero residuals")
    for x in bad1:
        print("  G1", x)
    print(f"G2 county->national: {len(g2)} checks, {len(bad2)} non-zero residuals")
    for x in bad2:
        print("  G2", x)


if __name__ == "__main__":
    main()
