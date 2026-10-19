"""Deterministic extraction of KNBS farmer prices, FX, marketed production and
national agriculture GVA from Economic Survey (ES) and Statistical Abstract (SA) PDFs.

No number in the outputs is typed by hand: every value is parsed from the PDF text
layer (PyMuPDF) located by table caption / start marker on a named page.

Outputs (this folder):
  knbs_farm_prices.csv            long table, every edition x commodity x year
  knbs_farm_prices_crosscheck.csv edition disagreements per commodity-year
  knbs_fx_kes_usd.csv             KSh per 1 US Dollar, annual average
  knbs_marketed_production.csv    ES Table 7.2 recorded marketed production (KSh mn)
  knbs_national_agri_gva.csv      ES Table 2.1 agriculture rows, current prices (KSh mn)

Run: /Users/pstewarda/miniforge3/bin/python build_knbs_prices.py
"""
import csv
import re
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
KNBS = Path("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/"
            "1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS")
SA = KNBS / "Statistical Abstract"

ES = {y: CACHE / f"ES{y}.pdf" for y in (2021, 2022, 2023, 2024, 2025)}
ES_URL = {
    2021: "https://www.knbs.or.ke/wp-content/uploads/2021/09/Economic-Survey-2021.pdf",
    2022: "https://www.knbs.or.ke/wp-content/uploads/2023/09/2022-Economic-Survey.pdf",
    2023: "https://www.knbs.or.ke/wp-content/uploads/2023/09/2023-Economic-Survey.pdf",
    2024: "https://www.knbs.or.ke/wp-content/uploads/2024/05/2024-Economic-Survey.pdf",
    2025: "https://www.knbs.or.ke/wp-content/uploads/2025/05/2025-Economic-Survey.pdf",
}
SAF = {2022: SA / "2022-Statistical-Abstract.pdf", 2023: SA / "2023-Statistical-Abstract.pdf",
       2024: SA / "2024-Statistical-Abstract1.pdf", 2025: SA / "2025-Statistical-Abstract.pdf"}

# vintage order (later = more revised). SA editions are released later in the year than ES.
VINTAGE = {"ES2021": 0, "ES2022": 1, "SA2022": 2, "ES2023": 3, "SA2023": 4, "ES2024": 5, "SA2024": 6,
           "ES2025": 7, "SA2025": 8}

NUM = re.compile(r"^\(?-?[\d,]+(?:\.\d+)?\)?$")
YEAR = re.compile(r"^(\d{4})(\*|\+)?$")
UNIT = re.compile(r"^(100\s*Kg|Tonne|100\s*Litres)$", re.I)

_docs = {}


def page_text(path, pdf_page):
    if path not in _docs:
        _docs[path] = fitz.open(path)
    return _docs[path][pdf_page - 1].get_text()


def printed_page(txt):
    m = re.search(r"PAGE\s*I?\s*(\d{1,3})\b", txt)
    if m:
        return int(m.group(1))
    m = re.search(r"Pg\.\s*(\d{1,3})", txt) or re.search(r"Better Lives\s*\|?\s*(\d{1,3})\b",
                                                         txt.replace("\n", " | "))
    return int(m.group(1)) if m else None


def tokens(txt, start, end=None, start_occ=0):
    i = -1
    for _ in range(start_occ + 1):
        i = txt.find(start, i + 1)
    if i < 0:
        raise ValueError(f"start marker not found: {start!r}")
    seg = txt[i + len(start):]
    if end:
        j = seg.find(end)
        if j < 0:
            raise ValueError(f"end marker not found: {end!r}")
        seg = seg[:j]
    out = []
    for ln in seg.split("\n"):
        ln = ln.strip().strip("\t").strip()
        if not ln:
            continue
        # some lines carry several numbers separated by runs of spaces
        if "\u2026" in ln:  # dotted leader between label and first value (ES2021 layout)
            lab, _, rest = re.split(r"(\u2026+)", ln, maxsplit=1)
            out.append(lab.strip())
            ln = rest.strip()
            if not ln:
                continue
        parts = re.split(r"\s{2,}", ln)
        if all(NUM.match(p) for p in parts) and len(parts) > 1:
            out.extend(parts)
        else:
            out.append(ln)
    return out


