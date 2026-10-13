# CLAUDE.md — ENSO Explorer (Kenya) notebook

Directory-scoped instructions for `notebooks/KE-enso-explorer/`. Loads when working here; does not
affect the rest of the atlas_notebooks repo. Keep under ~200 lines.

## What this is
An AAA Atlas story-notebook: how ENSO (El Niño / La Niña), the Indian Ocean Dipole and the Western-V
drive Kenya's rains, harvests, food security and (pastoralist) conflict — at county resolution.
Audience: Kenya county/national policymakers (non-coders). Standalone notebook: branch
`notebooks/KE-enso-explorer-dev` (off `develop`); PRs target `develop`, never `main`.
(NOT part of climateRationale — do not base on / merge into `notebooks/climateRationale-dev`.)

## Two stores (important)
- **Here (git, the deliverable):** notebook `notebook.qmd`; data `../../data/KE-enso-explorer/*.parquet`
  + `nbText.json`; durable record = `../../playbook/handovers/KE-enso-explorer/` (handover + dispatches).
- **D409 OneDrive (the validated data pipeline + all provenance, NOT in git):**
  `…/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/`.
  Catalog `_master/DATA_CATALOG.md`; QA method `METHODOLOGY_extraction_QA.md`; browser-verified
  standalone reference `notebook/index.qmd` (source of truth for block logic); brief
  `DESIGN_BRIEF_enso_explorer.md`. Python: `/Users/pstewarda/miniforge3/bin/python3`.

## Read first (durable record — the branch's "memory")
@../../playbook/handovers/KE-enso-explorer/README.md
@../../playbook/handovers/KE-enso-explorer/dispatches/2026-07-09_next-session-vscode.md

## Build / preview / verify
- Preview (from repo root): `quarto preview notebooks/KE-enso-explorer/notebook.qmd --no-browser --no-watch-inputs --port 4333`
- Render one file: `quarto render notebooks/KE-enso-explorer/notebook.qmd`  (slow; project post-render minifies)
- **Verify in a real browser** (OJS/DuckDB run client-side — render success ≠ works):
  `Skill verify` → repo skill `.claude/skills/verifier-quarto-notebook` (playwright vs `_site` HTML).
- ✅ **Boot blocker RESOLVED (2026-07-15):** root cause was `FileAttachment(...).parquet()` — that
  method does not exist in Quarto's OJS stdlib; parquet MUST be read via `DuckDBClient`. (The
  "boot signal" theory was wrong: `_include.html` just hides error callouts until the count hits 0
  or decreases+stabilises; persistent errors = spinner till the 60 s cap.) See
  `dispatches/2026-07-15_boot-blocker-fixed.md`.

## AAA conventions (from docs/nb_guidelines.qmd + climateRationale)
- Text in `nbText.json`, resolved via `_lang({en,fr})`; include `{{< include /components/_lang.qmd >}}`.
- Headings = question form, as ojs `_lang` vars with `{#id}`; H1 sections, H2 chart titles, H3 insights.
- Data: parquet via `DuckDBClient` (or `FileAttachment(...).parquet()`); small/precomputed → JSON.
- Reuse helpers — don't reinvent: `atlasTOC` (/helpers/toc.ojs), `enhancedMultiSelect`,
  `chartDownloadMenu`, `cleanAdminInput_SQL` (/helpers/data.js), `atlasHero` (uiComponents).
- County boundaries: shared `/data/shared/atlas_gaul24_a1_africa_simple-vlowres.topojson`
  (GAUL24 codes = our `gaul1_code`).
- Every figure: a download button. Fixed heights ≤800px, width ≤1000px. Colors: yellowGreen(good)/orangeRed(bad).
- Powering/data cells go in an Appendix at the bottom (out of the narrative).

## Framing rules (must hold — earned via review; do not regress)
- **ENSO leads** (the signal policymakers act on). IOD is coupled to ENSO in OND; **Western-V is a
  partly-independent control on MAM** (Niño3.4↔WNP r≈0.08) — NOT an ENSO conduit.
- **Detrend** production/rainfall before relating to the (stationary) driver anomalies.
- **Per-crop sourcing:** staples maize/wheat → FAOStat; cash crops → KNBS (national partner).
- Block 3 is **national** (no long county production series yet); its relationship is weak/non-sig —
  label it, show live r/n/p, don't imply a signal that isn't there.
