## [3.15.0] - 2026-11-21

### Changed
- **Build 303122404**: Capture figure contents and flood inventory in image exports and suppress downloads for unavailable selections.
- **Build 303122403**: Allow chart exports to read the Leaflet stylesheet and check gender SVG serialization and retired requests in browser tests.
- **Build 303122402**: Load the eight chart stylesheets through Quarto so image exports resolve them under the Atlas site path. Escape gender chart labels when serializing SVG.
- **Build 303122401**: Retire the unused ACLED loader, query and labels from the Atlas beta. Keep the historical exclusion check.
- **Build 303122303**: Match food trade and flood map controls to the reference edition and verify flood and trade values in the browser.
- **Build 303122302**: Restore drought annotations and controls for regional trade and correct county vegetation coverage through 1 December 2026.
- **Build 303122301**: Align with December climate and vegetation data, load licensed census, gender, livestock, trade and flood exposure data, use Natural Earth regional outlines and isolate unavailable sources by view.
- **Build 303121601**: Load verified Kenya trade tables from Atlas storage and expose national trade without local inputs.
- **Build 303120301**: Refresh FAOSTAT Food Balances through 2024 and WFP county NDVI through 11 November 2026; preserve source revisions and validation receipts.
- **Build 303112403**: Refresh NDMA national and county bulletin index through October 2026; validate both sort orders, duplicate reconciliation and cached replay.
- **Build 303112402**: Apply scoped FEWS NET Kenya cross-border trade permission and attribution; retain technical holds and separate price restrictions
- **Build 303112401**: **Build 303112401**: Removed legacy v1/v2 notebooks from the version switcher; disabled data (CSV) export on figures whose sources have unclear redistribution rights (Table 1.1, Figures 1.1, 1.3, 3.5, 4.1, 4.2, 4.4, 4.4B, 4.5, 4.6, 4.7); provenance drawer no longer links to project-held copies of those datasets.
- **Build 303112302**: Left-aligned Mode toggle and moved Similar years pill onto the Mode row above the 2026 Outlook banner
- **Build 303112301**: Fixed global control bar wrapping/overlap and implemented Tier-1 landing-page load optimizations (lazy html2canvas/JSZip, single shared dbCore DuckDB worker, lazy Leaflet/GeoTIFF, and hidden OJS code-block stripping)
- **Build 303112104**: Scope filter & maize harvest-imports fix brief (F1-F12): fixed ocean strip height, timing rules, CSV export formatter, trade test suites, release.json v3.15 entry, Kenya headings, hash-over-scope precedence, maize episode edge cases, disabled control styling, 12-point scope audit, temp-file T22, and editorial polish.
- **Build 303112103**: Scoped remaining county-name-txt spans in Figures 4.4B and 4.6 and lazy-gated Section 3.4 climForSeason behind tab-graphs.
- **Build 303112102**: Fixed #mainTabNav scope CSS specificity, lazy-gated Section 3.4 seasonRawP behind tab-graphs, and added explicit response window labels to Figure 4.7 maize table.
- **Build 303112101**: Added global County / Kenya scope split and Maize 'Harvest and imports' view in Figure 4.7 with 5-year rolling median harvest index, shortfall response windows, ocean-state strip, and 7-column cleared CSV export.

# Changelog

---

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)

---

## [3.14.0] - 2026-11-14

