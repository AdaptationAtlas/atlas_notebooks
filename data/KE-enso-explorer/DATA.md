# KE-ENSO Explorer — data acquisition & storage manifest

Repeatable record of every dataset powering `notebooks/KE-enso-explorer/notebook_v3.qmd`: where it comes
from, how to re-acquire it, its licence, and where it is stored. Grouped by **source / series** (one
report series = one dataset). Build scripts live in [`_sources/`](./_sources/).

## Storage — three locations
- **Processed parquets** (notebook inputs): here in `data/KE-enso-explorer/*.parquet` — git-versioned,
  public on the branch. **Canonical.**
- **Build/extract scripts**: `data/KE-enso-explorer/_sources/*.py` — git-versioned, public.
- **Raw sources** (KNBS/AFA PDFs, county gender sheets, CHIRPS admin extracts, staged CSVs): **D409
  OneDrive** `…/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO
  explorer/` — private, **not versioned**. Run raw-reading scripts with
  `/Users/pstewarda/miniforge3/bin/python3` (has pandas/pyarrow/pdfplumber/fitz).
- CGIAR Climate Data Hub / S3: **not yet** (no submission).
- **Provenance projection**: `provenance.json` — generated, never hand-edited. See below.

## Provenance — one generated projection, no third copy

The notebook's provenance drawer and the Section 6 master catalogue both render from
`provenance.json`, built by [`_sources/provenance_build.py`](./_sources/provenance_build.py) out of the
two upstream metadata stores in `hazards_prototype`:

