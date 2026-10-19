"""Rice (paddy) 2021 production triangulation -- evidence extraction (KE-ENSO valuation engine).

Deterministic: every number is read by a regex anchored on verbatim text of a cached / registered
source page (page text whitespace-normalised to single spaces). A missing anchor or a short row
raises, so a changed or wrong file can never silently yield a number. No figure is typed here.

Writes rice_triangulation_evidence.csv
  (source, year, geography, metric, basis, value, unit, page, quote, source_id)

Run: /Users/pstewarda/miniforge3/bin/python rice_triangulation_extract.py
"""
import csv, os, re
import fitz
import pdfplumber

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
EXPL = os.path.abspath(os.path.join(HERE, "..", ".."))
KNBS = ("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/"
        "D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS")
FAO_BULK = ("/Users/pstewarda/Documents/rprojects/common_data/hazards_prototype/Data/fao/"
            "Production_Crops_Livestock_E_Africa.csv")

DOCS = {
    "afa_yearbook_2025": os.path.join(C, "afa_yearbook_2025.pdf"),
    "knbs_es2021": os.path.join(C, "ES2021.pdf"),
    "knbs_es2022": os.path.join(C, "ES2022.pdf"),
    "knbs_es2023": os.path.join(C, "ES2023.pdf"),
    "knbs_es2024": os.path.join(C, "ES2024.pdf"),
    "knbs_es2025": os.path.join(C, "ES2025.pdf"),
    "knbs_sa2024": os.path.join(C, "knbs_sa2024.pdf"),
    "knbs_sa2025": os.path.join(KNBS, "Statistical Abstract", "2025-Statistical-Abstract.pdf"),
    "knbs_napr_2024": os.path.join(C, "knbs_napr_2024.pdf"),
    "knbs_napr_2025": os.path.join(C, "knbs_napr_2025.pdf"),
    "moalf_nrds2_2019_2030": os.path.join(C, "moalf_nrds2_2019_2030.pdf"),
    "usda_gain_ke2021_0007": os.path.join(C, "usda_gain_ke2021_0007.pdf"),
    "usda_gain_ke2022_0002": os.path.join(C, "usda_gain_ke2022_0002.pdf"),
    "usda_gain_ke2023_0002": os.path.join(C, "usda_gain_ke2023_0002.pdf"),
}
LABEL = {
    "afa_yearbook_2025": "AFA Yearbook 2025",
    "knbs_es2021": "KNBS Economic Survey 2021", "knbs_es2022": "KNBS Economic Survey 2022",
    "knbs_es2023": "KNBS Economic Survey 2023", "knbs_es2024": "KNBS Economic Survey 2024",
    "knbs_es2025": "KNBS Economic Survey 2025",
    "knbs_sa2024": "KNBS Statistical Abstract 2024", "knbs_sa2025": "KNBS Statistical Abstract 2025",
    "knbs_napr_2024": "KNBS NAPR 2024", "knbs_napr_2025": "KNBS NAPR 2025",
    "moalf_nrds2_2019_2030": "MoALF NRDS-2 (2019-2030)",
    "usda_gain_ke2021_0007": "USDA FAS GAIN KE2021-0007", "usda_gain_ke2022_0002": "USDA FAS GAIN KE2022-0002",
    "usda_gain_ke2023_0002": "USDA FAS GAIN KE2023-0002",
    "faostat_qcl_rice_ken_2026_05": "FAOSTAT QCL (bulk 2026-05)",
    "afa_county_returns_raw": "AFA raw county extract (afa_production.parquet)",
}
TOK = r"(?:[\d,]+(?:\.\d+)?|-|\.\.)"
_cache = {}
ROWS = []


def text(doc, pages, plumber=False):
    k = (doc, tuple(pages), plumber)
    if k not in _cache:
        if plumber:
            with pdfplumber.open(DOCS[doc]) as pdf:
                t = " ".join(pdf.pages[p - 1].extract_text() or "" for p in pages)
        else:
            d = fitz.open(DOCS[doc])
            t = " ".join(d[p - 1].get_text() for p in pages)
        _cache[k] = " ".join(t.split())
    return _cache[k]


def num(s):
    s = s.replace(",", "")
    return None if s in ("-", "..") else float(s)


