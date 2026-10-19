"""Livestock production parameters by zone (Behnke & Muthami 2011) and county -> zone map.

Behnke, R. and Muthami, D. 2011. The contribution of livestock to the Kenyan economy.
IGAD LPI Working Paper No. 03-11. https://cgspace.cgiar.org/items/0a642a3f-f5d3-4b44-be69-d96983bb584d
(cached: cache/Behnke_Muthami_2011.pdf; PDF page == printed page in this document).

Parameters: every value is captured by a regular expression from the page's text layer
(whitespace-normalised). A spec that does not match exactly once aborts the build.

County map: zone class per county from the State Department for Development of the ASALs
Strategic Plan 2018-2022, frontispiece 'Map of Kenya Showing Varying Aridity of ASAL Counties'
(cache/SDASAL_StrategicPlan_2018-22.pdf, PDF p4, printed 'ii'). The map is an image: the
classes below were READ VISUALLY from the map colours/legend (not machine-extracted) and are
listed once, here, as the single hand-entered input of this script. Supporting evidence from
Behnke Annex V (district-level zone tables, 2009 census cattle) is machine-extracted and joined
by district-name prefix matching.

Outputs: livestock_zone_parameters.csv, county_zone_map.csv, behnke_annexV_district_zones.csv
"""
import csv
import re
from pathlib import Path

import fitz
import pdfplumber
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
PDF = HERE / "cache" / "Behnke_Muthami_2011.pdf"
KEY = HERE.parent.parent / "county_key.parquet"
SRC = "Behnke_Muthami_2011.pdf"