| Store | Owns |
|---|---|
| `metadata/cdh/*.yaml` (CDH v0.3.0) | licence, attribution, citation, caveats (`note`), not-recommended uses, coverage, assets, processing, dimensions/variables |
| `metadata/catalogue/*.json` (issue #29) | host location, transfer strategy, stage wiring, status, `gaps[]` |

Rules (contract: `hazards_prototype/HANDOVER_2026-09-18_provenance-drawer-and-metadata-gaps.md` §1):

- **Never hand-write a licence, citation, attribution string or caveat into `notebook_v3.qmd`,
  `provenance_keymap.json` or `provenance.json`.** Those three would be a third copy and will drift.
  Fix the CDH record upstream and rebuild.
- `_sources/provenance_keymap.json` carries **ids and UI routing only** — notebook handle, aliases,
  category, which CDH/catalogue record it maps to, which parquets it backs.
- `note` is rendered **verbatim**, in full, never collapsed. That is where "255 = not observed, NOT
  dry", the SAR gaps, the GFM-vs-CHIRPS NDJ/DJF label mismatch and the KNBS 345-vs-290 admin trap live.
- Two orthogonal axes are both rendered: `state` (`authored` / `draft` / `invalid` / `catalogue-only` /
  `undocumented`) and `hosting` (`atlas` / `federated` / `unknown`). A dataset with no record renders
  **"provenance not documented"**, never a blank.

Rebuild (state is probed against the real CDH validator when a checkout is available):

```sh
git clone --depth 1 --branch v0.3.0 \
  https://github.com/CGIAR-Climate-Data-Hub/cdh-metadata-standard.git /tmp/cdh-std && (cd /tmp/cdh-std && npm ci)
uv run --with pyyaml python data/KE-enso-explorer/_sources/provenance_build.py
npm exec --yes --package=jsdom -- node data/KE-enso-explorer/_sources/provenance_drawer_test.js
```

Without the checkout the build still runs, but every entry records `state_basis: "version-probe"` —
a soft check that must not be reported as a strict one.

Current coverage (2026-09-18): **14 authored, 2 catalogue-only, 6 undocumented** of 22 entries. The 8
non-authored datasets are tracked in
`playbook/handovers/KE-enso-explorer/dispatches/2026-09-18_request-cdh-draft-records.md`.

## Reproducibility legend
- **git-full** — the script fetches the source and builds the parquet with no external inputs; anyone
  can reproduce from the repo alone.
- **git-transform** — the transform/extract script is in the repo, but it reads a **raw file held on
  D409 OneDrive** (acquisition of the raw file is not scripted in-repo).
- **D409-only** — neither acquisition nor transform is in this repo; the parquet was produced by the
  D409 OneDrive pipeline and staged here. Biggest repeatability gap.

---

## A. Novel extractions / derivations (built by this effort)

### 1. KNBS National Agriculture Production Report (NAPR)
- **Source:** KNBS, National Agriculture Production Report — 2023-24 + 2024-25 editions (county annexes).
- **URL:** <https://www.knbs.or.ke/> (Agriculture Production Report series). Raw PDFs on D409 OneDrive.
- **Acquire → build:** download the NAPR PDF(s) → `_sources/napr_build.py <NAPR2024.pdf> <NAPR2025.pdf>`
  (engine `napr_extract.py`; livestock/products via `napr_build_livestock.py` / `napr_build_products.py`).
  Reusable skill: `.claude/skills/extract-knbs-napr`.
- **Reproducibility:** git-transform (needs the raw PDFs from OneDrive).
- **Licence:** KNBS official statistics — public; cite KNBS.
- **Files:** `knbs_napr_county_production.parquet` (+`.meta.json`, stale: says 12 crops, actual 31),
  `knbs_napr_livestock.parquet` (+`.meta.json`), `knbs_napr_livestock_products.parquet`,
  `knbs_production_national.parquet` (+`.meta.json`). Provenance: `_sources/napr_audit_ledger.csv`,
  `_sources/napr_validation_report.csv`, `napr_sources.json`.

### 2. KNBS County Gender Data Sheets (GESI)
- **Source:** KNBS / State Dept for Gender, County Gender Data Sheets (2025) — 47 per-county PDFs.
- **URL:** `https://www.knbs.or.ke/wp-content/uploads/2026/0{4,5}/NN-County-…pdf` (download list
  `_urls.txt` + `download_datasheets.sh` on D409 OneDrive).
- **Acquire → build:** download the 47 PDFs → `_sources/gesi_extract.py --all "<sheets dir>"`.
  Reusable skill: `.claude/skills/extract-knbs-gender-sheets`.
- **Reproducibility:** git-transform (raw PDFs on OneDrive; download script on OneDrive).
- **Licence:** KNBS official statistics — public; cite KNBS.
- **Files:** `gesi_v2.parquet` (served, 35 series/24 codes) · `gesi.parquet` (superseded original). **No
  `.meta.json` yet.**

### 3. AFA (Agriculture & Food Authority, Kenya) — rice
- **Source:** AFA county crop returns. Only Rice folded in (KNBS omits it; all other AFA crops verified
  identical to the NAPR).
- **URL:** <https://www.afa.go.ke/> (raw extract `afa_production.parquet` staged from D409 OneDrive).
- **Acquire → build:** `_sources/afa_rice_build.py` (reads `afa_production.parquet` → `afa_rice.parquet`).
- **Reproducibility:** git-transform (needs `afa_production.parquet`, which is D409-sourced).
- **Licence:** AFA (public).
- **Files:** `afa_rice.parquet` (served) · `afa_production.parquet` (raw). **No `.meta.json` yet.**

### 4. ENSO / IOD / Western-V ocean-driver indices
- **Source:** NOAA CPC (Niño 3.4, RONI, SOI, ENSO-state probabilities); NOAA PSL (DMI/IOD, HadISST);
  Western-V (WNP/WEP) derived.
- **URLs (in the scripts, keyless):** RONI `https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt` ·
  SOI `https://www.cpc.ncep.noaa.gov/data/indices/soi` · DMI
  `https://psl.noaa.gov/gcos_wgsp/Timeseries/Data/dmi.had.long.data` · ENSO probs
  `https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/probabilities/`.
- **Acquire → build:** `_sources/enso_drivers_build.py` and `_sources/enso_state_prob_build.py` —
  **self-fetching** (rerun to refresh; the CPC probabilities update monthly). One-shot refresh of
  everything in this block plus the forecast plumes: `python3 scripts/update_drivers.py` (runs the
  builders, `scripts/fetch_iri_plume.py`, `_sources/sintex_iod_build.py`, then the
  `scripts/check_data_freshness.py` gate: live-snapshot fidelity, +40 d observation SLA on DMI and
  Niño 3.4, +45 d issue SLA on both plumes, +20 d on the CPC probabilities).
- **Niño 3.4 (Oct 2026):** CPC retired `ersst5.nino.mth.91-20.ascii` (last row 2026-06, de-listed).
  `nino34_anom_noaa` in `driver_indices.parquet` is now refreshed by `enso_drivers_build.py` from the
  maintained **ERSSTv6 monthly file** `https://www.cpc.ncep.noaa.gov/data/indices/detrend.nino34.ascii.txt`
  (centered 30-yr base periods, the ONI input). Whole column replaced — one product, never spliced
  onto v5. Months newer than the D409 bake carry only that column (Western-V/HadISST stay NULL).
- **Reproducibility:** **git-full** for `enso_*`. `driver_indices.parquet` (Niño 3.4/DMI/Western-V
  monthly) is **D409-only** for every column except `nino34_anom_noaa` (see above).
- **Licence:** US Government public domain (Western-V derived).
- **Forecast plumes (Section 2 outlook, D28):** `iri_forecast_plume.json` — CCSR/IRI ENSO prediction plume,
  decoded from the official figure SVG by `scripts/fetch_iri_plume.py` (per-model Niño 3.4 per 3-month
  season; `current.seasons` + `current.seasonYears`; snapshot `_sources/IRI_plume.snapshot.svg`);
  `iod_forecast_plume.json` — JAMSTEC SINTEX-F DMI ensemble by `_sources/sintex_iod_build.py` (init month
  from the CSV; snapshot `_sources/SINTEX_DMI.snapshot.csv`). Both carry `metadata.releaseYear/releaseMonth`
  for the 45-day issue SLA. Refreshed monthly by `scripts/update_drivers.py`; files are rewritten only when
  content changes.
- **Cadence:** CPC monthly indices for month M appear ~5th–8th of M+1; SINTEX M-init mid-M+1; IRI plume
  ~19th–21st; CPC probabilities 2nd Thursday. Run the refresh after the 10th and after the 21st.
- **Files:** `enso_drivers_seasonal.parquet`, `enso_drivers_monthly.parquet`,
  `enso_state_probabilities.parquet`, `driver_indices.parquet`, `iri_forecast_plume.json`,
  `iod_forecast_plume.json` (+ `.meta.json` for the parquets).

### 5. ENSO seasonal outlook (derived analogue)
- **Source:** derived — CHIRPS county rainfall (§6) + the driver indices (§4).
- **Acquire → build:** `_sources/enso_outlook_build.py` (reads `chirps_county.parquet` +
  `enso_drivers_seasonal.parquet` → tercile analogue base).
- **Reproducibility:** git-full given §4 + §6 parquets are present.
- **Licence:** derived (CHIRPS CC-BY + NOAA public domain).
- **Files:** `enso_outlook_base.parquet`. **No `.meta.json` yet.**

---

## B. Third-party data harmonized to Kenya's 47 counties

### 6. CHIRPS county rainfall / climate — UCSB Climate Hazards Center (via Atlas climate hub)
- **Source:** CHIRPS v3 precip + CHIRTS-ERA5 temp + SPEI, admin1 zonal.
- **URLs:** Atlas hub S3 `https://digital-atlas.s3.amazonaws.com/domain=climate/type=observational/
  source=chirps-chirts-era5/region=africa/processing=admin-monthly|admin-periods/variable=adm1_obs.parquet`;
  raw rasters `https://data.chc.ucsb.edu/products/CHIRPS/v3.0/`.
- **Reproducibility:** D409-only (zonal extraction ran in the D409 pipeline; staged here).
- **Licence:** CC-BY (CHC).
- **Files:** `chirps_county.parquet` (seasonal, PTOT+temp+SPEI, 1980–2026) ·
  `chirps_county_monthly.parquet` (monthly PTOT, 1981–2026). **No `.meta.json` yet.**

### 7. FAOSTAT national production — FAO
- **Source/URL:** <https://www.fao.org/faostat/en/#data/QCL>. **Reproducibility:** D409-only.
- **Licence:** CC-BY (FAO). **Files:** `faostat.parquet`, `faostat_detrended.parquet`.

### 8. FEWS NET — food security · prices · trade (one source, 3 series)
- **Source/URLs:** IPC <https://fews.net/>; FDW retail prices <https://fdw.fews.net/>; cross-border trade
  <https://fews.net/>. **Reproducibility:** `xbt_trade` has `_sources/parse_xbt.py` (git-transform);
  `ipc_county` + `market_prices` are D409-only.
- **Licence:** FEWS NET — reading and display unencumbered. **Redistribution caveat:** FEWS NET states
  that third-party series held in the warehouse may not be redistributed without the originating
  provider's consent, and market prices are usually collected by national agencies. Display is fine;
  **identify the originating agency for a given series before republishing it.**
- **Terms of trade is ours, not FEWS'.** No agency publishes it. The notebook derives it client-side
  (`notebook_v3.qmd` `totRows`) as median goat price (KES/head) ÷ median maize-grain price (KES/kg) per
  county-month. Being a ratio it is ambiguous alone — a fall can mean cheaper livestock **or** dearer
  grain, which imply opposite responses — so it must be read against both price legs.
- **FEWS NET price series vs. NDMA bulletins (D62 / D63):** The retail market price series in
  `market_prices.parquet` is ingested from the FEWS NET Data Warehouse (`fdw.fews.net`), not directly
  scraped from NDMA PDF bulletins. Earlier combined `"FEWS NET / NDMA"` provenance strings on the FEWS
  price tables were removed (2026-09-18). NDMA's document index (`ndma_bulletin_index.parquet`, §15)
  and derived pastoral lactation/offtake parameters in the Section 1.2 Valuation Engine (§18) are
  governed separately under the 4-tier NDMA copyright posture (**Decision D62 / D63**). NDMA and the
  Kenya Meteorological Department (KMD) are also cited in the institutional advisory directory.
- **`market_prices.parquet` is now a UNION (2026-10-23):** the 27,406 FEWS NET rows are preserved
  byte-for-byte (row count + content fingerprint gated in `_sources/kamis_build.py`) and the MoALD
  KAMIS live-animal monthly medians (§20) are appended with `source = 'MoALD KAMIS kamis.kilimo.go.ke'`,
  `price_type = 'Wholesale'`, `unit = 'head'` and an `n_quotes` column (NULL on FEWS NET rows). The
  terms-of-trade legs read the FEWS NET goat and maize series only.
- **Files:** `ipc_county.parquet` · `market_prices.parquet` · `xbt_trade.parquet` (+`.meta.json`).

### 9. ACLED — conflict
- **Source/URL:** <https://acleddata.com/> (API, registration + attribution required).
- **Reproducibility:** D409-only. **Licence:** ACLED attribution licence (not fully open).
- **Files:** `acled_conflict.parquet`. **No `.meta.json` yet.**

### 10. WFP VAM — NDVI vegetation condition
- **Source/URL:** WFP VAM / HDX <https://data.humdata.org/> (MODIS-derived).
- **Reproducibility:** `_sources/parse_ndvi.py` (git-transform). **Licence:** CC-BY (WFP VAM / OCHA COD).
- **Files:** `ndvi_county.parquet` (+`.meta.json`).

### 11. ReliefWeb — humanitarian reports (UN OCHA)
- **Source/URL:** <https://reliefweb.int/> API (appname `steward-cgiar-aaa-atlas-enso-…` registered).
- **Reproducibility:** D409-only (`impacts/reliefweb_pipeline.py` on OneDrive). **Licence:** OCHA terms.
- **Files:** `reliefweb_county.parquet`. **No `.meta.json` yet.**

### 12. Exposure / value of production — MapSPAM + GLW4 (Atlas)
- **Source/URL:** MapSPAM <https://mapspam.info/>; Gridded Livestock of the World 4 (FAO). Via Atlas hub.
- **Reproducibility:** `_sources/parse_exposure.py` (git-transform). **Licence:** CC-BY.
- **Files:** `exposure_vop.parquet` (+`.meta.json`), `exposure_totals.parquet`, `exposure_subcounty_lookup.parquet`.

### 13. JRC ASAP — crop calendar
- **Source/URL:** <https://mars.jrc.ec.europa.eu/asap/>. **Reproducibility:** `_sources/parse_seasonal_calendar.py`
  (git-transform). **Licence:** JRC open data (Decision 2011/833/EU).
- **Files:** `seasonal_calendar.parquet` (+`.meta.json`).

### 14. HarvestStat Africa — county crop production by season (FDW / Kenya MoALD)
- **Source:** HarvestStat Africa v1.2 (Lee et al. 2025, Sci Data 10.1038/s41597-025-05001-z) —
  harmonized FEWS NET Data Warehouse records whose sole Kenya source is the **Ministry of
  Agriculture & Livestock Development** (same reporting chain as the NAPR). Scan + provenance
  verification: 2026-08-13.
- **URL:** <https://github.com/HarvestStat/HarvestStat-Africa> (`public/hvstat_africa_data_v1.2.csv`,
  pinned to tag `v1.2`).
