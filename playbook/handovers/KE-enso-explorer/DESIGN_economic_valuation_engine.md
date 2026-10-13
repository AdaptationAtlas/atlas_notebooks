# Architecture & Design: Interactive Agricultural & Pastoral Economic Valuation Engine

> **Specification & Handover Plan**  
> Direct link to timestamped dispatch: [`playbook/handovers/KE-enso-explorer/dispatches/2026-10-13_plan-agricultural-and-pastoral-valuation-engine.md`](file:///Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/playbook/handovers/KE-enso-explorer/dispatches/2026-10-13_plan-agricultural-and-pastoral-valuation-engine.md)

---

## 1. Repository Locations & Environment Context

| Environment / Target | Type | URI / Path / URL |
| :--- | :--- | :--- |
| **Local Working Directory** | Local Repo | `/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso` |
| **Working Branch** | Git Branch | `dev/KE-enso-explorer` |
| **Upstream Repository (STRICT: ZERO PUSH)** | Remote `origin` | `https://github.com/AdaptationAtlas/atlas_notebooks` |
| **Deploy Staging Clone** | Local Repo | `/tmp/ke-enso-explorer-deploy` (branch `main`) |
| **Personal Deployment Repository** | Personal Remote | `https://github.com/peetmate/ke-enso-explorer` |
| **Live Review Deployment** | GitHub Pages | [https://peetmate.github.io/ke-enso-explorer/](https://peetmate.github.io/ke-enso-explorer/) |
| **Direct Notebook Live URL** | Web Target | [https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html](https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html) |
| **Target Notebook Source** | Quarto QMD | [`notebooks/KE-enso-explorer/notebook_v3.qmd`](file:///Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/notebooks/KE-enso-explorer/notebook_v3.qmd) |
| **Target Section** | Section Target | Tab 1 (`tab-profile`), Sub-tab 1.2 (`#subtab-profile-12`, `#section-vop-card`) |
| **Compiled Artifact** | HTML Output | [`_site/notebooks/KE-enso-explorer/notebook_v3.html`](file:///Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/_site/notebooks/KE-enso-explorer/notebook_v3.html) |
| **Local Preview Server** | Background Daemon | `http://localhost:8765/notebooks/KE-enso-explorer/notebook_v3.html` |
| **Upstream Methodology References** | Method Docs | `hazards_prototype/docs/methods/nominal_price_method.md` (`AdaptationAtlas/hazards_prototype`) |

### Core Local Data Assets (in `data/KE-enso-explorer/`)
* `knbs_napr_county_production.parquet`: KNBS crop balances (area in ha, production in tonnes).
* `knbs_napr_livestock.parquet`: KNBS livestock headcounts (cattle, camels, goats, sheep, poultry, donkeys, pigs).
* `knbs_napr_livestock_products.parquet`: KNBS livestock products (milk in liters, eggs, honey, unit prices).
* `market_prices.parquet`: FEWS NET monthly wholesale and retail prices (maize, beans, sorghum, goats, cattle).
* `population_knbs_census_adm1.parquet`: Official KNBS 2019 Census population benchmarks.
* `subcounty_rainfall_climatology.parquet`: Sub-county IEBC constituency boundaries and rainfall normals.
* `_sources/`: Extraction engines (`parse_napr.py`, `napr_build_livestock.py`, `napr_build_products.py`).

---

## 2. Executive Summary

This specification governs the replacement of Section 1.2 in `notebook_v3.qmd`. Direct downscaled econometric surfaces from global gridded models (IFPRI MapSPAM 2020 v1r2 and FAO GLW4) have been retired due to:
* **Conflation of Flow vs. Stock:** Annual production flow (offtake & milk) was conflated with standing herd capital stock, severely undercounting pastoral wealth (e.g., $30.9M cattle in Marsabit vs. ~$90M+ actual live herd asset value).
* **Omission of Camels:** Complete omission of camels (283,000+ head in Marsabit representing ~$200M in pastoral assets).
* **Black-Box Disconnect:** Inability of county officers to inspect or adjust baseline pricing assumptions.

Section 1.2 will be converted into a transparent, participatory **Agricultural & Pastoral Economic Valuation Engine** that directly monetizes official KNBS crop balances and livestock census headcounts into KES and USD.

---

## 3. Core Methodological Architecture

### A. Dual Economic Metrics
1. **Standing Capital Stock (Herd Asset Wealth):**
   $$\text{Capital Stock} = \sum_{\text{species}} \text{Headcount} \times \text{Live Animal Market Price (KES or USD)}$$
2. **Annual Production Flow (Economic Turnover / VoP):**
   $$\text{Annual Flow} = \sum_{\text{species}} \Big[ (\text{Headcount} \times \text{Offtake Rate \%} \times \text{Live Price}) + (\text{Milking Head} \times \text{Milk Yield} \times \text{Milk Price}) \Big] + \text{Crop Harvest VoP}$$

### B. Complete Species & Commodity Scope
* **Livestock (KNBS Census):** Cattle, Camels, Goats, Sheep, Donkeys, Indigenous Poultry, Commercial Poultry.
* **Crops (KNBS NAPR Table 3.x):** Maize, Beans, Sorghum, Cowpeas, Wheat, Cash Crops.

---

## 4. UI Component Architecture (Section 1.2)

1. **Currency Switcher:** Interactive toggle for `[ KES | USD ]` with live exchange rate anchor.
2. **Summary Metric Cards:**
   * Total Standing Capital Wealth (Assets).
   * Total Annual Production Flow (Commercial Offtake & Harvest).
   * Pastoralist Share vs. Crop Share %.
3. **Participatory Customizable Pricing Matrix (Observable Inputs):**
   * Default prices from FEWS NET sentinel market series and KIAMIS farm-gate series.
   * Default offtake rates informed by NDMA / MoALD pastoral baseline models.
   * Editable input cells allowing users to override any price or offtake rate.
   * `Reset to Defaults` button.
   * Instant reactive recalculation across the entire notebook.

---

## 5. Required Research Streams

1. **Multi-Year Valuation & Temporal Accounting:**
   * Comparing nominal historical values vs. deflating with KNBS Consumer Price Index (Constant 2021 KES).
2. **Representative Annual Price Formulation:**
   * Establishing Volume-Weighted Annual Average Prices (VWAP) or post-harvest farm-gate pricing from FEWS NET / KIAMIS.
3. **Constrained Sub-County Disaggregation:**
   * Distributing KNBS county totals across IEBC parliamentary constituencies using CropGRIDS / MapSPAM (crops) and GLW4 / grazing suitability (livestock) spatial priors, while strictly preserving $\sum_j \text{Subcounty}_j \equiv \text{KNBS}_{\text{county}}$.

---

## 6. Operational Constraints
* **Commit Trailer Requirement:** All commits must end with `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`. Strictly NO "Generated with Claude Code".
* **Deployment Boundary:** NEVER push or make pull requests against `origin` (`AdaptationAtlas/atlas_notebooks`). Only push deployments to `peetmate/ke-enso-explorer`.
* **Decision D58 Compliance:** Strict prohibition on the Gates Foundation visual logo anywhere in code, markdown, or rendered assets.
