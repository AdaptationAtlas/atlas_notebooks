# Partner Review Backlog — 2026-10-20 (Pete Steward In-Situ Review Notes)

Recovered from Chrome `localStorage` (`ke_enso_feedback_items`) on 2026-10-20.

---

## Completed Items

### 1. Partner-Generic Review Mode & Sidebar Control Placement (`note_1792500045949_tx9cr`) — **COMPLETED (Builds 3031909–3031910)**
- **Timestamp:** `2026-10-20T12:40:45.949Z`
- **Target:** `Figure 1.1` / Global Review System (`Marsabit / OND`)
- **Verbatim Note:**
  > *"For the feedback system it would be better if it was for any partner not just RCMRD. If the button could be in the sidebar under plot controls it would be better. The user should be able to select the feedback widget button and select or highlight a section of the page (rather than every section needing a custom link for feedback that adds clutter and will need tidying later on)."*
- **Resolution Implemented:**
  1. Removed all per-figure `Feedback on Figure X.Y` hyperlinks from `plotFooter` across the entire notebook.
  2. Added a dedicated **`Review Mode`** button (`#reviewModeSidebarHandle`) directly below **`Plot Controls`** on the right-hand edge of the viewport (plus a toggle card inside the `Plot Controls` drawer).
  3. Replaced `"RCMRD Partner Review"` / `"RCMRD Reviewer"` branding with partner-generic **`"Partner Review"`** / **`"Partner Reviewer"`** across the composer popover, Review Notes Dashboard, exported HTML/Markdown reports, and email subject lines.
  4. Added **`+ Select Section to Comment`** and **`+ Highlight Region`** buttons directly inside the Review Notes Dashboard toolbar alongside the bottom-right Review Mode bar.

---

## Open Items (Queued for Follow-Up)

### 2. Reduce Under-Figure Clutter & Redundant Footnotes/Links (`note_1792499930073`) — **OPEN**
- **Timestamp:** `2026-10-20T12:38:50.073Z`
- **Target:** `Table 1.1 / Figure 1.1` & Global Figure Footers (`Marsabit / OND`)
- **Verbatim Note:**
  > *"There is still a lot of clutter under this figure and in general. The Data sources & methods link just opens the folded section immediately below it and appears unnecessary (for all figures).*
  > *In this figure there is a footnote, a figure note and the folded section with more information. We need to reduce this redundancy and make it cleaner, the folded section with more information can handle some of this.*
  > *A general rule for the figures is that they should have a friendly caption that explains how to interpret them and explain anything not immediately obvious in the figure or table."*
- **Follow-Up Action Plan:**
  1. Remove the redundant `Data sources & methods ↓` link from `plotFooter` (`.enso-figure-footer-actions`) and static card footers since the collapsible `<details class="enso-more-details">` accordion sits immediately below the footer.
  2. In Table 1.1 (`#section-subcounty-profile`), move the inline `*Administrative Boundary & Demographic Footnote` out of the main table area into the `<details class="enso-more-details">` foldout body so there aren't three stacked layers (table footnote + figure note + foldout).

### 3. Remove Repetitive Sub-Section Heading Above Figure 1.1 (`note_1792500098079_7xwya`) — **OPEN**
- **Timestamp:** `2026-10-20T12:41:38.079Z`
- **Target:** `Figure 1.1` (`Marsabit / OND`) | **Tags:** `["Don't need this"]`
- **Verbatim Note:**
  > *"Title of Fig 1.1 and sub-section heading are repetitive remove the sub-section heading,"*
- **Follow-Up Action Plan:**
  1. Remove the redundant sub-section heading immediately above Figure 1.1 in Section 1.1 (`notebooks/KE-enso-explorer/notebook_v3.qmd`), letting the Figure 1.1 card header serve as the single title.
  2. Audit other sections for redundant `<h3>`/`<h4>` sub-headings immediately above `.enso-figure-card` blocks that duplicate the card's own `.enso-figure-title`.

### 4. Friendly Interpretive Captions, Non-Repetitive Figure Notes & Documentation Audit Skill (`note_1792500276333_u6pqa`) — **OPEN**
- **Timestamp:** `2026-10-20T12:44:36.333Z`
- **Target:** `Figure 1.1` & Global Figures/Tables (`Marsabit / OND`) | **Tags:** `["Confusing", "Don't need this"]`
- **Verbatim Note:**
  > *"For this figure and in general the captions are rather short and do not explain to the user the plot, how to interpret and why we care.*
  > *The Figure note repeats obvious information, what value does this add to the user? we already have this information under the Fig heading - the note should not repeat this.*
  > *We need to have a skill that identifies this duplication and handles the documentation of figures and tables consistently."*