def num(s):
    s = s.strip()
    neg = s.startswith("(") and s.endswith(")")
    v = float(s.strip("()").replace(",", ""))
    return -v if neg else v


def parse_header_years(toks, n):
    yrs, flags, rest = [], [], None
    for k, t in enumerate(toks):
        m = YEAR.match(t)
        if m:
            yrs.append(int(m.group(1)))
            flags.append(m.group(2) or "")
            if len(yrs) == n:
                rest = toks[k + 1:]
                break
    if len(yrs) != n:
        raise ValueError(f"expected {n} header years, got {yrs}")
    return yrs, flags, rest


def parse_rows(toks, n, with_unit=False):
    rows, label, unit = [], [], None
    k = 0
    while k < len(toks):
        t = toks[k]
        if NUM.match(t) and label:
            vals = toks[k:k + n]
            if len(vals) < n or not all(NUM.match(v) for v in vals):
                raise ValueError(f"short row after {label}: {vals}")
            rows.append((" ".join(label), unit, [num(v) for v in vals]))
            label, unit = [], None
            k += n
            continue
        if with_unit and UNIT.match(t):
            unit = re.sub(r"\s+", " ", t)
        else:
            label.append(t)
        k += 1
    return rows


def clean_label(s):
    s = s.replace("..", "").replace("⁴", "").replace("¹", "").replace("²", "")
    s = s.replace("³", "")
    s = re.sub(r"(?<=[A-Za-z])\d(,\d)*$", "", s.strip())
    return re.sub(r"\s+", " ", s).strip(" -")


CANON = {
    "coffee": "coffee", "tea": "tea", "sisal": "sisal", "sugar-cane": "sugarcane",
    "sugarcane": "sugarcane", "seed cotton": "seed_cotton", "cotton": "seed_cotton",
    "maize": "maize", "wheat": "wheat", "beef (third grade)": "beef", "beef": "beef",
    "pig meat": "pig_meat", "milk": "milk", "whole milk": "milk", "rice paddy": "rice_paddy",
    "pyrethrum extract": "pyrethrum_extract",
}

# factor converting the printed unit to KSh per tonne. Milk density 1.03 kg/L (assumption).
MILK_KG_PER_L = 1.03
TO_T = {
    "KSh per 100 Kg": (10.0, "x10 (100 kg -> 1 t)"),
    "KSh per Tonne": (1.0, "as printed"),
    "KSh per Kg": (1000.0, "x1000 (kg -> t)"),
    "KSh per 100 Litres": (10.0 / MILK_KG_PER_L, f"/100 L -> /L, / {MILK_KG_PER_L} kg/L, x1000"),
    "KSh per litre": (1000.0 / MILK_KG_PER_L, f"/ {MILK_KG_PER_L} kg/L, x1000"),
}

ES_BASIS = ("Average gross commodity prices to farmers (calendar year; tea = black tea, "
            "coffee = coffee beans)")
SA76_BASIS = ("Average prices for agricultural products (source: Marketing Boards, Millers and "
              "Ginneries; coffee & tea = auction prices)")
SA79_BASIS = ("Price to producers (source: slaughter houses, Farmers Choice, Kenya Dairy Board; "
              "milk = average price paid by milk processors)")


