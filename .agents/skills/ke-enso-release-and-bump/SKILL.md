---
name: ke-enso-release-and-bump
description: Automatically bumps the version or build number across all 6 mandatory synchronization points in release.json, notebook_v3.qmd, and CHANGELOG.md using tools/bump_version_build.py, renders Quarto, and runs the full CI and Playwright verification gate. Use before concluding any turn that modifies code, markup, styles, prose, datasets, or configurations.
---

# Kenya ENSO Explorer — Release & Version/Build Bump Skill (`ke-enso-release-and-bump`)

Use this skill whenever any modification is made to `notebooks/KE-enso-explorer/notebook_v3.qmd`, helper scripts, datasets, or documentation to satisfy `AGENTS.md` Rule 1 and Rule 7.

## 1. Synchronize Version & Build Across All 6 Targets

Run `tools/bump_version_build.py` from `/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso`:

### Minor Update (Build Bump Only — `303MMDDNN`)
```bash
python3 tools/bump_version_build.py --auto-build --note "Concise summary of the minor fix or refinement"
```
Or specify an explicit build number:
```bash
python3 tools/bump_version_build.py --build 3031905 --note "Concise summary of the minor fix or refinement"
```

### Major / Feature Update (Semver Version Bump + Build Reset)
```bash
python3 tools/bump_version_build.py --version 3.12.0 --build 3031901 --note "Summary of major feature release"
```

## 2. Run the Mandatory Verification Gate

Execute the 7-step verification gate in sequence and confirm exit code `0` on every step:

```bash
# Step 1: 10-Point Static Consistency Audit (D64)
python3 tools/audit_notebook_consistency.py

# Step 2: Quarto Production Render
quarto render notebooks/KE-enso-explorer/notebook_v3.qmd

# Step 3: CI Release & DOI / Parquet Schema Assertions
python3 tools/ci_release_assertions.py   # re-execs under /Users/pstewarda/miniforge3/bin/python3 if pandas missing

# Step 4: Section 1.2 Valuation Engine Headless Browser Suite
node tests/test_section12_valuation_engine.mjs

# Step 5: Cross-Tab Integrity & Methodology Foldout Suite
node tests/test_crosstab_integrity.mjs

# Step 6: v3.9+ Remediations & UI Regression Suite
node tests/test_v390_remediations.mjs

# Step 7: Deep Live-DOM & Card/Provenance/Token Audit across All 6 Tabs
node tests/test_deep_notebook_audit.mjs
```

## 3. Deployment Discipline (Rule D29)
- **NEVER** push or open a PR to `origin` (`AdaptationAtlas/atlas_notebooks`).
- Commit on branch `dev/KE-enso-explorer` in `/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso`.
- Deploy review editions solely to Pete Steward's personal GitHub Pages repository (`peetmate/ke-enso-explorer`).
