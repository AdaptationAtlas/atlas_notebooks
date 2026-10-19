"""coverage_gap_analysis.csv: how much of the county 2021 GVA gap the new crop/fish sources close.

Inputs (all in repo):
  ../../economic_valuation_baseline.parquet   current county flow 2021 (in_totals rows), KES
  knbs_gross_county_product_agri.csv          county Agriculture, Forestry & Fishing GVA, is_preferred 2021, KSh mn
  horticulture_county_2021.csv                built by crops_build_horticulture.py (rows with in_county_sum=True, year 2021)
  cache/knbs_napr_2025.pdf p89                Table 5.2.1(c) green-leaf tea by county: Tharaka-Nithi 2021 is absent
                                              from the current flow (16 of 17 tea counties parsed) -> valued at the
                                              current tea green-leaf price in ../../economic_valuation_prices.json
  knbs_national_agri_gva.csv                  ES Table 2.1 sub-rows (national shares of crops/animal/forestry/fishing)

Run after crops_build_horticulture.py:
  /Users/pstewarda/miniforge3/bin/python crops_coverage_gap.py
"""
import csv, json, os, re
from collections import defaultdict

import fitz
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "coverage_gap_analysis.csv")

base = pq.read_table(os.path.join(ROOT, "economic_valuation_baseline.parquet")).to_pylist()
cur = defaultdict(float); cur_crop = defaultdict(float)
tea_counties = set()
for r in base:
    if r["year"] == 2021 and r["in_totals"] and r["flow_kes"] is not None:
        cur[r["county"]] += r["flow_kes"]
        if r["sector"] == "crop":
            cur_crop[r["county"]] += r["flow_kes"]
        if r["commodity"] == "Tea (green leaf)":
            tea_counties.add(r["county"])

gva = {}
for r in csv.DictReader(open(os.path.join(HERE, "knbs_gross_county_product_agri.csv"))):
    if r["year"] == "2021" and r["is_preferred"] == "1":
        gva[r["county"]] = float(r["agri_forestry_fishing_gva_ksh_mn"]) * 1e6
assert len(gva) == 47

add = defaultdict(lambda: defaultdict(float))
for r in csv.DictReader(open(os.path.join(HERE, "horticulture_county_2021.csv"))):
    if r["year"] != "2021" or r["in_county_sum"] != "True":
        continue
    grp = ("vegetables" if r["commodity"].startswith("Vegetables") else
           "fruits" if r["commodity"].startswith("Fruits") else
           "macadamia" if r["commodity"].startswith("Macadamia") else
           "fish" if r["commodity"].startswith("Fish") else None)
    assert grp, r["commodity"]
    add[r["county"]][grp] += float(r["value_kes"])

# Tea: counties in NAPR 2025 Table 5.2.1(c) 2021 that are missing from the current flow
prices = json.load(open(os.path.join(ROOT, "economic_valuation_prices.json")))
tea_p = prices["crops"]["Tea (green leaf)"]["price_kes"]
d = fitz.open(os.path.join(HERE, "cache", "knbs_napr_2025.pdf"))
t = d[88].get_text()
assert "Production of Green leaf Tea by County" in t
m = re.search(r"Tharaka\s*-\s*Nithi\s+([\d,\.]+)\s+([\d,\.]+)", t)
assert "Tharaka Nithi" not in tea_counties
tn_kg_2021 = float(m.group(2).replace(",", ""))
add["Tharaka Nithi"]["tea_fix"] += tn_kg_2021 / 1000 * tea_p

cols = ["county", "gva_2021", "current_flow", "added_by_new_sources", "new_ratio", "old_ratio", "current_crop_flow",
        "added_vegetables", "added_fruits", "added_macadamia", "added_fish", "added_tea_fix", "remaining_gap_kes", "note"]
rows = []
for c in sorted(gva):
    a = add.get(c, {})
    tot = sum(a.values())
    new = cur[c] + tot
    rows.append(dict(county=c, gva_2021=round(gva[c]), current_flow=round(cur[c]), added_by_new_sources=round(tot),
                     new_ratio=round(new / gva[c], 4), old_ratio=round(cur[c] / gva[c], 4), current_crop_flow=round(cur_crop[c]),
                     added_vegetables=round(a.get("vegetables", 0)), added_fruits=round(a.get("fruits", 0)),
                     added_macadamia=round(a.get("macadamia", 0)), added_fish=round(a.get("fish", 0)),
                     added_tea_fix=round(a.get("tea_fix", 0)), remaining_gap_kes=round(max(gva[c] - new, 0)),
                     note=("ratio > 1 before additions" if cur[c] > gva[c] else "")))
# National line, including the national-only / unallocated rows of horticulture_county_2021.csv
nat_un = 0.0; un_items = []
for r in csv.DictReader(open(os.path.join(HERE, "horticulture_county_2021.csv"))):
    if r["year"] == "2021" and r["allocation"] in ("not_allocated",) or (r["year"] == "2021" and r["commodity"] == "Cut flowers"):
        nat_un += float(r["value_kes"]); un_items.append(r["commodity"])
G = sum(gva.values()); C = sum(cur.values()); A = sum(sum(v.values()) for v in add.values())
rows.append(dict(county="KENYA (county sum)", gva_2021=round(G), current_flow=round(C), added_by_new_sources=round(A),
                 new_ratio=round((C + A) / G, 4), old_ratio=round(C / G, 4), current_crop_flow=round(sum(cur_crop.values())),
                 added_vegetables=round(sum(v.get("vegetables", 0) for v in add.values())), added_fruits=round(sum(v.get("fruits", 0) for v in add.values())),
                 added_macadamia=round(sum(v.get("macadamia", 0) for v in add.values())), added_fish=round(sum(v.get("fish", 0) for v in add.values())),
                 added_tea_fix=round(sum(v.get("tea_fix", 0) for v in add.values())), remaining_gap_kes=round(G - C - A), note=""))
rows.append(dict(county="KENYA incl. national-only rows", gva_2021=round(G), current_flow=round(C), added_by_new_sources=round(A + nat_un),
                 new_ratio=round((C + A + nat_un) / G, 4), old_ratio=round(C / G, 4), current_crop_flow="", added_vegetables="", added_fruits="",
                 added_macadamia="", added_fish="", added_tea_fix="", remaining_gap_kes=round(G - C - A - nat_un),
                 note="adds national-only/unallocated: " + "; ".join(un_items)))
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

# National GVA composition 2021 (ES2025 Table 2.1 vintage) for the report
nat = {r["item"]: float(r["ksh_million"]) for r in csv.DictReader(open(os.path.join(HERE, "knbs_national_agri_gva.csv")))
       if r["year"] == "2021" and r["edition"] == "ES2025"}
tot = nat["Agriculture, forestry and fishing"]
for k, v in nat.items():
    print(f"{k:40s} {v:12,.0f}  {v / tot:6.1%}")
print(f"Tharaka-Nithi tea 2021 kg {tn_kg_2021:,.0f} x {tea_p} KES/t")
for r in rows:
    if r["county"].startswith("KENYA") or r["county"] in ("Meru", "Kisii", "Nyeri", "Nakuru", "Kiambu", "Murang'a", "Nyandarua", "Kirinyaga", "Vihiga"):
        print(r["county"], r["old_ratio"], "->", r["new_ratio"], f"added {r['added_by_new_sources']/1e9:,.2f} bn")