def farm_prices():
    out = []

    def emit(edition, src, pdf_page, table_id, basis, rows, years, flags, unit_fn):
        txt = page_text(src, pdf_page)
        pp = printed_page(txt)
        for label, unit, vals in rows:
            lab = clean_label(label)
            key = CANON.get(lab.lower())
            if key is None:
                raise ValueError(f"unmapped commodity {lab!r} in {edition} p{pdf_page}")
            u = unit_fn(lab, unit)
            f, note = TO_T[u]
            for y, fl, v in zip(years, flags, vals):
                out.append(dict(commodity=key, commodity_as_printed=lab, unit=u, year=y, value=v,
                                provisional=int(fl == "*"), revised_flag=int(fl == "+"),
                                value_kes_per_t=round(v * f, 2), conversion=note,
                                price_basis=basis, edition=edition,
                                source_pdf=src.name, table_id=table_id, pdf_page=pdf_page,
                                printed_page=pp))

    # Economic Survey Table 7.4
    es_spec = {2022: 187, 2023: 197, 2024: 211, 2025: 232}
    for ed, pg in es_spec.items():
        txt = page_text(ES[ed], pg)
        toks = tokens(txt, "KSh  per Unit" if "KSh  per Unit" in txt else "KSh per Unit",
                      "Provisional")
        toks = [t for t in toks if t != "Unit"]
        yrs, fl, rest = parse_header_years(toks, 5)
        rows = parse_rows(rest, 5, with_unit=True)
        if len(rows) != 10:
            raise ValueError(f"ES{ed} T7.4 expected 10 rows, got {len(rows)}")
        emit(f"ES{ed}", ES[ed], pg, "Table 7.4", ES_BASIS, rows, yrs, fl,
             lambda lab, unit: "KSh per " + unit.replace("Kg", "Kg"))

    # Statistical Abstract Table 7.6 (KSh per 100 Kg)
    sa76 = [  # (edition, pdf_page, start, end, table_id, start_occ)
        (2022, 266, "KSh Per 100 Kg", "Principal Crops", "Table 7.6", 0),
        (2022, 267, "(Cont’d)", "Source:", "Table 7.6 (continuation printed as "
         "'Table 7.5 ... (Cont'd)' with a '000 Tonnes header; values are prices)", 0),
        (2023, 272, "KSh Per 100 Kg", "Source:", "Table 7.6", 0),
        (2024, 214, "KSh Per 100 Kg", "Source:", "Table 7.6", 0),
        (2025, 221, "KSh Per 100 Kg", "Source:", "Table 7.6", 0),
    ]
    for ed, pg, st, en, tid, occ in sa76:
        txt = page_text(SAF[ed], pg)
        toks = tokens(txt, st, en, occ)
        toks = [t for t in toks if not t.startswith("‘000") and t != "'000  Tonnes"]
        n = sum(1 for t in toks[:14] if YEAR.match(t))
        yrs, fl, rest = parse_header_years(toks, n)
        rows = parse_rows(rest, n)
        emit(f"SA{ed}", SAF[ed], pg, tid, SA76_BASIS, rows, yrs, fl,
             lambda lab, unit: "KSh per 100 Kg")

    # Statistical Abstract Table 7.9 / 7.8 meat & milk producer prices (year rows)
    sa79 = [(2022, 268, "Table 7.9"), (2023, 273, "Table 7.9"), (2024, 216, "Table 7.9"),
            (2025, 222, "Table 7.8")]
    for ed, pg, tid in sa79:
        txt = page_text(SAF[ed], pg)
        toks = tokens(txt, "(per litre)", "Source")
        cols = [("Beef", "KSh per Kg"), ("Pig Meat", "KSh per Kg"), ("Whole Milk", "KSh per litre")]
        k = 0
        recs = []
        while k < len(toks):
            m = YEAR.match(toks[k])
            if m and k + 3 < len(toks) + 1 and all(NUM.match(x) for x in toks[k + 1:k + 4]):
                recs.append((int(m.group(1)), m.group(2) or "", [num(x) for x in toks[k + 1:k + 4]]))
                k += 4
            else:
                k += 1
        if len(recs) < 10:
            raise ValueError(f"SA{ed} {tid}: only {len(recs)} year rows")
        pp = printed_page(txt)
        for (lab, u), ci in zip(cols, range(3)):
            for y, fl, vals in recs:
                f, note = TO_T[u]
                v = vals[ci]
                out.append(dict(commodity=CANON[lab.lower()], commodity_as_printed=lab, unit=u,
                                year=y, value=v, provisional=int(fl == "*"),
                                revised_flag=int(fl == "+"),
                                value_kes_per_t=round(v * f, 2), conversion=note,
                                price_basis=SA79_BASIS, edition=f"SA{ed}", source_pdf=SAF[ed].name,
                                table_id=tid, pdf_page=pg, printed_page=pp))
    out = [r for r in out if r["year"] >= 2017]

    # preferred = latest vintage reporting that commodity-year
    # rule: Economic Survey Table 7.4 is the primary series; latest ES edition wins. Commodities
    # absent from ES 7.4 (rice paddy, pyrethrum extract) fall back to the latest SA edition.
    def rank(r):
        return (1 if r["edition"].startswith("ES") else 0, VINTAGE[r["edition"]])
    best = {}
    for r in out:
        k = (r["commodity"], r["year"])
        if k not in best or rank(r) > rank(best[k]):
            best[k] = r
    for r in out:
        r["is_preferred"] = int(best[(r["commodity"], r["year"])] is r)

    # cross-check on the per-tonne basis (unit-independent)
    xc = []
    groups = {}
    for r in out:
        groups.setdefault((r["commodity"], r["year"]), []).append(r)
    for (c, y), rs in sorted(groups.items()):
        vals = [r["value_kes_per_t"] for r in rs]
        lo, hi = min(vals), max(vals)
        rel = (hi - lo) / hi if hi else 0.0
        # tolerance 0.1 % covers print rounding (SA 1 dp per 100 kg / 2 dp per kg; ES2025 1 dp)
        status = "agree" if rel <= 0.001 else "DISAGREE"
        xc.append(dict(commodity=c, year=y, n_editions=len(rs), min_kes_per_t=lo, max_kes_per_t=hi,
                       rel_spread=round(rel, 4), status=status,
                       preferred_edition=best[(c, y)]["edition"],
                       preferred_kes_per_t=best[(c, y)]["value_kes_per_t"],
                       detail="; ".join(f"{r['edition']}={r['value']} {r['unit']}"
                                        f"{'*' if r['provisional'] else ''}" for r in
                                        sorted(rs, key=lambda r: VINTAGE[r['edition']]))))
    return out, xc