N = r"([\d,]+(?:\.\d+)?)"
# (species, zone, parameter, unit, page, section/table, primary source cited by Behnke, regex,
#  note)
SPECS = [
    # ---- cattle milk (section 2.2.1, p15; Annex II p42-44; Annex VI p56)
    ("cattle", "highland", "milk_for_human_use_per_head_of_herd", "L/head of herd/yr", 15,
     "s2.2.1 Cattle milk", "Ngigi 2005", r"This report uses " + N + r" litres per annum", "adopted"),
    ("cattle", "highland", "lactation_yield", "L/cow/lactation", 15, "s2.2.1 Cattle milk",
     "Ngigi 2005", r"Ngigi \(2005\) at " + N + r" lit/cow", ""),
    ("cattle", "highland", "adult_female_share_of_herd", "% of herd", 15, "s2.2.1 Cattle milk",
     "Ngigi 2005", r"with " + N + r"% of herd consisting of adult females", ""),
    ("cattle", "highland", "milk_per_100_head_of_herd", "L/100 head/yr", 15, "s2.2.1 Cattle milk",
     "Ngigi 2005", r"or " + N + r" lit per 100 head of cattle", ""),
    ("cattle", "highland", "daily_yield_per_cow", "L/cow/day", 42, "Annex II Cattle milk",
     "Ngigi 2005", r"Natl survey 2000 52 1733 litres per cow " + N + r" litres/day", ""),
    ("cattle", "highland", "milk_for_human_use_per_head_zero_grazing", "L/head/yr", 21,
     "s2.3 Manure", "Ngigi 2005; Muia et al. 2011; Musalia et al. 2007",
     r"with zero grazing rises to about " + N + r" lit/head", ""),
    ("cattle", "highland", "share_of_herd_under_zero_grazing", "% of highland cattle", 21,
     "s2.3 Manure", "Ngigi 2005", r"Assuming that " + N + r"% of highland cattle are kept under zero",
     ""),
    ("cattle", "semi-arid", "milk_for_human_use_per_head_of_herd", "L/head of herd/yr", 15,
     "s2.2.1 Cattle milk", "Rege et al. 2001 (4 sites, unweighted mean)",
     r"four research sites in this study is " + N + r" lit/head", "adopted (formula uses 108)"),
    ("cattle", "semi-arid", "milk_for_human_use_per_head_of_herd_formula", "L/head of herd/yr", 56,
     "Annex VI formula 1B", "Rege et al. 2001", r"head of semi-arid cattle \* " + N + r" lit/head", ""),
    ("cattle", "semi-arid", "lactation_yield", "L/cow/lactation", 15, "s2.2.1 Cattle milk",
     "Rege et al. 2001", r"Rege et al\. 2001 at " + N + r" lit/cow", "mean of 4 sites"),
    ("cattle", "semi-arid", "lactating_share_of_herd", "% of herd", 15, "s2.2.1 Cattle milk",
     "Rege et al. 2001", r"lit/cow and " + N + r"% of herd lactating", "mean of 4 sites"),
    ("cattle", "semi-arid", "milk_per_100_head_of_herd", "L/100 head/yr", 15, "s2.2.1 Cattle milk",
     "Rege et al. 2001", r"or " + N + r" lit/100 head of cattle", ""),
    ("cattle", "arid", "milk_for_human_use_per_head_of_herd", "L/head of herd/yr", 15,
     "s2.2.1 Cattle milk", "McPeak and Doss 2004 (Marsabit, Gabra)", r"estimates, at " + N +
     r" lit \(McPeak and Doss 2004\)", "adopted in text (Annex VI formula prints 58)"),
    ("cattle", "arid", "milk_for_human_use_per_head_of_herd_alt", "L/head of herd/yr", 15,
     "s2.2.1 Cattle milk", "McCabe 1987 (Turkana)", r"and " + N + r" lit \(McCabe 1987\)",
     "alternative, not adopted"),
    ("cattle", "arid", "milk_for_human_use_per_head_of_herd_formula", "L/head of herd/yr", 56,
     "Annex VI formula 1C", "McPeak and Doss 2004", r"head of arid cattle \* " + N + r" lit/head",
     "differs from text value 59"),
    ("cattle", "arid", "cows_share_of_herd", "% of herd", 44, "Annex II Cattle milk",
     "McCabe 1987 (Turkana)", r"Turkana Pastoral " + N + r" 12\.72 635 8077 McCabe 1987", ""),
    ("cattle", "arid", "lactating_share_of_herd", "% of herd", 44, "Annex II Cattle milk",
     "McCabe 1987 (Turkana)", r"Turkana Pastoral 53 " + N + r" 635 8077 McCabe 1987", ""),
    ("cattle", "arid", "lactation_yield", "L/cow/lactation", 44, "Annex II Cattle milk",
     "McCabe 1987 (Turkana)", r"Turkana Pastoral 53 12\.72 " + N + r" 8077 McCabe 1987", ""),
    # ---- cattle offtake (s2.2.4, p18) and prices (Table 2 p19, Table 5 p24)
    ("cattle", "ASAL (arid+semi-arid)", "net_offtake_rate", "% of herd/yr", 18, "s2.2.4 Cattle offtake",
     "McPeak et al. 2011 (in press)", r"offtake estimate of " + N + r"% based on recent research", ""),
    ("cattle", "highland", "net_offtake_rate", "% of herd/yr", 18, "s2.2.4 Cattle offtake",
     "Bebe n.d.", r"estimated at " + N + r"% per annum \(Bebe", ""),
    ("cattle", "national", "implied_offtake_rate", "% of herd/yr", 18, "s2.2.4 Cattle offtake",
     "derived by Behnke", r"national cattle offtake rate of " + N + r"% per year", ""),
    ("cattle", "commercial ranch", "offtake_rate", "% of herd/yr", 18, "s2.2.4 footnote 2",
     "Agriconsortium 2003", r"an assumed offtake rate of " + N + r"% per year", ""),
    ("cattle", "national", "live_sale_price_2009", "KSh/head", 19, "Table 2",
     "National Livestock Information System, MoLD",
     r"2009 " + N + r" 1,984 1,636 38,570", "excludes dairy cows and immature animals"),
    ("cattle", "national", "capital_value_per_head_2009", "KSh/head", 24, "Table 5",
     "Behnke assumption (75% of sale price)", r"Cattle 17,467,774 24,057 " + N + r" 315\.171", ""),
    # ---- camels
    ("camel", "national (98% arid)", "milk_for_human_use_per_head_of_herd", "L/head of herd/yr", 16,
     "s2.2.2 Camel milk", "Musinga et al. 2008 (Isiolo)", r"consumption in Isiolo at " + N + r" lit",
     "adopted"),
    ("camel", "national (98% arid)", "milk_for_human_use_per_head_of_herd_alt", "L/head of herd/yr", 16,
     "s2.2.2 Camel milk", "McCabe 1987 (Turkana)", r"Turkana camel milk at " + N + r" lit", ""),
    ("camel", "national (98% arid)", "lactating_share_of_herd", "% of herd", 17, "s2.2.2 Camel milk",
     "Musinga et al. 2008", r"with " + N + r"% of herd lactating", ""),
    ("camel", "national (98% arid)", "lactation_yield", "L/lactating camel/yr", 17, "s2.2.2 Camel milk",
     "Musinga et al. 2008", r"and " + N + r" lts/lactating camel/year", ""),
    ("camel", "national (98% arid)", "milk_producer_price_2008", "KSh/L", 17, "s2.2.2 Camel milk",
     "Musinga et al. 2008 (Isiolo, Oct 2008)", r"producer price of " + N + r" Ksh/lit for camel milk",
     ""),
    ("camel", "national (98% arid)", "offtake_rate", "% of herd/yr", 19, "s2.2.5 Camel offtake",
     "Agriconsortium 2003", r"annual offtake rate of " + N + r"% per annum", "adopted (lower)"),
    ("camel", "arid (Turkana)", "offtake_rate_low", "% of herd/yr", 19, "s2.2.5 Camel offtake",
     "McCabe 1987", r"camel offtake rates ranging from " + N + r"% to", "drought-cycle range"),
    ("camel", "arid (Turkana)", "offtake_rate_high", "% of herd/yr", 19, "s2.2.5 Camel offtake",
     "McCabe 1987", r"camel offtake rates ranging from [\d.]+% to " + N + r"%", "drought-cycle range"),
    ("camel", "national (98% arid)", "live_sale_price_2009", "KSh/head", 19, "Table 2",
     "National Livestock Information System, MoLD", r"2009 24,057 1,984 1,636 " + N, ""),
    ("camel", "national (98% arid)", "capital_value_per_head_2009", "KSh/head", 24, "Table 5",
     "Behnke assumption (75% of sale price)", r"Camels 2,971,111 38,570 " + N + r" 85\.945", ""),
    # ---- goats
    ("goat", "ASAL (arid+semi-arid)", "milk_for_human_use_per_head_of_flock", "L/head of flock/yr", 17,
     "s2.2.3 Sheep and goat milk", "Field n.d. (Rendille, Marsabit)",
     r"ASAL goats \* " + N + r" lit/head", "all ASAL goats assumed milked"),
    ("goat", "ASAL (arid+semi-arid)", "daily_yield_per_doe", "L/doe/day", 17,
     "s2.2.3 Sheep and goat milk", "Field n.d.", r"assuming " + N + r" lit/day/doe", ""),
    ("goat", "ASAL (arid+semi-arid)", "adult_female_share_of_flock", "% of flock", 17,
     "s2.2.3 Sheep and goat milk", "Field n.d.", r"head of goats, " + N + r"% of flock adult female",
     ""),
    ("goat", "highland", "milk_for_human_use_per_head_of_flock_if_milked", "L/head of flock/yr", 17,
     "s2.2.3 footnote 1", "Onim n.d.", r"coefficient is estimated at " + N + r" lit/head",
     "Behnke assumes no highland goats are milked; coefficient given for future use"),
    ("goat", "highland", "lactation_yield", "L/lactation", 17, "s2.2.3 footnote 1", "Onim n.d.",
     r"assuming " + N + r" lit/lactation", ""),
    ("goat", "highland", "adult_female_share_of_flock", "% of flock", 17, "s2.2.3 footnote 1",
     "Onim n.d.", r"lit/lactation, " + N + r"% of flock adult female", ""),
    ("goat", "highland", "kidding_rate", "% of adult females/yr", 17, "s2.2.3 footnote 1", "Onim n.d.",
     r"adult female and " + N + r"% kidding rate", ""),
    ("goat", "national", "offtake_rate", "% of flock/yr", 20, "s2.2.6 Sheep and goat offtake",
     "Agriconsortium 2003", r"13\.2%/year for sheep and " + N + r"%/year for goats", ""),
    ("goat", "arid (Turkana)", "small_stock_offtake_rate_drought", "% of flock/yr", 20,
     "s2.2.6 Sheep and goat offtake", "McCabe 1987", r"offtake rates for small stock of about " + N +
     r"%", "drought year, shared with sheep"),
    ("goat", "national", "live_sale_price_2009", "KSh/head", 19, "Table 2",
     "National Livestock Information System, MoLD", r"2009 24,057 " + N + r" 1,636 38,570", ""),
    ("goat", "national", "capital_value_per_head_2009", "KSh/head", 24, "Table 5",
     "Behnke assumption (75% of sale price)", r"Goats 27,740,153 1,984 " + N + r" 41\.277", ""),
    ("goat", "national", "goat_milk_price_multiple_of_formal_cow_milk", "ratio", 17,
     "s2.2.3 Sheep and goat milk", "Ogola et al. 2010", r"multiple of " + N +
     r" of the producer price of cow milk", ""),
    # ---- sheep
    ("sheep", "national", "offtake_rate", "% of flock/yr", 20, "s2.2.6 Sheep and goat offtake",
     "Agriconsortium 2003", r"offtake rate " + N + r"%/year for sheep", ""),
    ("sheep", "ASAL (Rendille)", "milk_per_100_head_of_flock_reference", "L/100 head/yr", 47,
     "Annex IV Sheep and goat milk", "Field n.d.", r"64 litres/adult female/yr " + N + r" Field",
     "reference only: Behnke assumes no sheep are milked"),
    ("sheep", "national", "live_sale_price_2009", "KSh/head", 19, "Table 2",
     "National Livestock Information System, MoLD", r"2009 24,057 1,984 " + N + r" 38,570", ""),
    ("sheep", "national", "capital_value_per_head_2009", "KSh/head", 24, "Table 5",
     "Behnke assumption (75% of sale price)", r"Sheep 17,129,606 1,636 " + N + r" 21\.018", ""),
    # ---- cross-species valuation assumptions
    ("all ruminants", "national", "capital_value_share_of_sale_price", "%", 24, "s2.5.2 / Table 5",
     "Behnke assumption", r"capital is " + N + r"% of their mean sale value", ""),
    ("cattle", "national", "formal_milk_price_2009", "KSh/L", 16, "s2.2.1 Cattle milk",
     "KNBS Economic Survey 2010", r"Formal cattle milk price in 2009 " + N + r" Ksh/litre", ""),
    ("cattle", "national", "informal_to_formal_milk_price_multiple", "ratio", 16, "s2.2.1 Cattle milk",
     "mean of 4 studies", r"or a multiple of " + N + r" of the formal price", ""),
    ("cattle", "national", "share_of_milk_sold_outside_formal_channels", "%", 16,
     "s2.2.1 Cattle milk", "Muriuki et al. 2003", r"Muriuki et al\. \(2003\) " + N + r"% of milk", ""),
    ("all ruminants", "pastoral", "share_of_animals_in_sharing_networks", "% of herd", 26, "Table 6",
     "Barrett et al. 2006; McPeak et al. 2011", r"Unweighted mean " + N, ""),
]