### Added
- **Build 303112002**: Fix desktop .enso-tooltip-pop CSS rules so tooltips never render inline in Figure 4.4B or Section 4 toolbars; clean up Figure 4.4B title and border post names
- **Build 303112001**: Add verified, explicitly calculated ERSSTv6 DMI supplement; retire CBK outputs, cross-checks and probes; correct WDI FX provenance.
- **Build 303111910**: Correct cleared collection to Atlas storage paths and full-filename sidecars; verify links and retire mistaken uploads
- **Build 303111909**: Complete local refresh catalogue evidence, separate FDW ministry rights, record NDVI public licence scope and CPC DMI follow-up
- **Build 303111908**: Migrate reviewed Kenya collection assets and metadata to versioned CDH-connected Atlas S3; verify public hashes and update records, review and wiki links.
- **Build 303111907**: Refresh FEWS prices and KNBS Economic Survey 2026; validate NDMA index refresh; update refresh skills and Monday checks
- **Build 303111906**: Reuse existing CDH JRC crop and ocean-driver records; replace vague dataset titles; add field-by-field review with saved corrections and hash-bound sign-off.
- **Build 303111905**: Repair five CDH schemas; reconcile 14 packaging records into 16 submission drafts, preserve valuation holds, split WFP county NDVI provenance, and provide readable collection review.
- **Build 303111904**: Bound KAMIS probe retries, reject empty freshness responses, and identify UNFCCC bot challenges explicitly
- **Build 303111903**: Review all 29 climate collection records and 44 Parquets; expand wiki with Marsabit, flood exposure, livelihoods and dated ENSO/IOD framing.
- **Build 303111902**: Refresh climate drivers, KMD alerts and WFP NDVI through 2026-11-01; validate revision-aware trade refresh; fix IRI mid-month slots and ranked cross-view checks; retain stale-feed diagnostics
- **Build 303111901**: Prepare versioned Kenya CDH collection with three credited extracts, strict v0.5.0 metadata candidates, and reproducible Nairobi/national wiki examples
- **Build 303111703**: Round 2 Trade & Phone Layout Fixes (R1-R10): live World Bank WDI / IMF IFS exchange rate series in Figure 4.10 (CC BY 4.0), removal of Central Bank of Kenya horticulture panel, phone typography & transposed Figure 4.9 completeness grid, full-width mobile figure footers, unformatted year columns & Figure 4.7 table headers, mobile Plot Controls Mode toggle & static Section 3 geography bar, and single-row Section 4 sub-navigation at 1280px
- **Build 303111702**: Resolve Phase 1 trade sub-tab and phone sticky bar design review brief (F1–F8.9) with T1–T6 verification suites
- **Build 303111701**: Complete Phase 1 review remediations: standardize Section 4.5 methodology folds, align trade KPI CSS, fix mobile 390px control grid and tab strip specificity, cache lazy DuckDB-WASM instances across tab walks, and wire Review Mode & sub-tab deep links
- **Build 303111402**: Standardized Section 4.5 methodology folds, aligned trade KPI CSS selectors, added Figure 4.4B/4.5 cross-navigation bridges, and wired Review Mode & sub-tab URL routing
- **Build 303111401**: Release v3.14.0: Kenya-Wide Food Trade Telemetry & Phone Ergonomics Release:
  - **Sub-section 4.5 Kenya-Wide Food Trade**: New interactive section quantifying national food balances, bilateral trading partner concentrations, and aggregate caloric exposure across ten agricultural commodities (maize, wheat, rice, dry beans, sugar, palm oil, tea, coffee, cut flowers/roses, avocados) with lazy DuckDB parquet loading gated on subtab visit.
  - **Figure 4.7 (Production, Imports & Exports)**: Small multiples on a shared physical tonnes scale with staple import dependency, hollow dots marking unobserved reporting years, peak-flow footnotes, and an optional ENSO telemetry strip sharing x-axis domain.
  - **Figure 4.8 & Table 4.6 (Bilateral Trade Origins)**: Ranked partner bars and 100% stacked timelines identifying Kenya's primary cross-border supply origins with interactive Charts/Table toggle and disabled unobserved reporting years.
  - **Figure 4.9 (Export Earnings vs Import Bill)**: Macroeconomic caloric import basket ratios comparing export earnings with staple food bills across complete reporting years (2013, 2015–2024), including dry beans toggle.
  - **Figure 4.10 (Macroeconomic Context)**: Governed display policy for global commodity benchmark prices, Central Bank horticulture exports, and exchange rates with direct official source links.
  - **Method 07 (Section 6.2)**: Mathematical formulation for national apparent food balances, staple import dependency ratios, partner shares, and caloric conversion factors.
  - **Section 6.4 & 6.5 Updates**: Added Limitation 6 disclosing cross-border trade attribution boundaries and custom classification gaps; registered `scripts/update_trade_data.py` and `tools/validate_trade_data.py` in the reproducibility toolchain; made dataset catalogue badges data-driven from `provenance.json` (27 records).
  - **Phone Ergonomics & Sticky Bar (P2 / Mockup T6)**: Mobile controls in a 2-column grid collapsing to a compact summary bar after scrolling with tap-to-expand 'Change' button, horizontal scroll-snap tab navigation, and strict elimination of horizontal page overflow (`documentElement.scrollWidth <= 390px`).

