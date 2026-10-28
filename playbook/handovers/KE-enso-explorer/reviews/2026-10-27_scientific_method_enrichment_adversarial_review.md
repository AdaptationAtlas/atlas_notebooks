# Adversarial Scientific & Engineering Review: Core Method Cards Enrichment
**Target Working Tree:** `/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso` (`dev/KE-enso-explorer`, build `303102701`)  
**Originating Dispatch:** `playbook/handovers/KE-enso-explorer/DISPATCH_SCIENTIFIC_METHOD_ENRICHMENT_2026-10-26.md`  
**Date:** 2026-10-27  
**Scope:** Uncommitted working tree (40 modified files)  
**Overall Verdict:** **SHIP WITH FIXES**

---

## 1. Executive Summary & Verification Highlights

A rigorous adversarial audit of the uncommitted working tree confirms that the **scientific foundations, mathematical formulations, and empirical baselines of the four core method cards are verified and accurate against the codebase and underlying data**:

1. **Figure 1.2 (`fig_1_2.yml`, Subnational Agricultural Capital Valuation):**
   - The capital share ($0.75$), camel herd ratios (Marsabit $1.39$, Isiolo $0.99$, total $1.17$), annual offtake rates, dairy/non-dairy milk coefficients ($800$, $100$, $55$, $180$ L/head), and 2021 fixed conversion rate ($109.65$ KES/USD) match `data/KE-enso-explorer/economic_valuation_prices.json` and `build_valuation_matrix.R` exactly.
   - The mass-preserving dasymetric subcounty weighting logic, fallback shares ($12\%$ for crops, $<1\%$ for livestock), and sum-to-identity constraints ($10^{-12}$) are verified in `economic_valuation_subcounty_weights.parquet`.

2. **Figure 3.1 (`fig_2_1.yml`, Precipitation Climatology & Empirical Quantiles):**
   - Non-parametric empirical quantile formulation (Hyndman-Fan Type 7 over 1991–2020 WMO baseline) matches client-side OJS (`rainPanel` / `d3.quantile`) and data processing pipelines.
   - All empirical statistics quoted in the card are confirmed against `chirps_county.parquet`: OND sample skewness has median $+1.23$ (IQR $0.95\text{--}1.65$, $33$ counties $>1.0$, Mandera $+2.30$); MAM skewness has median $+0.82$. Gaussian threshold displacement ($+15.7\%$) and misclassification shares ($36.7\%$ dry, $23.3\%$ wet) match the data exactly. Lognormal theoretical quantiles for $\text{CV}=0.5$ ($0.73\mu$, $1.10\mu$, $0.49\mu$) are mathematically exact.

3. **Figure 3.1B (`fig_2_1b.yml`, Consecutive Sequences & Multi-Season Drought Persistence):**
   - Independent seasonal standardization of OND and MAM against their respective 1991–2020 seasonal means and sample standard deviations ($N-1$ denominator) matches `sequenceCalculations` in `notebook_v3.qmd:19460-19625`.
   - Production year pairing ($\text{OND}_{Y-1} + \text{MAM}_Y$), sequence reset conditions, and HarvestStat yield shortfall in double-failure years match the data and execution code.

4. **Table 2.3 (`table_2_3.yml`, Forecast Verification & LOOCV Skill Assessment):**
   - 45-year LOOCV hindcast mechanics, Euclidean distance weights, $k \in \{5, 8\}$ ensemble sizing, RPS formulation ($K-1=2$ cumulative terms), equal-odds climatological reference, fractional tie crediting, and Heidke Skill Score match `enso_hindcast_skill_build.py` and `notebook_v3.qmd:15568`.
   - Quoted empirical metrics match `enso_hindcast_skill.parquet`: OND Projected Season $k=8$ has mean RPSS $+0.02$, 25 of 47 counties positive, mean hit rate $43.2\%$, mean HSS $+0.15$; MAM has negative mean RPSS ($-0.10$ to $-0.22$) across all criteria with $\le 2$ counties positive.

5. **Build & Automated Verification Suite:**
   - 6-point version synchronization verified at `v3.11.0` / build `303102701` (zero occurrences of stale build `303102603`).
   - `tools/audit_notebook_consistency.py` passes 11/11 consistency gates.
   - `tools/ci_release_assertions.py` passes all DOI and data assertions.
   - All three Playwright suites (`test_section12_valuation_engine.mjs`, `test_v390_remediations.mjs`, `test_deep_notebook_audit.mjs`) pass with 0 runtime errors.
   - Methods monograph compiles cleanly to HTML via Quarto.

---

## 2. Actionable Findings & Fixes Required Before Release

The following findings represent genuine discrepancies that require straightforward remediation:

### A. Critical: Dead Citation in Bibliography
`docs/methods/references.bib:35-43`: **CRITICAL**: Phantom citation with 404 dead DOI in `references.bib`.
- **Problem:** Lines 35–43 define `@article{van2021relative, title={Relative SST indices for ENSO}, journal={Climate Dynamics}, volume={56}, pages={3601--3614}, doi={10.1007/s00382-021-05680-4}}`. This DOI does not exist (`HTTP 404: Not Found` on doi.org, Crossref, and Springer). The authentic paper is already correctly registered at line 122 of `references.bib` as `vanoldenborgh2021defining` (*Environmental Research Letters*, DOI: `10.1088/1748-9326/abe9ed`).
- **Fix:** Delete the dead entry (lines 35–43) from `docs/methods/references.bib`.

