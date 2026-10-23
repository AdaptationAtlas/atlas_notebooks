# Scripts

Repository automation scripts are organized by purpose.

## Build

- `scripts/build/optimize.ts`
  - Purpose: post-render minification for `_site` HTML/CSS/JS.
  - Run: configured in `_quarto.yml` post-render hook.
- `scripts/build/cmsContent.lua`
  - Purpose: Quarto filter that embeds CMS-managed content (notebook prose, FAQ/glossary) at render.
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

## Data — KE-ENSO Section 2 climate-driver telemetry (D28)

- `scripts/update_drivers.py`
  - Purpose: one-shot refresh of NOAA CPC drivers (RONI/SOI/DMI/Niño 3.4), the JAMSTEC SINTEX-F IOD plume, the CCSR/IRI
    ENSO plume and CPC ENSO-state probabilities; updates `release.json` only when data changed; syncs `_site`; runs the gate.
  - Run: `python3 scripts/update_drivers.py` (repo root). `--allow-stale-plume` keeps the cached IRI bundle if IRI is down.
- `scripts/fetch_iri_plume.py`
  - Purpose: decode the official IRI plume figure (SVG) into `data/KE-enso-explorer/iri_forecast_plume.json`.
  - Run: `python3 scripts/fetch_iri_plume.py [--dry-run] [--year Y --month M] [--compare old.json]`.
- `scripts/check_data_freshness.py`
  - Purpose: freshness / fidelity / physical-invariant gate (observation SLAs, plume issue SLAs, snapshot equality, jumps, sync).
  - Run: `python3 scripts/check_data_freshness.py` (read-only; exit 1 on any FAIL).
- Cadence, feed URLs and gotchas: `.claude/skills/update-climate-drivers/SKILL.md`.

## Data — upstream watch for hand-staged sources (tiers 2–3)

- `scripts/check_upstream_sources.py`
  - Purpose: upstream watch for every hand-staged third-party source NOT covered by the driver gate (CHIRPS hub,
    WFP NDVI/HDX, HarvestStat, ASAP calendar, FEWS FDW prices, KNBS NAPR/Gender/Economic Survey, NDMA index age,
    KMD CAP + seasonal outlook pages). Compares banked marker (parquet max date / source_file / git commit date)
    against what the publisher advertises; prints NEW / current / changed / unreachable / manual with the
    re-extraction action. Read-only; downloads only index/API responses.
  - Run: `/Users/pstewarda/miniforge3/bin/python3 scripts/check_upstream_sources.py` (repo root, ~2 min, FDW is slow).
    `--only ndvi,napr` subset · `--no-write` skip the json · `--json` machine output. Exit 2 when anything is NEW.
  - Writes `data/KE-enso-explorer/_sources/upstream_watch.json` only when results change (git diff = what moved).
  - Gotchas: knbs.or.ke serves an incomplete TLS chain -> falls back to macOS `curl` (system keychain, still
    verified). FDW answers 202 while materialising -> retried. ASAP re-publishes the zip on site rebuilds, so a
    newer Last-Modified is not proof of new content.

