# Architecture & Design: Interactive Agricultural & Pastoral Economic Valuation Engine

> **Specification & Handover Plan**  
> Direct link to timestamped dispatch: [`playbook/handovers/KE-enso-explorer/dispatches/2026-10-13_plan-agricultural-and-pastoral-valuation-engine.md`](file:///Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/playbook/handovers/KE-enso-explorer/dispatches/2026-10-13_plan-agricultural-and-pastoral-valuation-engine.md)

---

## 1. Executive Summary

This specification governs the replacement of Section 1.2 in `notebook_v3.qmd`. Direct downscaled econometric surfaces from global gridded models (IFPRI MapSPAM 2020 v1r2 and FAO GLW4) have been retired due to:
* Conflation of annual production flow (offtake & milk) with standing herd capital stock, severely undercounting pastoral wealth (e.g., $30.9M cattle in Marsabit vs. ~$90M+ actual live herd asset value).
* Complete omission of camels (283,000+ head in Marsabit representing ~$200M in pastoral assets).
* Inability of county officers to inspect or adjust baseline pricing assumptions.

Section 1.2 will be converted into a transparent, participatory **Agricultural & Pastoral Economic Valuation Engine** that directly monetizes official KNBS crop balances and livestock census headcounts into KES and USD.

---

## 2. Core Methodological Architecture

### A. Dual Economic Metrics
1. **Standing Capital Stock (Herd Asset Wealth):**
   $$\text{Capital Stock} = \sum_{\text{species}} \text{Headcount} \times \text{Live Animal Market Price (KES or USD)}$$
2. **Annual Production Flow (Economic Turnover / VoP):**
   $$\text{Annual Flow} = \sum_{\text{species}} \Big[ (\text{Headcount} \times \text{Offtake Rate \%} \times \text{Live Price}) + (\text{Milking Head} \times \text{Milk Yield} \times \text{Milk Price}) \Big] + \text{Crop Harvest VoP}$$

### B. Complete Species & Commodity Scope
* **Livestock (KNBS Census):** Cattle, Camels, Goats, Sheep, Donkeys, Indigenous Poultry, Commercial Poultry.
* **Crops (KNBS NAPR Table 3.x):** Maize, Beans, Sorghum, Cowpeas, Wheat, Cash Crops.

---

## 3. UI Component Architecture (Section 1.2)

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

## 4. Required Research Streams

1. **Multi-Year Valuation & Temporal Accounting:**
   * Comparing nominal historical values vs. deflating with KNBS Consumer Price Index (Constant 2021 KES).
2. **Representative Annual Price Formulation:**
   * Establishing Volume-Weighted Annual Average Prices (VWAP) or post-harvest farm-gate pricing from FEWS NET / KIAMIS.
3. **Constrained Sub-County Disaggregation:**
   * Distributing KNBS county totals across IEBC parliamentary constituencies using CropGRIDS / MapSPAM (crops) and GLW4 / grazing suitability (livestock) spatial priors, while strictly preserving $\sum_j \text{Subcounty}_j \equiv \text{KNBS}_{\text{county}}$.