# Rege et al. 2001 semi-arid sites (Annex II, p43): % cows in herd, % lactating in herd,
# yield L/cow/lactation, L offtake per 100 head of cattle
REGE_SITES = [("Makueni", r"Makueni Zebu – sm\. Scale"), ("Kitui", r"Kitui Zebu – sm\. Scale"),
              ("Taita Taveta", r"Taita Tavitu Zebu – lg\. scale"),
              ("Kajiado", r"Kajiado Zebu – lg\. scale(?= 39)")]


def page_norm(doc, p):
    return " ".join(doc[p - 1].get_text().split())


def params():
    doc = fitz.open(PDF)
    out = []
    for sp, zone, par, unit, pg, sec, prim, rx, note in SPECS:
        t = page_norm(doc, pg)
        m = list(re.finditer(rx, t))
        if len(m) != 1:
            raise SystemExit(f"spec {sp}/{zone}/{par} p{pg}: {len(m)} matches for {rx!r}")
        v = float(m[0].group(1).replace(",", ""))
        out.append(dict(species=sp, zone=zone, parameter=par, value=v, unit=unit, site="",
                        page=pg, table_or_section=sec, primary_source=prim, note=note,
                        evidence_text=m[0].group(0)[:160], source_pdf=SRC))
    t = page_norm(doc, 43)
    for site, lab in REGE_SITES:
        m = list(re.finditer(lab + r" (\d+) (\d+) \(\.\d+\) (\d+) ([\d,]+) Rege et al\. 2001", t))
        if len(m) != 1:
            raise SystemExit(f"Rege row {site}: {len(m)} matches")
        for g, par, unit in [(1, "cows_share_of_herd", "% of herd"),
                             (2, "lactating_share_of_herd", "% of herd"),
                             (3, "lactation_yield", "L/cow/lactation"),
                             (4, "milk_per_100_head_of_herd", "L/100 head/yr")]:
            out.append(dict(species="cattle", zone="semi-arid", parameter=par,
                            value=float(m[0].group(g).replace(",", "")), unit=unit, site=site,
                            page=43, table_or_section="Annex II Cattle milk",
                            primary_source="Rege et al. 2001", note="site row underlying the "
                            "semi-arid mean", evidence_text=m[0].group(0)[:160], source_pdf=SRC))
    # internal-consistency gate: Rege site means reproduce the adopted semi-arid figures
    def mean(par):
        vs = [r["value"] for r in out if r["site"] and r["parameter"] == par]
        return sum(vs) / len(vs)
    adopted = {r["parameter"]: r["value"] for r in out if r["zone"] == "semi-arid" and not r["site"]}
    g = [("lactating_share_of_herd", mean("lactating_share_of_herd")),
         ("lactation_yield", mean("lactation_yield"))]
    msgs = []
    for par, mv in g:
        ok = abs(mv - adopted[par]) <= 1.0
        msgs.append(f"semi-arid {par}: site mean {mv:.2f} vs adopted {adopted[par]} -> "
                    f"{'PASS' if ok else 'FAIL'}")
    return out, msgs


