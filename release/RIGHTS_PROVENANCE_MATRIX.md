# Kenya ENSO Explorer: data rights and provenance matrix

**As of 23 November 2026.** Prepared for the clean Kenya ENSO release. This records evidence and release disposition. It is not a legal opinion.

## How to read this

- **Repository licence.** The MIT licence in `LICENSE` covers this repository's code and documentation only. It does not apply to any third-party data, and it does not relicense data that the notebook reads.
- **Disposition** decides whether we actively distribute a copy: in the Zenodo package, a GitHub release, a Climate Data Hub (CDH) publication, a catalogue or methods link, or a download button.
  - **Include**: packaged and may be linked or downloaded. Credit and licence travel with the file (see its `.meta.json` sidecar).
  - **Hold**: low-risk, but the licence evidence is not recorded. Not packaged until it is.
  - **Exclude**: the notebook still uses the table, and the live edition loads it from its web host like every other table. We do not package it, link to our copy, list it for download or publish it to CDH. Methods text credits the original provider.
- **Separate questions.** Being allowed to show a chart, quote a figure or publish an analysis does not mean we may redistribute the raw file or our Parquet/COG copy of it.
- **What does not count as permission.** Public access, an API, our nonprofit or research status, attribution, aggregation, encryption, or a request that has gone unanswered.
- **Machine-readable source.** `release/release_manifest.json` (dispositions) and, in the development archive, `data/KE-enso-explorer/governance/redistribution_register.json` (evidence and correspondence references).

## Files the notebook reads at runtime

