"""Cross-check (not primary): compare the PDF extract of Table 2.24 against the open.africa
CSV of the same table (dataset 9b94fe50-9d75-4b92-be00-6354c6e6cc88, resource
bf994988-4fe3-4443-bace-6513f35c44ed). Rows are compared in table order; blanks in the CSV
correspond to '-' (zero) in the PDF.

Usage: python kphc2019_crosscheck_openafrica.py <valuation_evidence_dir>
"""
import csv
import os
import sys

D = sys.argv[1]
pdf = list(csv.DictReader(open(os.path.join(D, "kphc2019_table224_raw.csv"))))
oa = list(csv.reader(open(os.path.join(D, "cache_kphc", "openafrica_table224.csv"), encoding="cp1252")))[1:]
species = [c for c in pdf[0] if c not in ("pdf_page", "y", "level", "label", "x0")]
diffs = []
if len(pdf) != len(oa):
    print(f"row count differs: pdf {len(pdf)} vs open.africa {len(oa)}")
import re
nfix = 0
def unmerge(o):
    """Some open.africa rows carry a merged cell '-    11,940' (dash + next value) which
    shifts every later column left by one; split it back and drop the trailing blank."""
    global nfix
    cells = []
    for c in o[1:]:
        m = re.match(r"^-\s*([\d,]+)$", c.strip())
        cells += ["-", m.group(1)] if m else [c]
    if len(cells) > len(species):
        nfix += 1
        extra = cells[len(species):]
        if any(x.strip() for x in extra):
            raise SystemExit(f"cannot unmerge row {o[0]}: {extra}")
        cells = cells[: len(species)]
    return [o[0]] + cells
for p, o in zip(pdf, oa):
    o = unmerge(o)
    if re.sub(r"[^A-Z]", "", p["label"].upper()) != re.sub(r"[^A-Z]", "", o[0].upper()):
        diffs.append((p["pdf_page"], p["label"], "label", p["label"], o[0]))
    for i, s in enumerate(species):
        raw = o[i + 1].strip()
        ov = raw.replace(",", "").replace(" ", "")
        if ov in ("", "-"):
            ov = 0
        elif ov.isdigit():
            ov = int(ov)
        else:
            diffs.append((p["pdf_page"], p["label"], s, p[s], "unparseable:" + raw))
            continue
        if ov != int(p[s]):
            diffs.append((p["pdf_page"], p["label"], s, p[s], ov))
with open(os.path.join(D, "kphc2019_crosscheck_openafrica.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pdf_page", "row_label", "field", "pdf_value", "openafrica_value"])
    w.writerows(diffs)
n = min(len(pdf), len(oa))
print(f"open.africa rows with a merged dash cell repaired: {nfix}")
print(f"compared {n} rows x {len(species)} values = {n*len(species)}; mismatches {len(diffs)}")
for d in diffs[:30]:
    print("  ", d)
