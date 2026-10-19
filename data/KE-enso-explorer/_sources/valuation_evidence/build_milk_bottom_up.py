"""Independent bottom-up county milk estimate for the 23 NDMA counties, compared with the
valuation-engine formula (Behnke zone coefficients) and KNBS NAPR county milk.

Deterministic. Inputs (all local; provenance in sources_zones_licence_milk.csv):
  ndma/ndma_prices_2019_2021.csv          milk_production_l_hh_day, milk_consumption_l_hh_day
                                          (NDMA county DEW bulletins; sentinel-site sampled households)
  cache/kphc2019_vol4.pdf                 KPHC 2019 Vol IV Table 2.23, HOUSEHOLDS rearing livestock
                                          (extracted here by kphc2019_extract_table223_hh.py; gated)
  ../../population_knbs_census_adm1.parquet  KPHC 2019 households per county
  ../../economic_valuation_baseline.parquet  formula milk_l by county x species, 2021
  ../../knbs_napr_livestock_products.parquet product='Milk', year=2022
  county_zone_map_v2.csv                  zones (build_zone_map_v2.py)

Bottom-up (litres/yr) = NDMA mean daily milk production per household (2021 months)
                        x household base x 365.
  Household bases (assumptions stated in zones_licence_milk.md section 3):
    low     = cattle-keeping households, lower bound = max(dairy, beef, indigenous cattle hh)
              [arid counties: max(cattle-lower, camel, goat hh)]
    central = farming households (KPHC Table 2.23 'Farming')
    high    = all households (KPHC 2019)
  The NDMA figure is an average over SAMPLED sentinel households, which include non-milking
  households (bulletins report zero milk in fishing / irrigated livelihood zones), so the
  consistent base is all rural farming households -> 'central'.

Run: /Users/pstewarda/miniforge3/bin/python build_milk_bottom_up.py
"""
import csv
import os
import statistics as st
import subprocess
import sys
import tempfile

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", ".."))
PY = sys.executable
DAYS = 365

# --- KPHC Table 2.23 households (extract + gate) ---------------------------------------
tmp = tempfile.mkdtemp()
subprocess.run([PY, os.path.join(HERE, "kphc2019_extract_table223_hh.py"),
                os.path.join(HERE, "cache", "kphc2019_vol4.pdf"), tmp], check=True)
t223 = list(csv.DictReader(open(os.path.join(tmp, "kphc2019_table223_hh_raw.csv"))))
nat = [r for r in t223 if r["level"] == "national"][0]
cty = [r for r in t223 if r["level"] == "county"]
assert len(cty) == 47
for col in ("farming_households", "exotic_cattle_dairy", "exotic_cattle_beef", "indigenous_cattle",
            "goats", "camels", "sheep"):
    s = sum(int(r[col]) for r in cty)
    assert s == int(nat[col]), f"G1 Table 2.23 county sum != KENYA for {col}: {s} vs {nat[col]}"
k224 = {r["county_kphc_label"]: (r["county"], int(r["gaul1_code"]), int(r["head"]))
        for r in csv.DictReader(open(os.path.join(HERE, "kphc2019_livestock_county.csv")))
        if r["species"] == "farming_households"}
hh223 = {}
for r in cty:
    lab = r["label"].strip().upper()
    assert lab in k224, f"Table 2.23 label {lab} not in Table 2.24 labels"
    c, g, farm224 = k224[lab]
    assert int(r["farming_households"]) == farm224, f"G2 farming hh 2.23 != 2.24 for {c}"
    hh223[g] = dict(county=c, farming=int(r["farming_households"]), dairy=int(r["exotic_cattle_dairy"]),
                    beef=int(r["exotic_cattle_beef"]), indig=int(r["indigenous_cattle"]),
                    goat=int(r["goats"]), camel=int(r["camels"]), pdf_page=r["pdf_page"])
print("G1 (county sums = KENYA) PASS; G2 (farming hh 2.23 == 2.24, 47/47) PASS")

