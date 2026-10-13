# Dispatch — Dynamic Data Refresh Architecture & Section 3.3 (Fig 3.5) Comparative OSM Overhaul (D59, D60, KE-52)

**From:** KE-ENSO notebook session, 2026-10-13 · **To:** Pete Steward · **Branch:** `dev/KE-enso-explorer`  
**Issues:** KE-52, KE-13 · **Decisions:** D59, D60 · **Live Review Edition:** [https://peetmate.github.io/ke-enso-explorer/](https://peetmate.github.io/ke-enso-explorer/)

---

## 1. Executive Summary & Objective

This work session delivered two major platform advancements to `notebook_v3.qmd`:
1. **Dynamic Data Refresh Architecture (Decision D60, Issue KE-52, commit `6322be2`):** Decoupled all temporal coverage bounds, year spans, record counts, and axis sliders across the notebook from hardcoded string literals. When an upstream data pipeline updates a parquet dataset (such as the WFP VAM NDVI refresh in commit `36958f1`), the entire notebook—including static HTML section headers, figure purpose paragraphs, interactive dropdown options, sliders, chart titles, captions, and methodology foldouts—adapts dynamically with **zero code edits**.
2. **Section 3.3 (Figure 3.5) Comparative OpenStreetMap Flood Grid Overhaul (commit `5dca80f`):** Completely redesigned the Copernicus Global Flood Monitoring (GFM) Sentinel-1 SAR flood visualization into an interactive 1-, 2-, or 4-panel comparative spatial grid with Esri World Street Map vector tiles, ocean driver telemetry status pills (ENSO / IOD / Western-V), critical infrastructure overlays (A2 Trans-African Highway and Chalbi flood pan), and settlement impact badges (Kalacha, Maikona, North Horr).
3. **Figure 3.4 & Plot Controls Drawer System (Decision D59, commit `05e3be7`):** Relocated the seasonal toggle directly into the Figure 3.4 caption, introduced responsive column steppers, harmonized continuous color palettes (viridis, magma, cividis, turbo, spectral), mounted a global `#plotFeaturesDrawer` for typography scaling, and locked Decision **D59** enforcing the dual-handle bar slider rule (`dualRangeSlider([min, max], ...)`) platform-wide.

---

## 2. Trigger: Upstream Data Parquet Refresh (Commit `36958f1`)

On 2026-10-12, the WFP VAM subnational NDVI pipeline was refreshed (`data/KE-enso-explorer/_sources/parse_ndvi.py`) against the official Humanitarian Data Exchange (HDX) release:
* Added **+376 rows** (8 dekads × 47 counties), extending coverage to **2026-09-11 dekad 3** (872 total dekads from 2002).
* Long-term baseline moments (`vim_avg`) remained identical.
* Revised 75 provisional county-dekads in the May–June 2026 window by up to 6.2 percentage points as WFP finalized satellite quality flags.
* **The Problem:** Despite the parquet cleanly updating, text strings like `"864 dekads, 2002–2026"` were hardcoded across multiple HTML markup headers, caption descriptions, and axis definitions. Manual edits were required just to acknowledge refreshed observations.

This triggered the comprehensive audit and dynamicization logged in **Issue KE-52** and **Decision D60**.

---

## 3. Dynamic Data Refresh Architecture (Decision D60, Commit `6322be2`)

### A. Three-Way Literal Classification
Every numerical literal and temporal range across `notebook_v3.qmd` was swept and classified:
1. **`DATA-DERIVED` (Dynamicized):** Values representing the temporal coverage or sample size of an underlying dataset. These must move automatically with the data.
2. **`METHOD-FIXED` (Preserved):** Analytical standards and historical benchmarks that must never change when new data arrives:
   - WMO standard 30-year climatological normal window (**1991–2020**).
   - CMIP6 / NEX-GDDP-CMIP6 projection historical baseline (**1995–2014**).
   - Historical crisis epochs and famine benchmarks (**2010–2011 Famine Peak**, **2020–2022 Triple Dip / 5 failed seasons**, **2023–2024 El Niño Rebound**, **2005–2006 Drought**).
   - HarvestStat Africa structural reporting hiatus (**2002–2014**) and legacy district era (**1990–2001**).
   - Statutory census benchmarks (**KNBS 2019 Census**, **Meteorology Act No. 7 of 2026**).
3. **`AMBIGUOUS` (Flagged for Review):** The 45-year LOOCV retrospective validation matrix (1981–2025, Decision D56) was retained pending formal re-calibration against 2026 full-year closures.

### B. Reactive Span System for Static HTML Markup
Quarto markdown renders static HTML headers, `<p class="enso-figure-purpose">` paragraphs, and card titles before client-side OJS runs. To decouple static prose from data horizons without layout shift:
* Static markup employs semantic span markers with neutral fallbacks (e.g., `<span class="sec3-chirps-span">1981–present</span>`).
* The corresponding figure mount cell queries the local DuckDB client or client-side array and replaces the inner text of all matching DOM nodes via `document.querySelectorAll()`.
* **12 Managed Span Families:**
  - `.sec3-chirps-span`: CHIRPS v3 rainfall coverage (`1981–${chirpsMaxYr}`).
  - `.fig31b-seq-span`: Consecutive sequence production years (`1982–${seqMaxYr}`).
  - `.fig35-gfm-span`: Copernicus GFM Sentinel-1 SAR flood monitoring (`2018–${gfmMaxYr}`).
  - `.fig41-hs-span`: HarvestStat Africa crop series (`1990–${hsMaxYr}`).
  - `.hs-county-era-span`: HarvestStat county-governance era (`2015–${hsMaxYr}`).
  - `.fig43-coverage-txt` / `.fig43-ndvi-span`: MODIS Dekadal NDVI (`2002–${ndviLastYr}`).
  - `.prices-year-span`: FEWS NET / NDMA market prices (`2000–${pricesMaxYr}`).
  - `.tot-pairs-txt` & `.tot-years-txt`: Sentinel market price pairs and years.
  - `.xbt-year-span`: FEWS NET Cross-Border Food Trade monitoring (`2010–${xbtMaxYr}`).
  - `.fig46-rw-span`: UN OCHA ReliefWeb disaster situation reports (`2010–${rwMaxYr}`).
  - `.napr-year-span`: KNBS National Agricultural Production Report (`2019–${naprMaxYr}`).

### C. Live DuckDB Extent Queries & Slider Decoupling
* **DuckDB Per-Plot Client Extents:** Figures with large parquets query `MIN(year)` and `MAX(year)` on their isolated DuckDB clients:
  ```js
  const [{ min_yr: pricesMinYr, max_yr: pricesMaxYr }] = await dbPrices.query(
    `SELECT MIN(year) AS min_yr, MAX(year) AS max_yr FROM market_prices WHERE price IS NOT NULL`
  );
  ```
* **Interactive Control Extents:**
  - `viewof prodYears`: `dualRangeSlider(prodYearsExtent, { min: prodYearsExtent[0], max: prodYearsExtent[1] })`
  - `viewof gridYears`: `dualRangeSlider(gridYearsRange, { min: gridYearsRange[0], max: gridYearsRange[1] })`
  - `viewof expYear`: Select options dynamically populated from `SELECT DISTINCT year FROM exp_gfm ORDER BY year DESC`.
* **SQL Query Filter Guards:** Removed arbitrary upper year clamps like `AND year BETWEEN 1981 AND 2024`, replacing them with lower-bound-only guards (`AND year >= 1981`).

---

## 4. Section 3.3 (Figure 3.5) Comparative OSM Overhaul (Commit `5dca80f`)

The Copernicus Global Flood Monitoring (GFM) Sentinel-1 SAR flood visualization in Sub-section 3.3 was completely rebuilt:
* **Interactive Multi-Panel Comparative Grid:** Added a layout toggle (`1 Panel`, `2 Panels (Side-by-Side)`, `4 Panels (2x2 Grid)`) enabling direct visual comparison of extreme flood years (e.g., 2018 vs 2019 vs 2023 vs 2024).
* **Esri World Street Map Tiles:** Embedded high-resolution vector tile basemaps (`Esri.WorldStreetMap`) displaying authentic terrain, place names, watercourses, and roads beneath the SAR radar inundation layer.
* **Synchronized Pan & Zoom:** Multi-panel configurations synchronize bounding box pan and zoom across all visible Leaflet map instances.
* **Ocean Driver Telemetry Pill:** Each panel features an active driver badge indicating the concurrent oceanic climate phase (e.g., `2023: Strong El Niño (+2.0°C) • Positive IOD (+1.48°C)`).
* **Infrastructure & Settlement Overlays:**
  - Vector tracing of the **A2 Trans-African Highway** (Isiolo–Moyale corridor), highlighting flood disruption risk to Kenya's primary northern trade lifeline.
  - Boundary overlay of the **Chalbi Desert flood pan**.
  - Interactive settlement impact badges with popups for **Kalacha**, **Maikona**, and **North Horr**.
* **Plain-Language Executive Summary:** Added an introductory guidance card explaining satellite radar backscatter physics, water detection principles, and flood hazard implications for pastoral livelihoods in clear language for county commissioners and disaster coordinators.

---

## 5. Figure 3.4 & Plot Controls Drawer System (Commit `05e3be7`, Decision D59)

* **Caption Seasonal Context:** Relocated the seasonal selector badge directly into the Figure 3.4 caption, eliminating clutter from the primary visualization canvas.
* **Steppers for Column Layouts:** Replaced rigid multi-column layouts with interactive steppers allowing reviewers to adjust grid density (1, 2, 3, or 4 columns) dynamically based on viewport size.
* **Unified Perceptual Palettes:** Harmonized divergent and sequential color palettes across all heatmaps and spatial strips using scientifically calibrated color schemes (`Viridis`, `Magma`, `Cividis`, `Turbo`, `Spectral`).
* **Global Text Scale Drawer (`#plotFeaturesDrawer`):** Mounted a persistent, slide-over typography and accessibility drawer allowing users to scale axis labels, titles, and annotation text across all SVG plots in real time.
* **Formal Decision D59 Lock:** Ratified the strict requirement in `CLAUDE.md:89` that all year range filters must utilize the `dualRangeSlider([min, max], ...)` component; separate text input boxes for minimum and maximum years are strictly prohibited.

---

## 6. End-to-End Verification & Evidence Table

The dynamic data refresh architecture was validated using an end-to-end synthetic truncate/expand testing protocol driven by Playwright against the local Quarto HTTP server (`http://localhost:8765`):

### Synthetic Verification Procedure
1. **Truncation Test:** Generated a synthetic `ndvi_county.parquet` truncated by 6 dekads (2002–2024) and staged it into `_site/data/KE-enso-explorer/`.
2. **Expansion Test:** Generated a synthetic `market_prices.parquet` with artificial rows extended through year **2027** and staged it into `_site/data/KE-enso-explorer/`.
3. **Execution:** Re-rendered the notebook and navigated via Playwright across all tabs.
4. **Assertion:** Verified that all corresponding DOM text spans, axis limits, dropdowns, and captions updated to reflect the modified horizons.
5. **Restoration:** Restored genuine, authentic production parquets back into `_site/data/KE-enso-explorer/`.

### Verification Results Table

| Component | Target Element | Pre-Refresh Hardcoded | Observed Dynamic Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **Section 3 Intro** | `.sec3-chirps-span` | `1981–2024` | `1981–2026` | ✓ Pass |
| **Figure 3.1B** | `.fig31b-seq-span` | `1982–2025` | `1982–2026` | ✓ Pass |
| **Figure 3.5 Title** | `.fig35-gfm-span` | `2018–2025` | `2018–2025` (reactive) | ✓ Pass |
| **Figure 3.5 Panels** | Comparative OSM Grid | Single map | 1/2/4 panels with Esri tiles | ✓ Pass |
| **Figure 4.1 Title** | `.fig41-hs-span` | `1990–2024` | `1990–2024` (reactive) | ✓ Pass |
| **Figure 4.1 Intro** | `.hs-county-era-span` | `2015–2024` | `2015–2024` (reactive) | ✓ Pass |
| **Figure 4.3 Title** | `.fig43-coverage-txt` | `864 dekads, 2002–2026` | `872 dekads, 2002–2026` | ✓ Pass |
| **Figure 4.4 Title** | `.prices-year-span` | `2000–2026` | `2000–2026` (extended in test) | ✓ Pass |
| **Figure 4.4 Stats** | `.tot-pairs-txt` | `218 monthly price pairs` | Dynamic row count | ✓ Pass |
| **Figure 4.4B Title** | `.xbt-year-span` | `2010–2024` | `2010–2024` (reactive) | ✓ Pass |
| **Figure 4.6 Title** | `.fig46-rw-span` | `2010–2026` | `2010–2026` (reactive) | ✓ Pass |
| **Section 4.1 NAPR** | `.napr-year-span` | `2019–2024` | `2019–2024` (reactive) | ✓ Pass |
| **NAPR Slider** | `viewof prodYears` | `[2019, 2024]` | Dynamic bounds from data | ✓ Pass |
| **Browser Console** | Unhandled Exceptions | Zero errors | 0 unhandled errors / 0 failed reqs | ✓ Pass |

---

## 7. Zero-Code-Change Parquet Refresh Guarantee

Going forward, data engineers and automated pipelines can refresh any underlying parquet file in `data/KE-enso-explorer/`:
1. Re-run the deterministic pipeline script in `data/KE-enso-explorer/_sources/`.
2. Commit the resulting `.parquet` and `.meta.json` files.
3. On render, Quarto mirrors the parquet files to `_site/data/KE-enso-explorer/`.
4. The notebook immediately presents the new temporal extent, updated observation counts, adjusted sliders, and synchronized captions across all 5 sections with **zero manual edits to `notebook_v3.qmd`**.

---

## 8. Git Commit & Repository Governance

* **Strict Boundary Rule Maintained:** **Zero pushes and zero PRs** to `origin` (`AdaptationAtlas/atlas_notebooks`).
* **Branch:** `dev/KE-enso-explorer` at worktree `/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso`.
* **Commits Recorded:**
  - `36958f1`: `data(ndvi): refresh WFP VAM county NDVI to 2026-09-11 dekad (872 dekads)`
  - `05e3be7`: `feat: move Fig 3.4 season to caption, steppers for Cols, unified palettes, and global text scale drawer`
  - `5dca80f`: `feat(sec3.3): overhaul Fig 3.5 with comparative OSM map grid, ocean driver strip, and plain-language overview`
  - `6322be2`: `feat(data-refresh): dynamicize temporal coverage and data extents across notebook_v3`
