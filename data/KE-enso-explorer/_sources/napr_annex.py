#!/usr/bin/env python3
"""Grid-anchored reader for the KNBS-NAPR livestock annexes and small national
tables (added 2026-10-15, napr_fix_2026-10-15.md).

Why a second reader next to napr_extract.py: the livestock annexes (NAPR 2024
Annex 15-27) are sparse (many dash cells), so napr_extract's full-row /
largest-gap column grid was unreliable there, and its name resolver missed
three printed county labels ('.iliʢ' = Kilifi in a broken font, 'T/Taveta',
'Makueni county') plus the unlabelled Kilifi rows on the 2022 product pages.
Every annex page, however, prints a TOTAL row in which every column is filled.
This reader anchors the column grid on that row (right edges: the numbers are
right-aligned) and keeps the printed Total for an independent additivity gate.

Deterministic, coordinate-based; no number is read or typed by a model.
"""
import re, statistics
import napr_extract as NE

NUMRE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
# printed labels that the shared resolver cannot see (checked against the
# rendered PDF pages, 2026-10-15): broken-font Kilifi, slash abbreviation,
# a stray suffix.
LOCAL_ALIAS = {"iliʢ": "kilifi", "t/taveta": "taita taveta", "makueni county": "makueni"}
TOTAL_LABELS = {"total", "totals", "kenya", "national", "grand total"}


def num(t):
    s = t.replace(",", "").replace("*", "").replace("+", "").strip()
    if not NUMRE.fullmatch(s.replace(",", "")):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def resolve(name):
    n = NE.norm(name)
    if n in LOCAL_ALIAS:
        return NE.CANON[LOCAL_ALIAS[n]]
    return NE.resolve(name)


def page_words(doc, pidx, rotated=False, bbox=None):
    """words as (x0, y0, x1, y1, text) in READING coordinates. For a page whose
    table is drawn rotated 90 deg (text dir (0,-1)) reading x = -y."""
    out = []
    for w in doc[pidx].get_text("words"):
        x0, y0, x1, y1, t = w[:5]
        if bbox and not (bbox[0] <= x0 <= bbox[2] and bbox[1] <= y0 <= bbox[3]):
            continue
        out.append((-y1, x0, -y0, x1, t) if rotated else (x0, y0, x1, y1, t))
    return out


def group_rows(words, tol=3.0):
    """cluster words into rows by vertical centre (reading coordinates)."""
    ws = sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    rows = []
    for w in ws:
        ym = (w[1] + w[3]) / 2
        if rows and abs(rows[-1][0] - ym) <= tol:
            rows[-1][1].append(w)
        else:
            rows.append([ym, [w]])
    return [(ym, sorted(r, key=lambda w: w[0])) for ym, r in rows]


def split(row, name_xmax):
    """(label, [(right_edge, value)]) - label = non-numeric tokens left of
    name_xmax; values = numeric tokens right of it."""
    label = " ".join(w[4] for w in row if w[0] < name_xmax and num(w[4]) is None).strip()
    nums = [(w[2], num(w[4])) for w in row if w[0] >= name_xmax - 25 and num(w[4]) is not None
            and not (w[0] < name_xmax and re.match(r"[A-Za-z]", w[4]))]
    return label, nums


def bin_cells(nums, centers):
    gap = min((b - a for a, b in zip(centers, centers[1:])), default=1e9)
    tol = 0.45 * gap
    cells, dist = [None] * len(centers), [None] * len(centers)
    for x, v in nums:
        j = min(range(len(centers)), key=lambda k: abs(centers[k] - x))
        d = abs(centers[j] - x)
        if d <= tol and (cells[j] is None or d < dist[j]):
            cells[j], dist[j] = v, d
    return cells