- **Acquire → build:** `_sources/harveststat_build.py` — self-fetching (downloads the pinned CSV,
  filters Kenya, joins `gaul1_code` via `county_key`, gate = 47/47 counties match).
- **Reproducibility:** **git-full** (no OneDrive input).
- **Licence:** MIT (HarvestStat); underlying statistics Kenya MoALD via FEWS NET — cite both.
- **Coverage:** 39 crops × 47 counties, harvest years 1965–2024. Seasons: Annual 1974–2020;
  **Long** (plant Mar → harvest Aug) & **Short** (plant Oct → harvest Mar **next year**; lag explicit
  via `planting_year`/`harvest_year`) 1991–2001 + 2015/16–2024. **Seasonal hole 2002–2014** (Annual
  only). Pre-2013 rows are HarvestStat's district→county remap (1989 districts ≈ 1:1 with counties).
- **Caveat:** maize cross-check vs NAPR 2019–24 = r 0.94, median ratio 0.92–1.04/yr, but per-county
  vintages differ up to ~2× — never present HarvestStat and NAPR values as interchangeable.
  HarvestStat = historical/seasonal time series; NAPR = current-level facts.
- **Files:** `harveststat_county_production.parquet` (+`.meta.json`). Served in Section 3 (Figure 3.1B
  consecutive-season crop impact table) and Section 4 (Figures 4.1, 4.2, and 4.2B).

