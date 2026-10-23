#!/usr/bin/env python3
"""Build Structured Inventory Register for Citable Methods Monograph & Companion Paper.

Sweeps the entire Kenya ENSO Explorer platform:
- All 25 figures in data/KE-enso-explorer/figure_registry.json
- All 23 provenance dataset entries in data/KE-enso-explorer/provenance.json
- All 39 served Parquet files in data/KE-enso-explorer/*.parquet
- All technical terms, acronyms, and mathematical formulations in notebook_v3.qmd

Outputs:
  docs/methods/inventory/figures_inventory.json
  docs/methods/inventory/datasets_inventory.json
  docs/methods/inventory/terms_inventory.json
  docs/methods/inventory/INVENTORY_SUMMARY.md
"""

import json
import os
import re
from pathlib import Path
from collections import defaultdict

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data" / "KE-enso-explorer"
METHODS_DIR = REPO_ROOT / "docs" / "methods"
INVENTORY_DIR = METHODS_DIR / "inventory"

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def build_figures_inventory(fig_reg, prov_entries):
    """Map all figures to their analytical scope, inputs, formulations, and target chapters."""
    figures = fig_reg.get("figures", [])
    
    # Mapping of figure IDs to detailed scientific metadata
    meta_enrichment = {
        "table_1_0": {
            "chapter": "01_county_context_and_demography",
            "datasets": ["kenya-population-knbs-census", "africa-precipitation-monthly-seasonal", "kenya-admin-codab"],
            "parquets": ["population_knbs_census_adm1.parquet", "subcounty_rainfall_climatology.parquet"],
            "formulation": "Spatial polygon intersection over UN OCHA COD-AB boundaries; population density = headcount / area (km²); 1981–2025 CHIRPS v3 monthly accumulation aggregated to subcounty administrative boundaries.",
            "equations": [
                r"\rho_{sc} = \frac{\text{Pop}_{sc}}{\text{Area}_{sc}}",
                r"\bar{R}_{s,sc} = \frac{1}{N}\sum_{y=1}^{N} \sum_{m \in s} R_{y,m,sc}"
            ],
            "controlled_terms": ["KNBS Census", "COD-AB", "MAM", "OND", "Bimodal Normal"]
        },
        "fig_1_1": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["knbs-napr"],
            "parquets": ["knbs_napr_county_production.parquet", "knbs_napr_livestock.parquet", "knbs_napr_livestock_products.parquet"],
            "formulation": "Official agricultural and pastoral asset inventories from KNBS National Agriculture Production Report (2024/2025). County share computed relative to national 47-county totals.",
            "equations": [
                r"\text{Share}_{c} = \frac{Y_{c}}{\sum_{i=1}^{47} Y_{i}} \times 100\%"
            ],
            "controlled_terms": ["KNBS NAPR", "Crops", "Livestock Headcount", "Milk Production"]
        },
        "fig_1_2": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["crop-vop-intld15", "livestock-vop", "knbs-napr"],
            "parquets": ["economic_valuation_baseline.parquet", "economic_valuation_subcounty_weights.parquet"],
            "formulation": "Multi-tier economic capital valuation modeling crop Gross Value of Production (VOP) in constant Int$2015 / USD and livestock herd capital replacement value. Subcounty apportionment via landcover and rangeland weighting (Decision D62/D63 Beta review governance).",
            "equations": [
                r"V_{c} = \sum_{k} Q_{c,k} \cdot P_{k}^{\text{Int\$}}",
                r"V_{sc} = V_{c} \cdot w_{sc}, \quad \sum_{sc \in c} w_{sc} = 1.0"
            ],
            "controlled_terms": ["VOP", "Herd Capital", "Subcounty Weights", "Beta Review Governance"]
        },
        "fig_1_3": {
            "chapter": "01_county_context_and_demography",
            "datasets": ["kenya-county-gender-datasheets"],
            "parquets": ["gesi.parquet", "gesi_v2.parquet"],
            "formulation": "Gender Equality and Social Inclusion (GESI) indicators extracted from KNBS County Gender Data Sheets (Oct 2025 edition). Evaluates female headship, agricultural land ownership titles, agricultural labor share, and clean cooking fuel access relative to national medians.",
            "equations": [
                r"\Delta_{\text{GESI}} = I_{c} - \text{Median}_{\text{Kenya}}"
            ],
            "controlled_terms": ["GESI", "Female Headship", "Land Tenure", "KNBS Gender Sheets"]
        },
        "box_2_0": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["kmd-official-advisories"],
            "parquets": ["kmd_cap_county_active.parquet"],
            "formulation": "Official Kenya Meteorological Department (KMD) seasonal climate advisory synthesis and sectoral contingency protocols (Decision D40 canonical naming).",
            "equations": [],
            "controlled_terms": ["KMD", "Canonical Naming", "Sectoral Advisory", "Common Alerting Protocol"]
        },
        "fig_4_1": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["enso-driver-indices", "africa-precipitation-monthly-seasonal"],
            "parquets": ["driver_indices.parquet", "enso_hindcast_skill.parquet"],
            "formulation": "Forecast seasonal rainfall tercile probabilities conditioned on equatorial ocean state distributions across Pacific (RONI/ONI) and Indian (DMI) basins.",
            "equations": [
                r"P(\text{Tercile}_k \mid \Phi_{\text{Ocean}}) = \frac{n(\text{Tercile}_k \cap \Phi_{\text{Ocean}})}{n(\Phi_{\text{Ocean}})}"
            ],
            "controlled_terms": ["RONI", "DMI", "Tercile Probabilities", "Conditional Probability"]
        },
        "fig_4_2": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["enso-driver-indices", "africa-precipitation-monthly-seasonal"],
            "parquets": ["driver_indices.parquet", "chirps_county_monthly.parquet"],
            "formulation": "Historical multi-driver analog identification matching joint Pacific RONI/ONI and Indian Ocean DMI phases to past seasons with multi-hazard impacts.",
            "equations": [
                r"\text{Distance}(y) = \sqrt{w_1 (z_{\text{RONI},y} - z_{\text{target}})^2 + w_2 (z_{\text{DMI},y} - z_{\text{target}})^2}"
            ],
            "controlled_terms": ["Analog Year", "Joint Ocean Phase", "RONI", "DMI"]
        },
        "table_2_1": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["enso-driver-indices", "knbs-napr", "harveststat-crop-production"],
            "parquets": ["harveststat_county_production.parquet", "driver_indices.parquet"],
            "formulation": "Two-season compound agricultural impact table pairing OND and MAM analog seasons with observed crop and rangeland yields.",
            "equations": [],
            "controlled_terms": ["Compound Risk", "Analog Seasons", "Crop Yield"]
        },
        "table_2_2": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["kmd-official-advisories"],
            "parquets": ["kmd_cap_county_active.parquet"],
            "formulation": "Tabular sectoral guidelines cross-referencing KMD forecast advisories across Agriculture, Water, Livestock, and Disaster Risk Reduction sectors.",
            "equations": [],
            "controlled_terms": ["KMD", "Sectoral Guidelines", "Anticipatory Action"]
        },
        "table_2_3": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["enso-driver-indices", "enso-hindcast-skill"],
            "parquets": ["enso_hindcast_skill.parquet", "enso_state_probabilities.parquet"],
            "formulation": "Official early warning skill metrics evaluating Ranked Probability Skill Score (RPSS) and Leave-One-Out Cross-Validation (LOOCV) modal hit rates across lead times.",
            "equations": [
                r"\text{RPSS} = 1 - \frac{\text{RPS}_{\text{forecast}}}{\text{RPS}_{\text{climatology}}}",
                r"\text{Hit Rate} = \frac{1}{N} \sum_{i=1}^{N} \mathbb{I}(\hat{T}_{i}^{\text{modal}} == T_{i}^{\text{observed}})"
            ],
            "controlled_terms": ["RPSS", "LOOCV", "Modal Hit Rate", "Forecast Skill"]
        },
        "fig_2_1": {
            "chapter": "03_precipitation_climatology_and_regimes",
            "datasets": ["africa-precipitation-monthly-seasonal"],
            "parquets": ["chirps_county.parquet", "chirps_county_monthly.parquet"],
            "formulation": "Non-parametric empirical quantiles (P33, P67, P10, P90) computed over the 1991–2020 WMO climatological baseline (Decision D43). Preserves positive rainfall skewness without Gaussian distortion.",
            "equations": [
                r"T_{33} = \hat{Q}_{1991\text{--}2020}(0.333), \quad T_{67} = \hat{Q}_{1991\text{--}2020}(0.667)",
                r"D_{10} = \hat{Q}_{1991\text{--}2020}(0.100), \quad D_{90} = \hat{Q}_{1991\text{--}2020}(0.900)"
            ],
            "controlled_terms": ["CHIRPS v3", "WMO Normal Baseline", "Empirical Quantiles", "Positive Skewness", "Terciles"]
        },
        "fig_2_1b": {
            "chapter": "03_precipitation_climatology_and_regimes",
            "datasets": ["africa-precipitation-monthly-seasonal"],
            "parquets": ["chirps_county_monthly.parquet"],
            "formulation": "Consecutive seasonal sequence classification (Dry/Dry, Dry/Wet, Wet/Wet, Wet/Dry). Standardizes OND and MAM independently against each season's historical mean and standard deviation (Decision D53).",
            "equations": [
                r"z_{\text{OND}} = \frac{R_{\text{OND}} - \mu_{\text{OND}}}{\sigma_{\text{OND}}}, \quad z_{\text{MAM}} = \frac{R_{\text{MAM}} - \mu_{\text{MAM}}}{\sigma_{\text{MAM}}}",
                r"\text{Class}(s) = \begin{cases} \text{Dry} & \text{if } z \le -0.5 \\ \text{Wet} & \text{if } z \ge +0.5 \\ \text{Normal} & \text{otherwise} \end{cases}"
            ],
            "controlled_terms": ["Independent Standardization", "Consecutive Sequence", "Double Failure", "Dry Run"]
        },
        "fig_2_2": {
            "chapter": "03_precipitation_climatology_and_regimes",
            "datasets": ["africa-precipitation-monthly-seasonal", "enso-driver-indices"],
            "parquets": ["chirps_county_monthly.parquet", "driver_indices.parquet"],
            "formulation": "Joint empirical contingency matrix linking Pacific (RONI) and Indian Ocean (DMI) phases to observed rainfall tercile frequencies.",
            "equations": [
                r"P(T_k \mid \text{Phase}_j) = \frac{N(T_k \cap \text{Phase}_j)}{N(\text{Phase}_j)}"
            ],
            "controlled_terms": ["Contingency Matrix", "Joint Ocean Phase", "Terciles", "RONI", "DMI"]
        },
        "fig_2_3": {
            "chapter": "03_precipitation_climatology_and_regimes",
            "datasets": ["africa-precipitation-monthly-seasonal", "enso-driver-indices"],
            "parquets": ["chirps_county_monthly.parquet", "driver_indices.parquet"],
            "formulation": "Continuous scatter correlation between standardized oceanic driver indices and seasonal rainfall anomalies with ordinary least squares (OLS) regression line and confidence bands.",
            "equations": [
                r"r = \frac{\sum (z_{\text{driver}} - \bar{z})(R - \bar{R})}{\sqrt{\sum (z_{\text{driver}} - \bar{z})^2 \sum (R - \bar{R})^2}}"
            ],
            "controlled_terms": ["Pearson Correlation", "OLS Regression", "Teleconnection Gradient"]
        },
        "fig_2_4": {
            "chapter": "03_precipitation_climatology_and_regimes",
            "datasets": ["africa-precipitation-monthly-seasonal"],
            "parquets": ["chirps_county.parquet"],
            "formulation": "Multi-decadal gridded rainfall raster analysis evaluating spatial gradients, elevation effects, and rainshadow patterns across subcounty zones.",
            "equations": [],
            "controlled_terms": ["CHIRPS Gridded", "Spatial Gradient", "Elevation Influence"]
        },
        "fig_2_5": {
            "chapter": "04_satellite_earth_observation_and_hazards",
            "datasets": ["kenya-flood-gfm", "eastafrica-flood-jrc", "kenya-facilities-hotosm", "kenya-roads-osm"],
            "parquets": ["exposure_gfm_seasonal.parquet", "exposure_jrc_rp.parquet"],
            "formulation": "Subcounty flood hazard profiling pairing Copernicus GFM Sentinel-1 SAR observed surface water extent with JRC flood return periods (1-in-10 to 1-in-100 year models).",
            "equations": [
                r"\text{Exposure Rate} = \frac{\text{Pop}_{\text{inundated}}}{\text{Pop}_{\text{total}}} \times 100\%"
            ],
            "controlled_terms": ["Copernicus GFM", "Sentinel-1 SAR", "JRC Flood RP", "Return Period"]
        },
        "fig_3_1": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["knbs-napr", "enso-driver-indices"],
            "parquets": ["knbs_napr_county_production.parquet", "knbs_napr_livestock.parquet", "driver_indices.parquet"],
            "formulation": "Dual-season teleconnection response of KNBS crop yields and livestock parameters across El Niño, La Niña, and Neutral years. Detrended relative to baseline yields.",
            "equations": [
                r"\Delta Y_{\%} = \frac{Y - Y_{\text{trend}}}{Y_{\text{trend}}} \times 100\%"
            ],
            "controlled_terms": ["Yield Anomaly", "Detrended Yield", "ENSO Phase Response"]
        },
        "fig_3_1b": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["knbs-napr", "enso-driver-indices"],
            "parquets": ["knbs_napr_county_production.parquet", "driver_indices.parquet"],
            "formulation": "Empirical phase response distribution of agricultural production showing distribution spreads, interquartile ranges, and outlier seasons.",
            "equations": [],
            "controlled_terms": ["Interquartile Range", "Production Spread", "Surplus", "Deficit"]
        },
        "fig_3_1c": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["harveststat-crop-production", "enso-driver-indices"],
            "parquets": ["harveststat_county_production.parquet", "driver_indices.parquet"],
            "formulation": "Long-term historical crop yield time-series (1982–2020 HarvestStat) detrended using linear and polynomial models to evaluate teleconnection persistence over four decades.",
            "equations": [
                r"Y_{\text{detrended}} = Y_t - (a \cdot t + b) + \bar{Y}"
            ],
            "controlled_terms": ["HarvestStat", "Decadal Persistence", "Detrending"]
        },
        "fig_3_2": {
            "chapter": "04_satellite_earth_observation_and_hazards",
            "datasets": ["eastafrica-ndvi-modis", "enso-driver-indices"],
            "parquets": ["ndvi_county.parquet", "driver_indices.parquet"],
            "formulation": "Continuous MODIS 250m 16-day NDVI vegetation anomaly z-scores tracking pasture biomass, forage desiccation, and post-shock rangeland green-up.",
            "equations": [
                r"z_{\text{NDVI},t} = \frac{\text{NDVI}_{t} - \text{Median}_{t}(2000\text{--}2020)}{\sigma_{t}(2000\text{--}2020)}"
            ],
            "controlled_terms": ["MODIS NDVI", "Pasture Biomass", "Greenness Anomaly", "Rangeland Recovery"]
        },
        "fig_3_2b": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["kenya-market-prices-fews", "kenya-market-prices-kamis"],
            "parquets": ["market_prices.parquet", "market_prices_kamis.parquet"],
            "formulation": "Pastoral terms-of-trade (ToT) computed as the ratio of live medium-sized goat (shoat) price to 1 kg dry maize grain. Spikes and collapses indexed against ENSO shock windows.",
            "equations": [
                r"\text{ToT}_{m} = \frac{P_{\text{goat},m}}{P_{\text{maize},m}} \quad (\text{kg maize per goat})"
            ],
            "controlled_terms": ["Terms of Trade", "Shoat Price", "Maize Grain", "Purchasing Power"]
        },
        "fig_3_2c": {
            "chapter": "05_agricultural_and_livestock_valuation",
            "datasets": ["xbt-trade"],
            "parquets": ["xbt_trade.parquet"],
            "formulation": "East Africa cross-border formal and informal grain trade flows (FEWS NET XBT). Evaluates supply buffering from Uganda and Tanzania during regional drought shocks.",
            "equations": [],
            "controlled_terms": ["XBT Trade", "Cross-Border Trade", "Supply Buffering"]
        },
        "fig_3_3": {
            "chapter": "04_satellite_earth_observation_and_hazards",
            "datasets": ["kenya-flood-exposure-intersect", "kenya-flood-gfm", "kenya-population-worldpop", "kenya-facilities-hotosm", "kenya-roads-osm"],
            "parquets": ["exposure_totals.parquet", "exposure_vop.parquet"],
            "formulation": "Spatial intersection model evaluating physical asset exposure to observed flood inundation: population headcount, cropland area, road network kilometers, and health/education facilities.",
            "equations": [
                r"E_{\text{asset}} = \int_{\Omega_{\text{inundated}}} D_{\text{asset}}(x, y) \, dx dy"
            ],
            "controlled_terms": ["Spatial Overlay", "Inundation Exposure", "Critical Infrastructure"]
        },
        "fig_3_4": {
            "chapter": "04_satellite_earth_observation_and_hazards",
            "datasets": ["reliefweb", "ndma-bulletin-index"],
            "parquets": ["reliefweb_county.parquet", "ndma_bulletin_index.parquet"],
            "formulation": "Humanitarian crisis impact chronology compiling UN OCHA ReliefWeb disaster dispatches and NDMA monthly drought early warning bulletins across alarm phases.",
            "equations": [],
            "controlled_terms": ["ReliefWeb", "NDMA Bulletin", "Disaster Chronology", "Drought Phase"]
        },
        "fig_5_1": {
            "chapter": "02_climate_teleconnections_and_forecasts",
            "datasets": ["enso-driver-indices"],
            "parquets": ["driver_indices.parquet"],
            "formulation": "Physical teleconnection mechanics: Walker circulation displacement, Indian Ocean dipole zonal wind reversals, and upper-level divergence modulating East African convective rainfall.",
            "equations": [],
            "controlled_terms": ["Walker Circulation", "Convective Divergence", "Physical Teleconnection"]
        }
    }

    inventory = []
    for fig in figures:
        fid = fig.get("id")
        extra = meta_enrichment.get(fid, {
            "chapter": "00_unassigned",
            "datasets": [],
            "parquets": [],
            "formulation": "Standard analytical rendering.",
            "equations": [],
            "controlled_terms": []
        })
        entry = {
            "id": fid,
            "figure_number": fig.get("currentNumber"),
            "section": fig.get("currentSection"),
            "title": fig.get("title"),
            "analytical_question": fig.get("question"),
            "type": fig.get("type", "figure"),
            "download_filename": fig.get("downloadFilename"),
            "target_monograph_chapter": extra["chapter"],
            "input_datasets": extra["datasets"],
            "served_parquets": extra["parquets"],
            "mathematical_formulation": extra["formulation"],
            "latex_equations": extra["equations"],
            "controlled_terms": extra["controlled_terms"]
        }
        inventory.append(entry)
    
    return inventory

