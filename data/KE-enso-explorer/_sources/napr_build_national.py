#!/usr/bin/env python3
"""Reproducible build of knbs_napr_national_tables.parquet (added 2026-10-15).

The NATIONAL livestock / livestock-product / sugarcane tables printed in the
body of the KNBS National Agriculture Production Report, both editions:

  NAPR 2024 (2019-2023): T4.2 sugarcane, T4.4 sugar, T6.1 cattle, T6.2 sheep &
    goats, T6.3(a) chicken, T6.3(b) other poultry, T6.4(a) donkeys & camels,
    T6.4(b) pigs/rabbits/crocodiles, T6.5 hives, T6.6 milk, T6.7(a) meat,
    T6.7(b) slaughter, T6.8 other products.
  NAPR 2025 (2020-2024): T5.3.2 sugarcane, T5.3.5 sugar, T7.1 cattle, T7.2 sheep
    & goats, T7.3 chicken, T7.4 other poultry, T7.5 donkeys & camels, T7.7 pigs
    & rabbits, T7.8 hives, T7.9 milk, T7.10 slaughter, T7.11 meat, T7.12 other
    products.

They are the independent reference for the county-annex gates in
napr_build_livestock.py / napr_build_products.py (county sum vs national).

Columns: table_id, edition, source_file, pdf_page, item, metric, unit, year,
value (AS PRINTED, in `unit`), unit_base, value_base (value x printed scale,
e.g. 'million kg' -> kg). Rows are located by their printed labels / year
stubs; each number is bound to its column by the right edge of its glyphs
(the tables are right-aligned). Gates (all must pass or the build aborts):
  * COMPLETENESS - every declared (item, year) cell is filled, except cells
    the PDF prints as '--' / blank (declared in ALLOW_MISSING).
  * IDENTITIES  - printed totals equal the sum of their printed parts
    (cattle, sheep, goats, hives, meat quantity + value) within rounding.
  * CROSS-EDITION agreement is REPORTED (2024 vs 2025 edition, same item-
    metric-year) - KNBS revises some years, so a difference is a finding,
    not a failure.
No number is read or typed by a model.
"""
import sys, re, csv, collections
import fitz
import pyarrow as pa, pyarrow.parquet as pq

HERE = "/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/data/KE-enso-explorer"
sys.path.insert(0, HERE + "/_sources")
import napr_annex as NA

D = "/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/Ag Production Reports"
PDF = {2024: f"{D}/National-Agriculture-Production-Report-2024.pdf",
       2025: f"{D}/National-Agriculture-Production-Report-2025.pdf"}
SRC = {e: p.rsplit("/", 1)[1] for e, p in PDF.items()}
PARQUET = f"{HERE}/knbs_napr_national_tables.parquet"
GATE_CSV = f"{HERE}/_sources/napr_national_gate.csv"
DOCS = {e: fitz.open(p) for e, p in PDF.items()}

Y24 = [2019, 2020, 2021, 2022, 2023]
Y25 = [2020, 2021, 2022, 2023, 2024]
# printed unit -> (base unit, multiplier)
SCALE = {"head": ("head", 1), "number": ("number", 1), "hives": ("hives", 1), "ha": ("ha", 1),
         "t": ("kg", 1e3), "t/ha": ("t/ha", 1), "KSh/t": ("KSh/t", 1), "KSh/50kg bag": ("KSh/50kg bag", 1),
         "KSh/kg": ("KSh/kg", 1), "million kg": ("kg", 1e6), "KSh billion": ("KSh", 1e9),
         "KSh million": ("KSh", 1e6), "'000 kg": ("kg", 1e3), "'000 trays": ("trays", 1e3),
         "'000 number": ("number", 1e3)}


def C(item, metric, unit):
    return (item, metric, unit)