### 15. NDMA drought early warning bulletins (document index)
- **Source:** National Drought Management Authority (NDMA) KnowledgeWeb document library —
  National (ID=7) + County (ID=11) Drought Early Warning Bulletin categories.
- **URL:** <https://knowledgeweb.ndma.go.ke/Public/Resources/Default.aspx?ID=7> (and `ID=11`).
  Per-document PDF: `…/Library/doclink.aspx?document=<doc_uuid>`.
- **Acquire → build:** `_sources/ndma_index_build.py` (self-fetching; `--selftest` first).
  Reusable skill: `.agents/skills/harvest-ndma-bulletins` (and `.claude/skills/harvest-ndma-bulletins`).
- **Reproducibility:** **git-full** — the script fetches from the live site and needs no OneDrive
  input. Caveat: git-full means reproducible *while the site is up and unchanged*;
  `_sources/.ndma_cache/` (gitignored) is the mitigation and is the thing to copy to D409 if NDMA
  changes the site.
- **Licence & 4-Tier Governance (Decision D62):** Governed under the 4-tier NDMA posture documented in
  `_sources/valuation_evidence/ndma_licence_assessment.md`: Tier A (derived indicators/coded facts) and
  Tier B (document pointers/metadata with no transcribed body values) may be published; Tier C (exact
  transcribed values) are held in Beta Review pending written NDMA permission; Tier D (verbatim PDF
  snippets/files) are never published.
