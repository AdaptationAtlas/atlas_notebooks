"""Deterministic extraction of KPHC 2019 Vol IV Table 2.23 (households rearing livestock by
type and fish, by county and sub-county). Adapted from kphc2019_extract_table224.py
(same layout, same column anchors); only the page finder and output name differ.

No number is typed by hand: every value is a PyMuPDF word token from the PDF, assigned
to a column by its right edge (all numeric columns are right-aligned) and to a row by
its baseline. Row level (national / county / sub-county) is read from the x-indent of
the row label (KENYA 18.6 pt, county ~24.4 pt, sub-county ~28.3 pt), which is the only
reliable signal because several sub-counties share their county's name (Kwale>Samburu,
Tana River>Tana River, Garissa>Garissa ...).

Usage: python kphc2019_extract_table224.py <pdf> <outdir>
Writes kphc2019_table223_hh_raw.csv (wide, one row per PDF row, with page + y).
"""
import csv
import hashlib
import os
import re
import sys

import fitz

PDF = sys.argv[1]
OUT = sys.argv[2]
TABLE = "Table 2.23"

# Header labels (in order) and the header-word whose right edge anchors each column.
COLS = [
    ("farming_households", "Farming"),
    ("exotic_cattle_dairy", "-Dairy"),
    ("exotic_cattle_beef", "Beef"),
    ("indigenous_cattle", "cattle"),  # 2nd-line 'cattle' under Indigenous
    ("sheep", "Sheep"),
    ("goats", "Goats"),
    ("camels", "Camels"),
    ("donkeys", "Donkeys"),
    ("pigs", "Pigs"),
    ("indigenous_chicken", "Chicken"),  # 2nd-line under Indigenous
    ("exotic_chicken_layers", "Layers"),
    ("exotic_chicken_broilers", "Broilers"),
    ("beehives", "Beehives"),
    ("rabbits", "Rabbits"),
    ("fish_ponds", "Ponds"),
    ("fish_cages", "Cages"),
]
NUM = re.compile(r"^(-|\d{1,3}(,\d{3})*)$")


def find_pages(doc):
    """Pages carrying the Table 2.24 header block: first page has the title, continuation
    pages repeat the header but no title; stop at the page that starts Table 2.25."""
    pages, on = [], False
    for i in range(doc.page_count):
        t = doc[i].get_text()
        if "Table 2.23:" in t and "Distribution of Households Rearing Livestock" in t and "..." not in t:
            on = True
        if "Table 2.24:" in t:
            on = False
        if on:
            pages.append(i)
    return pages


def header_anchors(words):
    """Right-edge x of each column, from the header words on this page. Table 2.23's header
    differs from 2.24's: 'Dairy'/'Beef' sit on line 2 without a hyphen, and 'Layers'/'Broilers'
    sit on a third header line. Each anchor is the right edge of the LAST header word of
    that column (all numeric columns are right-aligned)."""
    top = [w for w in words if w[4] == "County/Sub"]
    if len(top) != 1:
        raise SystemExit(f"header row not found: {top}")
    ty = top[0][1]
    hdr = [w for w in words if ty - 1 < w[1] < ty + 26 and w[0] > 140]
    rule = {
        "farming_households": ("Farming", None),
        "exotic_cattle_dairy": ("Dairy", None),
        "exotic_cattle_beef": ("Beef", None),
        "indigenous_cattle": ("cattle", lambda w: w[1] > ty + 5 and 280 < w[2] < 320),
        "sheep": ("Sheep", None),
        "goats": ("Goats", None),
        "camels": ("Camels", None),
        "donkeys": ("Donkeys", None),
        "pigs": ("Pigs", None),
        "indigenous_chicken": ("Chicken", lambda w: w[1] > ty + 5 and w[2] < 540),
        "exotic_chicken_layers": ("Layers", None),
        "exotic_chicken_broilers": ("Broilers", None),
        "beehives": ("Beehives", None),
        "rabbits": ("Rabbits", None),
        "fish_ponds": ("Ponds", None),
        "fish_cages": ("Cages", None),
    }
    anchors = {}
    for key, _ in COLS:
        lab, f = rule[key]
        cands = [w for w in hdr if w[4] == lab and (f is None or f(w))]
        if len(cands) != 1:
            raise SystemExit(f"header anchor ambiguous for {key}: {cands}")
        anchors[key] = cands[0][2]
    return anchors, max(w[1] for w in hdr)


def main():
    doc = fitz.open(PDF)
    sha = hashlib.sha256(open(PDF, "rb").read()).hexdigest()
    pages = find_pages(doc)
    rows = []
    for pi in pages:
        words = doc[pi].get_text("words")
        anchors, hdr_bottom = header_anchors(words)
        body = [w for w in words if w[1] > hdr_bottom + 2]
        # group by line: round baseline
        lines = {}
        for w in body:
            lines.setdefault(round(w[3]), []).append(w)
        # merge lines whose baseline differs by <= 1pt (labels vs numbers offset ~0.6pt)
        keys = sorted(lines)
        merged = []
        for k in keys:
            if merged and k - merged[-1][0] <= 1.5:
                merged[-1][1].extend(lines[k])
            else:
                merged.append([k, list(lines[k])])
        for y, ws in merged:
            ws.sort(key=lambda w: w[0])
            label_ws = [w for w in ws if w[2] < 110]
            num_ws = [w for w in ws if w[0] >= 105]
            if not label_ws and not num_ws:
                continue
            # skip page footer (page number centred, no label)
            if not label_ws:
                if len(num_ws) == 1 and y > 520:
                    continue
                raise SystemExit(f"p{pi+1} y{y}: numbers without label {[w[4] for w in num_ws]}")
            label = " ".join(w[4] for w in label_ws)
            x0 = label_ws[0][0]
            level = "national" if x0 < 21 else ("county" if x0 < 26.5 else "subcounty")
            vals = {}
            for w in num_ws:
                if not NUM.match(w[4]):
                    raise SystemExit(f"p{pi+1}: non-numeric token {w[4]!r} in row {label}")
                key = min(anchors, key=lambda k: abs(anchors[k] - w[2]))
                if abs(anchors[key] - w[2]) > 4:
                    raise SystemExit(f"p{pi+1}: token {w[4]} x1={w[2]:.1f} off-grid in {label}")
                if key in vals:
                    raise SystemExit(f"p{pi+1}: two tokens in column {key} for {label}")
                vals[key] = 0 if w[4] == "-" else int(w[4].replace(",", ""))
            if len(vals) == 0:
                # label-only line: a wrapped label; attach to previous row
                raise SystemExit(f"p{pi+1}: label-only line {label!r} (wrapped label?)")
            if len(vals) != len(COLS):
                raise SystemExit(f"p{pi+1}: row {label} has {len(vals)} values")
            rows.append(dict(pdf_page=pi + 1, y=y, level=level, label=label, x0=round(x0, 1), **vals))
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, "kphc2019_table223_hh_raw.csv")
    with open(out, "w", newline="") as f:
        cw = csv.DictWriter(f, fieldnames=["pdf_page", "y", "level", "label", "x0"] + [c for c, _ in COLS])
        cw.writeheader()
        cw.writerows(rows)
    print(f"pdf sha256 {sha}")
    print(f"pages {[p+1 for p in pages]}; rows {len(rows)}; "
          f"national {sum(r['level']=='national' for r in rows)}, "
          f"county {sum(r['level']=='county' for r in rows)}, "
          f"subcounty {sum(r['level']=='subcounty' for r in rows)}")


if __name__ == "__main__":
    main()
