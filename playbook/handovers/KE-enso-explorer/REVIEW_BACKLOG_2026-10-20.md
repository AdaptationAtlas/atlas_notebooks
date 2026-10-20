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
