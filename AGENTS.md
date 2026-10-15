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
- Maintain alignment with CGIAR / Global Methane Hub Cattle GHG Uncertainty standards:
  - Epistemic humility: Use probabilistic framing for climate outlooks; acknowledge observational and model uncertainties.
  - Deterministic procedural verbs for user interface guidance.
  - Zero decorative emojis across all notebooks, templates, and UI components.
  - Dual-audience phrasing where applicable: Operational planning guidance for county decision-makers alongside rigorous physical/mathematical formulations for climatologists.

---

## 3. Verification & Build Integrity
- Always verify changes before ending a turn:
  1. Run relevant automated test suites (e.g. `node tests/test_v390_remediations.mjs`).
  2. Compile notebooks using Quarto (`quarto render notebooks/KE-enso-explorer/notebook_v3.qmd`).
  3. Confirm exit code is 0 and verify rendered output displays synchronized version and build numbers.
