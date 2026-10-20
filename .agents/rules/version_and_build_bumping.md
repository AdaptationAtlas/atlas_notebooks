---
name: version-and-build-bumping
description: Enforce automatic version bumps (for major/feature updates) or build bumps (for minor fixes/updates) across all synchronization points with every code or content update.
trigger: always_on
always_on: true
---

# Rule: Automatic Version & Build Bumping on Every Update

## Core Directive
With **every update** made to the platform or codebase—whether modifying code, markup, styles, prose copy, datasets, or configurations—the agent MUST update either the **build number** (for minor changes) or the **version number** (for major/feature changes) before concluding the turn or marking work complete.

Never require the user to explicitly prompt for a version or build bump. It must occur automatically as part of the update workflow.

---

## Decision Matrix: Minor vs. Major Updates

### 1. Minor Updates -> Bump Build Number (`build`)
- **Applicable Changes**:
  - Bug fixes, regression fixes, error remediations
  - CSS styling, responsive layout tweaks, visual refinements
  - Copy adjustments, phrasing refinements, typo corrections
  - Accessibility (a11y) improvements (ARIA attributes, keyboard navigation, contrast)
  - Unit/integration test additions or test updates
  - Minor component optimizations or refactors that preserve existing public interfaces
  - Documentation, playbook, or schema description updates
- **Build Number Format**:
  - Formula: `303MMDDNN`
    - `3`: Major platform generation (e.g., v3)
    - `03`: Subplatform/project code identifier
    - `MM`: 2-digit month (e.g., `10` for October)
    - `DD`: 2-digit day of the month (e.g., `15`)
    - `NN`: 2-digit zero-padded daily revision sequence (`01`, `02`, `03`...)
  - **Increment Rules**:
    - If bumping on the **same day** as the prior build: increment `NN` by 1 (e.g., `3031501` -> `3031502`).
    - If bumping on a **new calendar day**: update `MMDD` to today's date and reset `NN` to `01` (e.g., `3031601`).
  - Semver `version` string remains unchanged (or increments patch `vX.Y.Z+1` if formally cutting a patch release).
  - Update `lastUpdated` in `release.json` to today's date (`YYYY-MM-DD`).

### 2. Major / Feature Updates -> Bump Version Number (`version`)
- **Applicable Changes**:
  - New analytical sections, tabs, interactive tools, or data visualizations
  - New datasets, data models, or backend pipeline integrations
  - Major architectural refactors or framework upgrades
  - Audience reading modes, track switchers, or fundamental UX additions
  - Institutional tone overhauls or extensive multi-section content rewrites
  - Breaking schema, API, or data contract changes
- **Version Number Format**:
  - Follows Semantic Versioning `vX.Y.Z`:
    - **Minor Bump (`vX.Y+1.0`)**: For substantial new features, new sections, or major enhancements (e.g., `v3.9.0` -> `v3.10.0` -> `v3.11.0`).
    - **Major Bump (`vX+1.0.0`)**: For breaking platform overhauls or total architecture redesigns (e.g., `v3.10.0` -> `v4.0.0`).
  - **Reset Build Sequence**: Reset `build` to `303MMDD01` using current date.
  - Set `releaseDate` and `lastUpdated` in `release.json` to today's date (`YYYY-MM-DD`).

---

## Mandatory 6-Point Synchronization Checklist

Whenever bumping a version or build, the agent MUST synchronize ALL of the following six targets simultaneously:

1. **`data/KE-enso-explorer/release.json`**:
   - Update top-level:
     - `"version"`: Semver string (e.g. `"3.10.0"`)
     - `"versionDisplay"`: `"v" + version` (e.g. `"v3.10.0"`)
     - `"build"`: New build identifier (e.g. `"3031502"`)
     - `"lastUpdated"`: Today's date (`"YYYY-MM-DD"`)
     - `"releaseDate"`: Date of version release (updated on version bumps)
   - In `"availableVersions"`:
     - On **version bump**: Prepend a new active version entry (`"status": "active"`) with full description, highlights, and categories. Mark previous versions as `"status": "archived"`.
     - On **build bump**: Update the `"build"` field in the currently active version entry.

2. **`notebooks/KE-enso-explorer/notebook_v3.qmd` — Hero Badges & Version Switcher**:
   - `#heroVersionBadge`: `<span class="release-badge" id="heroVersionBadge">vX.Y.Z</span>`
   - `#heroBuildBadge`: `<span class="build-badge" id="heroBuildBadge">build 303MMDDNN</span>`
   - `#versionSwitcher` dropdown: Ensure `<option value="X.Y.Z" selected>` is present and selected.

3. **`notebooks/KE-enso-explorer/notebook_v3.qmd` — Section 0 Citation Header**:
   - Update citation block: `Version X.Y.Z (build 303MMDDNN) · Released YYYY-MM-DD`.

4. **`notebooks/KE-enso-explorer/notebook_v3.qmd` — Section 6.1 Badge**:
   - Update methodology badge: `<span class="methodology-badge">Release vX.Y.Z • CDH Schema v0.3.0</span>`.

5. **`notebooks/KE-enso-explorer/notebook_v3.qmd` — Section 6 Pipeline Spec & Footer Colophon**:
   - Pipeline specification manifest line: `Release vX.Y.Z (build 303MMDDNN)`.
   - Footer colophon: `<span class="footer-meta">Release vX.Y.Z • build 303MMDDNN • Released YYYY-MM-DD</span>`.
   - OJS fallback data cell (around line 4830): Ensure fallback `version` and `build` match `release.json`.

6. **`CHANGELOG.md`**:
   - Formatted per [Keep a Changelog](https://keepachangelog.com/en/1.1.0/):
     - **Major/Version Bumps**: Add a new `## [X.Y.Z] - YYYY-MM-DD` section with subheadings `### Added`, `### Changed`, `### Fixed`, `### Removed`.
     - **Minor/Build Bumps**: Add or update entries under the current active version section, noting the build number (e.g., `- **Build 3031502**: Fixed CSS overflow in navigation tabs`).

---

## Verification Protocol
Before completing any turn with code or content modifications:
1. **Run Unit / Regression Tests**: Execute existing Playwright or Node test scripts (e.g., `node tests/test_v390_remediations.mjs`) to verify selector integrity and badge assertions.
2. **Quarto Compilation**: Run `quarto render notebooks/KE-enso-explorer/notebook_v3.qmd` (or the affected document) to confirm clean compilation (`exit code 0`).
3. **Consistency Verification**: Run a quick grep check across the codebase to ensure no stale version or build strings remain mismatched.
