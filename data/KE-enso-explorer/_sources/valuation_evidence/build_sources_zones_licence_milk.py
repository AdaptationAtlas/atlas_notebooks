"""Provenance log for the zones / NDMA licence / milk evidence: sources_zones_licence_milk.csv.

Deterministic. Rows for the zone and milk work are declared below; sha256 is computed from the
cached file at run time. Licence rows (source_id 'lic_*', researched separately) are carried over
from the existing log, or from --seed <csv> on first build, and their sha256 is re-verified
against the cached file. Any mismatch aborts.

Run: /Users/pstewarda/miniforge3/bin/python build_sources_zones_licence_milk.py [--seed rows.csv]
"""
import csv
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sources_zones_licence_milk.csv")
COLS = ["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status",
        "pages_used", "used_for", "notes"]
KW = "https://knowledgeweb.ndma.go.ke/Library/doclink.aspx?document="


def sha(p):
    p = os.path.join(HERE, p)
    if not os.path.isfile(p):
        return ""
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


R = [
    ("zon_sp8_2012", "Republic of Kenya (2012). Sessional Paper No. 8 of 2012 on National Policy for the Sustainable "
     "Development of Northern Kenya and other Arid Lands. 'Final Version, 11 October 2012'. Nairobi.",
     "https://repository.kippra.or.ke/server/api/core/bitstreams/896337f6-bd1c-490d-bc18-e80116c383f5/content",
     "", "2026-10-15", "cache/zon_sp8_2012.pdf", "cached", "PDF p8-9, p11 (printed 3-4, 6)", "zones",
     "Para 2.2.4 table lists the 23 ASAL counties (no arid/semi-arid split by county; no aridity %). Para 2.2.1: "
     "arid 150-550 mm, semi-arid 550-850 mm. KIPPRA repository item d1a39d24-cd28-47c8-b33b-ff7afe60bba2."),
    ("zon_ede_cpf_2015", "Republic of Kenya (2015). Common Programme Framework for Ending Drought Emergencies. "
     "April 2015. Nairobi (contact: National Drought Management Authority).",
     "https://resilience.igad.int/wp-content/uploads/2020/10/ken152740.pdf", "", "2026-10-15",
     "cache/zon_ede_cpf_2015.pdf", "cached", "PDF p57 (printed 46) Table 17; p82-83 (printed 71-72); p138",
     "zones",
     "Authoritative TEXT list: 9 arid (5 'arid northern' + 4 'arid intermediary' incl. Baringo) and 14 semi-arid. "
     "Categories are stated to be 'determined by the profile of their infrastructure coverage'. p138: HSNP in four "
     "arid counties + 'five non-HSNP arid counties' (= 9). IGAD resilience-portal mirror of the government PDF."),
    ("SDDA_StrategicPlan_2018-22", "State Department for Development of the ASALs (2018). Strategic Plan 2018-2022. "
     "Frontispiece map 'Map of Kenya Showing Varying Aridity of ASAL Counties' (footer: 'A Source Book for "
     "Legislators and Fiscal Analysts').",
     "https://www.asalrd.go.ke/sites/default/files/2024-02/State Department of ASAL Strategic plan 2018 22.pdf",
     "", "2026-10-15 (cached earlier the same day)", "cache/SDASAL_StrategicPlan_2018-22.pdf", "cached",
     "PDF p4 (map, image only), p6", "zones",
     "29 ASAL counties in bands arid 85-100 / semi-arid 30-84 / semi-arid 10-29 % aridity. No text layer: classes "
     "read visually (build_livestock_zone.MAP_CLASS) and re-checked by rendering p4 at 110 dpi on 2026-10-15. p6 text: "
     "'the 29 counties classified as ASAL'."),
    ("zon_ndma_about", "National Drought Management Authority. 'About NDMA' web page.", "https://ndma.go.ke/about-ndma/",
     "", "2026-10-15", "cache/zon_ndma_about.html", "cached", "history paragraph", "zones",
     "'the drought management system was covering 28 arid and semi-arid districts (now 23 counties)'. No county list."),
    ("zon_ndma_nat_2021-06", "National Drought Management Authority (2021). National Drought Early Warning Bulletin, "
     "June 2021. Nairobi: NDMA.", KW + "329691af-f374-4533-a855-624d4d95dee9", "", "2026-10-15",
     "cache/zon_ndma_nat_2021-06.pdf", "cached", "PDF p21-22 (Annex 2.0)", "zones; milk",
     "Annex 2.0: field monitors collect data 'in a number of sentinel sites across 23 arid and semi-arid counties'; "
     "milk production (production) and milk consumption (access) are monitored indicators. No arid/semi-arid "
     "county split anywhere in the bulletin text."),
    ("asals_go_ke_faqs", "State Department for ASALs and Regional Development. FAQs web page.",
     "https://www.asals.go.ke/faqs/", "", "2026-10-15", "", "blocked", "", "zones",
     "Connection timed out / refused (curl and WebFetch); no Wayback snapshot. A search snippet suggests it lists "
     "29 ASAL counties; NOT relied on."),
    ("ageconsearch_rr960002", "AgEcon Search record 30572, rr960002.pdf (1996 report with a 'percent of district in "
     "ASAL' table).", "https://ageconsearch.umn.edu/record/30572/files/rr960002.pdf", "", "2026-10-15", "", "blocked",
     "", "zones", "HTTP 202 bot challenge, empty body. Would give 1990s DISTRICT ASAL shares; NOT relied on."),
    ("asal2019_concept_note", "ASAL Conference 2019 concept paper (africacheck.org mirror).",
     "https://www.africacheck.org/sites/default/files/sources/CONFERENCE-CONCEPT-PAPER-ASAL2019-1.pdf", "",
     "2026-10-15", "", "blocked", "", "zones", "Cloudflare challenge page returned instead of PDF; NOT relied on."),
    ("kphc2019_vol4", "Kenya National Bureau of Statistics (2019). 2019 Kenya Population and Housing Census, Volume IV: "
     "Distribution of Population by Socio-Economic Characteristics. Nairobi: KNBS.",
     "local: D409 OneDrive RCMRD/ENSO explorer/KNBS/2019 Census/ (KNBS publication)", "", "2026-10-15",
     "cache/kphc2019_vol4.pdf", "cached", "PDF p379-388 (Table 2.23); p389-399 (Table 2.24)", "milk",
     "Table 2.23 = HOUSEHOLDS rearing livestock by type (farming, exotic dairy, exotic beef, indigenous cattle, "
     "goats, camels). Extracted by kphc2019_extract_table223_hh.py; gates: county sums = KENYA row for 7 columns; "
     "farming households equal Table 2.24 for 47/47 counties. sha256 matches README_kphc.md."),
    ("ndma_county_bulletins_2019_2021", "National Drought Management Authority. County Drought Early Warning "
     "Bulletins, January 2019 - December 2021 (23 counties, 810 bulletins). Nairobi: NDMA.",
     "https://knowledgeweb.ndma.go.ke/Public/Resources/CountyBulletins.aspx?ID=11", "", "2026-10-15",
     "ndma/pdf_cache/", "cached_collection", "per row (doc_uuid, pdf_page) in ndma/ndma_prices_2019_2021.csv",
     "milk", "Milk production and consumption (litres/household/day) series used via the existing deterministic "
     "extract; PDFs in ndma/pdf_cache/<doc_uuid>.pdf. sha256 is of the extract CSV. Licence: see "
     "ndma_licence_assessment.md (internal evidence; publish derived summaries only)."),
    ("ndma_baringo_2021-06", "NDMA (2021). Baringo Drought Early Warning Bulletin, June 2021.",
     KW + "73d72ec5-e380-4cd7-9ce9-2d756cf5a5ad", "", "2026-10-15",
     "ndma/pdf_cache/73d72ec5-e380-4cd7-9ce9-2d756cf5a5ad.pdf", "cached", "PDF p6, p9", "milk",
     "p6: 'The average milk produced per household per day was at 1.1 litres ... The milk was mainly from cattle "
     "and goats.' p9: consumption 'lowest in fishing livelihood zone where there was no milk consumed by households'."),
    ("ndma_laikipia_2021-06", "NDMA (2021). Laikipia Drought Early Warning Bulletin, June 2021.",
     KW + "3559abe6-ad1f-47b0-83ca-291614898a32", "", "2026-10-15",
     "ndma/pdf_cache/3559abe6-ad1f-47b0-83ca-291614898a32.pdf", "cached", "PDF p6", "milk",
     "'The sampled households recorded an average milk production of 4.1 litres per household per day ... The "
     "largest share of the decrease was recorded in the Mixed Farming zone. This milk was largely obtained from cattle.'"),
    ("ndma_narok_2020-05", "NDMA (2020). Narok Drought Early Warning Bulletin, May 2020.",
     KW + "f67dce62-7cde-4e3d-a243-0dce9f5ddf5e", "", "2026-10-15",
     "ndma/pdf_cache/f67dce62-7cde-4e3d-a243-0dce9f5ddf5e.pdf", "cached", "see ndma_prices_2019_2021.csv row", "milk",
     "'Milk production is 1.8 litres in the pastoral areas, 3.7 litres in agro- pastoral areas and 4.1 litres in the "
     "mixed farming livelihood zone.' (sentinel sample spans livelihood zones)."),
    ("behnke_muthami_2011", "Behnke, R. and Muthami, D. (2011). The Contribution of Livestock to the Kenyan Economy. "
     "IGAD LPI Working Paper 03-11.", "https://cgspace.cgiar.org (bitstream ae8118f4-cb42-4240-954f-27653e83f4a4)",
     "", "2026-10-15 (cached earlier the same day)", "cache/Behnke_Muthami_2011.pdf", "cached",
     "p15, p43-44, p56 (via livestock_zone_parameters.csv)", "milk",
     "Formula coefficients compared: highland dairy 900 L/head, semi-arid 108, arid 58 L/head of herd/yr."),
    ("knbs_pop_census_adm1", "KNBS 2019 KPHC households per county (project dataset population_knbs_census_adm1.parquet).",
     "local project dataset", "", "2026-10-15", "../../population_knbs_census_adm1.parquet", "cached", "column households",
     "milk", "High household base for the bottom-up range."),
    ("econ_valuation_baseline", "KE-ENSO valuation engine output economic_valuation_baseline.parquet (formula milk_l, "
     "dairy_head by county x species).", "local project dataset", "", "2026-10-15",
     "../../economic_valuation_baseline.parquet", "cached", "year=2021, commodity in Cattle/Camels/Goats", "milk",
     "Formula comparator (a). Built by _sources/build_valuation_matrix.R."),
    ("knbs_napr_livestock_products", "KNBS National Agricultural Production Report county livestock products "
     "(project dataset knbs_napr_livestock_products.parquet).", "local project dataset", "", "2026-10-15",
     "../../knbs_napr_livestock_products.parquet", "cached", "product='Milk', year=2022", "milk",
     "Comparator (b); 'suspect' flags carried through. Unit printed as kg."),
]

rows = []
for sid, cit, url, doi, acc, lp, status, pages, used, notes in R:
    h = sha(lp) if lp else ""
    if status == "cached":
        assert h, f"{sid}: cached file missing at {lp}"
    rows.append(dict(zip(COLS, [sid, cit, url, doi, acc, lp, h, status, pages, used, notes])))

seed = sys.argv[sys.argv.index("--seed") + 1] if "--seed" in sys.argv else OUT
lic = [r for r in csv.DictReader(open(seed)) if r["source_id"].startswith("lic_")] if os.path.exists(seed) else []
assert lic, "no licence rows found (pass --seed on first build)"
for r in lic:
    r["access_status"] = {"ok": "cached"}.get(r["access_status"], r["access_status"])
    if r["local_path"] and r["access_status"] == "cached":
        h = sha(r["local_path"])
        assert h == r["sha256"], f"sha256 mismatch for {r['source_id']}: {h} vs {r['sha256']}"
    rows.append({c: r.get(c, "") for c in COLS})

with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(f"wrote {OUT}: {len(rows)} rows ({len(lic)} licence)")
