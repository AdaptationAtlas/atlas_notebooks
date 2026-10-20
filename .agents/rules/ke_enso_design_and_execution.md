---
name: ke-enso-design-and-execution
description: Consolidated design system, semantic palettes, card methodology architecture, scientific standards, and OJS/DuckDB engineering rules for the Kenya ENSO Explorer (Decision D64).
trigger: always_on
always_on: true
---

# Rule: Kenya ENSO Explorer Design, Scientific & Execution Standards (D64)

## 1. UI Chrome vs. Data Visualization Semantic Palettes
- **UI Chrome & Editorial Surfaces** (`docs/style_guide_scientific_web_apps.md`):
  - Canvas: Warm parchment (`#F7F5F0`), elevated card white (`#FFFFFF`), warm stone (`#EFECE6`), subtle hairline borders (`#E2DFD7`).
  - Brand Accent: Deep forest green (`#2D6A4F` primary / `#1B4332` hover / `#E8F5E9` soft fill).
  - Typography: `DM Sans` for UI controls, headers, and narrative copy; `JetBrains Mono` (`tabular-nums`) for all numbers, codes, equations, thresholds, and tabular metrics.
- **Data Visualization Semantic Encoding Palettes** (`PALETTE` in `notebook_v3.qmd`):
  - **Ocean Phase Telemetry (RONI, ONI, DMI, Western-V)**: Warm Red (`#dc2626`) = El Niño / +IOD / Western-V High; Cool Blue (`#2563eb` / `#0284c7`) = La Niña / −IOD / Western-V Low; Slate (`#94a3b8` / `#cbd5e1`) = Neutral.
  - **Precipitation Terciles & Quantiles (Section 2 & 3)**: Deep/Sky Blue (`#0284c7` / `#0369a1`) = Wetter than normal ($>P_{67}$); Slate (`#64748b`) = Near-normal ($P_{33}\text{--}P_{67}$); Orange/Crimson (`#ea580c` / `#dc2626`) = Drier than normal ($\le P_{33}$).
  - **Agricultural Yield & Vegetation Performance (Section 4)**: Emerald Green (`#16a34a`) = Bumper / Surplus ($\ge 110\%$); Sky Blue (`#0284c7`) = Typical ($90\text{--}109\%$); Crimson Red (`#dc2626`) = Shortfall ($<90\%$).

## 2. Unified Single Methodology Fold per Card (D27, D57, D64)
- Every `.enso-figure-card` in Sections 1–4 MUST have **at most one** collapsible `<details>` methodology block (`<details class="enso-more-details plot-caption-details">`) at the bottom of the card.
- Never render a separate `<details class="plot-caption-details"><summary>About this plot...</summary>` stacked above `<details class="enso-more-details">`. `plotFooter` injects `opts.about` as a `.plot-about-summary-banner` at the top of the card's single `<details class="enso-more-details">` body.
- Never place redundant `.provenance-link-btn` (`Data & Methodology`) buttons inside `.enso-figure-header`.
- Every `openMethodDrawer('<key>')` button must reference a key registered in `data/KE-enso-explorer/provenance.json` and `helpers/provenanceDrawer.js`.

## 3. Scientific, Institutional & Editorial Integrity
- **Empirical Quantiles for Rainfall (D43)**: Partition rainfall regimes using non-parametric empirical quantiles ($P_{33}, P_{67}, P_{10}, P_{90}$) over the **1991–2020 WMO normal baseline**—never Gaussian $\pm 0.43\sigma$ or $\pm 1.5\sigma$ in mm space.
- **Independent Seasonal Standardization for Sequences (D53)**: In Figure 3.1B, standardize OND and MAM rainfall independently against each season's own 1991–2020 mean and standard deviation ($\mu_s, \sigma_s$).
- **Canonical Institutional Name (D40)**: Always write `Kenya Meteorological Department (KMD)` in user-facing text; never write `KMSA`.
- **Zero Decorative Emojis & Zero Leaked Ticket IDs**: Strictly zero emojis and zero internal tracking codes (`D22`–`D64`, `KE-xx`, `V2-xx`, `WP-xx`) in user-facing HTML.

## 4. Standing Rule Locks (D29, D58–D63)
- **D58**: Zero Gates Foundation visual logos anywhere on the platform.
- **D59**: Use `dualRangeSlider([min, max], ...)` for all year range controls; never use two number input boxes.
- **D60**: Wrap data-derived year ranges in static HTML with semantic span classes (`.sec3-chirps-span`, `.napr-year-span`, `.hs-county-era-span`, `.fig35-gfm-span`, etc.).
- **D61**: Gate all non-Section 0 `DuckDBClient.of(...)` tables and subcounty weights (`valSubcountyWeights`) behind `isTabVisited(tabId)`.
- **D62 & D63**: Section 1.2 valuation assets must display the Beta Review Edition disclaimer banner, must NOT be uploaded to S3/CDH, and must NOT expose bulk CSV downloads pending NDMA licensing.
- **D29**: Zero push and zero PR to `origin` (`AdaptationAtlas/atlas_notebooks`).