- **Follow-Up Action Plan:**
  1. Establish a clear 3-part contract for every figure/table card:
     - **Card Header (`.enso-figure-title` + `.enso-figure-purpose`)**: Concise title + 1-sentence statement of *why this matters* for decision-making.
     - **Friendly Caption (`.enso-figure-footer-note`)**: Explains *how to read/interpret the visual encodings* (e.g., axes, color tiers, dashed thresholds, error bars) and any non-obvious takeaways—never repeating dataset names or the card title.
     - **Foldout (`<details class="enso-more-details">`)**: Houses technical methodology, baseline periods, spatial aggregation footnotes, limitations, and the Provenance Drawer trigger.
  2. Rewrite all 25 figure/table captions (`plotFooter` captions and static `.plot-card-footer` notes) across Sections 1–4 to follow this interpretive contract.
  3. Add a dedicated check/skill (`ke-enso-audit-and-consistency` / figure documentation audit) that flags captions which merely repeat the card title/data sources or lack interpretive reading guidance.

### 5. Metadata-Linked Dynamic Dataset Citations & Section 1 "Copy Citation" Button Trial — **COMPLETED (Build 3031920)**
- **Source:** Pete Steward review feedback (`2026-10-21`, extracted from `/Users/pstewarda/Downloads/ENSO_Explorer_Review_Marsabit_2026-10-21.html`)
- **Target:** Section 1, Provenance Drawer, and Section 6 Master Dataset Catalogue
- **Verbatim Request:**
  > *"citations are important and it needs to be simple for the user to cite the information sources used in the notebook. We need to plan a strategy for making this simple for the user. I don't think we want to make major changes to the layout, but perhaps we could trial a copy citation button in section 1 - the citation should be linked to the dataset metadata it should not be that we need to hardcode it each time, however this does mean that when we update data we will need to update the "access date" type field in the meta-data for that data each time."*
- **Resolution Implemented:**
  1. **Structured Bibliographic Metadata**: Updated `data/KE-enso-explorer/_sources/provenance_build.py` to preserve structured citation fields (`authors`, `year`, `title`, `publisher`, `url`, `dois`, and `accessed` date derived from CDH update timestamps). Regenerated `data/KE-enso-explorer/provenance.json` with 22 validated dataset entries.
  2. **Automated Citation Formatting Engine**: Built `window.formatDatasetCitation(entry, opts)` and `window.copyDatasetCitation(key, btnEl)` in `helpers/provenanceDrawer.js`, formatting clean publication-ready APA citations linked dynamically to metadata with access dates and URLs/DOIs.
  3. **Section 1 Interactive Copy Actions**: Mounted `.enso-citation-btn` in card `<summary>` elements alongside `.enso-source-method-button` across Table 1.1 (`knbs_census`), Figure 1.1 (`knbs_napr`), Section 1.2 Valuation (`knbs_napr`), and Figure 1.3 GESI (`knbs_gesi`). Added dedicated `.fold-citation-bar` blocks inside methodology bodies displaying styled citation previews with 1-click copying.
  4. **Provenance Drawer & Master Catalogue Integration**: Added direct `Copy Dataset Citation` buttons inside the Provenance Drawer's "How to cite" module and on every dataset card across Section 6.
  5. **1-Click Clipboard Utility with Visual Feedback**: Implemented modern clipboard API with invisible textarea fallback and animated green `✓ Copied!` state reverting after 2000ms.
  6. **Automated Verification**: Created and passed `tests/test_citation_copy_system.mjs` verifying clipboard events, formatting output, and zero console errors across all Section 1 figures and Section 6.

### 6. Citable Methods Document to Accompany the Notebook — **OPEN**
- **Source:** Pete Steward review feedback (`2026-10-21`, extracted from `/Users/pstewarda/Downloads/ENSO_Explorer_Review_Marsabit_2026-10-21.html`)
- **Target:** Citable methods monograph / companion paper
- **Verbatim Request:**
  > *"We should also log an issue that we need to create a citable methods document to accompany this notebook."*
- **Follow-Up Action Plan:**
  1. Structure a dedicated standalone methods document (e.g. `docs/methods/kenya_enso_explorer_methodology.qmd` or Zenodo preprint) documenting:
     - 1991–2020 empirical rainfall quantile baselines and positive skewness treatment (D43, D53).
     - Standardized ocean driver anomalies (RONI, DMI, Western-V) and independent seasonal sequence classification.
     - Spatial weighting models (KNBS 2019 population, cropland masks, livestock distributions).
     - Cross-validated skill metrics (RPSS, LOOCV modal hit rate) and Long Rains (MAM) vs. Short Rains (OND) predictability contrasts.
  2. Register on Zenodo for a persistent DOI and link directly from Section 0 and Section 6.1.

---

## Completed in Build 3031915

### 7. Integrate Version and Build into Citations (`note_1792558509378_qveq8`) — **COMPLETED (Build 3031915)**
- **Timestamp:** `2026-10-21T05:15:48Z`
- **Target:** Section 0 & Section 6.1 Citation Blocks
- **Verbatim Note:**
  > *"the citation should integrate the version and build."*
- **Resolution Implemented:**
  1. Updated Section 0 `#notebookCitationText` and Section 6.1 `#section6CitationText` to include `Version X.Y.Z (build 303MMDDNN)`.
  2. Updated `tools/bump_version_build.py` with deterministic regex synchronization across both citation strings so all future bumps propagate seamlessly.

