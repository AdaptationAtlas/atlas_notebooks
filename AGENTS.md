# Agent Guidelines & Consolidated Workflow Rules

This file defines mandatory project-level conventions, design/scientific standards, and operating procedures for AI agents working in this repository (reconciled through Decision D64).

---

## 1. Automatic Version & Build Bumping Rule

### Core Directive
With **every update** made to the platform or codebase—whether modifying code, markup, styles, prose copy, datasets, or configurations—the agent MUST update either the **build number** (for minor changes) or the **version number** (for major/feature changes) before concluding the turn or marking work complete.

Never require the user to explicitly prompt for a version or build bump. Use `python3 tools/bump_version_build.py` (see `.agents/skills/ke-enso-release-and-bump/SKILL.md`) to synchronize all 6 points deterministically.

### Decision Matrix

| Change Scope | Type of Bump | Action | Format / Rule |
| :--- | :--- | :--- | :--- |
| **Minor Updates** | Build Bump | Increment `build` number | `303MMDDNN` (`NN` increments on same day, resets to `01` on new date). `version` stays constant. Update `lastUpdated` in `release.json`. |
| **Major / Feature Updates** | Version Bump | Increment Semver `version` | Increment `vX.Y.Z` (`Y` for major feature/section additions; `X` for platform-wide redesigns). Reset `build` to `303MMDD01`. Update `releaseDate` and `lastUpdated`. |

- **Minor changes include**: Bug fixes, CSS/styling refinements, copy edits, typo fixes, accessibility enhancements, test updates, minor component adjustments.
- **Major changes include**: New interactive sections, new analytical figures/tools, new datasets/data models, audience reading mode additions, institutional tone overhauls, breaking changes.

### Mandatory 6-Point Synchronization Checklist
Every bump MUST update all 6 points simultaneously:
1. `data/KE-enso-explorer/release.json`: Top-level `"version"`, `"versionDisplay"`, `"build"`, `"lastUpdated"`, and `"availableVersions"` active entry.
2. `notebooks/KE-enso-explorer/notebook_v3.qmd`: `#heroVersionBadge`, `#heroBuildBadge`, and `#versionSwitcher` options.
3. `notebooks/KE-enso-explorer/notebook_v3.qmd`: Section 0 citation line (`Version X.Y.Z (build 303MMDDNN)`).
4. `notebooks/KE-enso-explorer/notebook_v3.qmd`: Section 6.1 methodology badge (`Release vX.Y.Z • CDH Schema v0.3.0`).
5. `notebooks/KE-enso-explorer/notebook_v3.qmd`: Section 6 pipeline specification line, footer colophon, and OJS fallback metadata block.
6. `CHANGELOG.md`: Keep a Changelog entry (`[X.Y.Z] - YYYY-MM-DD` for new releases, or bullet point with build number for minor updates).

---

## 2. Design System vs. Data Visualization Semantic Palettes (D41, D43, D64)

Maintain strict separation between **UI Chrome & Editorial Tokens** and **Data Visualization Semantic Encoding Palettes**:

### 2.1 UI Chrome & Editorial Tokens (`docs/style_guide_scientific_web_apps.md`)
- **Canvas & Surfaces**: Warm parchment canvas (`#F7F5F0`), elevated card white (`#FFFFFF`), muted warm stone (`#EFECE6`), subtle borders (`#E2DFD7`).
- **Brand & Interactive Accent**: Deep forest green (`#2D6A4F` primary / `#1B4332` hover / `#E8F5E9` tint).
- **Text Hierarchy**: Deep charcoal (`#1A1A1A`), slate grey secondary (`#4A4A4A`), muted stone captions (`#6B6B6B`).
- **Callout Semantics**: Warning/limitation amber (`#FFF8E1` fill / `#FF6F00` border), error/alert red (`#FDF0F0` fill / `#C1121F` border).
- **Typography Architecture**: `DM Sans` (UI controls, headings, narrative prose) paired with `JetBrains Mono` (numerical KPIs, tabular cells, thresholds, equations, and badges with `font-variant-numeric: tabular-nums`).