---

### B. Major: Canonical Institutional Naming (`KMSA` Violation)
`docs/methods/cards/table_2_2.yml:10`, `docs/methods/cards/box_2_0.yml:12`, `docs/methods/chapters/02_climate_teleconnections_and_forecasts.qmd:18, 214`, `docs/methods/inventory/figures_inventory.json:503, 609`: **MAJOR**: Prohibited acronym `KMSA` used in method cards and monograph chapters.
- **Problem:** Standing project rule D40 mandates using `Kenya Meteorological Department (KMD)` exclusively in all user-facing prose, titles, cards, and tables. `table_2_2.yml` line 10 uses `title: Official KMSA Seasonal Sectoral Advisory Matrix` and `box_2_0.yml` line 12 uses `title: KMD / KMSA ClimWeb CAP Weather Advisories`.
- **Fix:** Replace `KMSA` with `KMD` or `Kenya Meteorological Department (KMD)` in these 4 files and regenerate Chapter 2.

---

### C. Major: Leaked Internal Decision Tracking Codes
`docs/methods/glossary/terms.yml:339, 643, 646, 895`: **MAJOR**: Internal decision codes (`D40`, `D53`, `D62`) exposed in glossary definitions and canonical references.
- **Problem:** Line 339 specifies `canonical_reference: Decision D53 Technical Architecture Specification.`; lines 643/646 specify `(Decision D40 canonical institutional naming)`; line 895 specifies `canonical_reference: Decision D62 Technical Valuation Specification.`. These strings compile directly into public glossary documentation (`07_controlled_glossary.qmd`).
- **Fix:** Remove `(Decision D40 canonical institutional naming)` from definition and tooltip in line 643/646, and replace the `canonical_reference` strings in lines 339 and 895 with standard scientific descriptions (e.g. `"African Agriculture Adaptation Atlas Technical Architecture"`). Recompile Chapter 7 using `python3 tools/compile_methods_monograph.py`.

---

### D. Major: Obsolete Spatial Prior Text in Live Notebook UI
`notebooks/KE-enso-explorer/notebook_v3.qmd:14652, 14701`: **MAJOR**: Discrepancy between live notebook UI text and true implementation.
- **Problem:** The Section 1.2 constituency dasymetric view banner (line 14652) and caption footer (line 14701) state that sub-county apportionment uses `"RCMRD arid rangeland suitability for camels, and CropGRIDS physical crop areas"`. Neither RCMRD rangeland suitability nor CropGRIDS is used in the pipeline; the actual implementation uses MapSPAM 2020 v1r2 for crops and KPHC 2019 Volume IV census counts for livestock (as correctly documented in `fig_1_2.yml`).
- **Fix:** Update lines 14652 and 14701 in `notebook_v3.qmd` to cite `MapSPAM 2020 v1r2 physical crop area` and `KPHC 2019 constituency livestock counts`.

---

### E. Major: Metadata Divergence in Figure Registry
`data/KE-enso-explorer/figure_registry.json:1-350`: **MAJOR**: Incomplete metadata and legacy titles in `figure_registry.json`.
- **Problem:** `figure_registry.json` lacks `figure_number` fields across all 25 figures and retains outdated pre-enrichment titles for the four core figures (e.g. `fig_2_1` is titled `"Multi-Decadal Precipitation Climatology & Standardized Anomalies"`, violating Decision D43; `fig_1_2` is titled `"Modeled Value of Production Portfolio (MapSPAM & GLW4)"`). `docs/methods/inventory/figures_inventory.json` already contains the authoritative, citable titles and figure numbers.
- **Fix:** Synchronize `figure_registry.json` titles and figure numbers with `figures_inventory.json`.

---

### F. Minor: Scaffold Card Schema Field Types
`docs/methods/cards/fig_1_3.yml:30`, `fig_2_5.yml:25`, `fig_3_1c.yml:24-25`, `table_2_1.yml:30-31`, `fig_5_1.yml:8`: **MINOR**: Validation warnings against `method-card.schema.json`.
- **Problem:** Five un-enriched scaffold cards have schema errors: `temporal_span` is `null` in `fig_1_3`, `fig_2_5`, `fig_3_1c`, and `table_2_1`; `fig_5_1` has `type: diagram` (schema enum allows `figure`, `chart`, `table`, `box`, `map`).
- **Fix:** Populate valid string values for `temporal_span` / `spatial_resolution` in those 4 cards, and change `fig_5_1.yml` to `type: figure`.

---

## 3. Summary Assessment

The scientific enrichment of the four core cards represents high-caliber, mathematically sound documentation that accurately reflects the underlying data and code. Resolving the 6 concrete items above (removing the dead DOI, fixing the 4 KMSA references, cleaning internal decision codes, updating the live UI prior text, syncing the figure registry, and polishing 5 scaffold schema fields) will make the methods monograph and Explorer platform 100% compliant and ready to ship.