def hdr_years(t, n, sep="/"):
    """First run of n consecutive crop-year header tokens (e.g. 2019/20 2020/21 ...), markers stripped."""
    t = re.sub(r"\d{4}/\d{2,4}\s*[-\u2013]\s*\d{4}/\d{2,4}", " ", t)  # drop title ranges
    m = re.search(r"(?<![\d/\-])((?:\d{4}%s\d{2,4}[*+]?\s+){%d})" % (sep, n), t + " ")
    if not m:
        raise SystemExit(f"no run of {n} year headers")
    return [re.sub(r"[*+]", "", y) for y in m.group(1).split()]


def segment(t, start, end=None):
    i = t.find(start)
    if i < 0:
        raise SystemExit(f"segment anchor not found: {start!r}")
    j = t.find(end, i + len(start)) if end else -1
    return t[i:j] if j > 0 else t[i:]


def row(t, anchor, n, occurrence=0, clean_leaders=False):
    """Return (tokens, quote) for the n value tokens following the occurrence-th match of anchor."""
    ms = list(re.finditer(anchor, t))
    if len(ms) <= occurrence:
        raise SystemExit(f"anchor not found (occ {occurrence}): {anchor!r}")
    rest = t[ms[occurrence].end():]
    if clean_leaders:
        rest = re.sub(r"^[\s.]+", " ", rest)
    m = re.match(r"\s*((?:" + TOK + r"\s+){%d})" % n, rest + " ")
    if not m:
        raise SystemExit(f"short row after {anchor!r}: {rest[:120]!r}")
    toks = m.group(1).split()
    return toks, (ms[occurrence].group(0) + " " + " ".join(toks))[:300]


def add(source_id, year, geo, metric, basis, value, unit, page, quote):
    ROWS.append({"source": LABEL.get(source_id, source_id), "year": year, "geography": geo,
                 "metric": metric, "basis": basis, "value": value, "unit": unit, "page": page,
                 "quote": quote, "source_id": source_id})


def emit(source_id, toks, years, geo, metric, basis, unit, page, quote, scale=1.0):
    if len(toks) != len(years):
        raise SystemExit(f"{source_id} {metric}: {len(toks)} tokens vs {len(years)} years")
    for y, tk in zip(years, toks):
        v = num(tk)
        add(source_id, y, geo, metric, basis, None if v is None else v * scale, unit, page, quote)


# ---------------------------------------------------------------- AFA Yearbook 2025 T68 / T69
def afa():
    sid = "afa_yearbook_2025"
    t68 = segment(text(sid, [95]), "Table 68: Rice Production", "Table 69")
    yrs = [2019, 2020, 2021, 2022, 2023, 2024]
    for anchor, metric, unit in [
        (r"Area \(Ha\)", "area (T68 national)", "ha"),
        (r"Production 90 Kg bag", "production (T68 national, 90 kg bags)", "90kg bags"),
        (r"90 Kg bag " + r"(?:" + TOK + r"\s+){6}MT", "production (T68 national)", "t"),
        (r"Average Farm Gate \(50 Kg bag\)", "farm-gate price per 50 kg bag", "KES/50kg"),
        (r"Total Value of Locally Produced Rice \(KES billion\)", "value of local production", "KES bn"),
    ]:
        toks, q = row(t68, anchor, 6)
        emit(sid, toks, yrs, "Kenya", metric, "paddy (inferred; see md)", unit, "p95 T68", q)
    # T68 wholesale row has only 5 values (2019-2023)
    toks, q = row(t68, r"Average Wholesale price \(50 Kg bag\)", 5)
    emit(sid, toks, yrs[:5], "Kenya", "wholesale price per 50 kg bag (product unstated)", "unstated",
         "KES/50kg", "p95 T68", q)
    t69 = segment(text(sid, [95, 96]), "Table 69: Area and Production of Rice", "5.5 Sorghum")
    counties = ["Bungoma", "Busia", "Embu", "Garissa", "Homa Bay", "Kakamega", "Kilifi", "Kirinyaga",
                "Kisumu", "Kwale", "Lamu", "Meru", "Migori", "Murang.a", "Siaya", "Taita Taveta",
                "Tana River", "Tharaka Nithi", "Total"]
    for c in counties:
        toks, q = row(t69, r"(?<![A-Za-z])" + c + r"(?= )", 10, occurrence=0)
        geo = "Kenya (T69 county sum)" if c == "Total" else c.replace("Murang.a", "Murang'a")
        for k, y in enumerate([2020, 2021, 2022, 2023, 2024]):
            for off, metric, unit in [(0, "area (T69 county)", "ha"), (1, "production (T69 county)", "t")]:
                v = num(toks[2 * k + off])
                add(sid, y, geo, metric, "paddy (= NIA paddy returns; see md)", v, unit, "p95-96 T69", q)
    # narrative basis statement
    t = text(sid, [94])
    q = segment(t, "In Kenya, 80 percent of the rice is grown in irrigated", "The remaining")[:200]
    add(sid, None, "Kenya", "share of rice grown in irrigated ecosystems", "n/a", 80.0, "%", "p94 5.4", q)


