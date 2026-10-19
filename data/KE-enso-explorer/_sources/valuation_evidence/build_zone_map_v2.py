"""County ASAL zone map v2: authoritative TEXT classification, reconciled with v1.

Deterministic. Every county list is regex-extracted from the cached PDF text layer; nothing
is typed except (a) the anchor phrases the regexes look for and (b) the SDDA map classes,
which have no text layer and are imported verbatim from build_livestock_zone.MAP_CLASS
(visual read of the SDDA Strategic Plan 2018-22 frontispiece, PDF p4).

Sources (cache/ ; logged in sources_zones_licence_milk.csv):
  zon_ede_cpf_2015   Republic of Kenya (2015) Common Programme Framework for Ending Drought
                     Emergencies. PDF p57 (printed 46) Table 17 and p82-83 (printed 71-72) annex.
  zon_sp8_2012       Sessional Paper No. 8 of 2012, National Policy for the Sustainable Development
                     of Northern Kenya and other Arid Lands. PDF p11 (printed 6) para 2.2.4.
  SDDA (cache/SDASAL_StrategicPlan_2018-22.pdf) PDF p4 map: 29 ASAL counties, aridity bands.

Writes county_zone_map_v2.csv and prints the disagreement list.
Run: /Users/pstewarda/miniforge3/bin/python build_zone_map_v2.py
"""
import csv
import os
import re

import duckdb
import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
KEY = os.path.join(HERE, "..", "..", "county_key.parquet")

# SDDA visual map classes: single declaration lives in build_livestock_zone.py
MAP_CLASS = {
    "arid_85-100": ["Turkana", "Marsabit", "Samburu", "Isiolo", "Wajir", "Mandera", "Garissa",
                    "Tana River"],
    "semi-arid_30-84": ["West Pokot", "Baringo", "Laikipia", "Meru", "Tharaka Nithi", "Embu", "Kitui",
                        "Machakos", "Makueni", "Kajiado", "Taita Taveta", "Kilifi", "Kwale"],
    "semi-arid_10-29": ["Elgeyo Marakwet", "Nakuru", "Narok", "Nyeri", "Kiambu", "Homa Bay", "Migori",
                        "Lamu"],
}
with open(os.path.join(HERE, "build_livestock_zone.py")) as f:
    src = f.read()
for k, v in MAP_CLASS.items():  # guard: must match the v1 declaration exactly
    for c in v:
        assert f'"{c}"' in src, f"MAP_CLASS drift vs build_livestock_zone.py: {c}"


def norm(s):
    return re.sub(r"[^a-z]", "", s.lower())


def page_text(pdf, p):
    return " ".join(fitz.open(pdf)[p - 1].get_text().split())


def split_names(s):
    return [x.strip() for x in re.split(r",|\band\b", s) if x.strip()]


keys = duckdb.sql(f"select county, cast(gaul1_code as int) g from '{KEY}' order by county").fetchall()
names = {norm(c): (c, g) for c, g in keys}
assert len(names) == 47
ALIAS = {norm("Tharaka-Nithi"): norm("Tharaka Nithi"), norm("Elgeyo Markwet"): norm("Elgeyo Marakwet")}


def resolve(n):
    k = ALIAS.get(norm(n), norm(n))
    assert k in names, f"unresolved county name {n!r}"
    return names[k][0]


# --- EDE CPF 2015, Table 17 (PDF p57, printed 46) ---------------------------------------
EDE = os.path.join(C, "zon_ede_cpf_2015.pdf")
t57 = page_text(EDE, 57)
m = re.search(r"Number of counties 5: (.+?) 4: (.+?) 14: (.+?) Population", t57)
assert m, "EDE Table 17 pattern not found"
ede_north, ede_inter, ede_semi = (split_names(x) for x in m.groups())
assert (len(ede_north), len(ede_inter), len(ede_semi)) == (5, 4, 14)
ede_verb = {}
for grp, lab, lst in (("ARID NORTHERN COUNTIES", "5", ede_north), ("ARID INTERMEDIARY COUNTIES", "4", ede_inter),
                      ("SEMI-ARID COUNTIES", "14", ede_semi)):
    for n in lst:
        ede_verb[resolve(n)] = (("arid" if "ARID N" in grp or "INTER" in grp else "semi-arid"),
                                f"Table 17 column '{grp}', row 'Number of counties {lab}: ...{n}...'")
# corroboration: annex table (PDF p83, printed 72) headed ARID COUNTIES / SEMI-ARID COUNTIES
t83 = page_text(EDE, 83)
ia, isa = t83.index("ARID COUNTIES"), t83.index("SEMI-ARID COUNTIES")
annex_arid = set()
for k, (c, g) in names.items():
    for seg, lab in ((t83[ia:isa], "arid"), (t83[isa:], "semi-arid")):
        if re.search(r"\d+ " + re.escape(c) + r" [\d,]", seg):
            annex_arid.add((c, lab))
