#!/usr/bin/env python3
"""Assemble valuation_parameters.csv: the single parameter table read by build_valuation_matrix.R (v3).

Every row is copied from an evidence file produced by a deterministic builder in this directory; nothing is
typed here except the selection rule and the evidence-file pointer. Columns:
  param_id, group, subject, zone, value, low, high, unit, source_ids (';', must resolve in source_registry.csv),
  evidence_file, evidence_ref, decision
Decisions recorded here (2026-10-15):
  - milk / offtake / capital share: behnke_audit.csv recommended_default + range (audit of Behnke & Muthami 2011
    against its primaries; Pete asked for traceable research).
  - goat milk ASAL: Field 1985 primary measurement (field1985_smallstock_milk.csv), not the audit's rounded 6.
  - camel herd value: camel_herd_value_ratio.csv (Thiakunu 2024 structure x Kuria 2016 class prices).
  - highland / non-NDMA live prices and donkey, pig, poultry: live_prices_recommended.csv (KAMIS 2021 + literature).
  - crop farm-gate prices: crop_price_recommended.csv (AFA Yearbook 2025 farm-gate; coffee, tea as documented).
  - pig offtake: KNBS NAPR 2021 pigs slaughtered / pig population (national tables parquet).
"""
import csv, re
from pathlib import Path
import pyarrow.parquet as pq, pyarrow.compute as pc

H = Path(__file__).parent
KE = H.parents[1]
rows = []
def add(param_id, group, subject, zone, value, low, high, unit, source_ids, evidence_file, evidence_ref, decision=""):
    assert value not in (None, ""), param_id
    rows.append(dict(param_id=param_id, group=group, subject=subject, zone=zone, value=float(value),
                     low="" if low in (None, "") else float(low), high="" if high in (None, "") else float(high),
                     unit=unit, source_ids=source_ids, evidence_file=evidence_file, evidence_ref=evidence_ref,
                     decision=decision))
