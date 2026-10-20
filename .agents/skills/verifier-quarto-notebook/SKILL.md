---
name: verifier-quarto-notebook
description: Verify a change to a Quarto / OJS notebook in this repo by driving a real browser against the rendered _site/ HTML, capturing network + console + screenshots across user-visible phases (initial load, scrolls, selection changes), and reporting an evidence-backed verdict. Use this whenever verifying changes to notebooks/**/*.qmd — including notebooks/KE-enso-explorer/notebook_v3.qmd (and its automated Playwright test suites) or notebooks/climateRationale/notebook.qmd.
---

# Quarto / OJS Notebook Browser Verifier

## Purpose

Verify changes to Quarto + Observable JS notebooks (`notebooks/**/*.qmd`) by running a real headless Chromium browser against the rendered `_site/` output.

## A. Verifying `notebooks/KE-enso-explorer/notebook_v3.qmd`

For the Kenya ENSO Explorer (`notebooks/KE-enso-explorer/notebook_v3.qmd` in `/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso`):

1. **Run the Static 10-Point Consistency Audit**:
   ```bash
   python3 tools/audit_notebook_consistency.py
   ```
2. **Render the Quarto Notebook**:
   ```bash
   quarto render notebooks/KE-enso-explorer/notebook_v3.qmd
   ```
3. **Ensure Local HTTP Server is Running on `:4333` (or set `PORT=<port>`)** serving `_site/`:
   ```bash
   python3 -m http.server 4333 --directory _site
   ```
   *(All Playwright test suites default to `PORT=4333` and respect `PORT=8765 node tests/...` if serving on `:8765`.)*
4. **Run the 5 Automated Verification Suites**:
   ```bash
   python3 tools/ci_release_assertions.py
   node tests/test_section12_valuation_engine.mjs
   node tests/test_crosstab_integrity.mjs
   node tests/test_v390_remediations.mjs
   node tests/test_deep_notebook_audit.mjs
   ```
   - `test_section12_valuation_engine.mjs`: Verifies Section 1.2 stock-flow decoupling, camel integration, sensitivity controls, 290-constituency sum identity, and D63 Beta Governance.
   - `test_crosstab_integrity.mjs`: Verifies cross-tab numerical equality (Section 0 Brief, Section 2 Figure 2.1, Section 3 Figure 3.1/3.1B, Section 4 Figure 4.4B), unified methodology foldout expand/collapse, dynamic county switching (`Marsabit` -> `Turkana`), and zero console errors.
   - `test_v390_remediations.mjs`: Verifies sticky controls, reading mode toggles, year range sliders (`dualRangeSlider`), and figure rendering across tabs.
   - `test_deep_notebook_audit.mjs`: Walks all 6 tabs in headless Chromium and verifies all 25 rendered `.enso-figure-card` elements (including OJS-rendered cards), cross-tab MAM/OND climatology equality, live `openMethodDrawer(...)` resolution, zero visible leaked tokens/`NaN`/`undefined`/emojis, and zero console/page/HTTP>=400 errors.
   - `ci_release_assertions.py`: Verifies academic DOIs, parquet schemas/bounds, cross-dataset equality, and `release.json` governance.

---

## B. Verifying `notebooks/climateRationale/notebook.qmd` (or Generic OJS Notebooks)

1. **Render if needed**:
   If `_site/notebooks/<name>/notebook.html` is older than `notebooks/<name>/notebook.qmd`, run `quarto render notebooks/<name>/notebook.qmd`.
2. **Start a local static server rooted at `_site/`**:
   `python3 -m http.server 8765 --directory _site`
3. **Drive Chromium with Playwright across user-visible phases**:
   - **Phase 1 — Initial load + 8s settle**: Assert 0 console errors, 0 page errors, and check network requests (e.g., verify lazy tab gating per D61 or IntersectionObserver gates).
   - **Phase 2 — Tab / scroll transitions**: Navigate across tabs/sections and verify charts mount with non-zero SVG bounding boxes (`width > 100 && height > 100`).
   - **Phase 3 — Reactive control mutation**: Change county/admin/season selector and verify reactive DOM spans and charts update cleanly without stale state.
4. **Report Verdict**:
   Report **PASS**, **FAIL**, or **PARTIAL** backed by concrete evidence (exit codes, console error counts, DOM/SVG measurements, and screenshot paths).