### 2.2 Data Visualization Semantic Encoding Palettes (`PALETTE` in `notebook_v3.qmd`)
- **Ocean Phase Telemetry (RONI, ONI, DMI, Western-V)**:
  - Warm Phase (`El Niño`, `+IOD`, `WV High`): Crimson Red (`#dc2626` / `#ef4444`)
  - Cool Phase (`La Niña`, `−IOD`, `WV Low`): Ocean Blue (`#2563eb` / `#0284c7`)
  - Neutral Phase: Cool Slate (`#94a3b8` / `#cbd5e1`)
- **Precipitation Terciles & Quantiles (Section 2 & Section 3)**:
  - Wetter than normal ($>P_{67}$ / $>P_{90}$): Sky / Deep Blue (`#0284c7` / `#0369a1`)
  - Near-normal ($P_{33}\text{--}P_{67}$): Neutral Slate (`#64748b` / `#94a3b8`)
  - Drier than normal ($\le P_{33}$ / $\le P_{10}$): Amber Orange / Crimson (`#ea580c` / `#dc2626`)
- **Agricultural Yield & Pasture Performance (Section 4)**:
  - Surplus / Bumper ($\ge 110\%$ of trend or positive NDVI anomaly): Emerald Green (`#16a34a`)
  - Typical ($90\text{--}109\%$ of trend): Sky Blue (`#0284c7`)
  - Shortfall / Deficit ($<90\%$ of trend or negative NDVI anomaly): Crimson Red (`#dc2626`)

---

## 3. Scientific, Statistical & Editorial Rigor (D1, D40, D43, D44, D53, D56)

- **Empirical Rainfall Quantiles vs. Standardized Anomalies (D43 & D53)**:
  - East African seasonal rainfall is positively skewed. Always partition rainfall regimes in Section 2 (`sec4TercileView`) and Section 3 (`rainPanel`, `sec23Data`) using **non-parametric empirical quantiles ($P_{33}, P_{67}$, and extreme deciles $P_{10}, P_{90}$)** over the **1991–2020 WMO normal baseline**—never Gaussian $\pm 0.43\sigma$ or $\pm 1.5\sigma$ in mm space.
  - Standardized $z$-scores ($\pm 0.5\sigma$) are used only for ocean driver indices (`RONI`, `DMI`) and for consecutive-season sequence classification in Figure 3.1B (where OND and MAM are standardized independently against their own 1991–2020 seasonal mean and standard deviation per D53).
- **Canonical Institutional Naming (D40)**:
  - Always use **`Kenya Meteorological Department (KMD)`** in all user-facing prose, cards, footers, and tables. Never use `KMSA` in user-facing text.
- **Epistemic Humility & Dual-Audience Tone**:
  - Frame outlooks probabilistically using empirical historical frequencies and LOOCV skill metrics (`RPSS`, modal hit rate). Explicitly state that **Long Rains (MAM)** exhibit low/negative Pacific ENSO skill (`RPSS <= 0`) compared to **Short Rains (OND)**.
- **Zero Decorative Emojis**:
  - Strictly zero decorative emojis (`📌`, `ℹ️`, `⚠️`, `🌧️`, `📊`, etc.) in any user-facing HTML, OJS templates, dispatches, or documentation.
- **Zero Leaked Internal Ticket or Decision Codes (D40 Workstream B)**:
  - Never expose internal tracking codes (`D22`–`D64`, `KE-01`–`KE-99`, `V2-75`, `ENSO-V3-xxx`, `WP-xx`) in user-facing HTML, captions, banners, or methodology folds.

---

## 4. Card Architecture & Unified Methodology Fold Contract (D27, D57, D64)

- **Single Methodology Foldout per Card (D64)**:
  - Every `.enso-figure-card` in Sections 1–4 MUST have **at most one** collapsible methodology element: `<details class="enso-more-details plot-caption-details">` at the bottom of the card.
  - Never render a separate `<details class="plot-caption-details"><summary>About this plot...</summary>` stacked above `<details class="enso-more-details">`. Instead, `plotFooter` injects `opts.about` as a `.plot-about-summary-banner` at the top of the card's single `<details class="enso-more-details">` body.