# ---------------------------------------------------------------- KNBS Economic Surveys (NIA)
SCHEMES = [("Mwea", r"Mwea"), ("Ahero", r"Ahero(?: 1)?"), ("West Kano", r"(?:W\.Kano|West Kano)"),
           ("Bunyala", r"Bunyala"), ("South West Kano", r"South West Kano\.?"),
           ("North Kano", r"North Kano\.?"), ("Bura", r"Bura"), ("Tana", r"Tana"),
           ("Lower Kuja", r"Lower K(?:inja|uja)(?:\.\.)?"), ("All schemes", r"TOTAL(?: PADDY)?")]


def es(sid, page, title, years_hdr_n=5, block_start=None, extra=()):
    t = segment(text(sid, [page]), title)
    years = hdr_years(t, years_hdr_n)
    blk = segment(t, block_start) if block_start else t
    for name, rx in list(SCHEMES) + list(extra):
        toks, q = row(blk, r"(?<![A-Za-z])" + rx + r" Tonnes", 5)
        emit(sid, toks, years, f"NIA scheme: {name}", "paddy production (NIA)", "paddy", "t",
             f"p{page}", q)
    for occ, geo in [(0, "NIA scheme: Mwea"), (1, "NIA scheme: All schemes")]:
        toks, q = row(t, r"Area cropped (?:- ?)?Hectares", 5, occurrence=occ)
        emit(sid, toks, years, geo, "area cropped (annual, all seasons)", "n/a", "ha", f"p{page}", q)
        toks, q = row(t, r"Gross value of output (?:- ?)?KSh Million", 5, occurrence=occ)
        emit(sid, toks, years, geo, "gross value of paddy output", "paddy", "KES mn", f"p{page}", q)


def es2021():
    sid = "knbs_es2021"
    t = segment(text(sid, [169]), "Table7.18: Rice Production of Irrigation Schemes")
    years = hdr_years(t, 5)
    names = [("Mwea", r"Mwea-Paddy"), ("Ahero", r"Ahero-Paddy"), ("West Kano", r"W\.Kano-Paddy"),
             ("Bunyala", r"Bunyala-Paddy"), ("South West Kano", r"South West Kano- Paddy(?:\.\.)*"),
             ("North Kano", r"North Kano Paddy"), ("Bura", r"Bura Paddy"), ("Tana", r"Tana Paddy"),
             ("Lower Kuja", r"Lower Kinja Paddy(?:\.\.)*"), ("All schemes", r"TOTAL PADDY")]
    for name, rx in names:
        toks, q = row(t, rx, 5, clean_leaders=True)
        emit(sid, toks, years, f"NIA scheme: {name}", "paddy production (NIA)", "paddy", "t", "p169 T7.18", q)
    toks, q = row(t, r"Gross value of output-KSh Million(?:\s*\.\.)*", 5, occurrence=1, clean_leaders=True)
    emit(sid, toks, years, "NIA scheme: All schemes", "gross value of paddy output", "paddy", "KES mn",
         "p169 T7.18", q)
    t2 = text(sid, [168])
    q = segment(t2, "Paddy rice production from Mwea", "The high")[:300]
    add(sid, "2019/20", "NIA scheme: Mwea", "Mwea share of total paddy (text)", "paddy",
        num(re.search(r"accounting for ([\d.]+) per cent", q).group(1)), "%", "p168 para 7.22", q)


def es_all():
    es2021()
    es("knbs_es2022", 198, "Table 7.18: Rice Paddy Production of Irrigation Schemes", block_start="PADDY PRODUCED")
    es("knbs_es2023", 206, "Table 7.18 Production of Irrigation Schemes", block_start="CROPS PRODUCED")
    es("knbs_es2024", 220, "Table 7.15: Rice Paddy Production of Irrigation Schemes", block_start="CROPS PRODUCED")
    es("knbs_es2025", 239, "Table 7.15: Rice Paddy Production from Irrigation Schemes", block_start="CROPS PRODUCED",
       extra=[("Taveta Clusters", r"Taveta Clusters2"), ("Anyiko", r"Anyiko2"), ("Oluch", r"Oluch2"),
              ("Nanundu Manya", r"Nanundu Manya2"), ("Kimira", r"Kimira2")])
    t = text("knbs_es2022", [197])
    q = segment(t, "Paddy production rose by", "Paddy production in")[:300]
    add("knbs_es2022", "2020/21", "NIA scheme: Mwea", "Mwea share of total paddy (text)", "paddy",
        num(re.search(r"accounting for ([\d.]+) per cent", q).group(1)), "%", "p197 para 7.22", q)