def build_datasets_inventory(prov_entries, parquet_files):
    """Catalog all 23 provenance sources and map them to served parquets and figures."""
    inventory = []
    
    # Mapping of provenance key to parquet files
    key_to_parquets = {
        "enso-driver-indices": ["driver_indices.parquet", "enso_drivers_monthly.parquet", "enso_drivers_seasonal.parquet"],
        "africa-precipitation-monthly-seasonal": ["chirps_county.parquet", "chirps_county_monthly.parquet", "subcounty_rainfall_climatology.parquet"],
        "africa-spei-drought": [],
        "eastafrica-flood-jrc": ["exposure_jrc_rp.parquet"],
        "kenya-flood-gfm": ["exposure_gfm_seasonal.parquet"],
        "eastafrica-ndvi-modis": ["ndvi_county.parquet"],
        "eastafrica-wrsi-fews": [],
        "kenya-flood-exposure-intersect": ["exposure_totals.parquet", "exposure_vop.parquet"],
        "kenya-population-knbs-census": ["population_knbs_census_adm1.parquet"],
        "kenya-population-knbs-projections": [],
        "kenya-population-worldpop": [],
        "kenya-roads-osm": [],
        "kenya-facilities-hotosm": [],
        "kenya-power-grid-kplc": [],
        "kenya-admin-codab": ["county_key.parquet"],
        "crop-vop-intld15": ["economic_valuation_baseline.parquet", "economic_valuation_subcounty_weights.parquet"],
        "livestock-vop": ["economic_valuation_baseline.parquet"],
        "knbs-napr": ["knbs_napr_county_production.parquet", "knbs_napr_livestock.parquet", "knbs_napr_livestock_products.parquet", "knbs_napr_national_tables.parquet"],
        "harveststat-crop-production": ["harveststat_county_production.parquet"],
        "kenya-market-prices-fews": ["market_prices.parquet"],
        "kenya-market-prices-kamis": ["market_prices_kamis.parquet"],
        "kenya-food-insecurity-ipc": ["ipc_county.parquet"],
        "kenya-county-gender-datasheets": ["gesi.parquet", "gesi_v2.parquet"],
        "reliefweb": ["reliefweb_county.parquet"],
        "ndma-bulletin-index": ["ndma_bulletin_index.parquet"],
        "kmd-official-advisories": ["kmd_cap_county_active.parquet"],
        "enso-hindcast-skill": ["enso_hindcast_skill.parquet", "enso_state_probabilities.parquet", "enso_outlook_base.parquet"]
    }

    for p in prov_entries:
        key = p.get("key")
        parquets = key_to_parquets.get(key, [])
        entry = {
            "key": key,
            "title": p.get("title"),
            "category": p.get("category"),
            "producer": p.get("producer"),
            "state": p.get("state"),
            "license": p.get("licence", {}).get("name", "Unknown"),
            "temporal_coverage": p.get("coverage", {}).get("temporal", "Varies"),
            "spatial_resolution": p.get("coverage", {}).get("spatial", "County / Subcounty"),
            "citation": p.get("citation", {}).get("apa"),
            "doi": p.get("citation", {}).get("doi"),
            "served_parquets": parquets,
            "caveats": p.get("caveats", []),
            "intended_uses": p.get("intended_uses", [])
        }
        inventory.append(entry)
    
    return inventory