- **Standardized Footer Action Stack & Zero Header Clutter**:
  - Card headers (`.enso-figure-header`) contain only the figure title/purpose on the left and view/mode toggles on the right. Never place redundant `.provenance-link-btn` (`Data & Methodology`) buttons in `.enso-figure-header`.
  - `plotFooter` renders the caption on the left (`.enso-figure-footer-note`) and a compact right-aligned action container (`.enso-figure-footer-actions`) containing `Download`. The card's single `<details class="enso-more-details">` sits directly below the footer without redundant "Data sources & methods ↓" toggles. Never render per-figure feedback hyperlinks inside `plotFooter`; all reviewer feedback uses the single unified Review Notes Dashboard (toggled via the right-hand `Review Mode` handle under `Plot Controls`).
- **Verified Provenance Drawer Keys**:
  - Every `openMethodDrawer('<key>')` button inside `<details class="enso-more-details">` must reference a valid key in `data/KE-enso-explorer/provenance.json` and `helpers/provenanceDrawer.js`.

---

## 5. Standing Architectural Decisions & Rule Locks

- **Bill & Melinda Gates Foundation Visual Logo Prohibition (D58)**: Under NO circumstances may the Gates Foundation visual logo (`gates-foundation-logo.svg`, PNG, or any visual mark) appear anywhere on the platform. Text-only attribution is permitted where legally required.
- **Year Range Bar Slider Rule Lock (D59)**: All year range filters across the entire notebook MUST use the dual-handle bar slider component (`dualRangeSlider([min, max], ...)`). Never use two separate number input boxes for year filtering.
- **Dynamic Parquet Refresh & Semantic Span Classes (D60)**: Data-derived temporal coverage ranges in static HTML must be wrapped in reactive semantic span classes (`.sec3-chirps-span`, `.fig31b-seq-span`, `.fig35-gfm-span`, `.fig41-hs-span`, `.hs-county-era-span`, `.fig43-coverage-txt`, `.prices-year-span`, `.tot-pairs-txt`, `.tot-years-txt`, `.xbt-year-span`, `.fig46-rw-span`, `.napr-year-span`) so upstream parquet updates propagate with zero manual edits.
- **Lazy Tab Query Loading (D61)**: Gate all non-Section 0 `DuckDBClient.of(...)` instances and subcounty parquets (including `valSubcountyWeights`) behind `isTabVisited(tabId)` so initial page load only requests datasets needed for Section 0.
- **NDMA 4-Tier Copyright Posture & Valuation Engine Beta Governance (D62, D63)**:
  - Section 1.2 economic valuation assets must carry the Beta Review Edition disclaimer banner, must NOT be uploaded to open-access S3 or CDH, and must NOT provide bulk CSV download buttons pending formal NDMA licensing.
- **Partner Review Deployment Discipline (D29)**: STRICT RULE: Zero push and zero PR to `origin` (`AdaptationAtlas/atlas_notebooks`). Review editions deploy solely to Pete Steward's personal GitHub Pages repo (`peetmate/ke-enso-explorer`).

---

## 6. OJS, Observable Plot & DuckDB-WASM Engineering Rules

- **Single Reactive Declaration per `{ojs}` Cell**: Keep reactive variables in separate `{ojs}` cells so Observable's topological dataflow graph resolves dependencies cleanly without circularity.
- **DuckDB Seasonal Chronology (D42)**: Always sort 3-month rolling seasons via explicit `CASE season WHEN 'DJF' THEN 1 ... WHEN 'NDJ' THEN 12 END` rather than alphabetical string sorting.
- **Right-Margin Label Clearance**: Any Observable Plot with right-side threshold annotations (e.g., `rainPanel` in Figure 3.1, Figure 4.1 bimodal plot) must allocate sufficient `marginRight` ($\ge 148\text{px}$ when quantile/mm labels are shown) and set `style: { overflow: "visible" }` so labels never clip.
- **Driver Strip Alignment**: When stacking a main time-series panel above an ocean driver phase strip (`Figure 3.1`, `Figure 4.2B`, `Figure 4.3`), both plots must share identical `width`, `marginLeft`, `marginRight`, and x-axis scale type/domain (`Plot.barX` / `Plot.rectX` with `[t1, t2]` for continuous date axes; `x: "year"` ordinal band for discrete annual bars).

