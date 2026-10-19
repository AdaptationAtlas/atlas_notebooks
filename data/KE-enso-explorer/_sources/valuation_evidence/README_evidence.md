# Valuation evidence: KNBS farmer prices, GCP agriculture, livestock zone parameters

Built 2026-10-15 for the KE-ENSO explorer valuation engine. All numeric values come from
PDF text layers through regex or positional parsing. None was typed by hand. The one
exception is the county ASAL class (section 3b), which was read visually from a map image.
It is declared once, in `build_livestock_zone.py::MAP_CLASS`.

Rebuild (order matters; `build_gcp_agri.py` reads the national-GVA csv):

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P build_knbs_prices.py && $P build_gcp_agri.py && $P build_livestock_zone.py
```

Source PDFs. Online documents are cached in `cache/`, and `cache/.gitignore` excludes `*.pdf`.

| id | file | origin | sha256 (first 12) |
|---|---|---|---|
| ES2021 | cache/ES2021.pdf | knbs.or.ke/wp-content/uploads/2021/09/Economic-Survey-2021.pdf | adfbd54c8fb1 |
| ES2022 | cache/ES2022.pdf | knbs.or.ke/wp-content/uploads/2023/09/2022-Economic-Survey.pdf | 49c2b507280b |
| ES2023 | cache/ES2023.pdf | knbs.or.ke/wp-content/uploads/2023/09/2023-Economic-Survey.pdf | c1e20c7be966 |
| ES2024 | cache/ES2024.pdf | knbs.or.ke/wp-content/uploads/2024/05/2024-Economic-Survey.pdf | 0d07e095289c |
| ES2025 | cache/ES2025.pdf | knbs.or.ke/wp-content/uploads/2025/05/2025-Economic-Survey.pdf | c37245d6eb13 |
| SA2022-25 | OneDrive `.../ENSO explorer/KNBS/Statistical Abstract/` | local | – |
| GCP 2019/2021/2023/2024/2025 | OneDrive `.../ENSO explorer/KNBS/Gross County Product/` | local | – |
| Behnke | cache/Behnke_Muthami_2011.pdf | cgspace bitstream ae8118f4-cb42-4240-954f-27653e83f4a4 | 7a4ebd386db3 |
| SDDA | cache/SDASAL_StrategicPlan_2018-22.pdf | asalrd.go.ke/sites/default/files/2024-02/State Department of ASAL Strategic plan 2018 22.pdf | – |

`pdf_page` is the 1-based PDF page index. `printed_page` is the folio printed on the page, where one could be parsed.

## 1. Farmer prices: `knbs_farm_prices.csv` (+ `_crosscheck.csv`)

The file is in long format: one row per edition × commodity × year, for 2017-2024. It covers 12 commodities:
coffee, tea, sisal, sugarcane, seed cotton, maize, wheat, beef (third grade), pig meat, milk,
rice paddy and pyrethrum extract.

| source | table | pdf page (printed) | years |
|---|---|---|---|
| ES2022 | Table 7.4 Average Gross Commodity Prices to Farmers | 187 (153) | 2017-21 |
| ES2023 | Table 7.4 | 197 (161) | 2018-22 |
| ES2024 | Table 7.4 | 211 (186) | 2019-23 |
| ES2025 | Table 7.4 | 232 (192) | 2020-24 |
| SA2022 | Table 7.6 Average Prices for Agricultural Products | 266 + 267 | 2015-21 |
| SA2023/24/25 | Table 7.6 | 272 / 214 / 221 | to 2022 / 2023 / 2024 |
| SA2022/23/24/25 | Table 7.9 (2025: 7.8) Price to Producers for Meat and Whole Milk | 268 / 273 / 216 / 222 | 2012-latest |

* `unit` and `price_basis` are recorded as printed. ES Table 7.4 is labelled "gross commodity prices to farmers,
  calendar year". In it, tea means black tea and coffee means coffee beans. SA Table 7.6 is labelled "Marketing Boards, Millers and
  Ginneries", and coffee and tea there are auction prices. For milk, SA Table 7.9 gives the "average price paid by milk processors". This is a formal-channel price.
* `value_kes_per_t` uses these conversions: per 100 kg ×10; per tonne ×1; per kg ×1000; milk per 100 L ×10/1.03,
  and per litre ×1000/1.03. **The milk density of 1.03 kg/L is an assumption, not a KNBS figure.**
* **Preferred value (`is_preferred=1`).** ES Table 7.4 is the primary series, and the latest ES edition reporting the
  year wins. Rice paddy and pyrethrum extract are not in ES Table 7.4, so they fall back to the latest SA edition.
  ES2025 prints one decimal place where ES2024 prints two; the difference is within the cross-check tolerance.
* SA2022 p267 is the continuation of Table 7.6, but it is captioned "Table 7.5 … (Cont'd)" under a '000 Tonnes
  header. The values are prices: they match ES Table 7.4.
* **Cross-check.** All editions were compared on a per-tonne basis, with a tolerance of 0.1 %. Thirteen
  commodity-years disagree:
  * maize 2022: 3,938.2 (provisional, ES/SA2023) → 5,301.0 (ES2024+), a +35 % revision.
  * tea 2023: 28,371.0 (provisional) → 31,212.2 (ES2025).
  * pig meat 2021: 25,995.09 (provisional, ES2022) → 24,550.90 (ES2023+).
  * beef 2019-21: SA2022 alone prints 370.43 / 379.20 / 411.98 per kg. ES and later SA editions print 422.22 / 425.10 / 448.40.
  * sugarcane 2022: 4,519.05 (provisional) → 4,514.0.
  * rice paddy 2017-21 and 2023: revised in SA2024 and SA2025 (2019 moved from 3,969.2 to 6,295.1).

  Everything else agrees.
* 2021 preferred values (ES2025 Table 7.4; rice and pyrethrum from SA2025 Table 7.6):

  | commodity | value (KSh, as printed) | KSh per tonne |
  |---|---|---|
  | maize | 3,002.7 per 100 kg | 30,027 |
  | wheat | 4,297.9 per 100 kg | 42,979 |
  | coffee | 65,864.9 per 100 kg | 658,649 |
  | tea | 23,444.4 per 100 kg | 234,444 |
  | sugarcane | 3,912 per tonne | 3,912 |
  | seed cotton | 5,023.5 per 100 kg | – |
  | sisal | 17,374.8 per 100 kg | – |
  | beef (third grade) | 44,839.6 per 100 kg | – |
  | pig meat | 24,550.9 per 100 kg | – |
  | milk | 4,200 per 100 L (= 42.00/L) | – |
  | rice paddy | 5,710.4 per 100 kg | – |

* **Not in any KNBS table:** beans, potatoes, eggs, and live cattle, sheep, goats or camels. KNBS reports no live-animal
  prices. Price these from NAPR or FAOSTAT.

### 1b. Other extracts

* `knbs_fx_kes_usd.csv` uses the "1 US Dollar" row of ES2022 and ES2023 Table 6.18 and of ES2024 and ES2025
  Table 6.19 (pages 182, 191, 202 and 226). Rates in KSh per USD: 2017 = 103.41, 2018 = 101.29, 2019 = 101.99, 2020 = 106.47,
  **2021 = 109.65**, 2022 = 117.87, 2023 = 139.85, 2024 = 134.82 (provisional). All editions agree.
* `knbs_marketed_production.csv` is ES Table 7.2, Recorded Marketed Agricultural Production at current prices, KSh million.
  It comes from ES2022-25 (pages 186, 195, 209 and 230).
  * 2021 values from ES2023 onward: total crops 365,405.6; livestock and products 161,619.6, made up of cattle and calves
    103,500.2, goats and sheep 10,592.8, milk 33,680.3, chicken and eggs 9,690.7, and others 4,155.7; grand total 527,025.2.
  * The ES2022 provisional grand total was 527,018.5.
  * Arithmetic gate: items must sum to their section total. It fails only where KNBS's own printed totals are
    inconsistent: temporary industrial crops 2022 (items 41,689.7 vs printed total 41,675.2, in ES2024 and ES2025), and 2019
    (18,866.0 vs 18,868.6, in ES2024). In those editions the pyrethrum row was revised but the total was not.
  * Note that this table is *recorded marketed* output only. It is far below GVA.
* `knbs_national_agri_gva.csv` holds the ES Table 2.1 GDP-by-activity rows at current prices, from ES2021-25. The rows are
  agriculture, forestry and fishing, with sub-rows for growing of crops, animal production, support activities, forestry and fishing. This is the
  independent reference for the GCP gate.

## 2. Gross County Product: `knbs_gross_county_product_agri.csv` (+ `knbs_gcp_agri_gate.csv`)

This file holds county "Agriculture, Forestry & Fishing" GVA at current prices, in KSh million, for 2017-2024.
In every annex, that is the first data column.

| edition | table | pdf pages | years |
|---|---|---|---|
| GCP2019 | Table 1 (current, 2017) | 20-21 | 2017 (2009-base national accounts) |
| GCP2021 | Annex I-III | 25-30 | 2020, 2019, 2018 |
| GCP2023 | Annexe I-III | 44-49 | 2022, 2021, 2020 |
| GCP2024 | Annexe I-III | 46/48/50, 52/54, 56/58 | 2023, 2022, 2021 |
| GCP2025 | Annexe I-III | 53-58 | 2024, 2023, 2022 |

**Gates**

* **G1 – coverage.** Each table has exactly 47 counties, each matched once to `county_key.parquet` `gaul1_code`. **PASS for all 13 tables.**
* **G2 – reconciliation.** The county sum is checked against an independent national figure, using the ES Table 2.1
  edition of the same vintage (GCP20xx is checked against ES20xx). GCP2019 is checked against its own "Total GVA" row instead.
  * **12 of 13 PASS**, all within 5 KSh million (rounding).
  * GCP2025-2022 FAILS by −100,005 (−3.5 %). The cause is a source typo: Kiambu is printed "06,000". The rendered page was
    checked and shows "06,000". GCP2024 prints 106,000. The row is kept as printed, flagged in `qa_flag`, and never preferred.
* **G3 – cross-edition comparison (report only).** Values for 2021 are identical in GCP2023 and GCP2024. Values for 2020,
  2022 and 2023 change between editions because of revisions.

`is_preferred` marks the latest GCP edition for each county-year, excluding flagged rows.

**2021, preferred (GCP2024 Annexe III), KSh million**

| county | value |
|---|---|
| Marsabit | 16,863 |
| Turkana | 39,984 |
| Garissa | 21,235 |
| Wajir | 21,829 |
| Mandera | 22,435 |
| Kiambu | 100,287 |
| Nakuru | 160,792 |

The county sum is 2,583,191. The national figure (ES2023-25) is 2,583,190.

**Caveat on vintages.** ES2022 had 2021 provisionally at 2,713,414. It was revised to 2,583,190. Use one vintage throughout.

## 3. Livestock

### 3a. `livestock_zone_parameters.csv` (Behnke & Muthami 2011)

The table has 55 adopted or alternative parameters plus 16 Rege et al. (2001) site rows (Annex II, p43). Each row carries the
page, the section or table, the primary source Behnke cites, and a short `evidence_text` snippet from the PDF.
The PDF page number equals the printed page number in this document.

* **Gate.** The Rege site means reproduce Behnke's semi-arid values: lactating share 28.75 % (PASS) and yield 378.5 vs
  378 L/lactation (PASS).
* **Gate.** Annex V district cattle sums by zone equal Table 1 (p12) exactly: arid 6,281,354, semi-arid 5,874,620 and
  highland 5,311,800. **PASS.**
* **Internal inconsistencies in Behnke (all recorded as separate rows):**
  * Arid cattle milk is 59 L/head in the text (p15) but 58 in the Annex VI formula (p56).
  * Semi-arid milk is 108.67 in the text but 108 in the formula.
  * Annex VI values camel milk at the formal *cattle* milk price. The text uses 29.3 KSh/L, the camel milk price.
  * Footnote 1 on p17 gives highland goats 19.2 L/head but says "5120 lit per 100 head". Annex IV (p47) gives 1920.
* **Assumptions given only in prose, so no number is extracted:** no sheep anywhere are milked; no highland goats are
  milked; all ASAL goats are milked.
* **Live prices** are 2009 national NLIS averages that exclude dairy cows and immature animals (Table 2, p19). Capital
  value per head is assumed to be 75 % of sale price (Table 5, p24).
* **Herd structure** is only partial. Behnke gives adult-female and lactating shares, not full age and sex structures.
* **Zones.** Behnke's offtake rates are ASAL and highland only; there is no separate arid or semi-arid split. Camel
  parameters are national, and 98 % of camels are in the arid zone.

### 3b. `county_zone_map.csv` (+ `behnke_annexV_district_zones.csv`)

**Basis.** The source is the SDDA (State Department for Development of the ASALs) Strategic Plan 2018-22, frontispiece "Map of Kenya Showing
Varying Aridity of ASAL Counties" (PDF p4). It shows 29 ASAL counties in three classes:

* **Arid (85-100 %), 8 counties:** Turkana, Marsabit, Samburu, Isiolo, Wajir, Mandera, Garissa, Tana River.
* **Semi-arid (30-84 %), 13 counties:** West Pokot, Baringo, Laikipia, Meru, Tharaka Nithi, Embu, Kitui, Machakos,
  Makueni, Kajiado, Taita Taveta, Kilifi, Kwale.
* **Semi-arid (10-29 %), 8 counties:** Elgeyo Marakwet, Nakuru, Narok, Nyeri, Kiambu, Homa Bay, Migori, Lamu.

The remaining 18 counties are non-ASAL. **These classes are a visual reading of the map's colours.** The map has no text layer.

**Rules**

* Arid → `arid`.
* Semi-arid (30-84 %) → `semi-arid`.
* Non-ASAL → `highland-high-potential`.
* Semi-arid (10-29 %) → Behnke's cattle-weighted dominant zone for that county's 2009 districts, matched by district-name
  prefix. Where no district matches, the default is highland. These counties are always `mixed_flag=1`.
* `mixed_flag=1` is also set where Behnke's district zoning disagrees with the assigned zone.

**Result:** 8 arid, 17 semi-arid and 22 highland counties. 13 are flagged mixed: Elgeyo Marakwet, Homa Bay, Kiambu, Nakuru,
Nyandarua, Siaya, Baringo, Lamu, Machakos, Meru, Migori, Narok and Nyeri.

* **Baringo.** The brief's NDMA list puts Baringo among 9 arid counties. The SDDA map shows Baringo as semi-arid (30-84 %),
  while Behnke Annex V puts its matched districts in the arid table. No text source for the 9-arid list could be retrieved:
  the download of Sessional Paper No. 8 of 2012 from the parliament library timed out, and the NDMA site has no list.
  Baringo is coded `semi-arid` with `mixed_flag=1`. If the 9-arid convention is adopted, recode Baringo to arid.
* **Laikipia and Kajiado.** Matched Behnke districts are all semi-arid, so no mixed flag is set from the evidence.
* **Meru and Machakos.** Matched Behnke districts are highland while the map says semi-arid, so both are flagged mixed.
* **Partial matching.** District matching is prefix-only: 81 of 168 Annex V district rows do not match (for example Imenti,
  Laisamis, Chalbi and Loitokitok). Behnke share columns therefore cover matched districts only. `behnke_cattle_matched`
  gives the cattle counted.

## 4. Unresolved

* Cross-check against the Kenya Livestock Master Plan and the Dairy Master Plan was **not done**.
* The 9-arid NDMA list needs a citable text source. See the Baringo note in 3b.
* KNBS publishes no farm-gate live-animal, egg, bean or potato prices.
* Completing the 2009-district → county crosswalk would make the Behnke zone shares complete.