# ---- table registry ---------------------------------------------------------
# year_rows : each data row starts with a year stub; cols = [(item, metric, unit)]
# item_rows : each data row starts with a label;    cols = [(year, metric, unit)],
#             items = [(label regex, item name, unit override or None)]
TABLES = [
    # ---------------- NAPR 2024 ----------------
    dict(id="T4.2", ed=2024, page=47, shape="item_rows", bbox=(0, 160, 600, 240),
         cols=[(y, None, None) for y in Y24],
         items=[(r"^Area under sugar cane", "Sugarcane", "area planted", "ha"),
                (r"^Area harvested", "Sugarcane", "area harvested (contracted)", "ha"),
                (r"^Total cane deliveries", "Sugarcane", "cane deliveries (production)", "t"),
                (r"^Average yield", "Sugarcane", "yield", "t/ha"),
                (r"^Average cane prices", "Sugarcane", "farm-gate price", "KSh/t")]),
    dict(id="T4.4", ed=2024, page=48, shape="item_rows", bbox=(0, 255, 600, 340),
         cols=[(y, None, None) for y in Y24],
         items=[(r"^Sugar Production", "Sugar", "production", "t"),
                (r"^Sugar Imports", "Sugar", "imports", "t"),
                (r"^Sugar Exports", "Sugar", "exports", "t")]),
    dict(id="T6.1", ed=2024, page=95, shape="year_rows", bbox=(0, 195, 600, 275), years=Y24,
         cols=[C("Cattle (dairy)", "population", "head"), C("Cattle (beef)", "population", "head"),
               C("Cattle", "population", "head")]),
    dict(id="T6.2", ed=2024, page=95, shape="year_rows", bbox=(0, 505, 600, 600), years=Y24,
         cols=[C("Sheep (wool)", "population", "head"), C("Sheep (hair)", "population", "head"),
               C("Sheep", "population", "head"), C("Goats (dairy)", "population", "head"),
               C("Goats (meat)", "population", "head"), C("Goats", "population", "head")]),
    dict(id="T6.3(a)", ed=2024, page=98, shape="year_rows", bbox=(0, 400, 600, 490), years=Y24,
         cols=[C("Broiler chicken", "population", "head"), C("Layer chicken", "population", "head"),
               C("Indigenous chicken", "population", "head"),
               C("Dual-purpose chicken", "population", "head")]),
    dict(id="T6.3(b)", ed=2024, page=98, shape="year_rows", bbox=(0, 655, 600, 745), years=Y24,
         cols=[C(s, "population", "head") for s in
               ("Turkeys", "Ducks", "Geese", "Guinea fowl", "Pigeons", "Doves", "Quails")]),
    dict(id="T6.4(a)", ed=2024, page=99, shape="year_rows", bbox=(0, 295, 300, 385), years=Y24,
         cols=[C("Donkeys", "population", "head"), C("Camels", "population", "head")]),
    dict(id="T6.4(b)", ed=2024, page=100, shape="year_rows", bbox=(0, 155, 600, 230), years=Y24,
         cols=[C("Pigs", "population", "head"), C("Rabbits", "population", "head"),
               C("Crocodiles", "population", "head")]),
    dict(id="T6.5", ed=2024, page=100, shape="year_rows", bbox=(0, 375, 600, 455), years=Y24,
         cols=[C(s, "population", "hives") for s in
               ("Hives (log)", "Hives (KTBH)", "Hives (Langstroth)", "Hives (box)", "Hives")]),
    dict(id="T6.6", ed=2024, page=100, shape="year_rows", bbox=(0, 615, 600, 695), years=Y24,
         cols=[C("Milk", "production", "million kg"), C("Milk", "production value", "KSh billion"),
               C("Milk", "processor intake", "million kg"), C("Milk", "processor intake value", "KSh billion")]),
    dict(id="T6.7(a)", ed=2024, page=102, shape="item_rows", bbox=(0, 235, 600, 350),
         cols=[(y, m, u) for y in Y24 for m, u in (("production", "t"), ("value", "KSh million"))],
         items=[(r"^Beef", "Beef", None, None), (r"^Chevon", "Goat meat", None, None),
                (r"^Mutton", "Mutton", None, None), (r"^Pork", "Pork", None, None),
                (r"^Rabbit", "Rabbit meat", None, None), (r"^Poultry", "Poultry meat", None, None),
                (r"^Camel", "Camel meat", None, None), (r"^Total", "Meat (total)", None, None)]),
    dict(id="T6.7(b)", ed=2024, page=103, shape="item_rows", bbox=(0, 195, 600, 295),
         cols=[(y, "slaughtered", "head") for y in Y24],
         items=[(r"^Cattle", "Cattle", None, None), (r"^Goats", "Goats", None, None),
                (r"^Sheep", "Sheep", None, None), (r"^Pigs", "Pigs", None, None),
                (r"^Rabbits", "Rabbits", None, None), (r"^Chicken", "Chicken", None, None),
                (r"^Camels", "Camels", None, None)]),
    dict(id="T6.8", ed=2024, page=104, shape="item_rows", bbox=(0, 195, 600, 295),
         cols=[(y, m, u) for y in Y24 for m, u in (("production", "Q"), ("value", "KSh million"))],
         items=[(r"^Eggs", "Eggs", None, "'000 trays"), (r"^Honey", "Honey", None, "'000 kg"),
                (r"^Wax", "Wax", None, "'000 kg"), (r"^Hides", "Hides", None, "'000 number"),
                (r"^Skins", "Skins", None, "'000 number"), (r"^Wool", "Wool", None, "'000 kg")]),
    # ---------------- NAPR 2025 ----------------
    dict(id="T5.3.2", ed=2025, page=98, shape="item_rows", bbox=(0, 240, 600, 320),
         cols=[(y, None, None) for y in [2019] + Y25],
         items=[(r"^Area under sugar cane", "Sugarcane", "area planted", "ha"),
                (r"^Area harvested", "Sugarcane", "area harvested (contracted)", "ha"),
                (r"^Total cane deliveries", "Sugarcane", "cane deliveries (production)", "t"),
                (r"^Average yield", "Sugarcane", "yield", "t/ha"),
                (r"^Average cane prices", "Sugarcane", "farm-gate price", "KSh/t")]),
    dict(id="T5.3.5", ed=2025, page=101, shape="item_rows", bbox=(0, 250, 600, 330),
         cols=[(y, None, None) for y in Y25],
         items=[(r"^Sugar Production", "Sugar", "production", "t"),
                (r"^Total Sugar Imports", "Sugar", "imports", "t"),
                (r"^Sugar Exports", "Sugar", "exports", "t")]),
    dict(id="T7.1", ed=2025, page=139, shape="year_rows", bbox=(0, 375, 600, 440), years=Y25,
         cols=[C("Cattle (dairy)", "population", "head"), C("Cattle (beef)", "population", "head"),
               C("Cattle", "population", "head")]),
    dict(id="T7.2", ed=2025, page=142, shape="year_rows", bbox=(0, 310, 600, 385), years=Y25,
         cols=[C("Sheep (wool)", "population", "head"), C("Sheep (hair)", "population", "head"),
               C("Sheep", "population", "head"), C("Goats (dairy)", "population", "head"),
               C("Goats (meat)", "population", "head"), C("Goats", "population", "head")]),
    dict(id="T7.3", ed=2025, page=144, shape="year_rows", bbox=(0, 615, 600, 690), years=Y25,
         cols=[C("Broiler chicken", "population", "head"), C("Layer chicken", "population", "head"),
               C("Indigenous chicken", "population", "head")]),
    dict(id="T7.4", ed=2025, page=149, shape="year_rows", bbox=(0, 210, 600, 285), years=Y25,
         cols=[C(s, "population", "head") for s in ("Turkeys", "Ducks", "Geese", "Guinea fowl", "Pigeons")]),
    dict(id="T7.5", ed=2025, page=151, shape="year_rows", bbox=(0, 565, 600, 640), years=Y25,
         cols=[C("Donkeys", "population", "head"), C("Camels", "population", "head")]),
    dict(id="T7.7", ed=2025, page=153, shape="year_rows", bbox=(0, 205, 260, 280), years=Y25,
         cols=[C("Pigs", "population", "head"), C("Rabbits", "population", "head")]),
    dict(id="T7.8", ed=2025, page=154, shape="year_rows", bbox=(0, 540, 600, 608), years=Y25,
         cols=[C(s, "population", "hives") for s in
               ("Hives (log)", "Hives (KTBH)", "Hives (Langstroth)", "Hives (box)", "Hives")]),
    dict(id="T7.9", ed=2025, page=155, shape="year_rows", bbox=(0, 630, 600, 700), years=Y25,
         cols=[C("Milk", "production", "million kg"), C("Milk", "production value", "KSh billion"),
               C("Milk", "processor intake", "million kg"), C("Milk", "processor intake value", "KSh billion")]),
    dict(id="T7.10", ed=2025, page=156, shape="item_rows", bbox=(0, 590, 600, 690),
         cols=[(y, "slaughtered", "head") for y in Y25],
         items=[(r"^Cattle", "Cattle", None, None), (r"^Goats", "Goats", None, None),
                (r"^Sheep", "Sheep", None, None), (r"^Pigs", "Pigs", None, None),
                (r"^Rabbits", "Rabbits", None, None), (r"^Chicken", "Chicken", None, None),
                (r"^Camels", "Camels", None, None)]),
    dict(id="T7.11", ed=2025, page=158, shape="item_rows", rotated=True,
         cols=[(y, m, u) for y in Y25 for m, u in (("production", "'000 kg"), ("value", "KSh million"))],
         items=[(r"^Beef", "Beef", None, None), (r"^Chevon", "Goat meat", None, None),
                (r"^Mutton", "Mutton", None, None), (r"^Pork", "Pork", None, None),
                (r"^Rabbit", "Rabbit meat", None, None), (r"^Poultry", "Poultry meat", None, None),
                (r"^Camel", "Camel meat", None, None), (r"^Total", "Meat (total)", None, None)]),
    dict(id="T7.12", ed=2025, page=163, shape="item_rows", rotated=True,
         cols=[(y, m, u) for y in Y25 for m, u in (("production", "Q"), ("value", "KSh million"))],
         items=[(r"^Eggs", "Eggs", None, "'000 trays"), (r"^Honey", "Honey", None, "'000 kg"),
                (r"^Wax", "Wax", None, "'000 kg"), (r"^Hides", "Hides", None, "'000 number"),
                (r"^Skins", "Skins", None, "'000 number"), (r"^Wool", "Wool", None, "'000 kg")]),
]
# cells the PDF prints as '--' / leaves blank (seen on the rendered page)
ALLOW_MISSING = {("T6.3(a)", "Dual-purpose chicken", 2019),          # printed '--' (data not available)
                 ("T6.8", "Wool", 2019)}                              # row starts at 2020 (blank 2019)