---

## 7. Workspace Skills & Mandatory Verification Gate

### Available Project Skills (`.agents/skills/`)
- `ke-enso-audit-and-consistency`: Runs `python3 tools/audit_notebook_consistency.py` and `node tests/test_deep_notebook_audit.mjs` to check all 10 architectural, editorial, provenance, and live-DOM consistency rules across `notebook_v3.qmd`.
- `ke-enso-release-and-bump`: Runs `python3 tools/bump_version_build.py` to synchronize version/build numbers across all 6 mandatory targets and runs the release test gate.
- `verifier-quarto-notebook`: Drives headless Playwright browser checks against the rendered `_site/` HTML across tabs and county switches.
- `update-climate-drivers`: Refreshes NOAA CPC RONI/ONI/DMI, JAMSTEC SINTEX-F, and Columbia IRI plume parquets/bundles (`scripts/update_drivers.py` + `scripts/check_data_freshness.py`).
- `extract-knbs-napr`, `extract-knbs-gender-sheets`, `harvest-ndma-bulletins`: Upstream data extraction pipelines for KNBS and NDMA sources.
- `update-kamis-market-prices`: Refreshes MoALD KAMIS live-animal quotes (`_sources/kamis_build.py`) into `market_prices_kamis.parquet` and the KAMIS monthly-median rows of `market_prices.parquet` with the FEWS NET history fingerprint-gated; `kamis_build.py --check` is the upstream-watch probe.

### Data Update Map (three tiers, one watch)
- **Tier 1 — scheduled drivers (Section 2):** `python3 scripts/update_drivers.py` (NOAA CPC RONI/SOI/DMI/Niño 3.4, SINTEX-F + IRI plumes, CPC ENSO-state probabilities) with its strict SLA gate `scripts/check_data_freshness.py`. The GitHub cron in `.github/workflows/update_drivers.yml` only fires on `main`; on this branch run it by hand on the 10th and 23rd.
- **Tier 2 — refreshable fetchers:** `_sources/kmd_cap_extract.py` (KMD CAP RSS), `_sources/ndma_index_build.py` (NDMA KnowledgeWeb index), `_sources/kamis_build.py` (KAMIS quotes), `_sources/harveststat_build.py` (GitHub release); derived rebuilds `enso_outlook_build.py` / `enso_hindcast_skill_build.py`; metadata regen `meta_build.py` / `provenance_build.py`.
- **Tier 3 — per-edition extractions:** KNBS NAPR / gender sheets (skills above), `parse_ndvi.py`, `parse_seasonal_calendar.py`, `parse_xbt.py`, `parse_exposure.py`, `afa_rice_build.py`, and everything under `_sources/valuation_evidence/` (Beta-gated, D62/D63).
- **Upstream watch:** `python3 scripts/check_upstream_sources.py` is the read-only "is anything new?" probe across tiers 2–3 (CHIRPS hub, HDX NDVI, HarvestStat, ASAP, FEWS FDW, KNBS NAPR/Gender/Economic Survey, NDMA index age, KMD CAP + seasonal outlook pages, KAMIS). It writes `_sources/upstream_watch.json` only when results change and exits 2 when a source is `NEW`; each `NEW` row names the script or skill to run. `unreachable` is never evidence of freshness.

### Mandatory Verification Sequence Before Ending Any Turn
1. Run static consistency audit: `python3 tools/audit_notebook_consistency.py`
2. Compile notebook: `quarto render notebooks/KE-enso-explorer/notebook_v3.qmd`
3. Run CI & Playwright verification suites:
   - `python3 tools/ci_release_assertions.py` (needs pandas/pyarrow; the script re-execs under miniforge python if `python3` lacks them)
   - `node tests/test_section12_valuation_engine.mjs`
   - `node tests/test_crosstab_integrity.mjs`
   - `node tests/test_v390_remediations.mjs`
   - `node tests/test_deep_notebook_audit.mjs`
4. Confirm all exit codes are `0` and rendered output displays synchronized version and build numbers.
