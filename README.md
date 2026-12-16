# ENSO Explorer — Kenya

An interactive Quarto / Observable JavaScript notebook on how El Niño–Southern Oscillation (ENSO, tracked with NOAA CPC's Relative Oceanic Niño Index), the Indian Ocean Dipole and the Western-V gradient shape Kenya's rains, harvests, rangelands, flood exposure and humanitarian operations. It has two views: **County** (all 47 counties, constituency detail where available) and **Kenya**, a national overview added after the Tegemeo Institute walkthrough.

**Beta review edition · v3.15.0 · build 303120301 · 3 December 2026**

[Open the full interactive notebook](https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html) · [View the Quarto source](notebooks/KE-enso-explorer/notebook_v3.qmd) · [Check the build](release/RELEASE_STATUS.md)

This [Africa Agriculture Adaptation Atlas](https://adaptationatlas.cgiar.org/) snapshot contains the notebook source, shared components and data cleared for distribution. For the complete County and Kenya views, use the live link above. A local render lacks 25 runtime files and will show errors on cards that depend on them.

## Requirements

| Tool | Version used | Needed for |
|---|---|---|
| [Quarto](https://quarto.org) | 1.9.37 (any 1.9.x expected to work) | Rendering. Bundles Pandoc and Deno |
| Network access at render | — | `scripts/build/optimize.ts` downloads esbuild 0.25.5 and html-minifier-terser 7.2.0 on first run |
| A modern browser | Chrome / Edge / Firefox / Safari | Viewing. DuckDB-WASM runs the queries in the browser |
| Python 3.10+ | 3.12 | `release/stage_site_data.py`; `tools/*.py` checks (pandas, pyarrow for `ci_release_assertions.py`) |
| Node.js + Playwright | Node 20+ | `release/smoke_test.mjs` and `tests/*.mjs` |

No Quarto extensions are required. No R or Python runs at render time (`execute: echo: false`; all cells are OJS).

## Render and view

```bash
quarto render
```

```bash
python3 release/stage_site_data.py
```

```bash
python3 -m http.server 8791 --directory _site
```

Then open `http://localhost:8791/notebooks/KE-enso-explorer/notebook_v3.html` (`?scope=kenya` opens the Kenya view).

`quarto render` does not copy files that the notebook reads through `FileAttachment` into `_site`. `release/stage_site_data.py` copies only the data files cleared for public copies, and refuses to run if an excluded file is present in `_site`. Deploy `_site` only after this step.

## Verification

Run `python3 release/verify_package.py` from the repository root to check file hashes, build identity and data exclusions. The [verification record](release/RELEASE_STATUS.md) explains which tests require the full development environment. The browser tests need a local server with the full licensed runtime data. Set `PORT` for the tests in `tests/` or `BASE` for `release/smoke_test.mjs`.

## Data

The notebook reads about 45 small files (Parquet, JSON, TopoJSON, CSV). Their rights differ by source. **The MIT licence in `LICENSE` covers code and documentation only, never the data.** Each data file keeps its own terms and credits, listed in its `.meta.json` sidecar.

`release/RIGHTS_PROVENANCE_MATRIX.md` lists every file with its source, terms, remaining uncertainty and disposition. In short:

- **Packaged here** (public licences or recorded clearance): NOAA CPC ENSO/IOD indices and probabilities (public domain; HadISST component terms), CHIRPS v3 county rainfall and derivatives (CC BY 4.0), HarvestStat Africa (CC0), WFP/HDX county NDVI (CC BY) on OCHA COD-AB boundaries (CC BY 3.0 IGO), FAOSTAT production (CC BY 4.0), World Bank WDI exchange rate (CC BY 4.0), and project-authored text and metadata.
- **Used by the notebook but not packaged, linked or offered for download** (redistribution rights unclear): NDMA-derived valuation (beta), FEWS NET / KAMIS market prices, UN Comtrade partner trade, World Bank Pink Sheet series, FEWS NET cross-border trade, ACLED, ReliefWeb, IPC, KNBS NAPR / gender sheets / census, AFA, KMD CAP alerts, IRI and SINTEX-F plume values, flood hotspots and population/asset exposure tables. Each is credited to its original provider.
- **Not packaged** until licence evidence is recorded: the FAO GAUL 2024 county key and Africa outline.

`release/release_manifest.json` is the machine-readable version. `FILE_MANIFEST.tsv` lists the size and SHA-256 of each packaged file except the manifest itself.

### Data versions in this candidate

Taken from the sidecars at the source commit: CHIRPS v3 monthly 1981–2026; NOAA driver indices 1950–2026 (DMI from 1870); NOAA CPC ENSO probabilities for the current issue; HarvestStat Africa harvest years 1965–2024; WFP NDVI dekads 2002-07-01 to 2026-11-11; FAOSTAT QCL to 2024; WDI `PA.NUS.FCRF` annual series. Exact retrieval dates and hashes are in each `.meta.json`.

## External services at runtime

| Host | Purpose |
|---|---|
| `digital-atlas.s3.amazonaws.com` | Atlas copy of Copernicus GFM seasonal flood rasters (Figure 3.5) |
| `cdn.jsdelivr.net`, `cdnjs.cloudflare.com`, `esm.sh` | JavaScript libraries (Leaflet 1.9.4, GeoTIFF 2.1.3, topojson-client 3.1.0, html2canvas 1.4.1, JSZip 3.10.1, html-to-image 1.11.13) |
| `server.arcgisonline.com`, `openstreetmap.org` | Basemap tiles |
| `gc.zgo.at` | GoatCounter page-view analytics (shared Atlas site setting) |
| Observable stdlib CDN | DuckDB-WASM, Observable Plot, D3, Inputs (loaded by Quarto's OJS runtime) |

## What cannot be reproduced from this tree alone

- **Data builds.** The shipped data files are outputs. Their refresh pipelines (`_sources/` builders, caches, evidence) are maintained separately. `scripts/update_drivers.py` and `scripts/check_data_freshness.py` are included for the ENSO driver files only.
- **Remote rasters** come from the Atlas S3 bucket, built by the separate Atlas hazards pipeline.
- **Live upstream feeds** change. A re-render on another day can show newer driver values only if the data files are refreshed first.
- **Unpackaged data.** Cards that need the unpackaged tables show errors when rendered from this package alone. The live edition shows them. Obtain those data from their original providers.

## Credits

See `CONTRIBUTORS.md`. Developed under the Africa Agriculture Adaptation Atlas by the Alliance of Bioversity International and CIAT and the CGIAR Climate Action Program, shared with RCMRD for review.

## Citation

See `CITATION.cff`. A Zenodo DOI will be added when the software record is created.

## Licence

Code and documentation: MIT (`LICENSE`). Data: each source's own terms, as above.
