# Data plans for KE-55 (landslides), KE-57 (impact record for analogue years), KE-58 (flood hotspots)

**Date:** 2026-10-16 · **Branch:** `dev/KE-enso-explorer` · **Status:** PLAN ONLY. Nothing is built or downloaded except a scratch GLC sample. No repo data files are changed.
**Origin:** gaps found by comparing our notebook with SERVIR's EA_OND El Niño OND 2026 page (Benson Kenduiywo, `bensonkenduiywo/EA_OND`). See ISSUES.md KE-54 to KE-58.
**Method:** three read-only research passes. Each stalled once and was finished on quick checks only (HEAD or ranged GETs, 20 s timeouts). Every item below is marked **VERIFIED** (URL responded as expected) or **UNVERIFIED**.

Rules that apply to all three plans:
- No GEE. Rasters go through Atlas S3 and a pipeline bake. Do not edit hazards_prototype directly: route requests to Pete.
- Never type numbers by hand. Every value must be machine-extracted, with a source, page or locator, and a gate.
- Key everything on IEBC COD-AB `adm_pcode` (county, and sub-county where possible).
- Shipping any of these in the notebook needs a version bump (new data layer → `Y` bump) per AGENTS.md.

---

## Cross-cutting

| Shared source | Used by | Status |
|---|---|---|
| **DesInventar Kenya** `https://www.desinventar.net/DesInventar/download/DI_export_ken.zip` | KE-55 (landslide events), KE-57 (deaths, affected people, crops, livestock by district or county) | VERIFIED (200 / 206 zip). Years covered, record counts and licence UNVERIFIED |
| **KFSSG Short and Long Rains Assessments** (KnowledgeWeb library categories 16–19) | KE-57 (main source), KE-58 (named flood areas as documentary evidence) | Category listings VERIFIED. PDF table structure UNVERIFIED |
| **IEBC ken_adm1/adm2** (local topojson) | all | local |

Decisions (Pete, 2026-10-16; recorded as DECISIONS D62):
1. **NDMA/KFSSG content: plan how to derive information without breaching copyright.** See the "Copyright-safe derivation" section below.
2. **ODbL share-alike on `flood_hotspots.geojson`: accepted.** Attribute "© OpenStreetMap contributors, ODbL" in the meta and the map caption.
3. **ReliefWeb API appname: approved.** Pete submits the request; it cannot be done from an agent session. Suggested appname: `cgiar-ke-enso-explorer`. Check the request procedure at `apidoc.reliefweb.int` (UNVERIFIED).

---

## Copyright-safe derivation (KE-57, KE-58)

**Basis.** This reuses the posture already set in `data/KE-enso-explorer/_sources/valuation_evidence/ndma_licence_assessment.md` (2026-10-15, not legal advice):
- NDMA publishes no licence, and KnowledgeWeb carries a "© All Rights Reserved" footer.
- The Kenya Copyright Act protects "reports" and "tables and compilations of data".
- Its exceptions cover fair dealing for scientific research and a right to quote.
- s.26(1)(d) "in any form recognizably derived" is what makes a complete row-level extraction riskier than summaries.

KFSSG SRA/LRA reports are multi-agency, chaired by NDMA, and hosted on the same KnowledgeWeb, so the same posture applies.

**Principle.** Take facts, publish our own derived products, point back to the source. Never republish the documents' expression: their text, table layouts, maps or complete transcriptions.

**Tiers applied to KE-57 (impact record)**

| Tier | KE-57 content | Posture |
|---|---|---|
| A, publish | **Derived indicators in our own schema:** impact class per county × analogue season (e.g. none / moderate / severe, by a published rule); rank among assessed counties; caseload as % of KNBS county population; change vs the county's non-analogue median; binary event flags (river flood reported, landslide reported, livestock deaths reported) | Publish, with citation and deep links. These are transformed statistics and coded facts, not a recognisable reproduction. |
| B, publish | Provenance pointers: county, season, indicator, `doc_uuid`, page, `table_ref`, KnowledgeWeb deep link, **no value** | Publish (same as the bulletin index). Anyone can verify against NDMA's copy. |
| C, hold | Exact transcribed values per county (e.g. a caseload of 312,400) | Local and private only, used to compute tier A. Release only with NDMA written permission or from an open alternative source (below). |
| D, never | `quote_snippet`, page images, PDFs | Kept in a gitignored local audit file used for the re-find gate. **Removed from the published schema.** |

