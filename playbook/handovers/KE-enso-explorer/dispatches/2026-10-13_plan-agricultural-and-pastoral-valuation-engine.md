# Implementation Plan & Specification: Interactive Agricultural & Pastoral Economic Valuation Engine (Sections 1.1 & 1.2)

**From:** KE-ENSO notebook session, 2026-10-13 · **To:** Pete Steward · **Branch:** `dev/KE-enso-explorer`  
**Target Milestone:** Section 1.2 Rebuild & Participatory Valuation · **Related Decisions:** D16, D58, D60, D61, D62 (Upcoming)  
**Live Review Edition:** [https://peetmate.github.io/ke-enso-explorer/](https://peetmate.github.io/ke-enso-explorer/)  
**Direct Notebook URL:** [https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html](https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html)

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

## 2. Context & Motivation

Direct downscaled econometric surfaces from global gridded models (IFPRI MapSPAM 2020 v1r2 and FAO GLW4) were previously served in Section 1.2 (`exposure_vop.parquet`). However, critical methodological limitations rendered them problematic for county climate decision-making:

1. **Conflation of Flow vs. Stock (Asset Undercounting):**
   Global livestock surfaces (FAO GLW4) model annual gross production flow (annual slaughter offtake meat + annual lactation milk output valued at national producer prices). However, the interface previously labeled this annual output flow as "Capital Portfolio" and "Gross Modeled Capital". This gave the misleading impression that Marsabit's ~270,000 cattle were worth only $30.9M in total, whereas their physical standing capital stock is worth **~$80M–$100M+**.
2. **Complete Omission of Camels ($200M+ Asset Blindspot):**
   FAO GLW4 maps cattle, sheep, goats, pigs, and poultry, but **completely excludes camels**. In northern pastoral ASALs (Marsabit, Wajir, Mandera, Garissa), camels represent over 283,000 head in Marsabit alone (KNBS 2021), constituting **~$200M in living asset capital** and critical dry-season milk resilience that generic global layers miss entirely.
3. **Black-Box Disconnect for County Officers:**
   County directors, CIDP planners, and adaptation proposal writers cannot inspect, verify, or adjust the underlying price or offtake assumptions, undermining local trust in the platform.

**Decision:** Direct display of MapSPAM/GLW4 has been retired from Section 1.2 (currently placeholder "Coming Soon"). We will transform Section 1.2 into a transparent, participatory **Agricultural & Pastoral Economic Valuation Engine** anchored directly to official KNBS crop production and livestock census numbers.

---

## 3. Core Economic Framework to Implement

### A. Decoupling Capital Stock (Herd Assets) from Annual Output Flow
The engine must explicitly separate and compute both economic dimensions:

1. **Standing Capital Stock (Live Herd Asset Wealth):**
   $$\text{Capital Stock} = \sum_{\text{species}} \text{Headcount} \times \text{Live Animal Market Price (KES or USD)}$$
   * Purpose: Establishes total standing pastoral wealth at risk from severe multi-season droughts (e.g. 2020–2022 mortality shocks).
2. **Annual Production Flow (Economic Output Turnover):**
   $$\text{Annual Flow} = \sum_{\text{species}} \Big[ (\text{Headcount} \times \text{Offtake Rate \%} \times \text{Live Price}) + (\text{Milking Head} \times \text{Milk Yield} \times \text{Milk Price}) + \text{Hides/Byproducts} \Big]$$
   * Purpose: Measures annual commercial revenue and nutritional flow, directly comparable to annual crop harvest Value of Production (VoP).

### B. Complete Species & Commodity Accounting
Directly integrated from official KNBS NAPR:
* **Livestock:** Cattle, Camels, Goats, Sheep, Donkeys, Indigenous Poultry, Commercial Poultry.
* **Crops:** County-specific crop production balances from KNBS NAPR Table 3.x (Maize, Beans, Sorghum, Cowpeas, Wheat, Cash Crops).

---

## 4. UI & Interactivity Requirements (Section 1.2)

1. **Currency Toggle & Live Conversion:**
   * Prominent interactive toggle: `[ KES (Kenya Shillings) | USD (US Dollars) ]`
   * Adjustable baseline exchange rate anchor (default: `1 USD = 130 KES`).
2. **Headline Valuation Metric Cards:**
   * **Card 1: Total Standing Agricultural & Pastoral Capital Stock** (Total live herd and farm asset valuation).
   * **Card 2: Annual Production Flow (VoP)** (Annual commercial offtake, milk, and crop harvest value).
   * **Card 3: Pastoral Wealth Share vs. Crop Share %** (Highlighting pastoral dominance in ASALs vs. mixed systems in highlands).
3. **Participatory Customizable Pricing & Offtake Table (Observable Inputs):**
   * A clean, interactive data table with user-editable inputs:
     | Commodity / Species | Category | Physical Quantity (KNBS) | Default Price (KES / USD) | Default Offtake Rate % | User Override Price | User Override Offtake % | Calculated Total | Source Attribution |
   * **Default Price Feeds:**
     * *Livestock prices:* FEWS NET sentinel market price series (e.g., Marsabit, Lodwar, Garissa, Isiolo markets) and NDMA monthly bulletins.
     * *Crop prices:* KIAMIS (Kenya Integrated Agriculture Management Information System) farm-gate prices and FEWS NET wholesale/retail series.
   * **User Action Controls:**
     * Real-time cell editing allowing county officials to input local prices or specific drought-recovery offtake rates.
     * `Reset to Defaults` button to restore audited empirical baselines in one click.
     * Downstream reactive re-computation of all summary cards, charts, and export tables without full page reloading.

---

## 5. Research Workstreams Required

### Workstream 1: Multi-Year Economic Valuation & Inflation Accounting
* Research and document how to handle multi-year comparisons:
  * **Option A: Nominal Annual Prices** (reflects actual cash flows in historical years, but conflates physical rainfall deficits with macroeconomic price inflation).
  * **Option B: Constant Baseline Currency** (deflates all historical series to Constant 2021 KES using official KNBS Consumer Price Index, then converts to USD).
  * *Deliverable:* A clear methodology recommendation with inflation-adjustment options for proposal writers.

### Workstream 2: Deriving a Representative Annual "Price"
* Agricultural and livestock market prices exhibit heavy intra-annual volatility (harvest gluts vs. lean-season peaks; dry-season distress livestock sales vs. post-rain restocking spikes).
* Research and formalize an economically defensible aggregation method:
  * Volume-Weighted Annual Average Price (VWAP).
  * Post-harvest farm-gate price for crops.
  * 12-month rolling median price from FEWS NET sentinel markets (to filter out extreme distress sales).
  * *Deliverable:* Formulated pricing algorithms documented in Section 6 (Methods).

### Workstream 3: Sub-County Spatial Allocation (Constrained Dasymetric Disaggregation)
* County CIDP planners require sub-county estimates (at IEBC parliamentary constituency level), but KNBS NAPR publishes data strictly at county level.
* Design a mathematically constrained spatial disaggregation method:
  $$\text{Subcounty}_j = \text{KNBS}_{\text{county}} \times \frac{\sum_{i \in j} w_i}{\sum_{i \in \text{county}} w_i}$$
  where:
  * *Crops:* Spatial weights $w_i$ are pixel physical crop areas from CropGRIDS (HarvestChoice) or MapSPAM 2020.
  * *Cattle / Sheep / Goats:* Spatial weights $w_i$ are pixel livestock densities from FAO GLW4 2020.
  * *Camels:* Spatial weights $w_i$ are arid rangeland grazing suitability masks / pastoral land-cover areas (RCMRD).
  * *Strict Rule D1 Constraint:* The mathematical sum of all sub-counties must identically equal the official KNBS county total ($\sum_j \text{Subcounty}_j \equiv \text{KNBS}_{\text{county}}$). Zero hallucination.

---

## 6. Deliverables & Implementation Checklist

- [ ] **1. Data Extraction & Price Dictionary (`_sources/build_valuation_matrix.py`):**
  - Harvest physical quantities from `knbs_napr_county_production.parquet` and `knbs_napr_livestock.parquet`.
  - Assemble baseline price dictionaries from FEWS NET market prices and NDMA bulletins.
- [ ] **2. OJS Valuation Engine Component (`notebooks/KE-enso-explorer/notebook_v3.qmd`):**
  - Replace Section 1.2 placeholder with interactive pricing table, currency switch, and reactive re-computation.
- [ ] **3. Automated Testing & Verification:**
  - Verify 0 console errors across all 47 counties and both currencies (KES, USD).
  - Assert cross-county and sub-county sum consistency.
- [ ] **4. Documentation & Governance:**
  - Document complete econometric formulation in Section 6.
  - Log Decision D62 in `playbook/handovers/KE-enso-explorer/DECISIONS.md`.

---

## 7. Operational Constraints
* **Commit Trailer Requirement:** All commits must end with `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`. Strictly NO "Generated with Claude Code".
* **Deployment Boundary:** NEVER push or make pull requests against `origin` (`AdaptationAtlas/atlas_notebooks`). Only push deployments to `peetmate/ke-enso-explorer`.
* **Decision D58 Compliance:** Strict prohibition on the Gates Foundation visual logo anywhere in code, markdown, or rendered assets.
