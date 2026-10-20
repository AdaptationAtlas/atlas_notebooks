# CLAUDE.md — ENSO Explorer (Kenya) notebook (`notebook_v3.qmd`)

Directory-scoped instructions for `notebooks/KE-enso-explorer/`. Loads when working here; does not
affect the rest of the `atlas_notebooks` repo. Keep under ~200 lines.

## What this is
An AAA Atlas story-notebook (`notebook_v3.qmd`, v3.11.0): how ENSO (El Niño / La Niña via NOAA CPC RONI),
the Indian Ocean Dipole (DMI), and the Western-V gradient drive Kenya's rains, harvests, pastoral rangelands,
flood exposure, and humanitarian operations — at county and subcounty/constituency resolution across all 47 counties.
Audience: Kenya county/national policymakers (operational planners) alongside climatologists and researchers.
Working branch: `dev/KE-enso-explorer` (worktree `atlas_nb-KE-enso`).
STRICT RULE (D29): **No push, no PR** to `origin` (`AdaptationAtlas/atlas_notebooks`). Review editions deploy solely to Pete Steward's personal GitHub Pages repo (`peetmate/ke-enso-explorer`).

## Two stores (important)
- **Here (git, the deliverable):** active production notebook `notebook_v3.qmd` (legacy archives: `notebook.qmd`, `notebook_v2.qmd`);
  data `../../data/KE-enso-explorer/*.parquet` + `release.json` + `provenance.json`; durable record = `../../playbook/handovers/KE-enso-explorer/` (handover + decisions + dispatches).
- **D409 OneDrive (the validated data pipeline + all provenance, NOT in git):**
  `…/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/`.
  Catalog `_master/DATA_CATALOG.md`; QA method `METHODOLOGY_extraction_QA.md`. Python: `/Users/pstewarda/miniforge3/bin/python3`.

## Read first (durable record — the branch's "memory")
@../../AGENTS.md
@../../.agents/rules/ke_enso_design_and_execution.md
@../../.agents/rules/version_and_build_bumping.md
@../../docs/style_guide_scientific_web_apps.md
@../../playbook/handovers/KE-enso-explorer/README.md
@../../playbook/handovers/KE-enso-explorer/DECISIONS.md

## Build / preview / verify
- Preview (from repo root): `quarto preview notebooks/KE-enso-explorer/notebook_v3.qmd --no-browser --no-watch-inputs --port 4333`
- Render one file: `quarto render notebooks/KE-enso-explorer/notebook_v3.qmd`
- **Verify before completion** (per `AGENTS.md` Rule 7):
  1. `python3 tools/audit_notebook_consistency.py`
  2. `python3 tools/ci_release_assertions.py`
  3. `node tests/test_section12_valuation_engine.mjs`
  4. `node tests/test_crosstab_integrity.mjs`
  5. `node tests/test_v390_remediations.mjs`
- **Parquet loading rule:** Quarto's OJS stdlib does not have `FileAttachment(...).parquet()`. All parquet datasets MUST be read via `DuckDBClient.of({...})` and gated on `isTabVisited(tabId)` for non-Section 0 datasets (Decision D61).

## Design, Card & Palette Conventions (Decision D64)
- **7-Tab Architecture (`notebook_v3.qmd`):**
  - `Section 0`: County Brief (`tab-brief`)
  - `Section 1`: County Baseline (`tab-profile`: §1.1 Production Balances, §1.2 Interactive Economic Valuation Engine, §1.3 GESI)
  - `Section 2`: Seasonal Outlook (`tab-outlook`: Fig 2.1 Analogue Explorer & LOOCV Skill, Fig 2.2 Driver Plumes)
  - `Section 3`: Past Rains & Hazards (`tab-climate`: Fig 3.1/3.1B Rainfall & Sequences, Fig 3.2/3.3 Driver Teleconnections, Fig 3.4 WRSI, Fig 3.5 GFM SAR Floods, Table 3.1 Hazard Summary)
  - `Section 4`: Impacts (`tab-impacts`: Subtab 1 Crops & Livestock [Fig 4.1, 4.2, 4.2B], Subtab 2 Rangeland & Markets [Fig 4.3, 4.4, 4.4B], Subtab 3 Flood Exposure [Fig 4.5], Subtab 4 Humanitarian Chronology [Fig 4.6])
  - `Section 5`: How It Works (`tab-science`)
  - `Section 6`: Sources & Methods (`tab-methods`)