- Climate-conflict "+drought-lag" is **suggestive only** (permutation p=0.052) — never a headline figure.

## Honesty / provenance (project's #1 risk = AI hallucination)
- No numeric value is produced by the LLM reading + typing it — deterministic parsers only, with
  dual-engine / additivity / cross-edition / consensus gates. See `METHODOLOGY_extraction_QA.md`.
- **KNBS NAPR is now comprehensively mined** (2026-07-22): 31 crops, 13 livestock species, 11
  products, both editions, all gated; `data/KE-enso-explorer/_sources/` (engine `napr_extract.py`,
  builders `napr_build*.py`, `napr_audit_ledger.csv`); reuse via the `extract-knbs-napr` skill.
  **Blank ≠ zero** — a missing county-year is a KNBS admin gap, never imputed 0.
- **Section 2 telemetry (D28):** refresh ONLY via `python3 scripts/update_drivers.py` (drivers → SINTEX →
  IRI plume → CPC probabilities → `check_data_freshness.py` gate). Never type a driver value, season/year
  anchor, issue month or member count into the notebook — read them from the bundles (`current.seasons`,
  `seasonYears`, `metadata.issueLabel`) / `currentState`. Niño 3.4 = CPC ERSSTv6 (`detrend.nino34`); IRI
  plume = decoded figure SVG; both feeds documented in the `update-climate-drivers` skill. "August" in
  early October is upstream cadence, not staleness — the validator's SLAs say when it IS stale.
- Branch management: `playbook/handovers/KE-enso-explorer/` — `README.md` (status), `ISSUES.md`
  (backlog), `DECISIONS.md` (settled calls), `dispatches/` (chronological). Update these as you work.
- Don't overclaim status. Remaining honest gaps: county crop series still short for Block 3 (uses
  national FAOStat); GESI county column not yet dual-engine-gated; climate-conflict exploratory.
- **Institutional boundary disclaimer (D29, KE-44):** NEVER claim direct institutional collaboration with
  KMD, KNBS, or NDMA. The platform utilizes their published empirical data under open access mandates / public bulletins.
  RCMRD is the active regional partner for review.
- **Partner review deployment discipline (D29):** STRICT RULE: **No push, no PR** to `origin` (`AdaptationAtlas/atlas_notebooks`).
  Review editions deploy solely to Pete Steward's personal GitHub Pages repo (`peetmate/ke-enso-explorer`).
  Live review edition: `https://peetmate.github.io/ke-enso-explorer/`.
- **In-situ review feedback system (D29, KE-43):** Incorporates the `cleaned-review` pattern. Reviewers have
  zero friction (no login, no department field), in-situ anchored comments, drag-to-highlight bounding boxes,
  client-side `html2canvas` screengrabs in `localStorage`, and 1-click bundled export via
  `📦 Download Report (with images)` (standalone HTML report with all Base64 images embedded inline),
  `📧 Email to Pete` (`p.steward@cgiar.org`), and `🗜️ Export ZIP` (`JSZip`).
- **NEVER PUT THE GATES LOGO (D58):** STRICT MANDATE FROM PETE STEWARD. Under NO circumstances should
  the Bill & Melinda Gates Foundation logo (`gates-foundation-logo.svg`, PNG, or any visual emblem) be
  mounted or rendered anywhere on the platform (header, hero, partner grid, cards, or footer). Philanthropic/grant
  support may only be acknowledged in plain text attribution where legally required, but NEVER with a visual logo.
- **Year Range Bar Slider (D59, Rule Lock):** All year range filters across the entire notebook MUST use the
  dual-handle bar slider (`dualRangeSlider([min, max], ...)`) with min/max draggable handles, range badge, and
  snap reset. NEVER use two separate number input boxes for year selection anywhere in the application.

## Working rhythm
Commit on `dev/KE-enso-explorer` (factual subject + why-body; end with
`Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`) → write/append a dispatch in the playbook →
verify against the running app → amend + verification appendix if a claim doesn't hold →
cross-reference dispatch ↔ commit SHA. Don't push to `main`; PRs → `develop`.