- **Coverage:** 3,513 documents — **3,406 county** bulletins (2012-08 → 2026-08, **23 ASAL
  counties**) + **107 national** (2016-10 → 2026-08).
- **Three traps:**
  1. `uploaded_date` is the **upload** date, not the reference period — the back catalogue was bulk
     uploaded in Dec 2021, so 1,537 rows carry a 2021 upload date including bulletins referencing
     2012–2018. Use `ref_period` (parsed from the title) and check `ref_basis`.
  2. NDMA's county category lists **3,410 rows but 3,406 distinct documents** — four are listed
     twice at different offsets with the same grid key. The index carries one row per document;
     the duplicate uuids are recorded in `_sources/ndma_index_validation_report.csv`.
  3. **ASAL counties only — 23 of 47.** A missing county is structural, **never a zero**.
- **Files:** `ndma_bulletin_index.parquet` (+`.meta.json`). Provenance:
  `_sources/ndma_index_validation_report.csv`, `_sources/ndma_index_ledger.csv`.

### 16. KNBS 2019 Population & Housing Census (Admin-1 Headcounts & Areas)
- **Source:** Kenya National Bureau of Statistics (KNBS), *2019 Kenya Population and Housing Census: Volume I — Population by County and Sub-County* (November 2019).
- **Reproducibility:** **git-full** (`_sources/` deterministic table).
- **Licence:** KNBS official statistics — public; cite KNBS (2019).
- **Coverage:** All 47 counties (national enumerated total: 47,564,296 persons; Marsabit: 459,785 persons across 70,944 km²; Turkana: 926,976 persons). Used as the canonical demographic and land-area denominator across Section 0 and Section 1 (`D48`).
- **Files:** `population_knbs_census_adm1.parquet`.

