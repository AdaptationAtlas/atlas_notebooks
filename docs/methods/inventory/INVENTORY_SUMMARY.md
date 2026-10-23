# Citable Methods Monograph & Companion Paper: Master Inventory Register

**Generated:** 2026-10-23  
**Status:** Complete Structured Inventory (Step 1 Baseline)  
**Governance:** Aligned with Decision D64, WMO 1991–2020 Baseline Standards, and NDMA Governance (D62/D63)

---

## 1. Inventory Metric Overview

| Inventory Category | Count | Source Registries & Files | Target Deliverable |
| :--- | :---: | :--- | :--- |
| **Analytical Figures & Cards** | **25** | `figure_registry.json`, `notebook_v3.qmd` | 25 Modular Method Cards (`docs/methods/cards/*.yml`) |
| **Catalogued Data Sources** | **23** | `provenance.json` | Master Dataset Catalogue & Provenance Chapter |
| **Active Parquet Datasets** | **39** | `data/KE-enso-explorer/*.parquet` | Underlying Data Layers & Live Temporal Spans |
| **Controlled Vocabulary Terms** | **65** | Codebase terminology audit | Standardized Glossary & Interactive UI Tooltips |
| **Core Mathematical Formulations** | **12** | Climatological, statistical, & spatial models | Mathematical Appendix & Derived Equations |

---

## 2. Figures & Analytical Components Inventory

Every one of the 25 figures across the platform is mapped to a specific target chapter in the citable methods monograph:

| Figure ID | Current No. | Section | Title | Primary Inputs | Target Monograph Chapter |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `table_1_0` | **Table 1.1** | 1.0 | Sub-county Baseline Geography & Rainfa | kenya-population-knbs-census, africa-precipitation-monthly-seasonal... | `01_county_context_and_demography` |
| `fig_1_1` | **Figure 1.1** | 1.1 | County Agricultural & Livestock Produc | knbs-napr | `05_agricultural_and_livestock_valuation` |
| `fig_1_2` | **Figure 1.2** | 1.2 | Modeled Value of Production Portfolio  | crop-vop-intld15, livestock-vop... | `05_agricultural_and_livestock_valuation` |
| `fig_1_3` | **Figure 1.3** | 1.3 | Socio-Economic & Gender Vulnerability  | kenya-county-gender-datasheets | `01_county_context_and_demography` |
| `fig_2_1` | **Figure 3.1** | 3 | Multi-Decadal Precipitation Climatolog | africa-precipitation-monthly-seasonal | `03_precipitation_climatology_and_regimes` |
| `fig_2_1b` | **Figure 3.1B** | 3 | Consecutive Seasonal Rainfall Sequence | africa-precipitation-monthly-seasonal | `03_precipitation_climatology_and_regimes` |
| `fig_2_2` | **Figure 3.2** | 3 | Empirical Contingency Probability Matr | africa-precipitation-monthly-seasonal, enso-driver-indices | `03_precipitation_climatology_and_regimes` |
| `fig_2_3` | **Figure 3.3** | 3 | Oceanic Driver Teleconnection Relation | africa-precipitation-monthly-seasonal, enso-driver-indices | `03_precipitation_climatology_and_regimes` |
| `fig_2_4` | **Figure 3.4** | 3 | Multi-Decadal Gridded Field History &  | africa-precipitation-monthly-seasonal | `03_precipitation_climatology_and_regimes` |
| `fig_2_5` | **Figure 3.5** | 3 | Subcounty Flood Hazard & Infrastructur | kenya-flood-gfm, eastafrica-flood-jrc... | `04_satellite_earth_observation_and_hazards` |
| `fig_3_1` | **Figure 4.1** | 4 | Dual-Season Teleconnection Drivers vs  | knbs-napr, enso-driver-indices | `05_agricultural_and_livestock_valuation` |
| `fig_3_1b` | **Figure 4.2** | 4 | Empirical Ocean Driver Phase Response  | knbs-napr, enso-driver-indices | `05_agricultural_and_livestock_valuation` |
| `fig_3_1c` | **Figure 4.2B** | 4 | Multi-Decadal Seasonal Crop Harvests & | harveststat-crop-production, enso-driver-indices | `05_agricultural_and_livestock_valuation` |
| `fig_3_2` | **Figure 4.3** | 4 | Continuous MODIS Dekadal NDVI Pasture  | eastafrica-ndvi-modis, enso-driver-indices | `04_satellite_earth_observation_and_hazards` |
| `fig_3_2b` | **Figure 4.4** | 4 | Pastoral Market Prices & Terms of Trad | kenya-market-prices-fews, kenya-market-prices-kamis | `05_agricultural_and_livestock_valuation` |
| `fig_3_2c` | **Figure 4.4B** | 4 | Regional Cross-Border Food Trade Flows | xbt-trade | `05_agricultural_and_livestock_valuation` |
| `fig_3_3` | **Figure 4.5** | 4 | Subcounty Sentinel-1 SAR Flood Inundat | kenya-flood-exposure-intersect, kenya-flood-gfm... | `04_satellite_earth_observation_and_hazards` |
| `fig_3_4` | **Figure 4.6** | 4 | Humanitarian Emergency Chronology & Si | reliefweb, ndma-bulletin-index | `04_satellite_earth_observation_and_hazards` |
| `box_2_0` | **Advisory Card 2.0** | 2 | Kenya Meteorological Department (KMD)  | kmd-official-advisories | `02_climate_teleconnections_and_forecasts` |
| `fig_4_1` | **Figure 2.1** | 2 | Empirical Tercile Probability Distribu | enso-driver-indices, africa-precipitation-monthly-seasonal | `02_climate_teleconnections_and_forecasts` |
| `fig_4_2` | **Figure 2.2** | 2 | Historical Analogue Scenario Multi-Haz | enso-driver-indices, africa-precipitation-monthly-seasonal | `02_climate_teleconnections_and_forecasts` |
| `table_2_1` | **Table 2.1** | 2 | Two-Season Compound Agricultural & Liv | enso-driver-indices, knbs-napr... | `02_climate_teleconnections_and_forecasts` |
| `table_2_2` | **Table 2.2** | 2 | Official KMSA Seasonal Sectoral Adviso | kmd-official-advisories | `02_climate_teleconnections_and_forecasts` |
| `table_2_3` | **Table 2.3** | 2 | Official Forecast, Early Warning & Adv | enso-driver-indices, enso-hindcast-skill | `02_climate_teleconnections_and_forecasts` |
| `fig_5_1` | **Figure 5.1** | 5.1 | Physical Teleconnection Mechanics: Pac | enso-driver-indices | `02_climate_teleconnections_and_forecasts` |