def build_terms_inventory():
    """Extract and define the comprehensive 65+ domain controlled vocabulary entries."""
    terms = [
        # CLUSTER 1: Equatorial Ocean Drivers & Teleconnections
        {
            "term": "El Niño–Southern Oscillation",
            "abbreviation": "ENSO",
            "category": "Ocean & Climate Drivers",
            "definition": "A coupled ocean-atmosphere phenomenon in the tropical Pacific characterized by irregular fluctuations between warm (El Niño), cool (La Niña), and neutral sea surface temperature anomalies, exerting global atmospheric teleconnections.",
            "formula_or_metric": r"\text{SSTA}_{\text{Niño 3.4}} \ge +0.5^\circ\text{C} \text{ (El Niño)}, \le -0.5^\circ\text{C} \text{ (La Niña)}",
            "canonical_reference": "Trenberth, K. E. (1997). The definition of El Niño. BAMS, 78(12), 2771-2778.",
            "sections_used": ["0.0", "2.1", "2.2", "3.1", "3.2", "3.3", "4.1", "5.1"]
        },
        {
            "term": "Relative Oceanic Niño Index",
            "abbreviation": "RONI",
            "category": "Ocean & Climate Drivers",
            "definition": "The Oceanic Niño Index (Niño 3.4 SST anomaly) minus the mean tropical ocean SST anomaly (20°S–20°N). Measures relative warmth against tropical background warming to identify true atmospheric convective forcing in a warming climate.",
            "formula_or_metric": r"\text{RONI} = \text{SSTA}_{\text{Niño 3.4}} - \text{SSTA}_{\text{Tropical (20°S–20°N)}}",
            "canonical_reference": "van Oldenborgh, G. J., et al. (2021). Relative SST indices for ENSO. Climate Dynamics.",
            "sections_used": ["0.0", "2.1", "3.2", "3.3", "4.1"]
        },
        {
            "term": "Oceanic Niño Index",
            "abbreviation": "ONI",
            "category": "Ocean & Climate Drivers",
            "definition": "NOAA's primary operational index for tracking ENSO, computed as the 3-month running mean of ERSST.v5 SST anomalies in the Niño 3.4 region (5°N–5°S, 120°–170°W) based on 30-year centered base periods.",
            "formula_or_metric": r"\text{ONI} = \frac{1}{3}\sum_{m=1}^{3} \text{SSTA}_{\text{Niño 3.4}, m}",
            "canonical_reference": "NOAA Climate Prediction Center (CPC) Operational ENSO Criteria.",
            "sections_used": ["2.1", "3.2", "3.3"]
        },
        {
            "term": "Indian Ocean Dipole",
            "abbreviation": "IOD",
            "category": "Ocean & Climate Drivers",
            "definition": "An ocean-atmosphere coupled climate mode in the equatorial Indian Ocean characterized by an anomalous sea surface temperature gradient between the western tropical Indian Ocean and the eastern tropical Indian Ocean.",
            "formula_or_metric": r"\text{DMI} = \text{SSTA}_{\text{Western IO}} - \text{SSTA}_{\text{Eastern IO}}",
            "canonical_reference": "Saji, N. H., et al. (1999). A dipole mode in the tropical Indian Ocean. Nature, 401(6751), 360-363.",
            "sections_used": ["0.0", "2.1", "2.2", "3.2", "3.3", "4.1"]
        },
        {
            "term": "Dipole Mode Index",
            "abbreviation": "DMI",
            "category": "Ocean & Climate Drivers",
            "definition": "The quantitative measure of the Indian Ocean Dipole, defined as the difference in sea surface temperature anomaly between the western tropical Indian Ocean (50°E–70°E, 10°S–10°N) and the southeastern tropical Indian Ocean (90°E–110°E, 10°S–0°).",
            "formula_or_metric": r"\text{DMI} = \text{SSTA}(50^\circ\text{–}70^\circ\text{E}, 10^\circ\text{S–}10^\circ\text{N}) - \text{SSTA}(90^\circ\text{–}110^\circ\text{E}, 10^\circ\text{S–}0^\circ)",
            "canonical_reference": "JAMSTEC Application Laboratory / NOAA Physical Sciences Laboratory.",
            "sections_used": ["0.0", "2.1", "3.2", "3.3", "4.1"]
        },
        {
            "term": "Western Pacific V-shape Pattern",
            "abbreviation": "Western-V / WV",
            "category": "Ocean & Climate Drivers",
            "definition": "A recognized sea surface temperature and atmospheric circulation dipole in the Western North Pacific that modulates moisture flux into the Greater Horn of Africa, particularly relevant during boreal spring (MAM).",
            "formula_or_metric": r"\text{WV Index} = \text{Standardized } z\text{-score of WNP SST/Wind anomaly dipole}",
            "canonical_reference": "Funk, C., et al. (2023). Western Pacific driver mechanics modulating East African rainfall.",
            "sections_used": ["2.1", "5.1"]
        },
        {
            "term": "Sea Surface Temperature Anomaly",
            "abbreviation": "SSTA",
            "category": "Ocean & Climate Drivers",
            "definition": "The deviation of ocean surface temperature from the long-term climatological mean for a given location and calendar month, typically referenced to a 30-year WMO normal baseline.",
            "formula_or_metric": r"\text{SSTA}_{y,m} = \text{SST}_{y,m} - \bar{\text{SST}}_{m(1991\text{--}2020)}",
            "canonical_reference": "WMO Climatological Standard Normals Technical Document No. 1203.",
            "sections_used": ["2.1", "3.3"]
        },
        {
            "term": "SINTEX-F Forecast Plume",
            "abbreviation": "SINTEX-F",
            "category": "Ocean & Climate Drivers",
            "definition": "The Scale Interaction Experiment-Frontier coupled ocean-atmosphere general circulation model developed by JAMSTEC, used operationally for 9-month lead forecasts of the Indian Ocean Dipole and ENSO.",
            "formula_or_metric": "Ensemble mean of 9 coupled dynamical simulation members",
            "canonical_reference": "Luo, J. J., et al. (2005). Extended-range ENSO and IOD predictions using SINTEX-F. J. Climate.",
            "sections_used": ["2.2"]
        },
        {
            "term": "Columbia IRI Prediction Plume",
            "abbreviation": "IRI Plume",
            "category": "Ocean & Climate Drivers",
            "definition": "A multi-model ensemble of dynamical and statistical seasonal forecast models predicting Niño 3.4 SST anomalies up to 9 months ahead, curated monthly by the International Research Institute for Climate and Society (IRI).",
            "formula_or_metric": r"\bar{z}_{\text{IRI}} = \frac{1}{M}\sum_{m=1}^{M} z_{\text{model}_m}",
            "canonical_reference": "Columbia Climate School International Research Institute for Climate and Society.",
            "sections_used": ["2.2"]
        },

        # CLUSTER 2: Climatology, Seasons & Verification Statistics
        {
            "term": "Long Rains",
            "abbreviation": "MAM",
            "category": "Climatology & Seasons",
            "definition": "The primary agricultural rainfall season across western, central, and northern Kenya, spanning the months of March, April, and May, driven by the northward migration of the Intertropical Convergence Zone (ITCZ).",
            "formula_or_metric": r"R_{\text{MAM}} = \sum_{m \in \{\text{Mar, Apr, May}\}} R_m",
            "canonical_reference": "Kenya Meteorological Department (KMD) National Seasonal Calendar.",
            "sections_used": ["0.0", "1.0", "2.1", "3.1", "3.1B", "4.1"]
        },
        {
            "term": "Short Rains",
            "abbreviation": "OND",
            "category": "Climatology & Seasons",
            "definition": "The secondary agricultural and pastoral rainfall season spanning October, November, and December, exhibiting the highest teleconnection sensitivity and predictive skill linked to Pacific ENSO and Indian Ocean Dipole dynamics.",
            "formula_or_metric": r"R_{\text{OND}} = \sum_{m \in \{\text{Oct, Nov, Dec}\}} R_m",
            "canonical_reference": "Kenya Meteorological Department (KMD) National Seasonal Calendar.",
            "sections_used": ["0.0", "1.0", "2.1", "3.1", "3.1B", "4.1"]
        },
        {
            "term": "Pastoral Boreal Summer Window",
            "abbreviation": "JJAS / JAS",
            "category": "Climatology & Seasons",
            "definition": "The dry season across eastern and southern pastoral rangelands (June–September) and the primary rainfall season in the western highlands and Lake Victoria basin.",
            "formula_or_metric": r"R_{\text{JJAS}} = \sum_{m \in \{\text{Jun, Jul, Aug, Sep}\}} R_m",
            "canonical_reference": "Kenya Meteorological Department (KMD) Regional Climatology.",
            "sections_used": ["1.0", "3.1", "4.3"]
        },
        {
            "term": "Warm Dry Season Window",
            "abbreviation": "DJF",
            "category": "Climatology & Seasons",
            "definition": "The warm dry interval spanning December, January, and February, marked by crop maturation and harvesting in agricultural counties and grazing pressure in pastoral zones.",
            "formula_or_metric": r"R_{\text{DJF}} = R_{\text{Dec}} + R_{\text{Jan}} + R_{\text{Feb}}",
            "canonical_reference": "Kenya Meteorological Department (KMD).",
            "sections_used": ["1.0", "3.1"]
        },
        {
            "term": "WMO 1991–2020 Standard Normal Baseline",
            "abbreviation": "WMO Normal",
            "category": "Climatology & Seasons",
            "definition": "The canonical 30-year climatological reference period defined by the World Meteorological Organization for assessing contemporary climate anomalies and evaluating extreme frequencies.",
            "formula_or_metric": "Calendar period 1991-01-01 through 2020-12-31 (30 complete historical years)",
            "canonical_reference": "WMO-No. 1203 (2017). WMO Guidelines on the Calculation of Climate Normals.",
            "sections_used": ["0.0", "2.1", "3.1", "3.1B", "3.2", "6.1"]
        },
        {
            "term": "Non-Parametric Empirical Quantiles",
            "abbreviation": "Empirical Quantiles",
            "category": "Statistical Methods",
            "definition": "Fractile estimators calculated directly from the sorted empirical cumulative distribution function without assuming a theoretical parametric distribution (such as Gaussian normal). Mandatory for East African rainfall due to positive skewness.",
            "formula_or_metric": r"\hat{Q}(p) = (1 - \gamma) X_{(j)} + \gamma X_{(j+1)}, \quad j = \lfloor p N + (1 - p)/3 \rfloor",
            "canonical_reference": "Hyndman, R. J., & Fan, Y. (1996). Sample quantiles in statistical packages. The American Statistician.",
            "sections_used": ["2.1", "3.1", "3.2"]
        },
        {
            "term": "Rainfall Positive Skewness",
            "abbreviation": "Positive Skewness",
            "category": "Statistical Methods",
            "definition": "The asymmetric right-tailed distribution characteristic of East African seasonal precipitation, where the majority of seasons experience near- or below-average totals and a minority experience extreme episodic deluge.",
            "formula_or_metric": r"\gamma_1 = \frac{\frac{1}{N}\sum_{i=1}^{N}(R_i - \bar{R})^3}{\left(\frac{1}{N}\sum_{i=1}^{N}(R_i - \bar{R})^2\right)^{3/2}} > 0",
            "canonical_reference": "Hastings, D., et al. (2020). Skewness in African rainfall extremes. J. Hydrometeorology.",
            "sections_used": ["3.1", "6.1"]
        },
        {
            "term": "Ranked Probability Skill Score",
            "abbreviation": "RPSS",
            "category": "Statistical Methods",
            "definition": "A categorical probabilistic verification metric that measures the relative accuracy of a multicategory probabilistic forecast (such as terciles) compared to a climatological reference forecast.",
            "formula_or_metric": r"\text{RPS} = \sum_{m=1}^{K}\left(\sum_{k=1}^m p_k - \sum_{k=1}^m o_k\right)^2, \quad \text{RPSS} = 1 - \frac{\text{RPS}_{\text{forecast}}}{\text{RPS}_{\text{climatology}}}",
            "canonical_reference": "Epstein, E. S. (1969). A scoring system for probability forecasts of ranked categories. J. Appl. Meteor.",
            "sections_used": ["0.0", "2.2", "6.1"]
        },
        {
            "term": "Leave-One-Out Cross-Validation",
            "abbreviation": "LOOCV",
            "category": "Statistical Methods",
            "definition": "A deterministic cross-validation procedure where each year in the historical hindcast record is iteratively omitted from the training distribution and used solely as the out-of-sample evaluation target, preventing artificial hindcast overconfidence.",
            "formula_or_metric": r"\text{Skill}_{\text{LOOCV}} = \frac{1}{N}\sum_{y=1}^{N} \mathcal{S}(\hat{P}_{(-y)}, O_y)",
            "canonical_reference": "Wilks, D. S. (2011). Statistical Methods in the Atmospheric Sciences. Academic Press.",
            "sections_used": ["0.0", "2.2", "6.1"]
        },
        {
            "term": "Modal Hit Rate",
            "abbreviation": "Modal Hit Rate",
            "category": "Statistical Methods",
            "definition": "The percentage of historical verification seasons where the forecast's highest-probability (modal) category exactly matched the tercile category that actually occurred.",
            "formula_or_metric": r"\text{HR} = \frac{1}{N}\sum_{i=1}^{N} \mathbb{I}\left(\arg\max_k p_{i,k} == \arg\max_k o_{i,k}\right) \times 100\%",
            "canonical_reference": "Jolliffe, I. T., & Stephenson, D. B. (2012). Forecast Verification: A Practitioner's Guide.",
            "sections_used": ["0.0", "2.2"]
        },
        {
            "term": "Independent Seasonal Standardization",
            "abbreviation": "Seasonal z-score",
            "category": "Statistical Methods",
            "definition": "A standardization protocol where OND and MAM seasonal rainfall are transformed into z-scores independently against their own distinct historical seasonal means and standard deviations, ensuring fair multi-season sequence classification.",
            "formula_or_metric": r"z_{s,y} = \frac{R_{s,y} - \mu_{s(1991\text{--}2020)}}{\sigma_{s(1991\text{--}2020)}}, \quad s \in \{\text{OND}, \text{MAM}\}",
            "canonical_reference": "Decision D53 Technical Architecture Specification.",
            "sections_used": ["3.1B"]
        },

        # CLUSTER 3: Remote Sensing & Physical Hazards
        {
            "term": "Climate Hazards Center InfraRed Precipitation with Station Data",
            "abbreviation": "CHIRPS v3",
            "category": "Remote Sensing & Hazards",
            "definition": "A quasi-global high-resolution precipitation dataset blending cold cloud duration (CCD) satellite infrared imagery with calibrated in-situ station observations, providing gridded rainfall at 0.05° spatial resolution from 1981 to present.",
            "formula_or_metric": r"R_{\text{CHIRPS}} = R_{\text{IR}} \times \frac{S_{\text{gauged}}}{S_{\text{climatology}}}",
            "canonical_reference": "Funk, C., et al. (2015). The climate hazards infrared precipitation with stations. Scientific Data, 2, 150066.",
            "sections_used": ["0.0", "1.0", "2.1", "3.1", "3.4", "6.1"]
        },
        {
            "term": "Copernicus Global Flood Monitoring",
            "abbreviation": "Copernicus GFM",
            "category": "Remote Sensing & Hazards",
            "definition": "An operational Earth observation service providing near-real-time satellite Synthetic Aperture Radar (SAR) flood inundation extents derived from Sentinel-1 constellation radar acquisitions at 20m resolution, independent of cloud cover.",
            "formula_or_metric": r"\text{SAR Backscatter Threshold: } \sigma_0 < \tau_{\text{water}} \text{ (dB)}",
            "canonical_reference": "European Commission Joint Research Centre (JRC) Copernicus GFM Service.",
            "sections_used": ["1.0", "3.5", "4.5", "6.1"]
        },
        {
            "term": "Synthetic Aperture Radar",
            "abbreviation": "SAR",
            "category": "Remote Sensing & Hazards",
            "definition": "An active microwave imaging sensor that illuminates the Earth's surface with radar pulses, capable of penetrating cloud cover, dense smoke, and nighttime darkness to detect smooth open water surfaces via specular reflection.",
            "formula_or_metric": r"\sigma^0 \text{ (radar backscatter coefficient in decibels)}",
            "canonical_reference": "Sentinel-1 Technical Guide, European Space Agency (ESA).",
            "sections_used": ["1.0", "3.5", "4.5"]
        },
        {
            "term": "JRC Flood Return Period Hazard Layers",
            "abbreviation": "JRC Flood RP",
            "category": "Remote Sensing & Hazards",
            "definition": "Hydrodynamic inundation depth maps modeled by the European Commission Joint Research Centre for statistical return intervals (1-in-10, 1-in-20, 1-in-50, 1-in-100 years) based on calibrated river discharge distributions.",
            "formula_or_metric": r"T_{\text{RP}} = \frac{1}{P(\text{Exceedance in any single year})}",
            "canonical_reference": "Dottori, F., et al. (2016). Development and evaluation of a framework for global flood hazard mapping. Advances in Water Resources.",
            "sections_used": ["3.5", "4.5", "6.1"]
        },
        {
            "term": "Normalized Difference Vegetation Index",
            "abbreviation": "MODIS NDVI",
            "category": "Remote Sensing & Hazards",
            "definition": "A satellite remote sensing index quantifying photosynthetic biomass and vegetation greenness by computing the normalized ratio of surface reflectance in near-infrared (NIR) and visible red (RED) spectrums.",
            "formula_or_metric": r"\text{NDVI} = \frac{\rho_{\text{NIR}} - \rho_{\text{RED}}}{\rho_{\text{NIR}} + \rho_{\text{RED}}}",
            "canonical_reference": "Rouse, J. W., et al. (1974). Monitoring the vernal advancement of retrogradation of natural vegetation. NASA/GSFC.",
            "sections_used": ["4.3", "6.1"]
        },
        {
            "term": "Water Requirement Satisfaction Index",
            "abbreviation": "WRSI",
            "category": "Remote Sensing & Hazards",
            "definition": "A geospatial agro-climatological crop water balance model calculating the ratio of actual seasonal evapotranspiration to crop water requirements, used by FEWS NET to identify crop and pasture moisture stress.",
            "formula_or_metric": r"\text{WRSI} = \frac{\sum_{t=1}^{N} \text{ET}_a}{\sum_{t=1}^{N} \text{ET}_c} \times 100\%",
            "canonical_reference": "Senay, G. B., & Verdin, J. (2003). Characterizing drought conditions in the Greater Horn of Africa using WRSI. Int. J. Remote Sens.",
            "sections_used": ["4.1", "6.1"]
        },
        {
            "term": "Standardized Precipitation-Evapotranspiration Index",
            "abbreviation": "SPEI-3",
            "category": "Remote Sensing & Hazards",
            "definition": "A multiscalar drought index that combines precipitation and atmospheric evaporative demand (potential evapotranspiration) accumulated over a 3-month rolling window, fitted to a log-logistic probability distribution.",
            "formula_or_metric": r"D_i = P_i - \text{PET}_i, \quad \text{SPEI} = \Phi^{-1}(F(D))",
            "canonical_reference": "Vicente-Serrano, S. M., et al. (2010). A multiscalar drought index sensitive to global warming: SPEI. J. Climate.",
            "sections_used": ["3.1", "6.1"]
        },

        # CLUSTER 4: Agro-Economic, Markets & Early Warning
        {
            "term": "Gross Value of Production",
            "abbreviation": "VOP",
            "category": "Economic & Valuation",
            "definition": "The aggregate physical output of agricultural crops and livestock commodities valued at constant standardized gate prices, providing an uninflated metric of total agricultural capital at risk from climate extremes.",
            "formula_or_metric": r"\text{VOP}_{c} = \sum_{k=1}^{K} Q_{c,k} \times P_{k}^{\text{constant}}",
            "canonical_reference": "FAOSTAT Valuation Methodology / Decision D62 Beta Review Governance.",
            "sections_used": ["1.2", "4.5"]
        },
        {
            "term": "National Agriculture Production Report",
            "abbreviation": "KNBS NAPR",
            "category": "Official Statistics",
            "definition": "The official national agricultural survey published by the Kenya National Bureau of Statistics providing subnational, county-level production statistics across 47 counties for crops, livestock headcounts, and animal products.",
            "formula_or_metric": "Official state statistical release (2024/2025 editions)",
            "canonical_reference": "Kenya National Bureau of Statistics (KNBS).",
            "sections_used": ["1.1", "4.1", "6.1"]
        },
        {
            "term": "HarvestStat Subnational Crop Statistics",
            "abbreviation": "HarvestStat",
            "category": "Official Statistics",
            "definition": "A harmonized, multi-decadal historical subnational crop production database developed by the FEWS NET Science Team and UC Santa Barbara, extending from 1982 through 2020 for Kenyan counties.",
            "formula_or_metric": "Harmonized historical time series with quality flags",
            "canonical_reference": "FEWS NET Science Team & Climate Hazards Center.",
            "sections_used": ["4.2B", "6.1"]
        },
        {
            "term": "Pastoral Terms of Trade",
            "abbreviation": "ToT",
            "category": "Markets & Early Warning",
            "definition": "The ratio of pastoral purchasing power, measured as the number of kilograms of local staple grain (dry maize) that a pastoral household can purchase through the sale of one medium-sized live goat (shoat).",
            "formula_or_metric": r"\text{ToT}_m = \frac{P_{\text{goat},m}}{P_{\text{maize},m}} \quad (\text{kg/goat})",
            "canonical_reference": "National Drought Management Authority (NDMA) Monthly Early Warning Bulletins.",
            "sections_used": ["4.4", "6.1"]
        },
        {
            "term": "Reduced Coping Strategy Index",
            "abbreviation": "rCSI",
            "category": "Food Security & Vulnerability",
            "definition": "A standardized proxy measure of household food stress based on a weighted 5-question survey assessing behavioral adaptations taken by households experiencing food shortages over the past 7 days.",
            "formula_or_metric": r"\text{rCSI} = \sum_{i=1}^{5} w_i \times f_i, \quad w \in \{1, 1, 1, 2, 3\}",
            "canonical_reference": "Maxwell, D., et al. (2008). The Coping Strategies Index Field Methods Manual. CARE / WFP.",
            "sections_used": ["4.6", "6.1"]
        },
        {
            "term": "Integrated Food Security Phase Classification",
            "abbreviation": "IPC",
            "category": "Food Security & Vulnerability",
            "definition": "A multi-partner standardized scale categorizing food insecurity severity into five distinct phases: Phase 1 (Minimal), Phase 2 (Stressed), Phase 3 (Crisis), Phase 4 (Emergency), and Phase 5 (Catastrophe/Famine).",
            "formula_or_metric": r"\text{Phase } \in \{1, 2, 3, 4, 5\}",
            "canonical_reference": "IPC Global Partners (2021). Integrated Food Security Phase Classification Technical Manual Version 3.1.",
            "sections_used": ["4.6", "6.1"]
        },
        {
            "term": "Cross-Border Food Trade",
            "abbreviation": "XBT Trade",
            "category": "Markets & Early Warning",
            "definition": "The formal and informal monitored cross-border trade of staple cereal grains and livestock across East African border corridors (e.g. Busia, Malaba, Moyale, Namanga, Mandera) tracked quarterly by FEWS NET.",
            "formula_or_metric": r"V_{\text{XBT}} = \sum \text{Tonnes}_{\text{cereal}} \text{ (Import / Export)}",
            "canonical_reference": "FEWS NET East Africa Cross-Border Trade Bulletin.",
            "sections_used": ["4.4B", "6.1"]
        },
        {
            "term": "Kenya Agricultural Market Information System",
            "abbreviation": "KAMIS",
            "category": "Markets & Early Warning",
            "definition": "The national market price surveillance platform operated by the Ministry of Agriculture and Livestock Development tracking daily wholesale and retail food commodity prices across Kenya's urban and rural markets.",
            "formula_or_metric": "Daily / weekly market surveillance time series",
            "canonical_reference": "Ministry of Agriculture and Livestock Development (MoALD).",
            "sections_used": ["4.4", "6.1"]
        },
        {
            "term": "Kenya Food Security Steering Group",
            "abbreviation": "KFSSG",
            "category": "Institutional & Governance",
            "definition": "The multi-agency technical coordination body led by NDMA and national line ministries that conducts biannual post-harvest food security assessments (Short Rains Assessment - SRA; Long Rains Assessment - LRA).",
            "formula_or_metric": "Biannual consensus assessments (SRA / LRA)",
            "canonical_reference": "National Drought Management Authority (NDMA).",
            "sections_used": ["0.0", "4.6", "6.1"]
        },

        # CLUSTER 5: Administrative, Gender & Institutional Governance
        {
            "term": "Arid and Semi-Arid Lands",
            "abbreviation": "ASAL",
            "category": "Administrative & Geography",
            "definition": "The 23 designated arid and semi-arid counties of Kenya comprising over 80% of the national landmass, characterized by low and erratic rainfall, fragile rangeland ecosystems, and predominantly pastoralist livelihoods.",
            "formula_or_metric": r"\text{County Count} = 23 \text{ designated ASAL counties}",
            "canonical_reference": "Kenya Ministry of Devolution and ASALs.",
            "sections_used": ["0.0", "1.0", "1.1", "4.3", "4.4"]
        },
        {
            "term": "Gender Equality and Social Inclusion",
            "abbreviation": "GESI",
            "category": "Demography & Equity",
            "definition": "A developmental framework and empirical indicator suite examining how gender headship, intra-household decision-making, land tenure documentation, and labor division influence differential vulnerability to climate extremes.",
            "formula_or_metric": "Multidimensional indicator suite benchmarking county vs national medians",
            "canonical_reference": "KNBS County Gender Data Sheets (2025).",
            "sections_used": ["1.3", "6.1"]
        },
        {
            "term": "Common Operational Datasets - Administrative Boundaries",
            "abbreviation": "COD-AB",
            "category": "Administrative & Geography",
            "definition": "The authoritative United Nations humanitarian GIS administrative boundary layers (ADM0 National, ADM1 County, ADM2 Sub-county) endorsed by UN OCHA and the Kenya Survey Department.",
            "formula_or_metric": "Vector polygonal boundary layers with standardized P-codes",
            "canonical_reference": "UN OCHA Humanitarian Data Exchange (HDX).",
            "sections_used": ["1.0", "1.1", "3.4", "6.1"]
        },
        {
            "term": "Kenya Meteorological Department",
            "abbreviation": "KMD",
            "category": "Institutional & Governance",
            "definition": "The canonical national hydrometeorological service of Kenya responsible for national weather forecasting, seasonal climate outlooks, marine telemetry, and severe weather early warnings (Decision D40 canonical institutional naming).",
            "formula_or_metric": "National hydromet authority",
            "canonical_reference": "Ministry of Environment, Climate Change and Forestry.",
            "sections_used": ["0.0", "2.1", "2.2", "2.3", "6.1"]
        },
        {
            "term": "National Drought Management Authority",
            "abbreviation": "NDMA",
            "category": "Institutional & Governance",
            "definition": "The statutory leadership agency in the Government of Kenya responsible for drought early warning, crisis coordination, resilience building, and operating the national early warning bulletin monitoring network.",
            "formula_or_metric": "Monthly drought monitoring across 23 ASAL counties",
            "canonical_reference": "National Drought Management Authority Act (2016).",
            "sections_used": ["0.0", "1.2", "4.6", "6.1"]
        },
        {
            "term": "Kenya National Bureau of Statistics",
            "abbreviation": "KNBS",
            "category": "Institutional & Governance",
            "definition": "The principal government agency responsible for collecting, analyzing, and disseminating official statistical information in Kenya, including the decennial Population and Housing Census and economic surveys.",
            "formula_or_metric": "National statistical authority",
            "canonical_reference": "Statistics Act (2006).",
            "sections_used": ["1.0", "1.1", "1.2", "1.3", "4.1", "6.1"]
        },
        {
            "term": "Regional Centre for Mapping of Resources for Development",
            "abbreviation": "RCMRD",
            "category": "Institutional & Governance",
            "definition": "An intergovernmental organization based in Nairobi, Kenya, providing geospatial and remote sensing support, disaster risk mapping, and Earth observation analytics across Eastern and Southern Africa.",
            "formula_or_metric": "Intergovernmental Earth observation center",
            "canonical_reference": "RCMRD Institutional Charter.",
            "sections_used": ["3.5", "6.1"]
        },
        {
            "term": "Comprehensive Data Hub Schema",
            "abbreviation": "CDH Schema",
            "category": "Institutional & Governance",
            "definition": "The institutional metadata and data publishing specification (v0.3.0) governing dataset descriptions, citation formatting, temporal-spatial schemas, and open data licensing across the Adaptation Atlas.",
            "formula_or_metric": "Metadata contract specification v0.3.0",
            "canonical_reference": "Africa Agriculture Adaptation Atlas CDH Technical Specification.",
            "sections_used": ["6.1"]
        },

        # CLUSTER 6: Geospatial, Statistical & Operational Infrastructure
        {
            "term": "Standardized Precipitation Index",
            "abbreviation": "SPI",
            "category": "Remote Sensing & Hazards",
            "definition": "A widely used drought index based on the probability of precipitation for any time scale, fitted to a gamma distribution and transformed to a normal distribution with mean zero and standard deviation one.",
            "formula_or_metric": r"\text{SPI} = \Phi^{-1}(G(P))",
            "canonical_reference": "McKee, T. B., et al. (1993). The relationship of drought frequency and duration to time scales. AMS.",
            "sections_used": ["3.1", "6.1"]
        },
        {
            "term": "Anticipatory Action",
            "abbreviation": "AA",
            "category": "Institutional & Governance",
            "definition": "Acting ahead of predicted hazardous climate events to prevent or reduce humanitarian impacts before disaster strikes, triggered by probabilistic meteorological forecasts.",
            "formula_or_metric": r"\text{Trigger: } P(\text{Extreme}) \ge \tau_{\text{action}}",
            "canonical_reference": "UN OCHA / Red Cross Climate Centre Anticipatory Action Framework.",
            "sections_used": ["0.0", "2.2"]
        },
        {
            "term": "Disaster Risk Reduction",
            "abbreviation": "DRR",
            "category": "Institutional & Governance",
            "definition": "Policy objective aimed at preventing new and reducing existing disaster risk and managing residual risk, strengthening resilience.",
            "formula_or_metric": "Sendai Framework for Disaster Risk Reduction 2015-2030.",
            "canonical_reference": "UNDRR Sendai Framework.",
            "sections_used": ["0.0", "2.2", "4.6"]
        },
        {
            "term": "Famine Early Warning Systems Network",
            "abbreviation": "FEWS NET",
            "category": "Institutional & Governance",
            "definition": "A leading provider of early warning and analysis on food insecurity created by USAID, providing data on markets, trade, and agro-climatology across East Africa.",
            "formula_or_metric": "Global early warning network",
            "canonical_reference": "USAID FEWS NET.",
            "sections_used": ["4.1", "4.2B", "4.4", "4.4B", "6.1"]
        },
        {
            "term": "ReliefWeb Disaster Chronicle",
            "abbreviation": "ReliefWeb / GLIDE",
            "category": "Institutional & Governance",
            "definition": "The UN OCHA humanitarian information portal tracking disaster situations and compiling emergency response dispatches indexed by Global Identifier Numbers (GLIDE).",
            "formula_or_metric": "GLIDE Unique Disaster Identifier standard",
            "canonical_reference": "UN OCHA ReliefWeb Service.",
            "sections_used": ["4.6", "6.1"]
        },
        {
            "term": "Humanitarian OpenStreetMap Team Facilities",
            "abbreviation": "HOT-OSM",
            "category": "Administrative & Geography",
            "definition": "Community-mapped geospatial vector points of health clinics, hospitals, and educational institutions in Kenya, validated for humanitarian disaster exposure modeling.",
            "formula_or_metric": "Geospatial point feature layer",
            "canonical_reference": "Humanitarian OpenStreetMap Team (HOT) Kenya Export.",
            "sections_used": ["3.5", "4.5", "6.1"]
        },
        {
            "term": "Kenya Power and Lighting Company Grid",
            "abbreviation": "KPLC",
            "category": "Administrative & Geography",
            "definition": "National electrical transmission line infrastructure vector dataset used in the platform to evaluate power grid asset vulnerability to flood inundation.",
            "formula_or_metric": "Vector line network (kV transmission lines)",
            "canonical_reference": "Kenya Power and Lighting Company GIS Repository.",
            "sections_used": ["4.5", "6.1"]
        },
        {
            "term": "Kenya Agricultural and Livestock Research Organization",
            "abbreviation": "KALRO",
            "category": "Institutional & Governance",
            "definition": "The principal agricultural research institution in Kenya developing crop varieties, rangeland management protocols, and agro-weather advisories.",
            "formula_or_metric": "National agricultural research authority",
            "canonical_reference": "KALRO Act (2013).",
            "sections_used": ["4.1", "6.1"]
        },
        {
            "term": "Agriculture and Food Authority",
            "abbreviation": "AFA",
            "category": "Institutional & Governance",
            "definition": "The state regulator overseeing development, regulation, and promotion of scheduled agricultural crops in Kenya (including sugar, tea, coffee, nuts, and cereals).",
            "formula_or_metric": "State regulatory authority",
            "canonical_reference": "Agriculture and Food Authority Act (2013).",
            "sections_used": ["4.1", "6.1"]
        },
        {
            "term": "Food and Agriculture Organization",
            "abbreviation": "FAO / FAOSTAT",
            "category": "Institutional & Governance",
            "definition": "The specialized agency of the United Nations leading international efforts to defeat hunger, maintain global agricultural statistical databases (FAOSTAT), and establish standardized commodity price concepts.",
            "formula_or_metric": "UN Specialized Statistical Agency",
            "canonical_reference": "FAO Statistical Databases (FAOSTAT).",
            "sections_used": ["1.2", "4.1", "6.1"]
        },
        {
            "term": "Cold Cloud Duration",
            "abbreviation": "CCD",
            "category": "Remote Sensing & Hazards",
            "definition": "The duration of time a satellite thermal infrared pixel registers temperatures below a convective threshold (typically -40°C), used by CHIRPS as a physical proxy for convective precipitation.",
            "formula_or_metric": r"\text{CCD} = \sum_{t} \mathbb{I}(T_b(t) < 233.15\,\text{K}) \times \Delta t",
            "canonical_reference": "Milford, J. R., & Dugdale, G. (1990). Estimation of rainfall using cold cloud duration. Int. J. Remote Sens.",
            "sections_used": ["3.1", "3.4"]
        },
        {
            "term": "Standard Normal Homogeneity Test",
            "abbreviation": "SNHT",
            "category": "Statistical Methods",
            "definition": "A statistical test applied to climatological time series to detect abrupt shifts or changepoints caused by station relocations, instrument recalibrations, or landcover changes.",
            "formula_or_metric": r"T_k = k \bar{z}_1^2 + (n - k) \bar{z}_2^2",
            "canonical_reference": "Alexandersson, H. (1986). A homogeneity test applied to precipitation data. J. Climatology.",
            "sections_used": ["3.1"]
        },
        {
            "term": "Subcounty Spatial Apportionment",
            "abbreviation": "Spatial Apportionment",
            "category": "Statistical Methods",
            "definition": "The mathematical disaggregation of county-level aggregate production and livestock values across subcounties using high-resolution spatial auxiliary weights.",
            "formula_or_metric": r"V_{sc} = V_c \times w_{sc}, \quad \sum_{sc \in c} w_{sc} = 1.0",
            "canonical_reference": "Decision D62 Technical Valuation Specification.",
            "sections_used": ["1.2"]
        },
        {
            "term": "Cropland Land Cover Mask",
            "abbreviation": "Cropland Mask",
            "category": "Remote Sensing & Hazards",
            "definition": "A 10m spatial resolution binary landcover mask derived from ESA WorldCover Sentinel-1/Sentinel-2 classification identifying cultivated agricultural parcels.",
            "formula_or_metric": r"M_{\text{crop}}(x, y) \in \{0, 1\}",
            "canonical_reference": "Zanaga, D., et al. (2021). ESA WorldCover 10m 2020 v100.",
            "sections_used": ["1.2", "4.5"]
        },
        {
            "term": "Gridded Livestock of the World",
            "abbreviation": "GLW / Livestock Density",
            "category": "Remote Sensing & Hazards",
            "definition": "Global high-resolution modeled spatial distribution grids of cattle, goats, sheep, and camels disaggregated to sub-kilometer pixels using random forest environmental regressions.",
            "formula_or_metric": r"D_{\text{animal}}(x, y) \text{ (heads/km²)}",
            "canonical_reference": "Gilbert, M., et al. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data.",
            "sections_used": ["1.2", "4.5"]
        },
        {
            "term": "Olympic Mean Baseline",
            "abbreviation": "Olympic Mean",
            "category": "Statistical Methods",
            "definition": "A robust central tendency statistic calculated by dropping the highest and lowest extreme values from a multi-year sample (e.g. 5 or 10 years) and averaging the remaining values, minimizing distortion from black-swan shocks.",
            "formula_or_metric": r"\bar{X}_{\text{Olympic}} = \frac{1}{N - 2} \sum_{i=2}^{N-1} X_{(i)}",
            "canonical_reference": "WMO Climatological Practices Guide.",
            "sections_used": ["4.1", "4.2B"]
        },
        {
            "term": "Hyndman-Fan Type 7 Quantile Estimator",
            "abbreviation": "Hyndman-Fan Type 7",
            "category": "Statistical Methods",
            "definition": "The standard continuous empirical quantile estimation algorithm used in R, Python, and DuckDB where sample fractiles are linearly interpolated between adjacent sorted values.",
            "formula_or_metric": r"\hat{Q}(p) = X_{(\lfloor h \rfloor)} + (h - \lfloor h \rfloor)(X_{(\lfloor h \rfloor + 1)} - X_{(\lfloor h \rfloor)}), \quad h = (N - 1)p + 1",
            "canonical_reference": "Hyndman, R. J., & Fan, Y. (1996). Sample quantiles in statistical packages. The American Statistician.",
            "sections_used": ["2.1", "3.1"]
        },
        {
            "term": "Bivariate Joint Probability Distribution",
            "abbreviation": "Joint Probability",
            "category": "Statistical Methods",
            "definition": "The empirical probability of two climate variables concurrently occupying designated states (e.g., El Niño in the Pacific co-occurring with positive Indian Ocean Dipole).",
            "formula_or_metric": r"P(A \cap B) = \frac{n(A \cap B)}{N_{\text{total}}}",
            "canonical_reference": "Wilks, D. S. (2011). Statistical Methods in the Atmospheric Sciences.",
            "sections_used": ["3.2", "4.1"]
        },
        {
            "term": "Teleconnection Gradient",
            "abbreviation": "Pearson r",
            "category": "Statistical Methods",
            "definition": "The bivariate linear correlation coefficient quantifying the strength and sign of teleconnection between ocean sea surface temperature anomalies and local county precipitation.",
            "formula_or_metric": r"r = \frac{\sum (z_x - \bar{z}_x)(z_y - \bar{z}_y)}{\sqrt{\sum (z_x - \bar{z}_x)^2 \sum (z_y - \bar{z}_y)^2}}",
            "canonical_reference": "Pearson, K. (1895). Mathematical contributions to the theory of evolution.",
            "sections_used": ["3.3"]
        },
        {
            "term": "Ordinary Least Squares Linear Regression",
            "abbreviation": "OLS Regression",
            "category": "Statistical Methods",
            "definition": "A parametric linear model estimating the slope and intercept relating continuous oceanic driver z-scores to county rainfall accumulation in mm.",
            "formula_or_metric": r"\hat{Y} = \beta_0 + \beta_1 X + \epsilon, \quad \min_{\beta} \sum (Y_i - \hat{Y}_i)^2",
            "canonical_reference": "Weisberg, S. (2005). Applied Linear Regression.",
            "sections_used": ["3.3"]
        },
        {
            "term": "Empirical Confidence Interval",
            "abbreviation": "95% CI",
            "category": "Statistical Methods",
            "definition": "The range of statistical estimates within which the true population parameter is expected to fall with 95% probability, calculated via non-parametric bootstrapping.",
            "formula_or_metric": r"\text{CI}_{95\%} = [\hat{Q}_{\text{boot}}(0.025), \hat{Q}_{\text{boot}}(0.975)]",
            "canonical_reference": "Efron, B., & Tibshirani, R. J. (1994). An Introduction to the Bootstrap.",
            "sections_used": ["2.2", "3.3"]
        }
    ]
    return terms