**Schema change.** The published `analogue_impact_record.parquet` drops `quote_snippet` and the raw `value`, and carries the tier-A fields plus tier-B pointers. The full extraction lives in `_sources/impact_record_audit/` (gitignored), which also holds the validation gate.

**Prefer open alternatives for the same facts (route around the problem).**
- **Food-insecure caseloads:** KFSSG SRA results feed the IPC Acute Food Insecurity analyses for Kenya. IPC population-by-phase per county via the IPC API or HDX (licence UNVERIFIED; check) would give the caseload openly. Our `ipc_county.parquet` (FEWS NET) has phase but no population. Investigate this first: if it is open, the main KE-57 indicator never needs SRA values.
- **Flood displacement:** IOM DTM on HDX, usually CC BY-IGO (UNVERIFIED).
- **Deaths, affected, houses, crops, livestock:** DesInventar Kenya (licence UNVERIFIED; check the zip and site terms).
- **2023 floods:** OCHA situation reports via ReliefWeb (now unblocked by decision 3). Check per-document rights; OCHA's own products are usually reusable with attribution (UNVERIFIED).

In that design the SRA/LRA serve as **corroboration** (tier B pointers plus coded flags) rather than as the value source.

**KE-58.** River names and "flooded in report X" are facts. `doc_evidence` holds a pointer only (`KFSSG SRA 2023, p.N, doc_uuid`), with no quotes, so it is tier B. No issue.

**Permission request.** Extend the existing draft NDMA letter (assessment §4) to add KFSSG LRA/SRA county annex values for 2013–2025, for tier-C release. RCMRD's relationship with NDMA may be the better channel. If permission is granted, record it in `_sources/valuation_evidence/` and move tier C to publish.

Suggested order: download DesInventar once (serves KE-55 and KE-57) → KE-58 prototype (all its inputs are already on S3) → KE-57 first slice (once the licence is settled) → KE-55 pipeline request.

---

## KE-58 · Named riverine flood hotspots

**Current state.** The notebook names rivers only in free-text county strings: Kerio/Kainuk at `notebook_v3.qmd:16579`, Nyando/Kano at `:16585`, Daua/Mandera at `:16591`. "Sabaki" and "Budalang'i" have 0 hits. The existing point overlay (Kalacha etc., around `:16615`) is a hand-coded `{name, lat, lon}` array. Do not repeat that pattern.