# ---------------- county zone map
# Visual read of the SDDA ASAL map legend (see module docstring). 29 ASAL + 18 non-ASAL = 47.
MAP_CLASS = {
    "arid_85-100": ["Turkana", "Marsabit", "Samburu", "Isiolo", "Wajir", "Mandera", "Garissa",
                    "Tana River"],
    "semi-arid_30-84": ["West Pokot", "Baringo", "Laikipia", "Meru", "Tharaka Nithi", "Embu", "Kitui",
                        "Machakos", "Makueni", "Kajiado", "Taita Taveta", "Kilifi", "Kwale"],
    "semi-arid_10-29": ["Elgeyo Marakwet", "Nakuru", "Narok", "Nyeri", "Kiambu", "Homa Bay", "Migori",
                        "Lamu"],
}


def norm(s):
    return re.sub(r"[^A-Z]", "", s.upper())


def annex_v():
    zones = {48: "semi-arid pastoral (subset)", 49: "semi-arid", 50: "semi-arid", 51: "highland",
             52: "highland", 53: "highland", 54: "arid", 55: "arid"}
    rx = re.compile(r"^([A-Z][A-Z .'’/()-]*?)\s*\**\s+((?:[\d,]+|-)(?:\s+(?:[\d,]+|-)){5,8})\s*$")
    rows = []
    with pdfplumber.open(PDF) as pdf:
        for pg, z in zones.items():
            for ln in pdf.pages[pg - 1].extract_text().split("\n"):
                m = rx.match(ln.strip())
                if not m:
                    continue
                name = m.group(1).strip(" *")
                if name in ("KENYA",) or name.startswith(("SEMI-ARID", "ARID")):
                    continue
                vals = [0.0 if v == "-" else float(v.replace(",", "")) for v in m.group(2).split()]
                rows.append(dict(district_2009=name, behnke_zone=z, cattle=vals[0], sheep=vals[1],
                                 goats=vals[2], camels=vals[3], page=pg,
                                 table="Annex V Livestock populations by district, 2009 census",
                                 source_pdf=SRC))
    return rows