- **UI Chrome vs Data Visualization Semantic Palettes:**
  - *UI Chrome*: Warm parchment `#F7F5F0`, forest green `#2D6A4F` / `#1B4332`, slate `#6B6B6B`, charcoal `#1A1A1A`, semantic amber `#FFF8E1`, error red `#C1121F`. Fonts: `DM Sans` + `JetBrains Mono`. Zero decorative emojis.
  - *Data Viz Palettes*: Ocean Phase = Red `#dc2626` (El Niño/+IOD/WV High), Blue `#2563eb`/`#0284c7` (La Niña/−IOD/WV Low); Rainfall Quantiles = Blue `#0284c7` (Wetter $>P_{67}$), Slate `#64748b` (Near-normal), Orange/Crimson `#ea580c`/`#dc2626` (Drier $\le P_{33}$); Crop/Pasture Performance = Green `#16a34a` (Bumper $\ge 110\%$), Blue `#0284c7` (Typical $90\text{--}109\%$), Red `#dc2626` (Shortfall $<90\%$).
- **Unified Single Methodology Fold per Card (D64):**
  - Every `.enso-figure-card` in Sections 1–4 has **at most one** collapsible `<details class="enso-more-details plot-caption-details">` at the bottom of the card. `plotFooter` injects `opts.about` as a `.plot-about-summary-banner` inside that single foldout. Never place duplicate `<details>` bars or `.provenance-link-btn` buttons in `.enso-figure-header`.
- **Canonical Institutional Naming (D40):** Always write `Kenya Meteorological Department (KMD)` in user-facing prose; never write `KMSA`.
- **Zero Leaked Ticket/Decision Codes:** Never render internal codes (`D22`–`D64`, `KE-xx`, `V2-xx`) in user-facing HTML.

## Framing & Scientific Rules (do not regress)
- **ENSO leads** (via NOAA CPC Relative ONI `RONI` removing global tropical mean warming). IOD (`DMI`) is coupled to ENSO in OND; **Western-V is a partly-independent control on MAM** (`Niño3.4↔WNP r≈0.08`) — NOT an ENSO conduit.
- **Empirical Quantiles for Rainfall (D43):** Partition seasonal rainfall using non-parametric empirical quantiles ($P_{33}, P_{67}, P_{10}, P_{90}$) over the **1991–2020 WMO normal baseline**—never Gaussian $\pm 0.43\sigma$ or $\pm 1.5\sigma$ in mm space.
- **Independent Seasonal Standardization for Sequences (D53):** In Figure 3.1B, standardize OND and MAM rainfall independently against each season's own 1991–2020 mean and standard deviation ($\mu_s, \sigma_s$).
- **Per-Section Crop & Livestock Sourcing:**
  - *Section 1.1 & Section 4.1/4.2*: County-level **HarvestStat Africa** (`1981–present`, with 2002–2014 MoALD reporting gap) + **KNBS NAPR** audited county balances (`2019–2024` across 31 crops, 13 livestock species, 11 products). **Blank ≠ zero** (missing county-year is an administrative reporting gap, never imputed 0).
  - *Section 1.2 Valuation Engine (D63)*: Decouples standing livestock asset capital stock from annual production flow across 47 counties and 290 IEBC constituencies, reintegrating camels and zone-specific lactation/offtake coefficients.

## Standing Governance & Rule Locks
- **Section 2 Telemetry Refresh (D28):** Refresh ONLY via `python3 scripts/update_drivers.py` (`update-climate-drivers` skill). Never hardcode driver values, season/year anchors, or member counts.
- **Dynamic Parquet Refresh (D60):** Wrap data-derived year spans in semantic span classes (`.sec3-chirps-span`, `.napr-year-span`, `.hs-county-era-span`, `.fig35-gfm-span`, etc.).
- **NEVER PUT THE GATES LOGO (D58):** Zero Gates Foundation visual logos anywhere on the platform.
- **Year Range Bar Slider (D59):** Always use `dualRangeSlider([min, max], ...)`; never use two separate number input boxes.
- **Beta Data Governance for Valuation Engine (D62, D63):** Section 1.2 carries the mandatory Beta Review Edition disclaimer banner, zero open-access S3/CDH upload, and zero bulk CSV downloads pending formal NDMA licensing.

## Working rhythm
Run `python3 tools/bump_version_build.py` → run `python3 tools/audit_notebook_consistency.py` → `quarto render` → run automated test suites → commit on `dev/KE-enso-explorer` → deploy to `peetmate/ke-enso-explorer` (`origin main`). Never push or open PRs to `AdaptationAtlas/atlas_notebooks`.