## [3.13.0] - 2026-11-13

### Changed
- **Build 303111301**: Release v3.13.0: High-resolution Copernicus GFM 20m SAR satellite radar flood raster integration in Section 4.3 Leaflet map with KE-58 riverine flood hotspots and Section 3.3/4.3 de-duplication


## [3.12.0] - 2026-11-03

### Added
- **Build 303111201**: Section 4.3 Leaflet SAR flood raster integration with KE-58 riverine flood hotspots and Section 3.3/4.3 de-duplication
- **Build 303110501**: Acquire national trade datasets with validated refresh, upstream revision checks, explicit source gaps and lazy Section 4 loading.
- **Build 303110403**: Add reproducible trade-source environment/API probes, FAOSTAT metadata inspection, and private raw-response cache exclusions; production ingestion remains pending schema reconciliation.
- **Build 303110402**: Address Marsabit partner review notes: Fig 3.1B ocean driver state & KPI card, Fig 3.2 quintiles & threshold ranges, Fig 3.3 2D collision avoidance for year labels, Fig 3.4 sub-county comparison toolbar & small-multiple centroid labels, Fig 3.5 Copernicus GFM Sentinel-1 SAR flood raster integration
- **Build 303110401**: Replace jargon version labels in #versionSwitcher and release.json with clean date and plain-English topic labels
- **Build 303110301**: Comprehensive Partner Review Remediation Release (45/45 in-situ review notes across Clusters 1–5 resolved and verified at 5.0/5):
  - **Interactive Flood Exposure Basemap (Figure 4.5 & Table 4.4)**: Added `viewof expMapViewMode` (`Choropleth` vs `Interactive Basemap (Esri / OSM)`) with Esri Street & Terrain, Esri World Imagery (Satellite), and OpenStreetMap layer switching plus external links to Google Flood Hub for Kenya, Copernicus GFM, and UNOSAT.
  - **Section 1.2 Valuation Engine Visual & UX Upgrade**: Added a 4-column single-row KPI summary strip positioned above controls, click-to-sort column headers (`▲/▼`), and a `View: [Table | Chart | Both]` interactive horizontal bar chart mode.
  - **4-Stage Pastoral Shock Transmission Timeline (Figure 4.4)**: Replaced overlapping inline crisis lines with a structured 4-stage pastoral shock transmission timeline (`Rain Deficit -> Forage Collapse -> Livestock Price Drop & Maize Spike -> Terms-of-Trade Crisis`), alongside a `dualRangeSlider` year filter and market observation counts.
  - **Section 5.9 Clickable Academic Bibliography**: Added 26 peer-reviewed references with live-verified DOIs (`id="ref-..."`) linked directly from inline prose citations across Section 5.
  - **Review Package Unpacker & Triage Skill**: Added `tools/unpack_review_package.py` and `.agents/skills/triage-and-remediate-review-notes/SKILL.md`.

### Changed
- **Historical Analogue Reliability Framing (Section 2.2)**: Replaced `"Forecast"` and `"Predicted"` terminology in `sec4TercileView` and Sub-section 2.2 headers with `Historical Analogue Reliability`, `Empirical Analogue Skill & Verification`, and `Analogue Majority Signal` to clearly distinguish empirical analogue conditioning from official Kenya Meteorological Department (KMD) dynamical forecasts.
- **Cross-Border Trade Units & Scope Clarity (Figure 4.4B)**: Replaced abbreviated `"kt"` / `"kL"` units with `"thousand tonnes"` and `"thousand litres"`, removed the redundant 4th KPI card, injected the active year span (`${yLo}–${yHi}`) across map/bar headers and captions, and wired `FEWS NET Cross-Border Trade (XBT)` to the provenance drawer.
- **ReliefWeb Scope Toggle & Guidance (Figure 4.6 & Table 4.5)**: Added a visible 3-column `Questions Answered • How Compiled • Dos & Don'ts` guide and a `County-Specific Mentions` vs `All Kenya National Appeals` filter.
- **County-Aware Historical Precedents (Section 0)**: Replaced static pastoral rangeland text in Section 0's Top 3 Historical Analogue Precedents with dynamic livelihood-zone-aware narratives (`urban`, `coastal`, `highland crop`, `agro-pastoral`, `pastoral ASAL`) driven by each county's historical CHIRPS v3 seasonal anomaly.
- **Table Unit Hygiene & Unified Tooltip Affordances**: Stripped repeated units from table cells across all notebook tables so units reside strictly in column headers, and unified all control/table help indicators to consistent `ℹ` badges.