# ---------------------------------------------------------------- KNBS Statistical Abstracts
def sa_irrig(sid, pages, title, n):
    t = segment(text(sid, pages), title)
    years = hdr_years(t, n)
    order = ["Mwea", "Ahero", "Bunyala", "West Kano", "Others (NK, SWK, Bura, Tana, L.Kuja, ...)", "All schemes"]
    for i, g in enumerate(order):
        toks, q = row(t, r"Paddy yields \(Tonnes\)\d?", n, occurrence=i)
        emit(sid, toks, years, f"NIA scheme: {g}", "paddy production (NIA)", "paddy", "t", f"p{pages}", q)
        toks, q = row(t, r"Gross value of output \(KSh Million\)", n, occurrence=i)
        emit(sid, toks, years, f"NIA scheme: {g}", "gross value of paddy output", "paddy", "KES mn", f"p{pages}", q)
    for i, g in enumerate(order):
        toks, q = row(t, r"Hectares cropped(?: \(Ha\))?\d?", n, occurrence=i)
        emit(sid, toks, years, f"NIA scheme: {g}", "area cropped (annual, all seasons)", "n/a", "ha", f"p{pages}", q)


def sa():
    sa_irrig("knbs_sa2024", [218], "Table 7.12: Irrigation Schemes", 8)
    sa_irrig("knbs_sa2025", [223, 224], "Table 7.9: Irrigation Schemes", 9)
    sid = "knbs_sa2025"
    yrs = list(range(2015, 2025))
    t = segment(text(sid, [221]), "Table 7.6: Average Prices for Agricultural Products")
    toks, q = row(t, r"Rice paddy\S*", 10)
    emit(sid, toks, yrs, "Kenya", "average price rice paddy (Marketing Boards, Millers)", "paddy",
         "KES/t", "p221 T7.6", q, scale=10.0)
    t = segment(text(sid, [220]), "Table 7.5: Sale of Selected Crops to Marketing Boards")
    toks, q = row(t, r"Rice paddy", 10)
    emit(sid, toks, yrs, "Kenya", "sales of rice paddy to marketing boards/millers", "paddy", "t",
         "p220 T7.5", q, scale=1000.0)
    t = text(sid, [224])
    q = segment(t, "² From 2020/21 to 2023/24", "³")[:200]
    add(sid, "2020/21", "NIA scheme: Ahero", "footnote: Ahero revised to include Ahero expansion", "paddy",
        None, None, "p224 T7.9 fn2", q)