def fx():
    spec = [(2022, 182, "Table 6.18"), (2023, 191, "Table 6.18"), (2024, 202, "Table 6.19"),
            (2025, 226, "Table 6.19")]
    out = []
    for ed, pg, tid in spec:
        txt = page_text(ES[ed], pg)
        toks = tokens(txt, tid + ":", "1 Pound Sterling")
        yrs, fl, rest = parse_header_years(toks, 5)
        i = rest.index("1 US Dollar")
        vals = [num(v) for v in rest[i + 1:i + 6]]
        for y, f_, v in zip(yrs, fl, vals):
            out.append(dict(year=y, kes_per_usd=v, provisional=int(f_ == "*"), edition=f"ES{ed}",
                            source_pdf=ES[ed].name, table_id=tid, pdf_page=pg,
                            printed_page=printed_page(txt),
                            basis="Foreign exchange rates of the Kenya Shilling, annual average "
                                  "(1 US Dollar row)"))
    best = {}
    for r in out:
        if r["year"] not in best or VINTAGE[r["edition"]] > VINTAGE[best[r["year"]]["edition"]]:
            best[r["year"]] = r
    for r in out:
        r["is_preferred"] = int(best[r["year"]] is r)
    return out


def marketed():
    spec = [(2022, 186), (2023, 195), (2024, 209), (2025, 230)]
    out = []
    for ed, pg in spec:
        txt = page_text(ES[ed], pg)
        toks = tokens(txt, "KSh Million", "Provisional")
        yrs, fl, rest = parse_header_years(toks, 5)
        rows = parse_rows(rest, 5)
        section = None
        for label, _, vals in rows:
            lab = clean_label(label)
            for sec in ("CEREALS", "HORTICULTURE", "TEMPORARY INDUSTRIAL CROPS", "PERMANENT CROPS",
                        "LIVESTOCK AND LIVESTOCK PRODUCTS", "LIVESTOCK AND PRODUCTS"):
                if lab.upper().startswith(sec):
                    section = "LIVESTOCK AND PRODUCTS" if sec.startswith("LIVESTOCK") else sec
                    lab = clean_label(lab[len(sec):].lstrip("1").lstrip("-"))
                    break
            if lab.upper() in ("TOTAL CROPS", "GRAND TOTAL"):
                sec_out = lab.upper()
            else:
                sec_out = section
            for y, f_, v in zip(yrs, fl, vals):
                out.append(dict(section=sec_out, item=lab, year=y, ksh_million=v,
                                provisional=int(f_ == "*"), revised_flag=int(f_ == "+"),
                                edition=f"ES{ed}", source_pdf=ES[ed].name, table_id="Table 7.2",
                                pdf_page=pg, printed_page=printed_page(txt)))
    # gate: items sum to section totals; sections sum to grand total
    gate = []
    for ed in {r["edition"] for r in out}:
        for y in {r["year"] for r in out if r["edition"] == ed}:
            rs = [r for r in out if r["edition"] == ed and r["year"] == y]
            secs = {}
            for r in rs:
                if r["section"] in ("TOTAL CROPS", "GRAND TOTAL"):
                    continue
                d = secs.setdefault(r["section"], {"items": 0.0, "total": None})
                if r["item"].lower().startswith("total"):
                    d["total"] = r["ksh_million"]
                else:
                    d["items"] += r["ksh_million"]
            for s, d in secs.items():
                if d["total"] is not None and abs(d["items"] - d["total"]) > 0.25:
                    gate.append(f"{ed} {y} {s}: items {d['items']:.1f} != total {d['total']}")
            gt = [r["ksh_million"] for r in rs if r["section"] == "GRAND TOTAL"][0]
            st = sum(d["total"] for d in secs.values() if d["total"] is not None)
            if abs(st - gt) > 0.5:
                gate.append(f"{ed} {y}: section totals {st:.1f} != grand total {gt}")
    return out, gate


