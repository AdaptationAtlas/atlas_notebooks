# Scientific Institutional Web Theme Boilerplate
**Derived from the CGIAR / IPCC Cattle GHG Uncertainty Calculator (`cattle-ghg-uncertainty`)**

---

## What is in this directory?

1. **`_brand.yml`**: Official Quarto 1.5+ and Posit Brand specification. Set `brand: _brand.yml` in `_quarto.yml` to automatically style any Quarto website, document, or dashboard.
2. **`theme_scientific.R`**: Standalone R helper for Shiny applications using `bslib`. Call `theme = theme_scientific()` in `page_navbar()` or `page_fluid()`.
3. **`scientific_theme.css`**: Standalone drop-in stylesheet with complete design tokens, stacked header layout, `.info-panel` left-border callouts, table styling, and font bindings.

---

## Quick Usage

### 1. In Quarto (`_quarto.yml`)
```yaml
project:
  type: website

format:
  html:
    brand: templates/scientific-theme/_brand.yml
    css: templates/scientific-theme/scientific_theme.css
```

### 2. In Shiny with `bslib` (`app.R` or `app_ui.R`)
```r
source("templates/scientific-theme/theme_scientific.R")

ui <- page_navbar(
  title = div(
    class = "app-title-block",
    div(class = "app-title", "My Scientific Tool"),
    div(class = "app-subtitle", "Institutional Subtitle · Alliance of Bioversity & CIAT")
  ),
  theme = theme_scientific(),
  header = tagList(
    tags$link(rel = "stylesheet", href = "templates/scientific-theme/scientific_theme.css"),
    scientific_header_js()
  ),
  nav_panel("1. Data Input", ...),
  nav_panel("2. Analysis", ...)
)
```

### 3. Key Component Classes
* **Instructional Guidance Panel:** `<div class="info-panel info-panel-mint"><strong>What to do:</strong> ...</div>`
* **Warning / Requirement Panel:** `<div class="info-panel info-panel-amber"><strong>Requirement:</strong> ...</div>`
* **Validation Error Panel:** `<div class="info-panel info-panel-danger"><strong>Validation:</strong> ...</div>`
* **Walkthrough Link Pill:** `<a href="..." class="walkthrough-pill"><span class="walkthrough-icon">▶</span> Watch tutorial (3 min)</a>`
* **Primary Computational Button:** `<button class="run-btn">Run Analysis</button>`