# printed totals = sum of printed parts
IDENTITIES = [
    ("Cattle", ["Cattle (dairy)", "Cattle (beef)"], "population"),
    ("Sheep", ["Sheep (wool)", "Sheep (hair)"], "population"),
    ("Goats", ["Goats (dairy)", "Goats (meat)"], "population"),
    ("Hives", ["Hives (log)", "Hives (KTBH)", "Hives (Langstroth)", "Hives (box)"], "population"),
    ("Meat (total)", ["Beef", "Goat meat", "Mutton", "Pork", "Rabbit meat", "Poultry meat", "Camel meat"],
     "production"),
    ("Meat (total)", ["Beef", "Goat meat", "Mutton", "Pork", "Rabbit meat", "Poultry meat", "Camel meat"],
     "value"),
]


def is_year(t):
    return re.fullmatch(r"(19|20)\d\d[*+]?", t) is not None


def label_and_nums(row):
    lab, nums, seen_num = [], [], False
    for w in row:
        v = NA.num(w[4])
        if v is not None and not is_year(w[4]):
            seen_num = True
            nums.append((w[2], v))
        elif not seen_num:
            lab.append(w[4])
    return " ".join(lab).strip(), nums


def grid(rowsnums, n):
    full = [[x for x, _ in nums] for nums in rowsnums if len(nums) == n]
    if not full:
        return None
    return [sorted(c)[len(c) // 2] for c in zip(*full)]


def parse(spec):
    doc = DOCS[spec["ed"]]
    rows = NA.group_rows(NA.page_words(doc, spec["page"] - 1, spec.get("rotated", False), spec.get("bbox")),
                         tol=4.0 if spec.get("rotated") else 3.0)
    out, problems = [], []
    if spec["shape"] == "year_rows":
        n = len(spec["cols"])
        data = []
        for _, r in rows:
            if r and is_year(r[0][4]):
                yr = int(r[0][4][:4])
                nums = [(w[2], NA.num(w[4])) for w in r[1:] if NA.num(w[4]) is not None]
                data.append((yr, nums))
        g = grid([nums for _, nums in data], n)
        for yr, nums in data:
            if yr not in spec["years"]:
                continue
            cells = [v for _, v in nums] if len(nums) == n else (NA.bin_cells(nums, g) if g else [None] * n)
            for (item, metric, unit), v in zip(spec["cols"], cells):
                out.append((item, metric, unit, yr, v))
        found = {yr for yr, _ in data}
        for yr in spec["years"]:
            if yr not in found:
                problems.append(f"{spec['id']}: year row {yr} not found")
    else:
        n = len(spec["cols"])
        data = []
        for _, r in rows:
            lab, nums = label_and_nums(r)
            for rx, item, metric, unit in spec["items"]:
                if lab and re.match(rx, lab, re.I) and nums:
                    data.append((item, metric, unit, nums))
                    break
        g = grid([nums for *_, nums in data], n)
        got = set()
        for item, metric, unit, nums in data:
            if (item, metric) in got:
                continue
            got.add((item, metric))
            cells = [v for _, v in nums] if len(nums) == n else (NA.bin_cells(nums, g) if g else [None] * n)
            for (yr, cm, cu), v in zip(spec["cols"], cells):
                u = unit if (cu is None or cu == "Q") else cu   # 'Q' = the row's own quantity unit
                out.append((item, metric or cm, u, yr, v))
        for _, item, metric, _ in spec["items"]:
            if (item, metric) not in got:
                problems.append(f"{spec['id']}: item row '{item}' {metric or ''} not found")
    return out, problems


rows, problems = [], []
for spec in TABLES:
    cells, prob = parse(spec)
    problems += prob
    for item, metric, unit, yr, v in cells:
        if v is None:
            if (spec["id"], item, yr) not in ALLOW_MISSING:
                problems.append(f"{spec['id']} p{spec['page']}: {item} {metric} {yr} EMPTY")
            continue
        ub, mult = SCALE[unit]
        rows.append({"table_id": spec["id"], "edition": spec["ed"], "source_file": SRC[spec["ed"]],
                     "pdf_page": spec["page"], "item": item, "metric": metric, "unit": unit, "year": yr,
                     "value": v, "unit_base": ub, "value_base": v * mult})

# ---- gates -------------------------------------------------------------------
gate = []
idx = {(r["edition"], r["item"], r["metric"], r["year"]): r for r in rows}
for ed in (2024, 2025):
    for tot, parts, metric in IDENTITIES:
        for yr in sorted({k[3] for k in idx if k[0] == ed and k[1] == tot and k[2] == metric}):
            t = idx[(ed, tot, metric, yr)]["value"]
            ps = [idx.get((ed, p, metric, yr)) for p in parts]
            if any(p is None for p in ps):
                problems.append(f"identity {ed} {tot} {metric} {yr}: part missing")
                continue
            s = sum(p["value"] for p in ps)
            ok = abs(s - t) <= max(2.0, 0.001 * abs(t))      # printed rounding
            gate.append({"check": "identity", "edition": ed, "item": tot, "metric": metric, "year": yr,
                         "a": s, "b": t, "diff": s - t, "status": "PASS" if ok else "FAIL"})
            if not ok:
                problems.append(f"identity {ed} {tot} {metric} {yr}: parts {s} vs printed total {t}")
# cross-edition agreement (reported, never a failure: KNBS revises figures)
for (ed, item, metric, yr), r in sorted(idx.items()):
    if ed != 2024:
        continue
    o = idx.get((2025, item, metric, yr))
    if o is None or r["unit_base"] != o["unit_base"]:
        continue
    a, b = r["value_base"], o["value_base"]
    # agree only if the PRINTED figures are identical (to the printed precision)
    same = abs(r["value"] - o["value"]) < 0.01 if r["unit"] == o["unit"] else abs(a - b) < 0.01 * SCALE[r["unit"]][1]
    gate.append({"check": "cross-edition", "edition": "2024 vs 2025", "item": item, "metric": metric,
                 "year": yr, "a": a, "b": b, "diff": b - a, "status": "agree" if same else "REVISED"})

with open(GATE_CSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["check", "edition", "item", "metric", "year", "a", "b", "diff", "status"])
    w.writeheader(); w.writerows(gate)

if problems:
    print("GATE FAILED - parquet NOT written:")
    for p in problems:
        print("  ", p)
    sys.exit(1)

schema = pa.schema([("table_id", pa.string()), ("edition", pa.int32()), ("source_file", pa.string()),
                    ("pdf_page", pa.int32()), ("item", pa.string()), ("metric", pa.string()),
                    ("unit", pa.string()), ("year", pa.int32()), ("value", pa.float64()),
                    ("unit_base", pa.string()), ("value_base", pa.float64())])
pq.write_table(pa.Table.from_pylist(rows, schema=schema), PARQUET)
cnt = collections.Counter(g["status"] for g in gate)
print(f"national tables parquet rows: {len(rows)}  tables: {len(TABLES)}  gate: {dict(cnt)}")
for g in gate:
    if g["status"] == "REVISED":
        print(f"  revised 2024->2025 ed: {g['item']:22} {g['metric']:28} {g['year']}  {g['a']:,.1f} -> {g['b']:,.1f}")