def read(f):
    with open(H / f, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
def ids(*parts):
    out = []
    for p in parts:
        for x in re.sub(r"\([^)]*\)", "", p or "").replace(",", ";").split(";"):
            x = x.strip().split(" ")[0]
            if x and x.lower() != "none" and x not in out:
                out.append(x)
    return ";".join(out)

# --- Behnke audit -------------------------------------------------------------------------------------------
ba = {r["coefficient"]: r for r in read("behnke_audit.csv")}
for coef, pid, group, subj, zone, unit, scale in [
    ("cattle_milk_highland_dairy_L_per_head", "milk_cattle_dairy", "milk", "cattle (dairy herd)", "all", "L/head/yr", 1),
    ("cattle_milk_semi_arid_L_per_head", "milk_cattle_semiarid", "milk", "cattle (non-dairy)", "semi-arid+highland", "L/head/yr", 1),
    ("cattle_milk_arid_L_per_head", "milk_cattle_arid", "milk", "cattle (non-dairy)", "arid", "L/head/yr", 1),
    ("camel_milk_L_per_head", "milk_camel", "milk", "camels", "all", "L/head/yr", 1),
    ("cattle_offtake_asal_pct", "offtake_cattle_asal", "offtake", "cattle", "arid+semi-arid", "share/yr", 0.01),
    ("cattle_offtake_highland_net_pct", "offtake_cattle_highland", "offtake", "cattle", "highland", "share/yr", 0.01),
    ("camel_offtake_pct", "offtake_camel", "offtake", "camels", "all", "share/yr", 0.01),
    ("goat_offtake_pct", "offtake_goat", "offtake", "goats", "all", "share/yr", 0.01),
    ("sheep_offtake_pct", "offtake_sheep", "offtake", "sheep", "all", "share/yr", 0.01),
    ("capital_value_share_of_sale_price_pct", "capital_share", "stock", "cattle, goats, sheep", "all", "share", 0.01)]:
    r = ba[coef]
    add(pid, group, subj, zone, float(r["recommended_default"]) * scale, float(r["range_low"]) * scale,
        float(r["range_high"]) * scale, unit, ids(r["primary_source_id"], r["independent_evidence_ids"], "behnke_2011_livestock_kenya"),
        "behnke_audit.csv", coef, f"Behnke value {r['behnke_value']}; verdict: {r['verdict']}")

# --- goat milk: Field 1985 primary --------------------------------------------------------------------------
g = [r for r in read("field1985_smallstock_milk.csv") if r["species"] == "goats"][0]
gl = ba["goat_milk_asal_L_per_head (prior audit)"]
add("milk_goat_asal", "milk", "goats", "arid+semi-arid", g["l_per_head_of_flock_yr"], gl["range_low"], gl["range_high"],
    "L/head of flock/yr", "field_1985;faostat_qcl_ken", "field1985_smallstock_milk.csv", "goats",
    "Field 1985 Table 3 35.1 ml/adult female/day x 40 % adult females; Behnke 51.2 rejected (10x transcription)")
add("milk_goat_highland", "milk", "goats", "highland", 0, 0, 15, "L/head of flock/yr", "behnke_2011_livestock_kenya;field_1985",
    "goat_milk_evidence.md", "highland", "Behnke assumes highland goats are not milked; dairy-goat milk not separately valued")

# --- camels: herd-structure ratio -----------------------------------------------------------------------------
for r in read("camel_herd_value_ratio.csv"):
    add(f"camel_herd_ratio_{r['county'].lower()}", "stock", "camels", r["county"], r["herd_avg_to_mature_male"], "", "",
        "ratio", "thiakunu_2024;kuria_2016", "camel_herd_value_ratio.csv", r["county"],
        "herd-average value / mature-male price; NDMA '4-year-old camel' taken as the mature-male class")

# --- live prices (KAMIS 2021 + literature) ------------------------------------------------------------------
lpmap = {"cattle|highland non-dairy (zebu/crosses)": "price_cattle_nondairy_highland",
         "cattle|dairy (exotic/crossbred females, highland)": "price_cattle_dairy",
         "goat|highland": "price_goat_highland", "sheep|highland": "price_sheep_highland",
         "donkey|all zones": "price_donkey", "chicken_indigenous|smallholder free-range (kienyeji), mature bird": "price_chicken_indigenous",
         "chicken_layer|commercial layer (value as spent hen)": "price_chicken_layer",
         "chicken_broiler|commercial broiler, market-ready": "price_chicken_broiler",
         "pig|smallholder (western Kenya, free-range/semi-intensive)": "price_pig"}
for r in read("live_prices_recommended.csv"):
    k = f"{r['species']}|{r['system_zone']}"
    assert k in lpmap, k
    add(lpmap[k], "live_price", r["species"], r["system_zone"], r["recommended_2021_kes"], r["low"], r["high"],
        "KES/head (2021)", ids(r["source_ids"]), "live_prices_recommended.csv", k, r["basis"])

# --- dairy herd + rural poultry (livestock_gaps_research.md): supersede the dairy/layer/indigenous rows above
gmap = {"cattle|dairy, in-milk crossbred/exotic cow (per cow, highland smallholder)": "price_cattle_dairy_cow",
        "cattle|dairy herd average (per dairy head, all classes, highland smallholder)": "price_cattle_dairy_herd",
        "chicken_indigenous|rural smallholder free-range (kienyeji), mature bird": "price_chicken_indigenous_rural_bird",
        "chicken_indigenous|rural smallholder free-range (kienyeji), flock average per bird (chicks+growers+adults)": "price_chicken_indigenous_flock",
        "chicken_indigenous|peri-urban (Kiambu/Nairobi supply chain), mature bird": None,   # = price_chicken_indigenous
        "chicken_layer|commercial layer (value as spent hen)": "price_chicken_layer_spent"}
for r in read("livestock_gaps_recommended.csv"):
    k = f"{r['species']}|{r['system_zone']}"
    assert k in gmap, k
    if gmap[k]:
        add(gmap[k], "live_price", r["species"], r["system_zone"], r["recommended_2021_kes"], r["low"], r["high"],
            "KES/head (2021)", ids(r["source_ids"]), "livestock_gaps_recommended.csv", k, r["basis"])

# --- dairy round 2 (dairy_round2_research.md): dated county-government / Auditor-General procurement prices;
# supersedes the herd average and the offtake price above. The cow value weights a quality tier (145,200) and a
# local tier (55,700) by the 0.323 zero-grazing share of 2021 dairy cows (SDL dairy GHG inventory): an assumption.
r2map = {"cattle|dairy herd average (per dairy head, all classes, national)": "price_cattle_dairy_herd",
         "cattle|dairy offtake (sale) price per head, primary market, all dairy-breed classes": "price_cattle_dairy",
         "cattle|dairy, in-milk crossbred/exotic cow (per cow, national smallholder mix)": "price_cattle_dairy_cow",
         "cattle|dairy, in-calf heifer (per head, national smallholder mix)": "price_cattle_dairy_heifer",
         "cattle|dairy cow, quality tier (certified/selected in-calf; optional county override)": "price_cattle_dairy_cow_quality",
         "cattle|dairy cow, local tier (ward-scheme crossbred; optional county override)": "price_cattle_dairy_cow_local"}
for r in read("dairy_round2_recommended.csv"):
    k = f"{r['species']}|{r['system_zone']}"
    assert k in r2map, k
    pid_ = r2map[k]
    old_rows = [x for x in rows if x["param_id"] == pid_]
    prev = f" Supersedes {old_rows[0]['value']:.0f} ({old_rows[0]['evidence_file']})." if old_rows else ""
    rows[:] = [x for x in rows if x["param_id"] != pid_]
    add(pid_, "live_price", r["species"], r["system_zone"], r["recommended_2021_kes"], r["low"], r["high"],
        "KES/head (2021)", ids(r["source_ids"]), "dairy_round2_recommended.csv", k, r["basis"] + prev)

# --- crop farm-gate prices ------------------------------------------------------------------------------------
csrc = {"Coffee": "moald_coffee_strategy_2024;standard_2026_nce_auction_6to1;knbs_es2025",
        "Tea (green leaf)": "ktda_2022_bonus;knbs_es2025;knbs_napr_2025",
        "Groundnut": "afa_yearbook_2025;faostat_pp_2026_05"}
for r in read("crop_price_recommended.csv"):
    add(f"price_crop_{r['crop'].lower().replace(' ', '_').replace('(', '').replace(')', '')}", "crop_price", r["crop"], "national",
        r["default_kes_t"], r["low_kes_t"], r["high_kes_t"], "KES/t (2021 farm-gate)",
        csrc.get(r["crop"], "afa_yearbook_2025;knbs_es2025"), "crop_price_recommended.csv", r["crop"], r["source"])
# minor crops (minor_crops_research.md): AFA Yearbook 2025 value / production on the NAPR tonnage basis
for r in read("minor_crop_price_recommended.csv"):
    name = {"Rice paddy": "Rice (paddy)"}.get(r["crop"], r["crop"])
    add(f"price_crop_{r['crop'].lower().replace(' ', '_')}", "crop_price", name, "national", r["default_kes_t"],
        r["low_kes_t"], r["high_kes_t"], f"KES/t ({r['year']} farm-gate)", ids(r["source_ids"]),
        "minor_crop_price_recommended.csv", r["crop"],
        (f"{r['year']} price (no 2021 source; low confidence). " if r["year"] != "2021" else "") + r["basis"].replace("\n", " "))
for r in read("price_pins.csv"):
    if r["commodity"] in ("Green grams", "Sunflower"):
        sid = {"Green grams": "standard_2021_ndengu", "Sunflower": "nation_2021_meru_sunflower"}[r["commodity"]]
        add(f"pin_crop_{r['commodity'].lower().replace(' ', '_')}", "crop_price_pin", r["commodity"], "national",
            r["value_kes"], "", "", "KES/t (2021 farm-gate)", sid, "price_pins.csv", r["commodity"], r["basis"])

# --- pig offtake: KNBS slaughter / population ------------------------------------------------------------------
nt = pq.read_table(KE / "knbs_napr_national_tables.parquet").to_pylist()
def nat(item, metric):
    v = [r["value"] for r in nt if r["year"] == 2021 and str(r["edition"]) == "2024" and r["item"] == item and r["metric"] == metric]
    assert len(v) == 1, (item, metric, v); return v[0]
add("offtake_pig", "offtake", "pigs", "all", nat("Pigs", "slaughtered") / nat("Pigs", "population"), "", "", "share/yr",
    "knbs_napr_2024", "knbs_napr_national_tables.parquet", "T6.7(b) Pigs slaughtered / T6.4(b) Pigs population, 2021")

with open(H / "valuation_parameters.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
reg = {r["source_id"] for r in csv.DictReader(open(H / "source_registry.csv", encoding="utf-8"))}
missing = sorted({s for r in rows for s in r["source_ids"].split(";") if s and s not in reg})
print(f"{len(rows)} parameters written; source_ids not in registry: {missing or 'none'}")