**Derivation (objective, reproducible; do not copy SERVIR's 7 coordinates)**
1. **Hazard core:** cluster pixels where the JRC GloFAS **RP20** depth is above 0.5 m (RP10 as a sensitivity check). These are 90 m COGs, already on S3 (KE-29).
2. **ENSO filter:** keep clusters that Copernicus GFM shows observed-flooded in El Niño / positive-IOD rains: **OND 2019 and OND 2023** (MAM 2018 and MAM 2024 as checks). GFM covers 2018–2025 only.
3. **Exposure rank:** count population (WorldPop/GHSL) and cropland on each cluster. Keep the top 10–15, or those above a threshold.
4. **Name:** snap each cluster to the nearest HydroRIVERS reach with upstream area of at least ~1,000 km² (this filters out dryland laggas). Take the river name from the OSM `waterway=river` `name` tag; HydroRIVERS has no names. Take the place label from GeoNames (feature class P).
5. **Codes:** point-in-polygon against IEBC adm1/adm2.
6. **Documentary cross-check (optional):** river names with page numbers from KFSSG SRA 2023 (the better match for OND 2023) and LRA 2023. Use the KnowledgeWeb copy; `ndma.go.ke` returns 406 to scripts. Extract with pymupdf.

**Sources:**
- HydroRIVERS v1.0 Africa `https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_af_shp.zip`: VERIFIED. Licence needs attribution; whether it allows redistributing derived points is UNVERIFIED.
- Geofabrik Kenya OSM `https://download.geofabrik.de/africa/kenya-latest.osm.pbf`: VERIFIED, ODbL.
- GeoNames `https://download.geonames.org/export/dump/KE.zip`: VERIFIED, CC-BY 4.0.
- UNVERIFIED: the GloFAS reporting-point list, and the WRA, ICPAC and NDOC hotspot lists.

**Output:** `data/KE-enso-explorer/flood_hotspots.geojson` (under 50 KB) with a `.meta.json`.
- One point per hotspot, with an optional reach line.
- Fields: `hotspot_id, river_name, name_source, place_name, county_code, adm2_pcode, jrc_rp20_area_km2, jrc_rp20_mean_depth_m, gfm_ond2019_pct, gfm_ond2023_pct, pop_exposed, cropland_ha, doc_evidence, method_version, sources[]`.
- Gate: every point needs a hazard-rule hit AND a name.

**Notebook:** load once as a FileAttachment and draw as a single-root `<g>` overlay on the JRC RP map, the GFM seasonal map and the §3.3 map, with tooltips showing the evidence fields. Rewrite the county strings at 16579–16591 to cite hotspot IDs.

**Caveats:**
- JRC depth does not depend on ENSO; GFM is short and SAR misses some floods (no data is not the same as dry).
- OSM names are sparse in arid lands.
- Budalang'i and Kano are lake-backwater floodplains and may cluster differently from SERVIR's points. That is acceptable.

**Next:**
1. Inspect `exposure_jrc_rp.parquet` / `exposure_gfm_seasonal.parquet` columns. Local Python lacks duckdb/pyarrow, so use a venv.
2. Prototype on RP20 plus GFM OND 2023.
3. KFSSG name and page extraction.
4. Settle attribution wording.

---

## KE-57 · Documented impact record for analogue years

**What the local files already hold:**
- `ndma_bulletin_index.parquet` has 3,513 rows (county DEW bulletins 2012–2026 for 23 counties, national bulletins 2016–2026) and **0 LRA/SRA rows**. The harvest skill knows categories 16–19 but excludes them by default.
- `ipc_county.parquet` covers 2011-01 to 2026-05, so nothing for 1997 or 2006.
- `events.json` holds 8 event windows with no numbers, by design.

**Source inventory**

| Season | Source | Access | County-level? |
|---|---|---|---|
| OND 2013, 2015, 2018, 2019, 2020, 2022, 2023, 2024, 2025 | National SRA (KnowledgeWeb category 18, 12 docs) | VERIFIED titles | Prose + county annex tables (food-insecure pop, water, livestock). Structure UNVERIFIED |
| SRA per county | KnowledgeWeb category 19 (251 docs) | VERIFIED count; year spread UNVERIFIED | Yes, ASAL counties only (~23) |
| LRA national / county | categories 16 (14) / 17 (275) | VERIFIED counts | as above |
| 1997/98 | FAO/WFP/OCHA El Niño assessments via ReliefWeb | UNVERIFIED (API 403) | pre-devolution districts, prose |
| SRA before 2013 (2006, 2010/11) | not in listing page 1 | UNVERIFIED | unknown |
| All years | DesInventar Kenya | VERIFIED zip; years covered UNVERIFIED | district/county events |
| 2023/24 | IOM DTM flood displacement (try HDX) | UNVERIFIED (403) | county/sub-county |
| All years | EM-DAT | login required, terms forbid redistribution | cross-check only |

**Schema:** `analogue_impact_record.parquet`, long format, one row per county × season × indicator.
- Fields: `county_code, admin_unit_raw, admin_level_raw (district|county), year, season (LR|SR|event), enso_phase (joined from driver series, not typed), indicator, value, value_text, unit, value_type, source_id, doc_title, doc_url, doc_uuid, page, table_ref, extract_method, quote_snippet, extracted_at, gate_status`.
- Indicators: `food_insecure_pop, crop_prod_dev_pct, flood_displaced, deaths, livestock_deaths, ipc_phase, river_name …`.

**Extraction:** follow the `extract-knbs-napr` house pattern (audit → decode layout → registry → gate), with pymupdf as the authoritative engine.
- **Tables first.**
- **Prose values** (deaths, displaced, rivers) keep their `quote_snippet` and page, and are re-verified by re-finding the snippet in the PDF text.

**Gate:**
1. County values add up to the national total printed in the same report.
2. The county SRA and the national SRA annex agree.
3. IPC phase is within ±1 of `ipc_county` for the overlapping date.
4. DesInventar is used as an order-of-magnitude check only, never merged in.

**First slice:** national SRA **2015, 2019 and 2023**, one indicator: food-insecure population by county (tabular, with a national total to gate against). Then flood deaths and displacement for 2019 and 2023. Then the La Niña contrast (SRA 2020 and 2022).

**Caveats:**
- **Only ASAL counties are assessed:** "no record" is not the same as "no impact". Show that coverage on the map.
- **SRA measures food-security caseload, not flood loss.** Label indicators precisely.
- **1997 and 2006 are by district:** they need a district-to-county crosswalk. Flag splits; do not allocate.

**Next:**
1. Turn on categories 16–19 in the `harvest-ndma-bulletins` skill and re-index to confirm the county SRA years.
2. Download the 3 national SRA PDFs by uuid and audit their table pages.
3. Settle the licence (open decision 1).
4. Get a ReliefWeb appname.
5. Check DesInventar's year coverage.

---

## KE-55 · Landslide hazard layer

**Sources:**
- **Broeckx et al. 2018, Africa susceptibility** (doi 10.1016/j.geomorph.2018.07.012): DOI VERIFIED. The KU Leuven repository returned 500, so the raster URL, licence and grid (~0.0083°) are UNVERIFIED. **Recommended primary layer:** it was calibrated on African inventories, including the East African Rift escarpments.
- **NASA LHASA v2 / Stanley & Kirschbaum 2017** (global, ~1 km, 5 classes): UNVERIFIED. Old hosts time out or return 404; content has moved to `landslides.nasa.gov` (200). Use it as a cross-check. The nowcast hindcast (~2015 onward, daily) is too short and too heavy for OND frequency; optional only.
- **NASA Global Landslide Catalog CSV** `https://data.nasa.gov/docs/legacy/Global_Landslide_Catalog_Export/Global_Landslide_Catalog_Export_rows.csv`: VERIFIED. Header includes `event_date, landslide_trigger, fatality_count, location_accuracy`, lat/lon. Kenya count and date span (~2007–2020?) UNVERIFIED. Scratch sample saved, outside the repo.
- **DesInventar Kenya:** see Cross-cutting.
- **EM-DAT:** cross-check only.
- UNVERIFIED: ICPAC, RCMRD, NDOC, Kenya Red Cross and ARC/GAR products.

**Products:**
1. **Susceptibility (map layer).**
   - Pipeline COG at `domain=climate/type=landslide/source=kuleuven-broeckx2018/region=kenya/`, mirroring the flood prefix in `hazards_prototype/R/observational/6_publish_obs_to_s3.R:270`.
   - `landslide_susceptibility_county.parquet` keyed on `county_code`: % of area in the high/very-high classes, and area-weighted mean score.
2. **Event inventory (ENSO-conditional view).**
   - GLC merged with DesInventar landslide records, de-duplicated on ±2 days within the same county.
   - Assigned by point-in-polygon. Drop or flag `location_accuracy` worse than 25 km. Do not join on GLC `admin_division_name`, which uses pre-2010 provinces.
   - Aggregated to `county × year × season (OND/MAM)`: event count and fatalities.
   - El Niño / +IOD seasons are flagged by joining the driver series, not by typing years.
   - Output: `landslide_events_county_season.parquet`, notebook-side, no S3 needed.

**Caveats:**
- **Resolution:** 1 km or coarser is fine for ranking counties, not for assessing sites.
- **Reporting bias:** inventories over-represent accessible areas (Murang'a, Nyeri, Elgeyo-Marakwet) and under-represent West Pokot. Kenya counts per season will be small (tens), so present them as indicative lower bounds.
- **Coverage:** 1997 and 2006 depend on DesInventar; OND 2023 may be missing if GLC stopped updating.

**Next:**
1. Pull the full GLC CSV and DesInventar zip, then count Kenya landslide rows per year.
2. Resolve the Broeckx raster URL and licence from the paper's data-availability statement.
3. Retry LHASA via landslides.nasa.gov.
4. Send the pipeline request below to Pete.

**Draft pipeline request (for Pete / the hazards_prototype session; not sent):**
> KE-55 landslide susceptibility bake. Add `type=landslide`:
> (a) `source=kuleuven-broeckx2018`: fetch the Africa susceptibility GeoTIFF (URL and licence to be confirmed from doi 10.1016/j.geomorph.2018.07.012), crop to the Kenya bbox, write a COG to `domain=climate/type=landslide/source=kuleuven-broeckx2018/region=kenya/`.
> (b) `source=nasa-lhasa-v2`: the static global susceptibility, same treatment, as a cross-check.
> (c) Zonal stats against IEBC ken_adm1 (47 counties): fraction of area per class and mean score. Output a parquet keyed `county_code`, with provenance (URL, retrieval date, checksum) in meta.json.
> No GEE. The notebook side owns the event-inventory parquet.