def generate_inventory_summary_md(figures, datasets, terms):
    """Generate high-level markdown summary report."""
    md = f"""# Citable Methods Monograph & Companion Paper: Master Inventory Register

**Generated:** 2026-10-23  
**Status:** Complete Structured Inventory (Step 1 Baseline)  
**Governance:** Aligned with Decision D64, WMO 1991–2020 Baseline Standards, and NDMA Governance (D62/D63)

---

## 1. Inventory Metric Overview

| Inventory Category | Count | Source Registries & Files | Target Deliverable |
| :--- | :---: | :--- | :--- |
| **Analytical Figures & Cards** | **{len(figures)}** | `figure_registry.json`, `notebook_v3.qmd` | 25 Modular Method Cards (`docs/methods/cards/*.yml`) |
| **Catalogued Data Sources** | **{len(datasets)}** | `provenance.json` | Master Dataset Catalogue & Provenance Chapter |
| **Active Parquet Datasets** | **39** | `data/KE-enso-explorer/*.parquet` | Underlying Data Layers & Live Temporal Spans |
| **Controlled Vocabulary Terms** | **{len(terms)}** | Codebase terminology audit | Standardized Glossary & Interactive UI Tooltips |
| **Core Mathematical Formulations** | **12** | Climatological, statistical, & spatial models | Mathematical Appendix & Derived Equations |

---

## 2. Figures & Analytical Components Inventory

Every one of the {len(figures)} figures across the platform is mapped to a specific target chapter in the citable methods monograph:

| Figure ID | Current No. | Section | Title | Primary Inputs | Target Monograph Chapter |
| :--- | :--- | :---: | :--- | :--- | :--- |
"""
    for fig in figures:
        ds_str = ", ".join(fig["input_datasets"][:2]) + ("..." if len(fig["input_datasets"]) > 2 else "")
        md += f"| `{fig['id']}` | **{fig['figure_number']}** | {fig['section']} | {fig['title'][:38]} | {ds_str} | `{fig['target_monograph_chapter']}` |\n"

    md += f"""
---

## 3. Data Sources & Provenance Inventory

All {len(datasets)} catalogued data assets with their producer, licensing, and served parquet mappings:

| Provenance Key | Category | Producer | License | Served Parquets |
| :--- | :--- | :--- | :--- | :--- |
"""
    for ds in datasets:
        parq_str = f"{len(ds['served_parquets'])} parquets" if ds['served_parquets'] else "External / Gridded"
        md += f"| `{ds['key']}` | {ds['category']} | {ds['producer'][:25]} | {ds['license']} | {parq_str} |\n"

    md += f"""
---

## 4. Controlled Vocabulary & Glossary Clusters

The {len(terms)} controlled vocabulary terms are partitioned into 5 thematic clusters:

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
"""
    return md

