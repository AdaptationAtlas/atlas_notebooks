# Agent Guidelines & Workflow Rules

This file defines mandatory project-level conventions and operating procedures for AI agents working in this repository.

---

## 1. Automatic Version & Build Bumping Rule

### Core Directive
With **every update** made to the platform or codebase—whether modifying code, markup, styles, prose copy, datasets, or configurations—the agent MUST update either the **build number** (for minor changes) or the **version number** (for major/feature changes) before concluding the turn or marking work complete.

Never require the user to explicitly prompt for a version or build bump. It must occur automatically as part of the update workflow.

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

## 2. Scientific & Editorial Tone
- Maintain strict alignment with the **Scientific & Policy Web Tool Design System** (`docs/style_guide_scientific_web_apps.md`) derived from CGIAR / Global Methane Hub Cattle GHG Uncertainty standards:
  - **Design System Tokens**: Warm parchment canvas (`#F7F5F0`), deep forest green (`#2D6A4F` / `#1B4332`), slate grey (`#6B6B6B`), charcoal body text (`#1A1A1A`), semantic amber (`#FFF8E1` / `#FF6F00`), and error red (`#FDF0F0` / `#C1121F`).
  - **Typography Architecture**: `DM Sans` (UI text, headings, body copy) paired with `JetBrains Mono` (numbers, codes, math formulas, tabular data).
  - **Epistemic Humility**: Use probabilistic framing for climate outlooks; acknowledge observational and model uncertainties.
  - **Deterministic Procedural Verbs**: Clear, action-oriented instructions for UI guidance.
  - **Zero Decorative Emojis**: Exactly zero decorative emojis across all notebooks, templates, dispatches, and UI components.
  - **Dual-Audience Phrasing**: Operational planning guidance for county decision-makers alongside rigorous physical/mathematical formulations for climatologists.

---

## 3. Standing Architectural Decisions & Rule Locks
- **Bill & Melinda Gates Foundation Visual Logo Prohibition (D58)**: Under NO circumstances may the Gates Foundation visual logo (`gates-foundation-logo.svg`, PNG, or any visual mark) appear anywhere on the platform (header, hero, cards, partner grid, footer). Text-only attribution is permitted where legally required.
- **Year Range Bar Slider Rule Lock (D59)**: All year range filters across the entire notebook MUST use the dual-handle bar slider component (`dualRangeSlider([min, max], ...)`). Never use two separate number input boxes for year filtering.
- **Beta Data Governance for Valuation Engine (D63)**: Section 1.2 economic valuation assets must carry the Beta Review Edition disclaimer banner, must NOT be uploaded to open-access S3 or CDH, and must NOT provide bulk CSV download buttons pending formal NDMA licensing.
- **Partner Review Deployment Discipline (D29)**: STRICT RULE: Zero push and zero PR to `origin` (`AdaptationAtlas/atlas_notebooks`). Review editions deploy solely to Pete Steward's personal GitHub Pages repo (`peetmate/ke-enso-explorer`).

---

## 4. Verification & Build Integrity
- Always verify changes before ending a turn:
  1. Run automated test suites (`node tests/test_section12_valuation_engine.mjs`, `node tests/test_crosstab_integrity.mjs`, `node tests/test_v390_remediations.mjs`, `python3 tools/ci_release_assertions.py`).
  2. Compile notebooks using Quarto (`quarto render notebooks/KE-enso-explorer/notebook_v3.qmd`).
  3. Confirm exit code is 0 and verify rendered output displays synchronized version and build numbers.