### Fixed
- **NOAA CPC DMI Link (`HTTP 403` Fix)**: Replaced broken directory URL (`/IODMI/`) in Section 2.1 with the direct `HTTP 200` data stream (`.../IODMI/mnth.ersstv6.clim19912020.dmi_current.txt`) and added clickable links for `CCSR/IRI`, `NOAA CPC`, and `JAMSTEC SINTEX-F`.
- **Figure 3.4 In-Memory Raster Caching**: Cached fetched COG rasters in `window._sec32CogTileCache` so narrowing the year slider slices immediately from memory with zero redundant HTTP requests.
- **Global Footer Links**: Wired `KMD`, `KNBS`, `NDMA`, `KALRO`, and `RCMRD` attribution links, pointed `GitHub` to the notebook directory, wired `Report an Issue` to open in-app Review Mode, and pointed `Policy` to `#methods-sec-governance`.

---

## [3.11.0] - 2026-10-19

### Added
- **Build 303103001**: Logged strategic feature request KE-60 (AI-ready backend, web findability/SEO/GEO, and Climate Data Hub unified data package) in playbook/handovers/KE-enso-explorer/ISSUES.md
- **Build 303102902**: Fixed Review Mode Highlight and scrolled screengrab capture (pass scrollX: 0, scrollY: 0 to bypass html2canvas 1.4.1 scrolling="no" iframe offset bug, crop highlight captures around the user selection with 20px context padding, and reset ctx.setTransform before drawing the highlight border)
- **Build 303102901**: Display explicit 3-month RONI observation window and ending month (e.g. `RONI (JAS)` and `[Obs: JAS (Sep) / Aug | Fct: Oct]`) in the sticky outlook bar so the Jul–Sep RONI vintage is not masked by the single-month DMI vintage; logged strategic framing issue KE-59
- **Build 303102803**: Reconciled 3-Part Figure Card Documentation Contract (16 card headers and captions) and 20 prose-vs-code discrepancies across Figures 2.1, 3.1, 3.2, 3.3, and 4.1 (`HANDOVER_2026-10-28`); added `tools/audit_figure_documentation.py` and `tools/apply_figure_documentation_fixes.py`
- **Build 303102802**: Methods monograph hardening: enriched Figure 2.1 (analogue outlook), Figure 3.2 (contingency matrix) and Figure 4.1 (production vs drivers) method cards from the code; corrected Table 2.3 card and Forecast Skill glossary term, which wrongly said zero-skill outlooks are muted and that the live lead-in matches the hindcast; resolved all 54 unresolved controlled terms (8 new glossary entries, 84 total); new tools/audit_methods_monograph.py wired into audit Check 11 (schema, terms, registry sync, glossary parity, leaks, bibliography, chapter freshness, optional DOI resolution)
- **Build 303102801**: Adversarial review remediation for the method-card enrichment: removed dead van2021relative citation (404 DOI), replaced KMSA with KMD in method cards, inventory and registry titles, scrubbed internal decision codes from glossary references, corrected Section 1.2 sub-county prior text to MapSPAM 2020 v1r2 crop area and KPHC 2019 constituency livestock counts, synced figure_registry.json titles and figure numbers with the methods inventory, fixed five scaffold cards to validate against the method-card JSON schema, and replaced the same phantom Climate Dynamics citation on the RONI glossary term with the Environmental Research Letters paper
- **Build 303102701**: Deep scientific enrichment of four core method cards (Figure 3.1 empirical quantiles, Figure 3.1B consecutive sequences, Table 2.3 forecast verification, Figure 1.2 valuation engine) with measured CHIRPS skewness and LOOCV hindcast statistics; monograph compiler now renders equation labels, rationale blocks and per-card references; 11 new controlled glossary terms; decision codes scrubbed from all method cards and chapter intros
- **Build 303102602**: Wire interactive glossary tooltips and link citable methods monograph into notebook header (Phase 4)
- **Build 303102601**: Compile citable methods monograph, companion book PDF, and wire Check 11 living parity gate into CI (Phase 3)
- **Build 3031935**: Establish method card & glossary schemas and scaffold 25 modular method cards plus master terms.yml (Step 2)
- **Build 3031934**: Fix analogue-year selection reading the ENSO/IOD plume by column position (data[2]) - the October issue shifted that column from OND to NDJ; now resolved by season label (target season, then OND). Plume captions compute dynamical/statistical model counts instead of hard-coding 24/14/10
- **Build 3031933**: Driver refresh: October 2026 IRI ENSO plume (27 models, decoded from figure slot 2026/10 after the apex host's TLS cert broke), CPC ENSO-state probabilities (Oct issue), SINTEX-F IOD plume (Sep init); fetch_iri_plume.py manual mode now tolerates a dead Quick Look page and tries both figure slots; update_drivers.py --allow-stale-plume actually continues past a failed IRI step
- **Build 3031932**: KAMIS handover for the notebook developer (HANDOVER_2026-10-23_kamis-notebook-integration.md), decision D65 logged, update-kamis-market-prices skill mirrored into .claude/skills for Antigravity discovery, provenance keymap pointed at market_prices_kamis.parquet.enc, handover README status line
- **Build 3031931**: Initialize structured inventory register for methods monograph and controlled glossary (Step 1)
- **Build 3031930**: Obfuscated delivery for the MoALD KAMIS market-day quotes: kamis_build.py now serves market_prices_kamis.parquet.enc (KEP1 container, AES-256-GCM, keyfile or PBKDF2 password mode) with the plain parquet and key git-ignored, helpers/encryptedParquet.js decrypts in the browser for DuckDBClient (DuckDB-WASM cannot read DuckDB parquet encryption), CI decrypts via the builder or skips without a key; documented in the CDH draft, DATA.md, sidecar, skill and dispatch as a courtesy to MoALD, not access control
- **Build 3031929**: Upstream watch: KAMIS row delegates to kamis_build.py --check; interpreter guard in gate scripts; AGENTS.md data-update map (3 tiers + watch) and scripts/README subsection
- **Build 3031928**: Scope correction for the KAMIS track: data, metadata and update skill only. Withdrew the Figure 4.4 notebook integration from build 3031925 into dispatches/2026-10-23_kamis-fig44-integration.patch (verified, not applied), added the update-kamis-market-prices skill, a kamis_build.py --check upstream-watch probe (banked vs portal newest quote date, exit 2 when NEW), and corrected the KAMIS licence facts (portal asserts Copyright KAMIS, no licence or terms, contact info@kilimo.go.ke)
- **Build 3031927**: Interpreter guard (re-exec under miniforge python when pandas/pyarrow missing) in ci_release_assertions.py, update_drivers.py, check_data_freshness.py, check_upstream_sources.py; upstream watch now filters FEWS vs KAMIS rows in market_prices.parquet and reads KAMIS banked date; docs updated
- **Build 3031926**: Correct the KAMIS licence statement across the CDH draft record, DATA.md, sidecar and dispatch: the portal footer asserts Copyright (c) KAMIS with MoALD contact details (info@kilimo.go.ke) and the About page credits NARIGP; no licence or terms of use are published, so the posture stays display-only pending MoALD terms
- **Build 3031925**: KAMIS market data expansion: new git-full harvester data/KE-enso-explorer/_sources/kamis_build.py pulls MoALD KAMIS live-animal quotes (cattle, sheep, goats, camels; breed, grade, sex, supply volume) via the portal's Excel export with an independent pagination row-count gate (116,575 quotes, 2021-05-24 to 2026-10-23), writes market_prices_kamis.parquet (market-day quotes, dirty rows flagged not dropped) and rebuilds market_prices.parquet as a gated union (27,406 FEWS NET rows preserved by count and fingerprint + 7,800 KAMIS county x market x species monthly wholesale medians); Figure 4.4 commodity picker now offers Cattle, Sheep, Goats and Camels (Live, all grades) with a new Panel C of market-day quotes by grade and sex; notebook-local CDH draft record and provenance entry kenya-market-prices-kamis (alias market_prices_kamis), KAMIS metadata sidecars, DATA.md section 20, and CI assertions guarding the FEWS NET history and the KAMIS union
- **Build 3031924**: Add scripts/check_upstream_sources.py upstream data watch (CHIRPS hub, HDX NDVI, HarvestStat, ASAP, FEWS FDW, KNBS NAPR/Gender/Economic Survey, NDMA index age, KMD CAP + seasonal outlook) with upstream_watch.json snapshot and README entry
- **Build 3031923**: Move Climate Action logo to top navbar alongside Adaptation Atlas and remove duplicate hero logos
- **Build 3031922**: Designate active version as Working Draft & Testing Environment across hero badges, edition switcher, and changelog modal
- **Build 3031921**: Track C Analytical & Data Layers: Enriched `data/KE-enso-explorer/events.json` with 11 structured, verified historical climate events (1982, 1997, 1999, 2005, 2006, 2010, 2015, 2016, 2019, 2020–23, 2023) detailing 4 multi-sector impact dimensions (Agricultural Crops & Seasonal Harvest Balance, Pastoral Rangelands & Livestock Dynamics, Fluvial Flooding & Infrastructure Corridors, Multi-Agency Early Action & Relief Response); wired interactive Ground Impact Chronicles with authoritative attribution to KFSSG, NDMA, and KMD into Section 2 Figure 2.2 / Table 2.1; authored `data/KE-enso-explorer/flood_hotspots.geojson` and `.meta.json` with 12 verified national riverine flood hotspots and upgraded Section 3 Figure 3.5 (Copernicus GFM) with basin metadata, distinct Leaflet hotspot markers, and dynamic county-tailored infrastructure hazard findings. Verified by `tests/test_track_c_layers.mjs`.
- **Build 3031920**: Track B Citation & Metadata Enhancements: Added structured bibliographic metadata fields (authors, year, title, publisher, URL, DOIs, and access date) to `data/KE-enso-explorer/provenance.json` via updated `provenance_build.py`, built dynamic 1-click citation formatter and clipboard engine (`window.copyDatasetCitation` / `window.formatDatasetCitation`), and mounted interactive Copy Citation buttons and styled citation preview bars across Section 1 cards (Table 1.1, Figure 1.1, Section 1.2 Valuation, Figure 1.3 GESI), inside the Provenance Drawer, and across all Section 6 Master Dataset Catalogue cards. Backed by automated Playwright test suite `tests/test_citation_copy_system.mjs`.
- **Build 3031919**: Track A Visual De-Cluttering & Editorial Polish: Upgraded all figure captions across Sections 1–4 to interpretive decision-support guidance, removed duplicate subheadings and redundant footer buttons, and verified deep audit across all 24 cards.
- **Build 3031918**: Fix review mode comment registration when Section 6 provenance drawer is open, add JPEG compression for review note screengrabs to prevent storage quota exhaustion, and support jump-to-dataset in review dashboard
- **Build 3031917**: Fix review composer popover clipping on low highlights with dynamic positioning, viewport clamping, and draggable header
- **Build 3031916**: Add numbered source reference interrogation system [1]-[8] to Section 0 Executive Climate Brief and Anticipatory Action Matrix with interactive Section 6 navigation
- **Build 3031915**: Add Category classification and 4-tier Priority to in-situ Review Mode, integrate version and build into citation strings, and log citable methods/metadata backlog.
- **Build 3031914**: Ensure Highlight Mode automatically captures screengrabs on any save action, and set explicit DM Sans font-family on .enso-section-title.
- **Build 3031913**: Removed duplicate upper partner logos and statement in Section 0 citation box, enlarged and enhanced RCMRD logo contrast, added Alliance logo, updated archive reference to Zenodo, streamlined blue footer layout, and suppressed default Quarto footer.
- **Build 3031912**: Fixed Highlight Mode selection box positioning (position: fixed instead of position: absolute) and high-contrast dashed outline so the drag rectangle is visible at any scroll depth and stays visible while composing a note.
- **Build 3031911**: Fixed Review Mode toggle so turning off Review Mode hides the bottom-right review action buttons even when saved notes exist in localStorage or ?review=true was in the initial URL.
- **Build 3031910**: Made Review Mode partner-generic ('Partner Review' instead of 'RCMRD Partner Review'), added '+ Select Section to Comment' and '+ Highlight Region' buttons directly inside the Review Notes Dashboard toolbar, and logged the 2026-10-20 review backlog in playbook/handovers/KE-enso-explorer/REVIEW_BACKLOG_2026-10-20.md.
- **Build 3031909**: Unified feedback into a single Review Notes Dashboard system by removing duplicate per-figure feedback links from plotFooter and adding a dedicated Review Mode toggle button directly below Plot Controls on the right-hand sidebar.
- **Build 3031908**: Fixed in-situ feedback localStorage persistence by invoking loadFeedbackNotes() on startup, before saving notes, and on opening the Review Notes Drawer; auto-show floating Notes badge whenever saved notes exist.
- **Build 3031907**: Promoted deep live-DOM audit (test_deep_notebook_audit.mjs) to gating test, suppressed anonymous OJS cell-8 expression outputs, and synchronized skill definitions.
- **Build 3031906**: Deep cross-tab & live DOM consistency remediation: unified countyRainClim object lookup across Section 0 Executive Brief and Section 3 Countywide Baseline card (fixing fallback 133/185 mm and unweighted 243/203 mm discrepancies), updated remaining CHIRPS v2.0 strings to CHIRPS v3, capped Figure 3.4 COG raster grid upper year at 2025 to eliminate 2026 404 console errors, added unified single methodology foldouts to Section 2 cards (#section-mam-teleconnection, Table 2.2, Table 2.3, Table 2.1B), and purged decorative emojis and legacy KMSA/ticket tokens from release.json changelog modal entries.
- **Build 3031905**: Consolidated design and execution ruleset, unified single methodology fold per card, provenance key resolution, and full notebook consistency remediation (Decision D64).
- **Interactive Agricultural & Pastoral Economic Valuation Engine (Section 1.2)**: Participatory monetization of official county production balances and livestock census headcounts with customizable prices, offtake rates, currency toggles, and constituency disaggregation.
- **Stock-Flow Decoupling Architecture**: Formally decouples standing herd capital stock (live animal asset wealth at risk from multi-season droughts) from annual production flow ("valued commodities": commercial offtake turnover, milk yields, crop harvests, and official livestock products).
- **Comprehensive Species Scope & Camel Integration**: Reintegrates camels (283k head in Marsabit representing $108M standing capital and $49M annual flow) alongside cattle, goats, sheep, donkeys, pigs, and poultry.
- **Audited Lactation & Offtake Parameters**: Zone-specific lactation coefficients (arid 55 L/head/yr, semi-arid 100 L/head/yr, highland dairy 800 L/head/yr) and offtake rates parameterized against NDMA county bulletins, KNBS NAPR agricultural balances, and empirical rangeland audits.
- **High-Grade Dairy Share Sensitivity Control**: Interactive sensitivity input for high-grade dairy cow quality share ($s \in [0.05, 0.95]$, default 0.323), allowing county livestock officers to adjust local herd demographics.
- **Constrained Dasymetric Constituency Disaggregation**: Spatial allocation across all 290 IEBC parliamentary constituencies using FAO GLW4, RCMRD rangeland grazing suitability, and CropGRIDS physical areas, strictly preserving county sum identities ($\sum \text{Constituency} \equiv \text{County Total}$).
- **Beta Data Governance Compliance**: Displays mandatory Beta Review Edition disclaimer banner, omits bulk CSV downloads, and enforces zero open-access release pending formal NDMA licensing (Decision D63).

### Changed
- **Figure 4.3 Temporal Aggregations & Pasture AOC (build 3031904)**: Added interactive temporal aggregation view toggle to Figure 4.3 (`Continuous Dekadal`, `Agro-Pastoral Year Oct–Sep AOC`, `OND Short Rains`, `JF Dry Season`, `MAM Long Rains`, `JJAS Dry Season`), defining the agro-pastoral cycle starting in October to align with pastoral transhumance and Section 4.1's bimodal production cycle. Staggered historical drought event labels to eliminate visual collisions between the 2020–2022 Triple Dip and 2023–2024 El Niño Flush, integrated an aligned Ocean Phase Strip under both continuous and aggregated views, and added the standard folded methodology details block.
- **Figure 4.2B Crop Outcome Encoding & Driver Alignment (build 3031904)**: Clarified HarvestStat seasonal crop bar colors by encoding realized harvest performance relative to the era median (green $\ge 110\%$ bumper surplus, blue $90–109\%$ typical harvest, crimson $< 90\%$ acute deficit) with era median baseline rules and an explicit outcome legend. Fixed horizontal alignment between crop bar panels and the planting-season climate driver strip (`marginLeft: 62`, `width: plotW`), adding an ENSO phase teleconnection lane.
- **Figure Footers & Information Architecture (build 3031904)**: Restructured `.enso-figure-footer-actions` into a clean right-aligned vertical stack (`Download PNG`, `Feedback`, and `Data sources & methods ↓`), expanding horizontal space for Figure Notes to prevent squashing and excess whitespace. Eliminated duplicate inline methodology foldouts in favor of single authoritative in-card `<details class="enso-more-details">` blocks.
- **Section 4.1 Resilience & Query Hardening (build 3031903)**: Encapsulated KNBS crop, livestock, and product DuckDB queries in defensive `try/catch` handlers with automatic schema fallbacks (supporting parquets with or without the `suspect` column), hardened `prodAll` and `prodNatlAll` array ingestion to prevent cross-sector Promise rejection cascades, filtered `(no data)` from initial commodity default picks, and integrated multi-sector automated browser assertions across Crops, Livestock, and Products.
- **KNBS NAPR & AFA Source Parquet Ingestion**: Integrated corrected KNBS NAPR county production, livestock headcounts, livestock products, and AFA rice tables, filtering unverified 2021 milk/meat records.
- **Housekeeping, Rule Alignment & Test Hardening (build 3031902)**: Saved the comprehensive scientific design system to `docs/style_guide_scientific_web_apps.md`, resolved branch and PR contradictions in `CLAUDE.md`, dynamicized CI release assertions and regression test suites against semver bumps and preview ports, eliminated emoji artifacts in developer scripts and `CLAUDE.md`, and added local backup paths to `.gitignore`.

---

## [3.10.0] - 2026-10-15

### Added
- **Audience Reading Mode Switcher**: Added an instant, zero-latency toggle (`Operational` vs `Technical`) in the sticky navigation shell, backed by CSS attribute selectors (`[data-audience-mode]`) and `localStorage` persistence.
- **Dual-Audience Phrasing**:
  - **Section 0 (User Guide)**: Operational planning descriptions paired with coupled equatorial ocean-atmosphere mode diagnostics.
  - **3-Step Workflow**: Action-oriented steps vs. formal methodological diagnostic protocol.
  - **Ocean Patterns Reference**: Plain-language weather drivers vs. Walker circulation dynamics, DMI zonal gradients, and Western North Pacific monsoon dynamics.
  - **Section 2 / Figure 2.1**: Empirical tercile probability bar, 4 hindcast metric tiles (RPSS, LOOCV Hit Rate, Upper Tercile BSS, Severe False Alarm Rate), and 4-tile explanation matrix with full mathematical formulations and operational committee rules.
  - **Sections 1–4 Headers**: Dual-audience introductory summaries across County Context, Seasonal Outlook, Climate Evidence, and Sector Vulnerability.
- **Standardized Figure & Table Accordions**: Standardized all 17 details foldout `<summary>` tags to dual-mode headers (`Data Sources & Planning Guidance` vs `Data Provenance, Methodology & Limitations`).
- **Bidirectional Section 5 Sync**: Linked the global reading mode switcher with Section 5 Science track (`Policy & Planning` vs `Physical Dynamics`).

### Changed
- **Tone Alignment**: Harmonized platform diction with CGIAR / Global Methane Hub Cattle GHG Uncertainty style guidelines, emphasizing epistemic humility, deterministic procedural verbs, and dignified operational framing.

### Removed
- **Emoji Purge**: Completely purged 100% of decorative emojis across all 26,000+ lines of code, HTML templates, and titles.

---

## [3.9.0] - 2026-10-08

### Added
- Comprehensive remediation of V3.8.11 review across all 27 reviewer comments.
- County Climatological & Hazard Baseline card in Section 3.
- Collision-avoidance dynamic offsets for Figure 3.1 Normal Mean and Wetter horizontal lines.
- Halo-ring analogue highlighting in Figure 3.3 driver scatter plot.