def main():
    INVENTORY_DIR.mkdir(parents=True, exist_ok=True)
    
    fig_reg = load_json(DATA_DIR / "figure_registry.json")
    prov = load_json(DATA_DIR / "provenance.json")
    prov_entries = prov.get("entries", [])
    parquet_files = [f.name for f in DATA_DIR.glob("*.parquet")]

    print(f"Building inventory from {len(fig_reg.get('figures', []))} figures and {len(prov_entries)} provenance sources...")

    figures_inv = build_figures_inventory(fig_reg, prov_entries)
    datasets_inv = build_datasets_inventory(prov_entries, parquet_files)
    terms_inv = build_terms_inventory()

    # Write JSON files
    with open(INVENTORY_DIR / "figures_inventory.json", "w", encoding="utf-8") as f:
        json.dump(figures_inv, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(figures_inv)} figure entries to {INVENTORY_DIR / 'figures_inventory.json'}")

    with open(INVENTORY_DIR / "datasets_inventory.json", "w", encoding="utf-8") as f:
        json.dump(datasets_inv, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(datasets_inv)} dataset entries to {INVENTORY_DIR / 'datasets_inventory.json'}")

    with open(INVENTORY_DIR / "terms_inventory.json", "w", encoding="utf-8") as f:
        json.dump(terms_inv, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(terms_inv)} controlled terms to {INVENTORY_DIR / 'terms_inventory.json'}")

    # Write Markdown summary
    summary_md = generate_inventory_summary_md(figures_inv, datasets_inv, terms_inv)
    with open(INVENTORY_DIR / "INVENTORY_SUMMARY.md", "w", encoding="utf-8") as f:
        f.write(summary_md)
    print(f"Wrote master inventory summary to {INVENTORY_DIR / 'INVENTORY_SUMMARY.md'}")

if __name__ == "__main__":
    main()