# ---------------------------------------------------------------- KNBS NAPR
def napr():
    sid = "knbs_napr_2025"
    t = segment(text(sid, [36]), "Table 3.4: Area, Production and Value of Rice")
    yrs = [2020, 2021, 2022, 2023, 2024]
    for anchor, metric, unit in [(r"Area Ha", "area (NAPR T3.4)", "ha"),
                                 (r"Production Tons", "production (NAPR T3.4)", "t"),
                                 (r"Total Value KSh \(Billion\)", "total value (NAPR T3.4)", "KES bn")]:
        toks, q = row(t, anchor, 5)
        emit(sid, toks, yrs, "Kenya", metric, "unstated (= AFA T69 totals)", unit, "p36 T3.4", q)
    cy = hdr_years(t, 5)
    for anchor, metric in [(r"Total Production", "Mwea total paddy (NAPR T3.5)"),
                           (r"Main Crop Production Tonnes", "Mwea main crop paddy"),
                           (r"Ratoon Crop Production Tonnes", "Mwea ratoon crop paddy"),
                           (r"Double crop Production Tonnes", "Mwea double crop paddy")]:
        toks, q = row(t, anchor, 5)
        emit(sid, toks, cy, "NIA scheme: Mwea", metric, "paddy", "t", "p36 T3.5", q)
    toks, q = row(t, r"Area cropped-Main Crop Hectares", 5)
    emit(sid, toks, cy, "NIA scheme: Mwea", "Mwea main-crop (physical) area", "n/a", "ha", "p36 T3.5", q)
    q = segment(t, "Average paddy yield was 32 bags", "Basmati rice.")
    add(sid, 2024, "NIA scheme: Mwea", "paddy price (Basmati) per kg", "paddy",
        num(re.search(r"KSh ([\d.]+) per kilogramme", q).group(1)) * 1000, "KES/t", "p36 text", q[:250])
    q = segment(t, "Overall, rice production is predominantly", "yielding")[:300]
    add(sid, None, "Kenya", "statement: production predominantly irrigated NIA paddy schemes", "paddy",
        None, None, "p36 text", q)
    sid = "knbs_napr_2024"
    t = segment(text(sid, [30]), "Irrigated Rice")
    cy = hdr_years(t, 5)
    toks, q = row(t, r"Total Production Tonnes", 5)
    emit(sid, toks, cy, "NIA scheme: Mwea", "Mwea total paddy (NAPR24 T3.6)", "paddy", "t", "p30 T3.6", q)
    for anchor, metric in [(r"Yields-Main Crop Tonnes", "Mwea main crop paddy (NAPR24 T3.6)"),
                           (r"Yields-Ratoon Tonnes", "Mwea ratoon crop paddy (NAPR24 T3.6)"),
                           (r"Yields -Double Crop Tonnes", "Mwea double crop paddy (NAPR24 T3.6)")]:
        toks, q = row(t, anchor, 5)
        emit(sid, toks, cy, "NIA scheme: Mwea", metric, "paddy", "t", "p30 T3.6", q)
    q = segment(t, "An average yield was 33 bags", "The estimated")
    add(sid, 2023, "NIA scheme: Mwea", "paddy price per kg", "paddy",
        num(re.search(r"KSh ([\d.]+) per kilogram", q).group(1)) * 1000, "KES/t", "p30 text", q[:250])


# ---------------------------------------------------------------- NRDS-2
def nrds():
    sid = "moalf_nrds2_2019_2030"
    t = text(sid, [47])
    toks, q = row(t, r"2018 \(Baseline\)", 12)
    lab = ["irrigated physical area", "irrigated annual cropped area", "irrigated yield",
           "irrigated paddy production", "rain-fed lowland area", "rain-fed lowland yield",
           "rain-fed lowland paddy production", "rain-fed upland area", "rain-fed upland yield",
           "rain-fed upland paddy production", "total cropped area", "total paddy production"]
    units = ["ha", "ha", "t/ha", "t", "ha", "t/ha", "t", "ha", "t/ha", "t", "ha", "t"]
    for l, u, tk in zip(lab, units, toks):
        add(sid, 2018, "Kenya", f"NRDS-2 baseline: {l}", "paddy", num(tk), u, "p47 T6.1", q)
    toks, q = row(t, r"Projected 2019 (?:" + TOK + r"\s+){12}2020 (?:" + TOK + r"\s+){12}2021", 12)
    add(sid, 2021, "Kenya", "NRDS-2 TARGET (not actual): total paddy production", "paddy", num(toks[-1]), "t", "p47 T6.1", q)
    t = text(sid, [50])
    toks, q = row(t, r"deficit \(milled rice\) 2018", 4)
    add(sid, 2018, "Kenya", "NRDS-2 T6.2 paddy production", "paddy", num(toks[0]), "t", "p50 T6.2", q)
    add(sid, 2018, "Kenya", "NRDS-2 T6.2 milled rice", "milled", num(toks[1]), "t", "p50 T6.2", q)
    q = segment(t, "NOTE: Conversion ratio for milled rice", "%") + "%"
    add(sid, None, "Kenya", "milling conversion ratio (paddy->milled)", "ratio",
        num(re.search(r"is (\d+)", q).group(1)), "%", "p50 note", q)
    t = text(sid, [24])
    q = segment(t, "In Kenya, rice is mainly produced under irrigation", "Rice is also grown")[:300]
    add(sid, None, "Kenya", "statement: irrigated rice counties (incl. non-NIA Homa Bay, Siaya, Kwale, Taita Taveta)",
        "n/a", None, None, "p24 2.1", q)
    q = segment(t, "Rice is also grown under rain-fed conditions", "and about")[:300]
    add(sid, None, "Kenya", "statement: rain-fed rice counties", "n/a", None, None, "p24 2.1", q)