### 17. Empirical Hindcast Skill & LOOCV Verification Matrix (Decision D56)
- **Source:** Derived via 45-year Leave-One-Out Cross-Validation (LOOCV, 1981–2025) over CHIRPS v3 seasonal precipitation (§6) and NOAA CPC RONI / PSL DMI ocean trajectories (§4).
- **Acquire → build:** `python3 data/KE-enso-explorer/_sources/enso_hindcast_skill_build.py`.
- **Reproducibility:** **git-full**.
- **Coverage:** 576 rows across 48 spatial units (47 counties + National mean), 2 seasons (`OND`, `MAM`), 3 matching windows (`full_trajectory`, `lead_only`, `peak_only`), and $K \in \{5, 8\}$ nearest neighbours. Reports Ranked Probability Skill Score (`RPSS`), Heidke Skill Score (`HSS`), modal hit rate, Brier Skill Score (`BSS`), severe false alarm rate (`FAR`), and 3×3 confusion matrix counts.
- **Files:** `enso_hindcast_skill.parquet`, `enso_hindcast_skill.json`.

### 18. Agricultural & Pastoral Economic Valuation Engine (Decision D63 — Beta Governance)
- **Source:** Synthesized county and constituency valuation tables combining KNBS NAPR 2024/25 audited balances (§1), FAO GLW4 / RCMRD rangeland suitability masks, CropGRIDS physical areas, and zone-specific pastoral lactation/offtake parameters (`_sources/build_economic_valuation.py`, `_sources/build_subcounty_valuation.py`).
- **Reproducibility:** **git-full** (given repo inputs in `_sources/valuation_evidence/`).
- **Governance (Decision D62 / D63):** **BETA REVIEW EDITION ONLY.** Pending formal NDMA licensing confirmation, these files carry a mandatory Beta Review Edition disclaimer banner in Section 1.2, must **NOT** be uploaded to open-access S3 (`s3://digital-atlas`) or the CGIAR Data Hub, and must **NOT** expose bulk CSV download buttons in the UI.
- **Files:** `economic_valuation_county.parquet`, `economic_valuation_summary.parquet`, `economic_valuation_subcounty_weights.parquet`, `economic_valuation_parameters.json`.

### 19. Subcounty Rainfall Climatology & Active KMD Advisories
- **Source:** CHIRPS v3 subcounty seasonal normal extracts (`subcounty_rainfall_climatology.parquet`) and Kenya Meteorological Department (KMD) Common Alerting Protocol (CAP) feed (`kmd_cap_county_active.parquet`).
- **Files:** `subcounty_rainfall_climatology.parquet`, `kmd_cap_county_active.parquet`.

### 20. MoALD KAMIS — live-animal market prices by grade and sex (cattle, sheep, goats, camels)
- **Source/URL:** Ministry of Agriculture and Livestock Development (MoALD), Kilimo AgriMarkets Market
  Information System (KAMIS) <https://kamis.kilimo.go.ke/site/market>; search export
  `/site/market_search?product[]=<id>&start=&end=&per_page=500000&export=excel` (OOXML served with
  `.xls` headers). Product ids: Cattle 140 · Sheep 167 · Goat 168 · Camel 186 (`--list` re-verifies).
  **Not KIAMIS** (`kiamis.kalro.org`, a farmer registry with no prices).
- **Reproducibility:** **git-full** — `_sources/kamis_build.py` (no auth, no key; raw OOXML cached in
  `_sources/.kamis_cache/`, git-ignored; run log in `_sources/kamis_build_ledger.json`). Refresh
  procedure, gates and traps: skill `.agents/skills/update-kamis-market-prices/SKILL.md`. Upstream watch:
  `kamis_build.py --check` (banked vs portal newest quote date; exit 2 = NEW).