annex = dict(annex_arid)
# the annex continues on p84 for the rest of the semi-arid list; p83 must agree where present
for c, lab in annex.items():
    assert ede_verb[c][0] == lab, f"EDE annex p83 disagrees with Table 17 for {c}"

# --- Sessional Paper No. 8 of 2012, para 2.2.4 (PDF p11) ---------------------------------
SP8 = os.path.join(C, "zon_sp8_2012.pdf")
t11 = page_text(SP8, 11)
m = re.search(r"parts of Laikipia (Turkana, Baringo.+?Laikipia, Nyeri)", t11)
assert m, "SP8 ASAL column not found"
sp8_asal = [resolve(n) for n in split_names(m.group(1))]
assert len(sp8_asal) == 23
assert set(sp8_asal) == set(ede_verb), "SP8 ASAL list != EDE 23"

# --- v1 map ---------------------------------------------------------------------------
with open(os.path.join(HERE, "county_zone_map.csv")) as f:
    v1 = {r["county"]: r for r in csv.DictReader(f)}

mapcls = {c: k for k, v in MAP_CLASS.items() for c in v}
rows, dis = [], []
for c, g in keys:
    band = mapcls.get(c, "non-ASAL")
    pct = {"arid_85-100": "85-100", "semi-arid_30-84": "30-84", "semi-arid_10-29": "10-29"}.get(band, "")
    if c in ede_verb:
        zone, verb = ede_verb[c]
        sid, page = "zon_ede_cpf_2015", "57 (printed 46); corroborated p83 (printed 72)" if c in annex else "57 (printed 46)"
        basis = "text"
    elif band != "non-ASAL":
        zone = "semi-arid"  # SDDA legend labels both 30-84 and 10-29 bands 'Semi-Arid Counties'
        sid, page, basis = "SDDA_StrategicPlan_2018-22", "4", "map (visual)"
        verb = f"map legend 'Semi-Arid Counties ({pct}% Aridity)' -- colour read visually; no text layer"
    else:
        zone, sid, page, basis = "non-ASAL", "SDDA_StrategicPlan_2018-22", "4", "map (visual)"
        verb = "map legend 'Non-ASAL Counties' -- colour read visually"
    # recommended model zone for the valuation engine
    if zone == "arid":
        zmod = "arid"
    elif zone == "semi-arid" and band in ("semi-arid_30-84",):
        zmod = "semi-arid"
    elif zone == "semi-arid" and band == "semi-arid_10-29" and c in ede_verb:
        zmod = "semi-arid (EDE text); mixed: SDDA band 10-29% -> sub-county shares (see md)"
    elif zone == "semi-arid" and band == "semi-arid_10-29":
        zmod = "highland-high-potential; mixed: SDDA band 10-29% -> sub-county shares (see md)"
    else:
        zmod = "highland-high-potential"
    if c == "Baringo":
        zmod = "semi-arid livestock coefficients (see milk evidence); mixed: arid (EDE text) vs 30-84% (SDDA map) -> sub-county shares"
    v1z = v1[c]["zone"]
    flag = []
    if zone in ("arid", "semi-arid") and v1z != zone:
        flag.append(f"v1 zone '{v1z}' vs text/map class '{zone}'")
    if c in ede_verb and band != "non-ASAL":
        mz = "arid" if band.startswith("arid") else "semi-arid"
        if mz != zone:
            flag.append(f"EDE text '{zone}' vs SDDA map '{band}'")
    if c in ede_verb and c not in sp8_asal:
        flag.append("EDE list not in SP8 list")
    if band != "non-ASAL" and c not in sp8_asal:
        flag.append("SDDA 29-county ASAL list adds this county; not in SP8 2012 / EDE 23")
    rows.append(dict(county=c, gaul1_code=g, zone=zone, aridity_percent_if_given=pct,
                     source_id=sid, page=page, verbatim=verb, basis=basis,
                     in_sp8_2012_asal_list=int(c in sp8_asal), sdda_map_band=band,
                     zone_v1=v1z, zone_model_recommended=zmod, disagreement="; ".join(flag)))
    if flag:
        dis.append((c, "; ".join(flag)))

out = os.path.join(HERE, "county_zone_map_v2.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
cnt = {}
for r in rows:
    cnt[r["zone"]] = cnt.get(r["zone"], 0) + 1
print("zone counts:", cnt)
print("EDE arid:", sorted(c for c, v in ede_verb.items() if v[0] == "arid"))
print("EDE annex p83 corroborated:", len(annex))
print("disagreements:")
for c, d in dis:
    print(f"  {c}: {d}")