def national_agri_gva():
    out = []
    for ed in (2021, 2022, 2023, 2024, 2025):
        d = fitz.open(ES[ed])
        for i in range(40, 110):
            txt = d[i].get_text()
            if not re.search(r"Table 2\.1\s*:\s*Gross Domestic Product by Activity", txt):
                continue
            if "Agriculture, forestry and fishing" not in txt:
                continue
            toks = tokens(txt, "Industry", "Mining and quarrying")
            yrs, fl, rest = parse_header_years(toks, 5)
            rows = parse_rows(rest, 5)
            for label, _, vals in rows:
                for y, f_, v in zip(yrs, fl, vals):
                    out.append(dict(item=clean_label(label), year=y, ksh_million=v,
                                    provisional=int(f_ == "*"), revised_flag=int(f_ == "+"),
                                    edition=f"ES{ed}", source_pdf=ES[ed].name,
                                    table_id="Table 2.1 (current prices)", pdf_page=i + 1,
                                    printed_page=printed_page(txt)))
            break
        else:
            raise ValueError(f"ES{ed}: Table 2.1 agriculture row not found")
    return out


def write(name, rows):
    with open(HERE / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


if __name__ == "__main__":
    fp, xc = farm_prices()
    write("knbs_farm_prices.csv", fp)
    write("knbs_farm_prices_crosscheck.csv", xc)
    write("knbs_fx_kes_usd.csv", fx())
    mp, gate = marketed()
    write("knbs_marketed_production.csv", mp)
    print("marketed-production arithmetic gate:", "PASS" if not gate else gate)
    write("knbs_national_agri_gva.csv", national_agri_gva())