def county_annex(doc, pidx, ncells, name_xmax=140):
    """-> dict(counties={canonical: cells}, total=cells|None, centers, notes=[...],
               unattributed=[...]).  Column grid = right edges of the printed
    Total row (all columns filled); fallback = median right edges of county rows
    that carry exactly ncells numbers."""
    rows = group_rows(page_words(doc, pidx))
    parsed = []
    for ym, r in rows:
        label, nums = split(r, name_xmax)
        if nums:
            parsed.append((ym, label, nums))
    total_row = None
    for ym, label, nums in parsed:
        if NE.norm(label) in TOTAL_LABELS and len(nums) == ncells:
            total_row = (ym, label, nums)
    cty_rows = [(ym, l, n) for ym, l, n in parsed if l and resolve(l)]
    if total_row is None:   # unlabelled total = the last full numeric row below every county row
        last_cty = max((ym for ym, _, _ in cty_rows), default=0)
        tail = [(ym, l, n) for ym, l, n in parsed if not l and ym > last_cty and len(n) == ncells]
        if tail:
            total_row = tail[-1]
    if total_row is not None:
        centers = [x for x, _ in total_row[2]]
    else:
        full = [[x for x, _ in n] for _, _, n in cty_rows if len(n) == ncells]
        if len(full) < 3:
            raise RuntimeError(f"p{pidx + 1}: no Total row and <3 full county rows - cannot anchor grid")
        centers = [statistics.median(c) for c in zip(*full)]
    counties, notes, nameless = {}, [], []
    for ym, label, nums in parsed:
        if total_row is not None and ym == total_row[0]:
            continue
        cells = bin_cells(nums, centers)
        if not any(c is not None for c in cells):
            continue
        if label:
            hit = resolve(label)
            if hit:
                cty = hit[0]
                if cty in counties:
                    notes.append(f"duplicate row for {cty} ('{label}') - fuller row kept")
                    if sum(c is not None for c in cells) <= sum(c is not None for c in counties[cty]):
                        continue
                counties[cty] = cells
                if NE.norm(label) in LOCAL_ALIAS:
                    notes.append(f"label '{label}' -> {cty} (LOCAL_ALIAS)")
            elif len(nums) >= max(2, ncells // 2) and not NE._is_header(label):
                nameless.append((ym, label, cells))
        elif len(nums) >= max(2, ncells // 2):
            nameless.append((ym, "", cells))
    # an unlabelled data row is attributed only when exactly ONE canonical
    # county is otherwise absent from the page (the printed label exists in
    # the rendered page but not in the text layer - verified for Kilifi).
    # every county whose LABEL is printed on the page (incl. all-dash rows)
    seen = set()
    for ym, r in rows:
        lab = " ".join(w[4] for w in r if w[0] < name_xmax and num(w[4]) is None).strip()
        hit = resolve(lab) if lab else None
        if hit:
            seen.add(hit[0])
    unattributed = []
    missing = sorted({v[0] for v in NE.CANON.values()} - seen - set(counties))
    if len(nameless) == 1 and len(missing) == 1:
        ym, label, cells = nameless[0]
        counties[missing[0]] = cells
        notes.append(f"unlabelled row at y={ym:.0f} -> {missing[0]} (only county absent from page)")
    else:
        unattributed = [(round(ym), label) for ym, label, _ in nameless]
    return dict(counties=counties, total=(bin_cells(total_row[2], centers) if total_row else None),
                centers=centers, notes=notes, unattributed=unattributed)


def second_engine_presence(pl, pidx, counties):
    """corroboration: share of served numeric cells whose printed token also
    occurs in pdfplumber's word list for the page (engine-independent read)."""
    toks = {}
    for w in pl.pages[pidx].extract_words():
        v = num(w["text"])
        if v is None:
            v = num(w["text"][::-1])
        if v is not None:
            toks[v] = toks.get(v, 0) + 1
    hit = tot = 0
    for cells in counties.values():
        for c in cells:
            if c is None:
                continue
            tot += 1
            hit += c in toks
    return hit / tot if tot else 0.0