# --- other inputs ------------------------------------------------------------------------
con = duckdb.connect()
pop = {r[0]: r[1] for r in con.sql(f"""
    select k.g, p.households from '{DATA}/population_knbs_census_adm1.parquet' p
    join (select county, cast(gaul1_code as int) g from '{DATA}/county_key.parquet') k
      on lower(replace(replace(p.adm1_name, '-', ' '), '''', '')) = lower(replace(replace(k.county, '-', ' '), '''', ''))
""").fetchall()}
assert len(pop) == 47, f"population join {len(pop)}/47"
nd = con.sql(f"""select gaul1_code, ref_year, ref_month, item, avg(value_std) v
    from read_csv('{HERE}/ndma/ndma_prices_2019_2021.csv')
    where item in ('milk_production_l_hh_day','milk_consumption_l_hh_day') and value_std is not null
      and coalesce(flags,'') not like '%out_of_band%'
    group by all""").fetchall()  # avg() merges the duplicated Kwale 2021-06 bulletin
ndma = {}
for g, y, m, item, v in nd:
    ndma.setdefault((g, item), {}).setdefault(y, []).append(v)
form = {}
for g, sp, milk, head, dairy in con.sql(f"""select gaul1_code, commodity, milk_l, quantity, dairy_head
    from '{DATA}/economic_valuation_baseline.parquet' where year = 2021
      and commodity in ('Cattle','Camels','Goats')""").fetchall():
    form[(g, sp)] = (milk or 0.0, head or 0.0, dairy or 0.0)
napr = {int(g): (q, s) for g, q, s in con.sql(f"""select gaul1_code, quantity, coalesce(suspect,false)
    from '{DATA}/knbs_napr_livestock_products.parquet' where product='Milk' and year=2022""").fetchall()}
zones = {int(r["gaul1_code"]): r for r in csv.DictReader(open(os.path.join(HERE, "county_zone_map_v2.csv")))}
DAIRY_COEF, ZONE_COEF = 900.0, {"arid": 58.0, "semi-arid": 108.0}  # formula values (Behnke 2011)