| File(s) | Source and terms found | What is allowed | Remaining uncertainty | Disposition |
|---|---|---|---|---|
| `enso_drivers_monthly`, `enso_drivers_seasonal`, `driver_indices` | NOAA CPC / PSL (US Government, public domain); Met Office HadISST component terms; derived Western-V index | Display, derived download, mirror. Packaged in CDH collection 0.2.x | HadISST component terms recorded at collection level only | **Include** |
| `enso_state_probabilities` | NOAA CPC official RONI-based probabilities, public domain | All uses with credit | None material | **Include** |
| `chirps_county`, `chirps_county_monthly`, `subcounty_rainfall_climatology` | UCSB Climate Hazards Center CHIRPS v3, CHIRTS-ERA5, SPEI zonal statistics; CC BY 4.0 per provenance | All uses with credit | Not yet a record in the redistribution register | **Include**; add register record |
| `enso_outlook_base`, `enso_hindcast_skill` | Project derivatives of CHIRPS and NOAA indices | As inputs | As CHIRPS | **Include** |
| `harveststat_county_production` | HarvestStat Africa (Lee et al.), CC0; CDH 0.2.x | All uses, citation requested | 2002–2014 reporting gap is a data gap, not a rights issue | **Include** |
| `ndvi_county` | NASA MODIS via WFP VAM on HDX (CC BY), joined to OCHA COD-AB (CC BY 3.0 IGO); CDH 0.2.x | All uses with both credits | None material | **Include** |
| `kenya_wdi_fx.csv` | World Bank WDI `PA.NUS.FCRF` (from IMF IFS), CC BY 4.0 | Display, download, mirror | None material | **Include** |
| `kenya_trade_production` | FAOSTAT QCL, CC BY 4.0 plus FAO database terms | Display, download, mirror with FAO citation and change notice | Recheck at each FAOSTAT edition | **Include** |
| `ken_adm{0,1,2}_iebc_simple.topojson` | OCHA COD-AB Kenya (IEBC), CC BY 3.0 IGO | All uses with credit | None material | **Include** |
| `county_key`, `data/shared/atlas_gaul24_a0_africa_simple-vlowres.topojson` | FAO GAUL 2024 lookup and outlines | Unknown in repo | GAUL 2024 licence not recorded | **Hold**: record licence evidence, or rebuild from COD-AB / Natural Earth |
| `economic_valuation_baseline`, `economic_valuation_subcounty_weights`, `economic_valuation_prices.json` | Beta valuation package. Values derived from NDMA County Drought Early Warning Bulletins (NDMA, all rights reserved) | Nothing confirmed. Beta posture: no S3/CDH, no bulk CSV | Signed form not returned; scope of any approval unknown | **Exclude**. Link to NDMA bulletins |
| `market_prices.parquet` | Blend: FEWS NET FDW rows originating from NDMA (11,854), KNBS LEI (9,113), other KNBS (213), ministry (5,746), FEWS NET (476); plus MoALD KAMIS monthly medians | FEWS-origin rows only, with FEWS credit (see `kenya-fews-retail-prices` CDH record) | Whole-file basis absent; four rows have ambiguous origin | **Exclude**. Link to FDW and KAMIS |
| `market_prices_kamis.parquet.enc` | MoALD KAMIS quotes; portal claims copyright | Nothing confirmed | Encryption is not access control | **Exclude** (not read by the notebook) |
| `kenya_trade_partners` | UN Comtrade partner rows | Charts as described | Record count across all versions not yet established; no clearance recorded | **Exclude** (charts kept) |
| `kenya_trade_macro`, `kenya_trade_macro_display` | FAOSTAT TCL/FBS + UN Comtrade + World Bank Pink Sheet series | FAOSTAT parts only | Mixed-file basis absent | **Exclude**. Split out a FAOSTAT-only display file |
| `xbt_trade` | FEWS NET East Africa cross-border trade (regional partner collection) | Credited charts | Partner conditions unconfirmed | **Exclude** |
| `acled_conflict` | ACLED event data | ACLED terms: registered use, attribution; redistribution of event data restricted | No register record | **Exclude**. Link to ACLED |
| `reliefweb_county` | UN OCHA ReliefWeb report metadata | ReliefWeb terms | No register record | **Exclude**. Link to ReliefWeb Kenya |
| `ipc_county` | IPC phase classifications via FEWS NET | Provenance says CC BY-NC-SA 3.0 IGO; sidecar says "FEWS NET public" | Which licence governs; share-alike effect on the release | **Exclude** until resolved |
| `gesi_v2` | KNBS County Gender Data Sheets 2025 (six credited parties per sheet) | Item records show CC BY-NC 4.0 for owned content | Third-party elements; sidecar says unresolved | **Exclude** |
| `knbs_napr_county_production`, `knbs_napr_livestock`, `knbs_napr_livestock_products` | KNBS NAPR 2024 and 2025 editions | Owned content CC BY-NC 4.0 (copyright leaves) | Third-party tables; register records no clearance; NC fit with funded purpose unverified | **Exclude** until KNBS reply or recorded decision |
| `population_knbs_census_adm1` | KNBS 2019 Census | Attributed extracts allowed on copyright leaves | Volume I BY-NC-SA 4.0 vs volume IV CC0 | **Exclude** |
| `afa_rice` | Agriculture and Food Authority county returns | Unknown | No terms evidence | **Exclude** |
| `kmd_cap_alerts.json`, `kmd_cap_county_active` | KMD CAP warning feed (`meteo.go.ke/api/cap/rss.xml`) | Unknown | No licence evidence | **Exclude**. Link or fetch live from KMD |
| `iri_forecast_plume.json` | Values decoded from the IRI ENSO forecast figure | Unknown | IRI re-serving terms | **Exclude**. Link to IRI |
| `iod_forecast_plume.json` | JAMSTEC SINTEX-F member values | Unknown | JAMSTEC re-serving terms | **Exclude**. Link to JAMSTEC |
| `flood_hotspots.geojson` | KFSSG/NDMA/KMD material with OpenStreetMap (ODbL) | Unknown | Component terms not reconciled | **Exclude** |
| `exposure_gfm_seasonal`, `exposure_totals` | Copernicus GFM flood extent with KNBS population projections (all rights reserved) and HOTOSM facilities (ODbL) | GFM extent itself is redistributable with credit | KNBS projections; ODbL share-alike for derived counts | **Exclude**. A GFM-only extent table could be included |
| `events.json`, `nbText.json`, `glossary.json`, `release.json`, `provenance.json`, `figure_registry.json` | Project-authored. `events.json` paraphrases and cites KFSSG/NDMA/KMD records; no copied text or numbers | Project licence | None material | **Include** |

## Runtime requests to other hosts

| Host | What | Note |
|---|---|---|
| `digital-atlas.s3.amazonaws.com` | Atlas COG mirror of Copernicus GFM seasonal flood extent | Copernicus licence allows redistribution with credit. CDH record cites Copernicus GFM as the original source |
| `cdn.jsdelivr.net`, `cdnjs.cloudflare.com`, `esm.sh` | Leaflet, GeoTIFF, topojson-client, html2canvas, JSZip, html-to-image | Pinned versions; needs network |
| `server.arcgisonline.com`, `openstreetmap.org` | Basemap tiles and attribution | Esri and OSM terms |
| `gc.zgo.at` | GoatCounter page-view analytics from the shared Atlas site config | Keep or drop is an open decision |

## Climate Data Hub collection

`kenya-climate-impacts` 0.2.3 (development archive) packages only items with recorded clearance or a documented public licence. Each record's source block names the original provider (FAOSTAT, HDX, Copernicus GFM, WorldPop, OSM, HOTOSM, energydata.info, HarvestStat, World Bank/IMF, USGS FEWS). None of the excluded files above are in it.
