"""Deterministic extraction of county 'Agriculture, forestry and fishing' GVA (current prices,
KSh million) from the KNBS Gross County Product (GCP) reports.

Every value is parsed from the PDF text layer: on each annex page the first number following
an upper-case county-name token is the Agriculture, Forestry & Fishing column (first data
column of every 'GCP by Economic Activity at Current Prices' annex). Nothing is typed.

Gates
  G1 coverage: exactly 47 counties per (edition, year), each once.
  G2 reconciliation: sum of counties vs an independent national figure:
     - GCP2019 (2017): the table's own 'Total GVA' row (GCP2019 is on the 2009 base);
     - all other editions: ES Table 2.1 'Agriculture, forestry and fishing', current prices,
       from knbs_national_agri_gva.csv (run build_knbs_prices.py first). The gate uses the
       vintage-matched ES edition (GCP20xx -> ES20xx: same national-accounts vintage); every ES
       edition reporting the year is listed alongside. Tolerance 1 %.
  G3 cross-edition: same county-year in different GCP editions (report only).

Outputs: knbs_gross_county_product_agri.csv, knbs_gcp_agri_gate.csv
"""
import csv
import re
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
GCPDIR = Path("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/"
              "1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/"
              "Gross County Product")
KEY = HERE.parent.parent / "county_key.parquet"

# (edition label, file, year, [pdf pages], table caption as printed, gate ES edition)
SPEC = [
    ("GCP2019", "Kenya-Gross-County-Product-2019.pdf", 2017, [20, 21],
     "Table 1: Gross County Product (GCP) by Economic Activities, 2017 (current)", None),
    ("GCP2021", "Kenya-Gross-County-Product-2021.pdf", 2020, [25, 26],
     "Annex I: GCP by Economic Activity at Current Prices, 2020", "ES2021"),
    ("GCP2021", "Kenya-Gross-County-Product-2021.pdf", 2019, [27, 28],
     "Annex II: GCP by Economic Activity at Current Prices, 2019", "ES2021"),
    ("GCP2021", "Kenya-Gross-County-Product-2021.pdf", 2018, [29, 30],
     "Annex III: GCP by Activity at Current Prices, 2018", "ES2021"),
    ("GCP2023", "Gross-County-Product-2023-min.pdf", 2022, [44, 45],
     "Annexe I: GCP by Economic Activity at Current Prices, 2022", "ES2023"),
    ("GCP2023", "Gross-County-Product-2023-min.pdf", 2021, [46, 47],
     "Annexe II: GCP by Economic Activity at Current Prices, 2021", "ES2023"),
    ("GCP2023", "Gross-County-Product-2023-min.pdf", 2020, [48, 49],
     "Annex III: GCP by Activity at Current Prices, 2020", "ES2023"),
    ("GCP2024", "2024-Gross-County-Product.pdf", 2023, [46, 48, 50],
     "Annexe I: GCP by Economic Activity at Current Prices, 2023", "ES2024"),
    ("GCP2024", "2024-Gross-County-Product.pdf", 2022, [52, 54],
     "Annexe II: GCP by Economic Activity at Current Prices, 2022", "ES2024"),
    ("GCP2024", "2024-Gross-County-Product.pdf", 2021, [56, 58],
     "Annexe III: GCP by Economic Activity at Current Prices, 2021", "ES2024"),
    ("GCP2025", "2025-Gross-County-Product.pdf", 2024, [53, 54],
     "Annexe I: GCP by Economic Activity at Current Prices, 2024", "ES2025"),
    ("GCP2025", "2025-Gross-County-Product.pdf", 2023, [55, 56],
     "Annexe II: GCP by Economic Activity at Current Prices, 2023", "ES2025"),
    ("GCP2025", "2025-Gross-County-Product.pdf", 2022, [57, 58],
     "Annexe III: GCP by Economic Activity at Current Prices, 2022", "ES2025"),
]

NUM = re.compile(r"^\(?-?[\d,]+(?:\.\d+)?\)?$")

# Values printed wrongly in the source, verified by rendering the page (see README). The printed
# value is kept in the table; the row is flagged and never preferred.
KNOWN_PRINT_ERRORS = {
    ("GCP2025", "Kiambu", 2022): "printed '06,000' (leading digit missing; rendered page shows "
                                  "'06,000'); GCP2024 Annexe II prints 106,000 and the county sum "
                                  "then misses ES2025 by exactly -100,005",
}


def norm(s):
    return re.sub(r"[^A-Z]", "", s.upper())


def county_names():
    import pyarrow.parquet as pq
    t = pq.read_table(KEY).to_pylist()
    m = {norm(r["county"]): (r["county"], int(r["gaul1_code"])) for r in t}
    aliases = {"NAIROBICITY": "NAIROBI", "TAITATAVETA": "TAITATAVETA", "MURANGA": "MURANGA",
               "ELGEYOMARAKWET": "ELGEYOMARAKWET", "THARAKANITHI": "THARAKANITHI",
               "UASINGISHU": "UASINGISHU", "HOMABAY": "HOMABAY"}
    for a, b in aliases.items():
        m[a] = m[norm(b)] if norm(b) in m else m[b]
    return m


def first_num(s):
    p = re.split(r"\s{2,}", s.strip())[0]
    return p if NUM.match(p) else None


def num(s):
    neg = s.startswith("(")
    v = float(s.strip("()").replace(",", ""))
    return -v if neg else v