# ---------------------------------------------------------------- USDA GAIN PSD
def gain():
    for sid, page, cols in [
        ("usda_gain_ke2021_0007", 7, ["2019/20 USDA official", "2019/20 Post", "2020/21 USDA official",
                                      "2020/21 Post", "2021/22 Post"]),
        ("usda_gain_ke2022_0002", 11, ["2020/21 USDA official", "2020/21 Post", "2021/22 USDA official",
                                       "2021/22 Post", "2022/23 Post"]),
        ("usda_gain_ke2023_0002", 13, ["2021/22 USDA official", "2021/22 Post", "2022/23 USDA official",
                                       "2022/23 Post", "2023/24 Post"])]:
        t = text(sid, [page], plumber=True)
        hdr = segment(t, "Rice, Milled", "Market Year")
        full = lambda c: c.split()[0][:5] + "20" + c.split()[0][5:]
        assert full(cols[0]) in hdr and full(cols[-1]) in hdr, (sid, hdr)
        for anchor, metric, basis, unit, sc in [
            (r"Milled Production \(1000 MT\)", "milled production (PSD)", "milled", "t", 1000),
            (r"Rough Production \(1000 MT\)", "rough (paddy) production (PSD)", "paddy", "t", 1000),
            (r"Milling Rate \(\.9999\) \(1000 MT\)", "milling rate", "ratio", "x1e-4", 1),
            (r"Area Harvested \(1000 HA\)", "area harvested (PSD)", "n/a", "ha", 1000)]:
            toks, q = row(t, anchor, 5)
            for c, tk in zip(cols, toks):
                add(sid, c.split()[0], "Kenya", f"{metric} [{c.split(' ', 1)[1]}]", basis, num(tk) * sc,
                    unit, f"p{page} PSD", q)
        if sid == "usda_gain_ke2021_0007":
            t8 = text(sid, [8], plumber=True)
            q = segment(t8, "Reliable sources note", "Trade")[:300]
            add(sid, "2020/21", "Kenya", "milled non-aromatic rice price", "milled",
                num(re.search(r"milled rice at Ksh (\d+) per kg", q).group(1)) * 1000, "KES/t", "p8 Prices", q)
        m = re.search(r"Nearly 100 percent of[^.]*\.", t)
        if m:
            add(sid, None, "Kenya", "statement: share produced in irrigation schemes", "n/a", None, None,
                f"p{page} text", m.group(0)[:250])


# ---------------------------------------------------------------- FAOSTAT (flagged bulk -> cached extract)
def fao():
    sid = "faostat_qcl_rice_ken_2026_05"
    out = os.path.join(C, f"{sid}.csv")
    keep = []
    with open(FAO_BULK, encoding="latin-1") as f:
        r = csv.reader(f)
        hdr = next(r)
        for x in r:
            if x[2] == "Kenya" and x[5] == "Rice":
                keep.append(x)
    if len(keep) != 3:
        raise SystemExit(f"FAOSTAT Kenya Rice rows != 3: {len(keep)}")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(keep)
    H = {h: i for i, h in enumerate(hdr)}
    for x in keep:
        el, unit = x[H["Element"]], x[H["Unit"]]
        for y in range(2017, 2025):
            v, fl = x[H[f"Y{y}"]], x[H[f"Y{y}F"]]
            q = f"Kenya,{x[H['Item Code']]},Rice,{el},{unit},Y{y}={v},flag={fl}"
            add(sid, y, "Kenya", f"FAOSTAT {el}", "paddy (FAO item 27 'Rice' = rice, paddy)",
                num(v) if v else None, unit, "bulk csv (cached extract)", q)


# ---------------------------------------------------------------- AFA raw county extract (served parquet input)
def afa_raw():
    import pyarrow.parquet as pq
    sid = "afa_county_returns_raw"
    t = pq.read_table(os.path.join(EXPL, "afa_production.parquet")).to_pandas()
    r = t[(t.Crop == "Rice") & (t.Year == "2021")]
    for _, x in r.sort_values(["Metric", "County"]).iterrows():
        add(sid, 2021, x.County, f"{x.Metric} (raw extract)", "unstated", float(x.Value), x.Unit,
            "parquet row", f"Rice|{x.County}|2021|{x.Category}|{x.Metric}|{x.Value}|{x.Unit}")


def main():
    afa(); es_all(); sa(); napr(); nrds(); gain(); fao(); afa_raw()
    out = os.path.join(HERE, "rice_triangulation_evidence.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()))
        w.writeheader()
        w.writerows(ROWS)
    print(f"wrote {out}: {len(ROWS)} rows")


if __name__ == "__main__":
    main()
