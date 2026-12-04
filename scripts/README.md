# Scripts

Repository automation scripts are organized by purpose.

## Build

- `scripts/build/optimize.ts`
  - Purpose: post-render minification for `_site` HTML/CSS/JS.
  - Run: configured in `_quarto.yml` post-render hook.
- `scripts/build/cmsContent.lua`
  - Purpose: Quarto filter that embeds CMS-managed content (notebook prose,
    FAQ/glossary) at render.
  - Run: configured in `_quarto.yml` filters.
- `scripts/build/proseShortcode.lua`
  - Purpose: `{{< prose <id> >}}` sugar for the cmsContent.lua prose markers.
  - Run: configured in `_quarto.yml` shortcodes.
- `scripts/build/checkTranslations.ts`
  - Purpose: verify every notebook's locale files and prose blocks match.
  - Run: `quarto run scripts/build/checkTranslations.ts`

## Assets

- `scripts/assets/cropToWebP.ts`
  - Purpose: crop and convert images to WebP for notebook hero assets.
  - Run: `quarto run scripts/assets/cropToWebP.ts <inputPath> <outputPath>`

## Tests

- `scripts/tests/checkObservedClimate.ts`
  - Purpose: verify the observed-climate OJS dependency graph, cached trend
    results, and rendering with synthetic data. Presentation changes must not
    rerun trend calculations; data changes must. Covers annual and monthly
    series, SPEI, tables, short series, and empty selections.
  - Run: `quarto run scripts/tests/checkObservedClimate.ts`
  - Optionally pass a previous version of `notebook.qmd` as the first argument
    to compare chart specifications, captions, badges, and export data against
    that version. This checks rendering inputs, not browser layout.

- `scripts/tests/checkObservedMap.ts`
  - Purpose: verify that map annotation controls leave raster preparation and
    colouring untouched, palettes only recolour, and smoothing only redraws the
    display canvas. Covers selected regions, no-data pixels, constant rasters,
    SPEI, and recovery after a failed fetch using synthetic raster data.
  - Run: `quarto run scripts/tests/checkObservedMap.ts`
  - Optionally pass a previous version of `notebook.qmd` to compare pixel bytes,
    canvas drawing commands, SVG attributes, legends, captions, and export
    options. Uses real D3 calculations with drawing recorders, not a browser.