rows = []
for (g, item), byy in sorted(ndma.items()):
    if item != "milk_production_l_hh_day":
        continue
    h = hh223[g]
    z = zones[g]
    p21 = byy.get(2021, [])
    p_all = [v for y in byy for v in byy[y]]
    c21 = ndma.get((g, "milk_consumption_l_hh_day"), {}).get(2021, [])
    mean21 = st.mean(p21)
    cattle_lo = max(h["dairy"], h["beef"], h["indig"])
    cattle_hi = min(h["dairy"] + h["beef"] + h["indig"], h["farming"])
    arid = z["zone"] == "arid"
    keep_lo = max(cattle_lo, h["camel"], h["goat"]) if arid else cattle_lo
    bu_lo = mean21 * keep_lo * DAYS
    bu_c = mean21 * h["farming"] * DAYS
    bu_hi = mean21 * pop[g] * DAYS
    cm, chead, cdairy = form.get((g, "Cattle"), (0, 0, 0))
    cam = form.get((g, "Camels"), (0, 0, 0))[0]
    gm = form.get((g, "Goats"), (0, 0, 0))[0]
    cdairy_l = cdairy * DAIRY_COEF
    cnond_l = cm - cdairy_l
    f_all = cm + cam + gm
    nq, ns = napr.get(g, (None, None))
    # implied traditional (non-dairy) cattle coefficient from the bottom-up central estimate, ASSUMING
    # sentinel households hold traditional herds only (sentinel sites sit in drought-prone livelihood
    # zones, not dairy zones): remove the formula's camel + goat milk, divide by non-dairy head.
    nondairy_head = chead - cdairy
    # Not computed for arid counties (household milk is multi-species and the homestead figure misses
    # satellite-camp milk) or where non-dairy cattle are < 50 % of the formula herd (residual too small).
    implied = ((bu_c - cam - gm) / nondairy_head
               if (not arid and chead > 0 and nondairy_head / chead >= 0.5) else None)
    rows.append(dict(
        county=h["county"], gaul1_code=g, zone_v1=z["zone_v1"], zone_v2=z["zone"],
        ndma_milk_prod_l_hh_day_mean_2021=round(mean21, 3), ndma_n_months_2021=len(p21),
        ndma_milk_prod_l_hh_day_median_2021=round(st.median(p21), 3),
        ndma_milk_prod_l_hh_day_mean_2019_2021=round(st.mean(p_all), 3), ndma_n_months_2019_2021=len(p_all),
        ndma_milk_cons_l_hh_day_mean_2021=round(st.mean(c21), 3) if c21 else None,
        kphc_households_2019=pop[g], kphc_farming_hh=h["farming"],
        kphc_cattle_hh_lower=cattle_lo, kphc_cattle_hh_upper=cattle_hi,
        kphc_dairy_hh=h["dairy"], kphc_goat_hh=h["goat"], kphc_camel_hh=h["camel"],
        kphc_t223_pdf_page=h["pdf_page"], hh_base_low=keep_lo,
        bu_low_l=round(bu_lo), bu_central_l=round(bu_c), bu_high_l=round(bu_hi),
        formula_cattle_milk_l=round(cm), formula_cattle_dairy_l=round(cdairy_l),
        formula_cattle_nondairy_l=round(cnond_l), formula_camel_milk_l=round(cam),
        formula_goat_milk_l=round(gm), formula_all_milk_l=round(f_all),
        formula_cattle_head=round(chead), formula_dairy_head=round(cdairy),
        napr_milk_2022_kg=nq, napr_2022_suspect=ns,
        ratio_formula_all_to_bu_central=round(f_all / bu_c, 2),
        ratio_formula_cattle_to_bu_central=round(cm / bu_c, 2),
        ratio_formula_nondairy_plus_other_to_bu_central=round((cnond_l + cam + gm) / bu_c, 2),
        ratio_napr_to_bu_central=round(nq / bu_c, 2) if nq else None,
        ratio_formula_cattle_to_napr=round(cm / nq, 2) if nq else None,
        bu_central_within_low_high_of_formula_all=int(bu_lo <= f_all <= bu_hi),
        implied_nondairy_cattle_l_per_head_if_bu_is_nondairy=round(implied, 1) if implied is not None else None,
        formula_nondairy_coef_l_per_head=ZONE_COEF.get(z["zone_v1"], 108.0),
    ))

# --- Scenario: remove the national dairy uplift (k_d) in ASAL counties -------------------
# The formula sets dairy_head = head x min(1, kphc_exotic_dairy_share x k_d), with ONE national
# k_d solved so the national dairy herd equals NAPR T6.1. Scenario A: k_d = 1 in the 29 SDDA/EDE
# ASAL counties (zone_v2 arid|semi-arid); other counties unchanged. Scenario B: as A, plus k_d
# re-solved for the 18 non-ASAL counties so the national dairy herd is unchanged.
kp = {}
for r in csv.DictReader(open(os.path.join(HERE, "kphc2019_livestock_county.csv"))):
    if r["species"] in ("exotic_cattle_dairy", "exotic_cattle_beef", "indigenous_cattle"):
        d = kp.setdefault(int(r["gaul1_code"]), [0, 0])
        d[1] += int(r["head"])
        if r["species"] == "exotic_cattle_dairy":
            d[0] += int(r["head"])
allc = con.sql(f"""select gaul1_code, county, zone, quantity, dairy_head, milk_l
    from '{DATA}/economic_valuation_baseline.parquet' where year=2021 and commodity='Cattle'""").fetchall()
assert len(allc) == 47
nat_dairy = sum(x[4] for x in allc)
def nd_coef(z):
    return 58.0 if z == "arid" else 108.0
def milk(head, dairy, z):
    return dairy * DAIRY_COEF + (head - dairy) * nd_coef(z)