def county_map(av):
    key = pq.read_table(KEY).to_pylist()
    names = {norm(r["county"]): r for r in key}
    cls = {c: k for k, v in MAP_CLASS.items() for c in v}
    assert len(cls) == 29 and all(norm(c) in names for c in cls), "map class list vs county_key"
    # district -> county by prefix (longest county-name prefix); main zone tables only
    for r in av:
        d = norm(r["district_2009"])
        cands = [k for k in names if d.startswith(k)]
        r["county_match"] = names[max(cands, key=len)]["county"] if cands else ""
    out = []
    for k, r in sorted(names.items(), key=lambda kv: kv[1]["county"]):
        c = r["county"]
        mc = cls.get(c, "non-ASAL")
        zone = {"arid_85-100": "arid", "semi-arid_30-84": "semi-arid"}.get(mc,
                                                                         "highland-high-potential")
        ds = [a for a in av if a["county_match"] == c and a["behnke_zone"] != "semi-arid pastoral (subset)"]
        cat = {}
        for a in ds:
            cat[a["behnke_zone"]] = cat.get(a["behnke_zone"], 0) + a["cattle"]
        tot = sum(cat.values())
        share = {z: (cat.get(z, 0) / tot if tot else None) for z in ("arid", "semi-arid", "highland")}
        bz = {z for z in cat if cat[z] > 0}
        mixed_reasons = []
        dom = max(cat, key=cat.get) if tot else None
        zmap = {"arid": "arid", "semi-arid": "semi-arid", "highland": "highland-high-potential"}
        zone_rule = "ASAL map class"
        if mc == "semi-arid_10-29":
            # ASAL fringe county: take Behnke's cattle-weighted dominant zone where districts match
            if dom:
                zone = zmap[dom]
                zone_rule = "map class 10-29% -> Behnke Annex V dominant zone (matched districts)"
            else:
                zone_rule = "map class 10-29%, no Behnke district match -> highland default"
        elif mc == "non-ASAL":
            zone_rule = "map: non-ASAL -> highland-high-potential"
        if dom and zmap[dom] != zone:
            mixed_reasons.append(f"Behnke 2011 Annex V puts matched districts in '{dom}' "
                                 f"({cat[dom] / tot:.0%} of matched cattle) vs zone '{zone}'")
        if mc == "semi-arid_10-29":
            mixed_reasons.append("ASAL map class 10-29% aridity (ASAL fringe in a mainly non-ASAL county)")
        if len(bz) > 1:
            if cat[dom] / tot < 0.9:
                mixed_reasons.append("Behnke Annex V matched districts split across zones "
                                     + ", ".join(f"{z} {cat[z] / tot:.0%}" for z in sorted(cat)))
        out.append(dict(county=c, gaul1_code=int(r["gaul1_code"]), zone=zone, zone_rule=zone_rule,
                        mixed_flag=int(bool(mixed_reasons)), mixed_reason="; ".join(mixed_reasons),
                        asal_map_class=mc,
                        basis="SDDA Strategic Plan 2018-22, 'Map of Kenya Showing Varying Aridity of "
                              "ASAL Counties' (PDF p4), colour read visually",
                        behnke_districts_matched="|".join(f"{a['district_2009']}:{a['behnke_zone']}"
                                                          for a in ds),
                        behnke_cattle_share_arid=None if share["arid"] is None else round(share["arid"], 3),
                        behnke_cattle_share_semiarid=None if share["semi-arid"] is None else round(share["semi-arid"], 3),
                        behnke_cattle_share_highland=None if share["highland"] is None else round(share["highland"], 3),
                        behnke_cattle_matched=tot))
    return out


