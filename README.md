# ENSO Explorer — Kenya

An interactive Quarto / Observable JavaScript notebook on how El Niño–Southern Oscillation (ENSO, tracked with NOAA CPC's Relative Oceanic Niño Index), the Indian Ocean Dipole and the Western-V gradient shape Kenya's rains, harvests, rangelands, flood exposure and humanitarian operations. It has two views: **County** (all 47 counties, constituency detail where available) and **Kenya**, a national overview added after the Tegemeo Institute walkthrough.

**Beta review edition · v3.15.0 · build 303121601 · 16 December 2026**

[Full notebook source](notebooks/KE-enso-explorer/notebook_v3.qmd) · [Release notes](release/RELEASE_STATUS.md)

This [Africa Agriculture Adaptation Atlas](https://adaptationatlas.cgiar.org/) edition has two entry points. The public view combines county rainfall and food security with national trade calculated in the browser using two verified cloud tables. The complete review notebook needs 21 separately authorized files on the viewer’s computer. The remaining 21 exclude the two national trade tables. The optional offline review server still takes the original 23-file set.

## Requirements

| Tool | Version used | Needed for |
|---|---|---|
| [Quarto](https://quarto.org) | 1.9.37 | Rendering. Bundles Pandoc and Deno |
| Network access at render | — | `scripts/build/optimize.ts` downloads esbuild 0.25.5 and html-minifier-terser 7.2.0 on first run |
| A modern browser | Chrome / Edge / Firefox / Safari | Viewing. DuckDB-WASM runs the queries in the browser |
| Python 3.10+ | 3.14 | Post-render staging and package verification |
| Node.js + Playwright | Node 20+ | `release/smoke_test.mjs` and `tests/*.mjs` |

Quarto runs the Python staging script automatically after optimising the HTML. The notebook itself runs in the browser.

## Render and view

```bash
quarto render
python3 release/verify_package.py --runtime
python3 -m http.server 8791 --bind 127.0.0.1 --directory _site
```

Open `http://127.0.0.1:8791/` for county rainfall, ENSO and food security context. Use the full notebook link for all review views. On a trusted HTTPS site or localhost, select the 21 matching input files together. Only the exact edition listed in [the SHA-256 inventory](release/RELEASE_AUDIT.json) activates the notebook. Files are read into browser memory. The loader does not upload them. Reloading requires a new selection. The page also runs third-party scripts. Only use inputs authorized for this environment.

### Local review with an existing data directory

To avoid manual file selection, run the following after rendering. Supply the external parent of `data/KE-enso-explorer/` and `data/shared/`. Keep that folder outside the repository, build output and static hosting.

```bash
python3 release/serve_review.py /path/to/authorized-root --open
```

The local server validates each file before it starts, binds to loopback and serves the verified inputs from memory. Keep it on a trusted single-user machine. Never forward this port or expose this service publicly. Stop with Ctrl+C. Only the ordinary static `_site/` is intended for publication.

### Verification

Run `python3 release/verify_package.py` offline to check source files and exclusions. After rendering, `--runtime` checks the deployed assets and local-input gate. With the static server above, run `node release/test_public.mjs` to exercise public data and rejection of invalid selections. To test the full review on the same trusted server, set `REVIEW_ROOT` to the authorized folder and run `BASE=http://127.0.0.1:8791 node release/smoke_test.mjs`. The suites in `tests/` use the loopback server with `--port 8792` and `PORT=8792`.

## Data

The notebook reads 46 files (Parquet, JSON, TopoJSON, CSV). Their rights differ by source. **The MIT licence in `LICENSE` covers code and documentation only, never the data.** Each data file keeps its own terms and credits, listed in its `.meta.json` sidecar.

`release/RIGHTS_PROVENANCE_MATRIX.md` lists every file with its source, terms, remaining uncertainty and disposition. In short:

The package includes the 47-county lookup with FAO, IEBC and OCHA credits and the FEWS NET food-security aggregation with its attribution requirements. See [county provenance](data/KE-enso-explorer/county_key.meta.json) and [FEWS NET provenance](data/KE-enso-explorer/ipc_county.meta.json). Credit original providers when sharing. Pass the [FEWS NET attribution policy](https://help.fews.net/fdp/data-and-information-use-and-attribution-policy) to recipients and require them to do the same.

`release/release_manifest.json` is the machine-readable version. `FILE_MANIFEST.tsv` lists the size and SHA-256 of each packaged file except the manifest itself.

### Data versions in this candidate

Taken from the sidecars at the source commit: CHIRPS v3 monthly 1981–2026; NOAA driver indices 1950–2026 (DMI from 1870); NOAA CPC ENSO probabilities for the current issue; HarvestStat Africa harvest years 1965–2024; WFP NDVI dekads 2002-07-01 to 2026-11-11; FAOSTAT QCL to 2024; WDI `PA.NUS.FCRF` annual series. Exact retrieval dates and hashes are in each `.meta.json`.

## External services at runtime

| Host | Purpose |
|---|---|
| `digital-atlas.s3.amazonaws.com` | Atlas copy of Copernicus GFM seasonal flood rasters (Figure 3.5) |
| `cdn.jsdelivr.net`, `cdnjs.cloudflare.com`, `esm.sh` | JavaScript libraries (Leaflet 1.9.4, GeoTIFF 2.1.3, topojson-client 3.1.0, html2canvas 1.4.1, JSZip 3.10.1, html-to-image 1.11.13) |
| `server.arcgisonline.com`, `openstreetmap.org` | Basemap tiles |
| Observable stdlib CDN | DuckDB-WASM, Observable Plot, D3, Inputs (loaded by Quarto's OJS runtime) |

## What cannot be reproduced from this tree alone

- **Data builds.** The shipped data files are outputs. Their refresh pipelines (`_sources/` builders, caches, evidence) are maintained separately. `scripts/update_drivers.py` and `scripts/check_data_freshness.py` are included for the ENSO driver files only.
- **Remote rasters** come from the Atlas S3 bucket, built by the separate Atlas hazards pipeline.
- **Live upstream feeds** change. A re-render on another day can show newer driver values only if the data files are refreshed first.
- **Offline use.** Unavailable remote rasters or browser libraries can prevent dependent charts from loading. Updating the live branch does not change this snapshot.

## Credits

See `CONTRIBUTORS.md`. Developed under the Africa Agriculture Adaptation Atlas by the Alliance of Bioversity International and CIAT and the CGIAR Climate Action Program, shared with RCMRD for review.

## Citation

See `CITATION.cff`. A Zenodo DOI will be added when the software record is created.

## Licence

Code and documentation: MIT (`LICENSE`). Data: each source's own terms, as above.