asal = {g for g, r in zones.items() if r["zone"] in ("arid", "semi-arid")}
scA, scB = {}, {}
fixed = 0.0
for g, c, z, head, dh, ml in allc:
    share = kp[g][0] / kp[g][1]
    if g in asal:
        d1 = head * min(1.0, share)
        scA[g] = scB[g] = (c, z, head, d1, milk(head, d1, z), ml)
        fixed += d1
    else:
        scA[g] = (c, z, head, dh, ml, ml)
rest = [(g, c, z, head, kp[g][0] / kp[g][1], ml) for g, c, z, head, dh, ml in allc if g not in asal]
lo, hi = 0.01, 100.0
for _ in range(200):  # bisection: deterministic
    k = (lo + hi) / 2
    tot = fixed + sum(h * min(1.0, sh * k) for _, _, _, h, sh, _ in rest)
    lo, hi = (k, hi) if tot < nat_dairy else (lo, k)
kB = (lo + hi) / 2
for g, c, z, head, sh, ml in rest:
    d = head * min(1.0, sh * kB)
    scB[g] = (c, z, head, d, milk(head, d, z), ml)
natA = sum(v[4] for v in scA.values()); natB = sum(v[4] for v in scB.values()); nat0 = sum(x[5] for x in allc)
print(f"national cattle milk: current {nat0/1e9:.3f} bn L; scenario A {natA/1e9:.3f}; scenario B {natB/1e9:.3f} (k_B non-ASAL {kB:.3f})")
for r in rows:
    g = r["gaul1_code"]
    r["scenA_formula_cattle_milk_l"] = round(scA[g][4])
    r["scenA_ratio_formula_all_to_bu_central"] = round((scA[g][4] + r["formula_camel_milk_l"] + r["formula_goat_milk_l"]) / r["bu_central_l"], 2)
    r["scenA_ratio_formula_cattle_to_napr"] = round(scA[g][4] / r["napr_milk_2022_kg"], 2) if r["napr_milk_2022_kg"] else None
SCEN_ALL = {g: dict(county=v[0], zone_v1=v[1], current=v[5], A=v[4], B=scB[g][4]) for g, v in scA.items()}

out = os.path.join(HERE, "milk_bottom_up_county.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"wrote {out}: {len(rows)} counties")
for r in rows:
    print(f"{r['county']:15s} {r['zone_v2']:9s} L/hh/d {r['ndma_milk_prod_l_hh_day_mean_2021']:5.2f} "
          f"BUc {r['bu_central_l']/1e6:7.1f}M [{r['bu_low_l']/1e6:6.1f}-{r['bu_high_l']/1e6:6.1f}] "
          f"F_all {r['formula_all_milk_l']/1e6:7.1f}M F_cat {r['formula_cattle_milk_l']/1e6:6.1f} "
          f"(dairy {r['formula_cattle_dairy_l']/1e6:5.1f}) NAPR {((r['napr_milk_2022_kg'] or 0)/1e6):6.1f}"
          f"{'*' if r['napr_2022_suspect'] else ' '} F/BU {r['ratio_formula_all_to_bu_central']:5.2f} "
          f"NAPR/BU {r['ratio_napr_to_bu_central']} impl {r['implied_nondairy_cattle_l_per_head_if_bu_is_nondairy']}")

napr_all = {int(g): (q, sus) for g, q, sus in con.sql(f"""select gaul1_code, quantity, coalesce(suspect,false)
    from '{DATA}/knbs_napr_livestock_products.parquet' where product='Milk' and year=2022""").fetchall()}
print("\nall counties, cattle milk formula / NAPR 2022 (non-suspect): current -> A -> B")
for g, v in sorted(SCEN_ALL.items(), key=lambda kv: kv[1]["county"]):
    q, sus = napr_all.get(g, (None, True))
    if q and not sus:
        print(f"  {v['county']:16s} {v['zone_v1']:9s} {v['current']/q:5.2f} -> {v['A']/q:5.2f} -> {v['B']/q:5.2f}")