### 8. Multi-Tier Review Classification (Category + 4-Tier Priority + Auto-Tagging) — **COMPLETED (Build 3031915)**
- **Source:** Pete Steward review feedback on limited review options
- **Target:** `#fbComposerPanel`, `#fbNotesDrawer`, and exported Visual Reports
- **Resolution Implemented:**
  1. Added **Category** selector (`Feature Request / Idea`, `Data / Scientific Issue`, `Bug / Defect`, `Citation / Editorial`, `Usability / Layout`).
  2. Expanded **Priority** to 4 distinct levels (`P0 — Blocker`, `P1 — High`, `P2 — Medium`, `P3 — Low`).
  3. Added interactive quick chips (`Feature Request`, `Data / Science`, `Bug / Defect`, `Citation / Source`, `UX / Layout`) that auto-populate Category on click.
  4. Updated Review Notes Dashboard header with a dedicated **Features** count tile and styled badges for both Category and Priority.
  5. Included Category and Priority in Markdown, CSV, and HTML report exports.

### 9. Numbered Source Reference Interrogation System [1]–[8] across Section 0 (`note_1792564287515_8f55c`) — **COMPLETED (Build 3031916)**
- **Timestamp:** `2026-10-21T06:44:30Z`
- **Target:** Section 0 Executive Climate Brief & Anticipatory Action Matrix (`Marsabit / OND`)
- **Verbatim Note:**
  > *"These statements need to be linked their sources which the user can then interrogate or open if they need to (could be as simple as a reference link that cab be clicked that takes you to a reference in the sources section) - mouse over should dispaly the reference, click takes you too it. If we want to minimize clutter (especially in the operational view) consider using numbers"*
- **Resolution Implemented:**
  1. Implemented a compact, numbered reference citation system (`[1]` to `[8]`) across Section 0 (Precedent Cards, Administrative Baseline Strip, Diagnostic KPI Tiles, 4-Sector Anticipatory Action Matrix, and Citable Climate Rationale Paragraph).
  2. Hovering over a reference pill (`.brief-ref-pill`) displays the full bibliographic citation, dataset name, and navigation hint.
  3. Clicking any reference pill automatically switches to Section 6 (`tab-methods`), smoothly scrolls to the target reference card or partner institution card (`#card-${key}` or `#methods-partner-${key}`), activates a gentle highlight animation (`.fb-flash`), and displays a persistent floating return pill (`← Return to Executive Brief` / `Open Metadata Drawer →`).
  4. At the bottom of Page 2 (`.brief-doc-footer`), added a 2-column numbered reference key displaying references `[1]` through `[8]`, ensuring full auditability and citation clarity for both screen view and 2-page print/PDF export.
  5. In print stylesheets (`@media print`), `.brief-ref-pill` renders cleanly as superscript text `[1]` without background pills, and the floating return pill is hidden to preserve strict 2-page print compliance.

### 10. Review Composer Viewport Clipping & Draggable Dialog — **COMPLETED (Build 3031917)**
- **Source:** Pete Steward in-situ testing feedback (`2026-10-21`)
- **Target:** `#fbComposerPanel`, `#fbComposerHeader`, `.fb-composer-popover`
- **Verbatim Feedback:**
  > *"review box seem to be cut-off at bottom of the screen, I cannot move it. Happens if I draw highlight too low on the page."*
- **Root Cause:**
  - The in-situ review composer (`#fbComposerPanel`) had expanded in height to ~500px after incorporating the multi-tier Category selector, 4 Priority levels, and quick chips.
  - The vertical positioning logic previously used a hardcoded 340px offset: when a region was highlighted near the bottom of the viewport, the dialog was placed below the selection and clamped at `window.innerHeight - 350`, pushing the bottom ~150px (including the Save and Cancel buttons) off-screen.
  - The dialog had `position: fixed` without dragging capabilities, making it impossible for the user to reposition it.
- **Resolution Implemented:**
  1. **Dynamic Viewport Measurement & Inversion**: `window.openComposer` now measures the panel's actual rendered height. If placing the dialog below the selection would clip the bottom of the screen, it automatically flips and renders **above** the selection (`r.top - panelHeight - 10`).
  2. **Viewport Safety Clamping**: Strict mathematical bounds ensure `top` and `left` can never position any part of the panel outside the visible viewport (`16px <= top <= window.innerHeight - panelHeight - 16px`).
  3. **Scrollable Dialog Body**: Added `max-height: calc(100vh - 24px)` to `.fb-composer-popover` and `overflow-y: auto` to `.fb-composer-body`, guaranteeing that even on very short laptop viewports, the composer never extends beyond the window and all controls remain accessible.
  4. **Draggable Header**: Added pointer drag-and-drop handlers to `#fbComposerHeader` with visual `(drag to move)` guidance, allowing the user to click and smoothly drag the review dialog anywhere across the screen.


