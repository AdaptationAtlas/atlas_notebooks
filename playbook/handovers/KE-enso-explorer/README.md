# Handover — `dev/KE-enso-explorer`

**Notebook:** ENSO Explorer (Kenya) (`notebooks/KE-enso-explorer/notebook_v3.qmd`) — how El Niño/La Niña (RONI), the Indian Ocean Dipole (DMI), and the Western-V gradient drive Kenya's rains, harvests, pastoral rangelands, flood exposure, and humanitarian operations at county and constituency resolution.

**Audience:** Kenya county & national policymakers (operational planners) alongside climatologists and researchers.

**Branch:** `dev/KE-enso-explorer` (worktree `atlas_nb-KE-enso`).
**Strict Deployment Rule (D29):** Zero push and zero PR to `origin` (`AdaptationAtlas/atlas_notebooks`). Review editions deploy solely to Pete Steward's personal GitHub Pages repo (`peetmate/ke-enso-explorer`).

## Current Status — v3.11.0 Review Edition (2026-10-19)
- **Live Review Edition:** [https://peetmate.github.io/ke-enso-explorer/](https://peetmate.github.io/ke-enso-explorer/)
- **Consolidated Design, Scientific & Execution Ruleset + Unified Card Methodology Fold (D64, build 3031905):**
  - Reconciled all design, statistical, data, and execution rules across `AGENTS.md`, `.agents/rules/`, `CLAUDE.md`, `DECISIONS.md`, and `DATA.md`.
  - Unified card methodology foldouts: eliminated the duplicate `<details class="plot-caption-details"><summary>About this plot...</summary>` accordion that previously stacked above `<details class="enso-more-details">`. Every `.enso-figure-card` across Sections 1–4 now renders **at most one** `<details class="enso-more-details plot-caption-details">` foldout, with `plotFooter` injecting `opts.about` as a `.plot-about-summary-banner` at the top of the foldout body.
  - Added missing `<details class="enso-more-details">` blocks to **Table 3.1** and **Figure 4.2**, removed redundant header `.provenance-link-btn` buttons from Section 4 cards, and added `'reliefweb'` dataset resolution to `provenance.json` and `helpers/provenanceDrawer.js`.
  - Built automated enforcement tooling (`tools/audit_notebook_consistency.py` and `tools/bump_version_build.py`) and synchronized all 7 project skills across `.agents/skills/` and `.claude/skills/`.
- **Section 1.2 Agricultural & Pastoral Economic Valuation Engine (D63, v3.11.0):**
  - Formally decouples standing livestock asset capital stock from annual production flow ("valued commodities": commercial offtake turnover, milk yields, crop harvests, and official livestock products) across all 47 counties and 290 IEBC parliamentary constituencies.
  - Reintegrates camels (283k head in Marsabit representing \$108M standing capital and \$49M annual flow) and exposes interactive user sensitivity overrides (prices, offtake rates, high-grade dairy cow share $s \in [0.05, 0.95]$, KES/USD currency toggle).
  - Enforces Beta Data Governance (D62/D63): mandatory Beta Review Edition disclaimer banner, zero open-access S3/CDH upload, and zero bulk CSV download buttons pending formal NDMA licensing.
- **Section 4 Visual Enhancements (Builds 3031903–3031904):**
  - **Figure 4.3**: Added `Area Over Curve (AOC)` cumulative vegetation productivity view across the Oct–Sep Agro-Pastoral Year (`OND → JF → MAM → JJAS`) alongside seasonal anomaly bars and synchronized continuous/blocked Ocean Phase strips; staggered 2020–2022 vs 2023–2024 crisis annotation callouts to prevent overlap.
  - **Figure 4.2B**: Added explicit 3-tier Crop Yield Performance legend (`Bumper ≥110%`, `Typical 90–109%`, `Shortfall <90%`) and aligned the stacked Ocean Driver Phase strip with the ordinal year bars.
  - **Figure Footers**: Stacked `Download`, `Report issue`, and `Data sources & methods ↓` into a compact right-hand column (`.plot-footer-actions`) so figure captions receive full horizontal reading width.
- **Lazy Tab Query Loading (D61, KE-48 Tier 3):**
  - Gated all non-Section 0 `DuckDBClient.of(...)` instances and `valSubcountyWeights` behind `isTabVisited(tabId)`, reducing initial parquet network requests by >75% on initial page load.
- **Dynamic Parquet Refresh Architecture (D60, KE-52):**
  - 12 reactive DOM span families (`.sec3-chirps-span`, `.fig31b-seq-span`, `.fig35-gfm-span`, `.fig41-hs-span`, `.hs-county-era-span`, `.fig43-coverage-txt`, `.prices-year-span`, `.tot-pairs-txt`, `.tot-years-txt`, `.xbt-year-span`, `.fig46-rw-span`, `.napr-year-span`) and live `MIN(year)`/`MAX(year)` slider bounds ensure upstream parquet updates propagate with zero manual code edits.
- **Empirical Hindcast Skill & LOOCV Verification (D56, KE-48):**
  - 45-year Leave-One-Out Cross-Validation protocol across 48 counties (`enso_hindcast_skill.parquet`); interactive verification panel in Section 2 Figure 2.1 (RPSS, Modal Accuracy, BSS, FAR, 3x3 confusion matrix) and Section 0 Executive Brief KPI card.
- **Consecutive-Season Sequence View, Figure 3.1B (D53, KE-51):**
  - 2-cell domino strip per year for `OND(Y−1) → MAM(Y)` compounding drought runs using independent seasonal standardization ($\mu_{\text{OND}}, \sigma_{\text{OND}}$ and $\mu_{\text{MAM}}, \sigma_{\text{MAM}}$ over 1991–2020).
- **Standing Rule Locks:**
  - **D58**: Strict prohibition on Gates Foundation visual logos anywhere on the platform.
  - **D59**: Mandatory `dualRangeSlider([min, max], ...)` for all year range controls; zero separate number input boxes.

## Validated Data & Provenance Architecture
- **Driver Indices & Plumes (D28, D31, D42, D45):** Refreshed via `python3 scripts/update_drivers.py` and verified by `scripts/check_data_freshness.py` (30 checks). Uses NOAA CPC Relative ONI (`RONI`), ERSSTv6 Niño 3.4, DMI, JAMSTEC SINTEX-F, and Columbia CCSR/IRI multi-model plumes with state-space relaxation ($\tau = 6\text{ mo}$).
- **KNBS NAPR & HarvestStat Africa:** Both KNBS NAPR editions (`2023-24` + `2024-25`) deterministically extracted (`31 crops`, `13 livestock species`, `11 products`, `2019–2024`) and paired with HarvestStat Africa (`1981–present`, with documented `2002–2014` reporting gap). **Blank ≠ zero** (D6).
- **GESI County Gender Data Sheets:** 47 KNBS County Gender Data Sheets deterministically extracted (`_sources/gesi_extract.py`, `gesi_v2.parquet`, 35 served series / 24 codes).
- **MoALD KAMIS live-animal prices (KE-50, 2026-10-23):** cattle, sheep, goats and camels with breed, grade, sex and supply volume harvested from `kamis.kilimo.go.ke` (`_sources/kamis_build.py`, git-full, portal-total gated); 7,800 county × market × species monthly wholesale medians appended to `market_prices.parquet` with the 27,406 FEWS NET rows fingerprint-gated; the 116,575 market-day quotes served only as an AES-GCM container (`market_prices_kamis.parquet.enc`, obfuscation as a courtesy to MoALD, not access control). **Not yet wired into Figure 4.4**: see `HANDOVER_2026-10-23_kamis-notebook-integration.md`. Refresh: skill `update-kamis-market-prices`.
- **NDMA Bulletin Index & Valuation Evidence (D30, D62, D63):** 3,513 NDMA county drought bulletins indexed (`ndma_bulletin_index.parquet`); valuation parameters governed under the 4-tier NDMA copyright posture (`D62`).

## Branch Management & Verification
- `README.md` — current status + architecture (this file).
- `DECISIONS.md` — settled decisions `D1` through `D64`.
- `REVIEW_BACKLOG_2026-10-20.md` — logged in-situ review notes from 2026-10-20 (completed Review Mode improvements + 3 open follow-up items on under-figure clutter, repetitive sub-headings, and interpretive figure captions).
- `ISSUES.md` — issue tracker and remediation log.
- `dispatches/` — chronological session dispatches.
- **Mandatory Verification Suite:**
  1. `python3 tools/audit_notebook_consistency.py`
  2. `quarto render notebooks/KE-enso-explorer/notebook_v3.qmd`
  3. `python3 tools/ci_release_assertions.py`
  4. `node tests/test_section12_valuation_engine.mjs`
  5. `node tests/test_crosstab_integrity.mjs`
  6. `node tests/test_v390_remediations.mjs`