- **How the portal pages (corrects the 2026-10-05 scout note):** the HTML table pages by a CodeIgniter
  offset in the URL path (`/site/market_search/<offset>`), the `page=` query parameter is ignored, and
  `per_page=1` makes the pagination block enumerate every row — its last offset + 1 is the exact total,
  which the builder uses as an independent row-count gate (116,634 rows on 2026-10-23, matched exactly).
- **Licence:** **UNSTATED** — the portal footer asserts `Copyright © KAMIS` and gives `info@kilimo.go.ke`
  / +254-20-2718870 (MoALD, Cathedral Road); no licence or terms of use anywhere; About page credits
  NARIGP (World Bank) for the build. Copyright without a licence is a reservation, not a grant. Read for analysis, display monthly medians, **no S3/CDH upload, no bulk CSV**
  until MoALD confirms terms. CDH draft record held locally at `_sources/cdh_local/kenya-market-prices-kamis.yaml`
  (state `draft`, basis `local-draft`) pending a move into `hazards_prototype/metadata/cdh/`.
- **Data facts that drive the QC:** 99.8% of live-animal quotes sit in the portal's *Wholesale* column
  (per-head price at the livestock market; the Retail column is empty for animals). 2021-05-24 is the
  history floor **and** an 11,079-quote bulk backfill carrying the upload date → `launch_day_bulk`.
  3,203 exact duplicates → `duplicate`. A county named `test` → `bad_county`. 591 order-of-magnitude
  outliers vs the same market-day median → `outlier_vs_marketday_median`. Hyphenated county spellings
  (`Tana-River`, `Homa-bay`, `Muranga`) canonicalised to `county_key.parquet`; raw kept in `county_raw`.
  Camel quotes stop 2025-11-24. Reporting thins sharply after 2023. No coordinates (plain parquet).
- **Files:** `market_prices_kamis.parquet.enc` (the served artefact: KEP1 container, AES-256-GCM over
  the market-day parquet, +`market_prices_kamis.meta.json`) and the KAMIS monthly-median rows inside
  `market_prices.parquet` (§8). The plain `market_prices_kamis.parquet` and the key
  `_sources/.kamis_parquet_key` are **git-ignored, local only**; `kamis_build.py --decrypt OUT` or
  `plain_parquet_path()` recover the plain file for `meta_build.py`, CI and `--check`.
- **Obfuscated delivery (agreed 2026-10-23):** a courtesy to MoALD while reuse terms are sought, and
  what we tell partners we do. It stops casual download and crawlers. It is **not access control**: a
  static page must hold whatever decrypts (key constant, or a reviewer password via PBKDF2 mode), so
  devtools recovers the bytes. Browser side: `helpers/encryptedParquet.js` (WebCrypto; DuckDB-WASM
  cannot read DuckDB's own parquet encryption, verified 2026-10-23). The notebook is not yet wired.
- **Notebook:** not wired (2026-10-23). Backward compatible: KAMIS rows are `Wholesale`, so the Figure 4.4
  Retail filter ignores them. Integration held as a forward patch,
  `playbook/handovers/KE-enso-explorer/dispatches/2026-10-23_kamis-fig44-integration.patch`.

### (Reference) county ↔ GAUL24 lookup
`county_key.parquet` — join key (FAO GAUL 2024); not a standalone dataset.

---

## State summary (v3.11.0)
- **20 source-grouped dataset families** across **35 parquet files** + JSON bundles in `data/KE-enso-explorer/`.
- Reproducible from git alone (**git-full**): `enso_*` driver/outlook/hindcast sets (§4, §5, §17), `harveststat_county_production` (§14), `ndma_bulletin_index` (§15), `population_knbs_census_adm1` (§16), `economic_valuation_*` (§18), and `market_prices_kamis` + the KAMIS rows of `market_prices` (§20).
- **git-transform**: NAPR, GESI, AFA-rice, NDVI, XBT, exposure, ASAP (script in repo, raw on OneDrive).
- **D409-only**: CHIRPS, FAOSTAT, IPC, market prices, ACLED, ReliefWeb, `driver_indices` base columns.