def parse_page(txt, names):
    toks = [t.strip() for t in txt.split("\n") if t.strip()]
    found, total = [], None
    k = 0
    while k < len(toks) - 1:
        t = toks[k]
        if t.upper() != t or not re.search(r"[A-Z]", t):  # upper-case county tokens only
            if t.startswith("Total GVA") and k + 1 < len(toks) and first_num(toks[k + 1]):
                total = num(first_num(toks[k + 1]))
            elif t == "Total" and k + 2 < len(toks) and toks[k + 1] == "GVA" \
                    and first_num(toks[k + 2]):
                total = num(first_num(toks[k + 2]))
            k += 1
            continue
        two = (norm(t + toks[k + 1]) if k + 2 < len(toks) and re.search(r"[A-Za-z]", toks[k + 1])
               else None)
        if two in names and first_num(toks[k + 2]):
            found.append((t + " " + toks[k + 1], names[two], num(first_num(toks[k + 2]))))
            k += 3
            continue
        if norm(t) in names and first_num(toks[k + 1]):
            found.append((t, names[norm(t)], num(first_num(toks[k + 1]))))
            k += 2
            continue
        k += 1
    return found, total


def printed_page(txt):
    m = re.search(r"(?:GROSS COUNTY PRODUCT\s*(?:I|-)?\s*\d{4}\s*\|?\s*|Report\s*•\s*\d{4}\s*)"
                  r"\|?\s*(\d{1,3})\b", txt.replace("\n", " | "))
    return int(m.group(1)) if m else None


def main():
    names = county_names()
    rows, gate = [], []
    nat = {}
    with open(HERE / "knbs_national_agri_gva.csv") as f:
        for r in csv.DictReader(f):
            if r["item"] == "Agriculture, forestry and fishing":
                nat[(r["edition"], int(r["year"]))] = (float(r["ksh_million"]), r["pdf_page"],
                                                      r["provisional"], r["revised_flag"])
    for ed, fn, yr, pages, cap, es in SPEC:
        doc = fitz.open(GCPDIR / fn)
        got, tot = [], None
        for pg in pages:
            txt = doc[pg - 1].get_text()
            f_, t_ = parse_page(txt, names)
            tot = t_ if t_ is not None else tot
            pp = printed_page(txt)
            for printed, (cname, code), v in f_:
                got.append(dict(county=cname, gaul1_code=code, year=yr,
                                agri_forestry_fishing_gva_ksh_mn=v, county_as_printed=printed,
                                edition=ed, source_pdf=fn, table_id=cap, pdf_page=pg,
                                printed_page=pp, price_basis="current prices, KSh million"))
        codes = [g["gaul1_code"] for g in got]
        g1 = len(got) == 47 and len(set(codes)) == 47
        s = sum(g["agri_forestry_fishing_gva_ksh_mn"] for g in got)
        if es is None:
            ref, refsrc = tot, f"{fn} 'Total GVA' row (same table)"
        else:
            ref = nat.get((es, yr), (None,))[0]
            refsrc = f"{es} Table 2.1 Agriculture, forestry and fishing (p{nat.get((es, yr), (0, '?'))[1]})"
        diff = None if ref is None else s - ref
        rel = None if ref is None else diff / ref
        g2 = rel is not None and abs(rel) <= 0.01
        typo = [g for g in got if (ed, g["county"], yr) in KNOWN_PRINT_ERRORS]
        others = "; ".join(f"{e}={v[0]:,.0f}{'*' if v[2] == '1' else ''}"
                           for (e, y), v in sorted(nat.items()) if y == yr)
        gate.append(dict(edition=ed, year=yr, n_counties=len(got), n_unique=len(set(codes)),
                         G1_coverage="PASS" if g1 else "FAIL", county_sum_ksh_mn=s,
                         national_ref_ksh_mn=ref, national_ref_source=refsrc,
                         diff_ksh_mn=diff, rel_diff=None if rel is None else round(rel, 5),
                         G2_reconcile_1pct="PASS" if g2 else "FAIL",
                         known_print_errors="; ".join(f"{g['county']}: "
                                                      f"{KNOWN_PRINT_ERRORS[(ed, g['county'], yr)]}"
                                                      for g in typo),
                         all_es_national_values=others))
        for g in got:
            g["qa_flag"] = KNOWN_PRINT_ERRORS.get((ed, g["county"], yr), "")
            g["county_share_of_sum"] = round(g["agri_forestry_fishing_gva_ksh_mn"] / s, 6)
        rows.extend(got)

    # preferred = latest GCP edition for each county-year
    order = {"GCP2019": 1, "GCP2021": 2, "GCP2023": 3, "GCP2024": 4, "GCP2025": 5}
    best = {}
    for r in rows:
        k = (r["gaul1_code"], r["year"])
        if r["qa_flag"]:
            continue
        if k not in best or order[r["edition"]] > order[best[k]["edition"]]:
            best[k] = r
    for r in rows:
        r["is_preferred"] = int(best[(r["gaul1_code"], r["year"])] is r)
    # G3 cross-edition spread
    spread = {}
    for r in rows:
        spread.setdefault((r["gaul1_code"], r["year"]), []).append(r)
    for r in rows:
        vs = [x["agri_forestry_fishing_gva_ksh_mn"] for x in spread[(r["gaul1_code"], r["year"])]]
        r["n_editions"] = len(vs)
        r["cross_edition_rel_spread"] = round((max(vs) - min(vs)) / max(vs), 4) if max(vs) else 0

    for name, data in (("knbs_gross_county_product_agri.csv", rows), ("knbs_gcp_agri_gate.csv", gate)):
        with open(HERE / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
        print(f"wrote {name}: {len(data)} rows")
    for g in gate:
        print(g["edition"], g["year"], g["n_counties"], g["G1_coverage"],
              f"{g['county_sum_ksh_mn']:,.0f}", g["national_ref_ksh_mn"], g["rel_diff"],
              g["G2_reconcile_1pct"])


if __name__ == "__main__":
    main()