---

## 3. Data Sources & Provenance Inventory

All 23 catalogued data assets with their producer, licensing, and served parquet mappings:

| Provenance Key | Category | Producer | License | Served Parquets |
| :--- | :--- | :--- | :--- | :--- |
| `enso-driver-indices` | climate | [{'organization': 'NOAA Climate Prediction Center', 'name': None, 'url': 'https://www.cpc.ncep.noaa.gov/', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}] | Unknown | 3 parquets |
| `africa-precipitation-monthly-seasonal` | climate | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'Climate Hazards Center, UC Santa Barbara', 'name': None, 'url': 'https://www.chc.ucsb.edu/data/chirps', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | 3 parquets |
| `africa-spei-drought` | climate | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['licensor', 'producer', 'processor', 'point-of-contact']}] | Unknown | External / Gridded |
| `eastafrica-flood-jrc` | satellite | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'Source Cooperative / Radiant Earth Foundation', 'name': None, 'url': 'https://source.coop/nlebovits/jrc-glofas', 'email': None, 'roles': ['processor']}, {'organization': 'European Commission Joint Research Centre (JRC)', 'name': None, 'url': 'https://data.jrc.ec.europa.eu/', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | 1 parquets |
| `kenya-flood-gfm` | satellite | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'Copernicus Emergency Management Service (CEMS)', 'name': None, 'url': 'https://global-flood.emergency.copernicus.eu/', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | 1 parquets |
| `eastafrica-ndvi-modis` | satellite | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'NASA LP DAAC / USGS EROS', 'name': None, 'url': 'https://lpdaac.usgs.gov/products/mod13q1v061/', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | 1 parquets |
| `eastafrica-wrsi-fews` | satellite | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'USGS FEWS NET', 'name': None, 'url': 'https://earlywarning.usgs.gov/fews', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | External / Gridded |
| `kenya-flood-exposure-intersect` | satellite | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['producer', 'processor', 'licensor', 'point-of-contact']}] | Unknown | 2 parquets |
| `kenya-population-knbs-census` | demographics | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'Kenya National Bureau of Statistics (KNBS)', 'name': None, 'url': 'https://www.knbs.or.ke/', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | 1 parquets |
| `kenya-population-knbs-projections` | demographics | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['point-of-contact']}, {'organization': 'Kenya National Bureau of Statistics (KNBS)', 'name': None, 'url': 'https://www.knbs.or.ke/', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | External / Gridded |
| `kenya-population-worldpop` | demographics | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'WorldPop, University of Southampton', 'name': None, 'url': 'https://www.worldpop.org/', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | External / Gridded |
| `kenya-roads-osm` | spatial | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'OpenStreetMap contributors (Geofabrik extract)', 'name': None, 'url': 'https://www.openstreetmap.org/copyright', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | External / Gridded |
| `kenya-facilities-hotosm` | spatial | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'Humanitarian OpenStreetMap Team (via HDX)', 'name': None, 'url': 'https://data.humdata.org/organization/hot', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | External / Gridded |
| `kenya-power-grid-kplc` | spatial | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'Kenya Power and Lighting Company (KPLC), via energydata.info', 'name': None, 'url': 'https://energydata.info/dataset/kenya-kenya-electricity-network', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | External / Gridded |
| `kenya-admin-codab` | spatial | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}, {'organization': 'OCHA / Independent Electoral and Boundaries Commission (IEBC), via HDX', 'name': None, 'url': 'https://data.humdata.org/dataset/cod-ab-ken', 'email': None, 'roles': ['licensor', 'producer']}] | Unknown | 1 parquets |
| `crop-vop-intld15` | agri | [{'organization': 'Alliance of Bioversity International and CIAT', 'name': None, 'url': 'https://alliancebioversityciat.org/', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'International Food Policy Research Institute (IFPRI)', 'name': None, 'url': 'https://www.ifpri.org/', 'email': None, 'roles': ['producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}] | Unknown | 2 parquets |
| `livestock-vop` | agri | [{'organization': 'Food and Agriculture Organization of the United Nations (FAO)', 'name': None, 'url': 'https://www.fao.org/livestock-systems/global-distributions/en/', 'email': None, 'roles': ['producer', 'licensor']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}] | Unknown | 1 parquets |
| `knbs-napr` | agri | [{'organization': 'Kenya National Bureau of Statistics (KNBS)', 'name': None, 'url': 'https://www.knbs.or.ke/', 'email': None, 'roles': ['producer', 'licensor']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}] | Unknown | 4 parquets |
| `harveststat-crop-production` | agri | [{'organization': 'NASA Harvest / University of Maryland', 'name': None, 'url': 'https://github.com/HarvestStat/HarvestStat-Africa', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'Famine Early Warning Systems Network (FEWS NET)', 'name': None, 'url': 'https://fews.net/', 'email': None, 'roles': ['producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['point-of-contact']}] | Unknown | 1 parquets |
| `kenya-market-prices-fews` | markets | [{'organization': 'Famine Early Warning Systems Network (FEWS NET), USAID', 'name': None, 'url': 'https://fews.net/', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['point-of-contact']}] | Unknown | 1 parquets |
| `kenya-market-prices-kamis` | markets | [{'organization': 'Ministry of Agriculture and Livestock Development (MoALD), Kenya', 'name': None, 'url': 'https://kamis.kilimo.go.ke/', 'email': None, 'roles': ['producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['processor', 'point-of-contact']}] | Unknown | 1 parquets |
| `kenya-food-insecurity-ipc` | markets | [{'organization': 'Integrated Food Security Phase Classification (IPC) Global Partnership', 'name': None, 'url': 'https://www.ipcinfo.org/', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'Kenya Food Security Steering Group (KFSSG)', 'name': None, 'url': None, 'email': None, 'roles': ['producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['point-of-contact']}] | Unknown | 1 parquets |
| `kenya-county-gender-datasheets` | demographics | [{'organization': 'Kenya National Bureau of Statistics (KNBS)', 'name': None, 'url': 'https://www.knbs.or.ke/', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'State Department for Gender and Affirmative Action, Ministry of Gender, Culture and Children Services', 'name': None, 'url': None, 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'Council of Governors', 'name': None, 'url': None, 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'UN Women (Women Count)', 'name': None, 'url': 'https://data.unwomen.org/women-count', 'email': None, 'roles': ['licensor', 'producer']}, {'organization': 'SDGs Kenya Forum', 'name': None, 'url': None, 'email': None, 'roles': ['producer']}, {'organization': 'Alliance of Bioversity International and CIAT', 'name': 'Peter Steward', 'url': None, 'email': 'p.steward@cgiar.org', 'roles': ['point-of-contact']}] | Unknown | 2 parquets |

---

## 4. Controlled Vocabulary & Glossary Clusters

The 65 controlled vocabulary terms are partitioned into 5 thematic clusters:

1. **Equatorial Ocean Drivers & Teleconnections** (ENSO, RONI, ONI, IOD, DMI, Western-V, SST, SINTEX-F, IRI)
2. **Climatology, Seasons & Verification Statistics** (MAM, OND, JJAS, DJF, WMO Normal, Empirical Quantiles, Skewness, RPSS, LOOCV, Modal Hit Rate)
3. **Remote Sensing & Physical Hazards** (CHIRPS v3, Copernicus GFM, Sentinel-1 SAR, JRC Flood RP, MODIS NDVI, FEWS NET WRSI, SPEI-3)
4. **Agro-Economic, Markets & Early Warning** (VOP, KNBS NAPR, HarvestStat, ToT, rCSI, IPC, XBT Trade, KAMIS, KFSSG)
5. **Administrative, Gender & Institutional Governance** (ASAL, GESI, COD-AB, KMD, NDMA, KNBS, RCMRD, CDH Schema)

---

## 5. Next Steps: Transitioning to Step 2 (Schemas & Scaffolder)

Now that the complete inventory is codified in machine-readable JSON:
1. `docs/methods/inventory/figures_inventory.json`
2. `docs/methods/inventory/datasets_inventory.json`
3. `docs/methods/inventory/terms_inventory.json`

The **Card Scaffolder (`tools/scaffold_method_card.py`)** can directly consume these inventory files to auto-generate the 25 modular YAML card skeletons in `docs/methods/cards/` and initialize `docs/methods/glossary/terms.yml` deterministically.