def write(name, rows):
    with open(HERE / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


if __name__ == "__main__":
    p, msgs = params()
    write("livestock_zone_parameters.csv", p)
    print("\n".join(msgs))
    av = annex_v()
    cm = county_map(av)
    write("behnke_annexV_district_zones.csv", av)
    write("county_zone_map.csv", cm)
    tot = {}
    for a in av:
        if a["behnke_zone"] in ("arid", "semi-arid", "highland"):
            tot[a["behnke_zone"]] = tot.get(a["behnke_zone"], 0) + a["cattle"]
    t12 = page_norm(fitz.open(PDF), 12)
    m = re.search(r"Cattle [\d,]+ \d+% [\d,]+ 100% [\d,]+ \d+% ([\d,]+) \d+% ([\d,]+) \d+% ([\d,]+) \d+%", t12)
    ref = dict(zip(("arid", "semi-arid", "highland"), (float(x.replace(",", "")) for x in m.groups())))
    for z in ref:
        d = tot.get(z, 0) - ref[z]
        print(f"gate Annex V cattle sum {z}: {tot.get(z, 0):,.0f} vs Table 1 (p12) {ref[z]:,.0f} "
              f"-> {'PASS' if abs(d) / ref[z] < 0.005 else 'FAIL'} ({d:+,.0f})")
    um = sorted({a["district_2009"] for a in av if not a["county_match"]})
    print(f"unmatched districts: {len(um)}")
