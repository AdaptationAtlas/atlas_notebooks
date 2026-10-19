# 2021 live-animal prices (KES/head) for weakly valued species

Built 2026-10-15 for the KE-ENSO explorer valuation engine. The basis is primary market or farm gate, in 2021 KES.
Nothing in `economic_valuation_prices.json` has been changed. This note is evidence and a recommendation only.

Rebuild:

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P kamis_livestock_fetch.py      # network; cached pages are reused unless --refresh
$P live_prices_build.py          # offline; checks every quoted figure against its cached source
```

| file | what it holds |
|---|---|
| `live_prices_recommended.csv` | the recommended value per species/system, with low/high, basis, rationale and source_ids |
| `live_prices_evidence.csv` | one row per figure used, with its verbatim quote and page, the deflator, the 2021 value and a confidence rating |
| `sources_live_prices.csv` | the source log: url, doi, local path, sha256, access status |
| `live_prices_kamis_summary.csv` | KAMIS 2021 by species × zone × breed group × sex: record median/IQR/mean, median of county medians and its IQR, share of rows dated 2021-05-24 |
| `live_prices_kamis_gate_ndma.csv` | KAMIS county median vs NDMA county median, same county, 2021 |
| `cache/kamis_livestock_2019_2025.csv` + `cache/kamis_raw/` | 114,708 KAMIS records and the raw HTML pages (61 MB; **not gitignored**; `cache/.gitignore` covers `*.pdf` only) |

## Recommended values

| species | system/zone | 2021 KES | low | high | basis | current engine |
|---|---|---|---|---|---|---|
| cattle | highland non-dairy (zebu/crosses) | **25,000** | 19,440 | 28,000 | market, as traded | 69,108 |
| cattle | dairy (exotic/crossbred females) | **35,000** | 25,000 | 60,000 | market; high = in-calf heifer | 69,108 |
| goat | highland | **4,650** | 3,620 | 5,000 | market | 5,699 |
| sheep | highland | **4,500** | 3,500 | 5,000 | market | 4,700 |
| donkey | all zones | **8,000** | 6,220 | 15,300 | market / household purchase | none |
| indigenous chicken | kienyeji, mature bird | **849** | 527 | 1,270 | farm gate | none |
| layer | value as spent hen | **424** | 371 | 477 | farm gate | none |
| broiler | market-ready | **361** | 350 | 424 | farm gate | none |
| pig | smallholder, western Kenya | **4,570** | 4,480 | 6,310 | farm gate | none |

The low and high bounds for the KAMIS-based rows are not a confidence interval. The low bound is the lower of
two figures: the county-median Q1, and the median divided by 1.29, the KAMIS-to-NDMA ratio (see the gate below).
The high bound is the higher of the county-median Q3 and the record mean. A herd value is a mean, and the means sit a little above the medians.

## 1. KAMIS: what exists

* **Endpoint.** The endpoint is public and needs no login:
  `GET https://kamis.kilimo.go.ke/site/market_search[/<offset>]?product[]=<id>&start=YYYY-MM-DD&end=YYYY-MM-DD&per_page=3000[&county[]=<Name>]`.
  It returns an HTML table. The `&export=excel` variant returns an xlsx, but that is capped at `per_page` rows. The product and county
  ids come from the `<select>` lists on `/site/market` and `/site/market_search`.
* **Live-animal products.** The live-animal products are Cattle 140, Sheep 167, Goat 168, Donkey 169, Camel 186, Rabbit 187 and Pigs 211.
  * There is **no live chicken product**. KAMIS lists only 75 "Meat Indiginous Chicken", 76 "Meat Broiler" and 72 Eggs.
  * KAMIS has **no dairy-cow product**. Dairy animals are Cattle rows whose `Classification` is Friesian, Ayrshire, Guernsey or Exotic. No Jersey rows were seen.
* **Columns.** The columns are Market, Commodity, Classification (breed), Grade (1-5), Sex (Male/Female/Castrate), Wholesale (`<n>/Head`),
  Retail, Supply Volume, County and Date. Prices are in the Wholesale column, so the basis is the primary or secondary livestock market.
* **Years.** There are **no livestock records before 2021-05-24**; queries for 2019 and 2020 return 0 rows. 2021 therefore covers late May to December only.
  * 2021: 12,970 cattle, 11,044 goat, 8,895 sheep, 1,507 donkey, 813 camel, 22 rabbit and 11 pig records.
  * Cattle cover 43 counties and 147 markets. Volumes fall after 2023: cattle 3,657 rows in 2024, 1,462 in 2025.
* **A 2021 counterpart exists for cattle, goats, sheep, donkeys and camels. It does not exist for pigs** (11 noisy records, mostly piglet-scale prices at
  Amukura, Busia) **or for chickens.**
* **Data quirks.**
  1. 4,542 cattle rows (35 %) carry the date 2021-05-24. This looks like a backlog load. For every recommended group, the median with and without that block is identical; the largest difference among the reported groups is semi-arid dairy females, at 40,000 vs 45,000.
     The block is kept, and the excluded-block median is reported for each group.
  2. Offset paging is unstable for national queries that need more than one page, because many rows share a date. Rows repeat
     across pages. Every multi-page product-year was therefore re-fetched county by county, one page each. The county totals equal the
     national totals exactly (cattle 2021: 12,970 = 12,970).
  3. 3,247 exact duplicate rows across all years were dropped. 314 out-of-band 2021 rows were dropped, for example a pig at KES 240,000 or cattle at KES 4.6 M. The bands are in the script.
  4. A "test" county and market exist and are excluded.
  5. **Grade is undefined on the site, and it is not monotonic in price.** In highland cattle the Grade 1 median is 25,000 and the Grade 2 median is 30,000. Grade is ignored.
* **Gate (independent reference, same county and year).** The KAMIS 2021 county median was compared with the NDMA bulletin 2021 county median
  for 45 county × species pairs (20 cattle, 21 goat, 4 sheep).
  * 91 % fall within 0.5-2×. The median ratio is **1.29** (cattle 1.27, goat 1.26).
  * KAMIS sits systematically above NDMA. NDMA prices a "medium-sized" animal at primary markets, while KAMIS includes larger secondary
    markets. KAMIS is therefore treated as the upper-middle of the farm-gate range, which is why the low bounds divide by 1.29.
* **Stability.** 2022 KAMIS medians, deflated to 2021 with the KNBS beef producer price, are within 9 % of the 2021 medians for cattle, goats, sheep and donkeys in every zone except arid goats, which are 17 % apart (5,200 in 2021 vs 4,337 for 2022 deflated).

## 2. Findings by target

1. **Highland non-dairy cattle.** KAMIS 2021 gives 25,000, the median of 14 highland county medians from 2,917 records. The record mean is 26,924, males 28,000 and females 26,000.
   The current 69,108 is **2.8×** the observed market median and is not supported. The beef producer-price index (2.873) that
   lifts Behnke's 2009 price of 24,057 tracks carcass prices, and live-animal prices did not move with it. The 2021 KAMIS value is
   close to Behnke's unindexed 2009 national figure. ASAL cattle already use NDMA, and KAMIS confirms that order of magnitude (arid and semi-arid 30,000).
2. **Dairy cattle.** KAMIS gives 35,000 for highland Friesian/Ayrshire/Guernsey/Exotic females, the median of 8 county medians from 528 records, IQR 25,000-47,000.
   * This is what dairy females fetch *at livestock markets*, which includes culls and young stock. It is a floor for an in-milk cow.
   * The only farm-gate figure found is an in-calf heifer at KES 60,000 and a male calf at 20,000, in Nandi and Makueni (Menjo et al. 2024, p10).
     The data year is not stated, so it is used only as the high bound.
   * Lukuyu et al. 2019 (2011 survey, western Kenya) gives dairy animals at 16,000 locally, 25,000 outside the locality and 55,500 from large farms.
     There is no cached 2011 deflator, so it is context only.
   * No Kenya Dairy Board, KMDP/SNV or cooperative auction series was found or cached. The Dairy Master Plan 2010 (cached by another task)
     contains no heifer price.
3. **Donkeys.** KAMIS 2021 gives 8,000, the median of 13 county medians from 1,293 records. Arid zones are 12,000, semi-arid 7,250 and highland 9,000 (2 counties only).
   * Carder et al. 2019, a Brooke-funded survey run 13-24 Aug 2018 in 5 counties, gives a median purchase price of KES 10,000. Deflated by CPI ×1.177, that is 11,771.
   * The Star (Sep 2020) reports 7,000-10,000 before the Feb 2020 slaughter ban and 20,000-25,000 after it. This is a welfare-group claim and is not used numerically.
   * 2021 sits after the ban was lifted in court. No cached source dates that event, so it is not cited.
4. **Poultry.** There is no KAMIS or KNBS live-bird series. The only primary source is FAO 2022, with fieldwork in Oct-Dec 2020 in Kiambu and Nairobi:
   * broilers sell at 330-400/bird at the farm gate, and traders buy at 340 (p16, p23);
   * ex-layers are bought from farmers at 350-450 (p21);
   * kienyeji birds are bought from farmers at about 800 (p21), and producers sell indigenous birds at 800-1,200 (p16).

   These are deflated by CPI 2021/2020 = 1.061. Omondi 2022 (2016 survey) is a cross-check: spent indigenous birds 808 in Thika and 527 in Kisumu; spent layers 317 and 488.
   The values are peri-urban, and rural indigenous-chicken prices are likely lower. A layer's value is its cull value, so a hen in lay is worth more to the farm.
5. **Pigs.** Gichuyia et al. 2026 (Busia, prices quoted in 2018) gives retailers buying live pigs from farms at a mean of 4,316 (95 % CI 4,231-4,401)
   with a dressed weight of 25.7 kg. Deflated by the KNBS pig-meat producer price (×1.059), that is 4,569.
   * Carcass check: 25.7 kg × the KNBS 2021 producer pig-meat price of 245.5/kg gives 6,309.
   * Commercial pigs: the only figure found is Farmers Choice at Sh147/kg dead weight (single farm, Dec 2019) with no carcass weight, so it is not converted.
6. **Highland goats and sheep.** KAMIS gives goats 4,650 (14 counties, 3,235 records) and sheep 4,500 (16 counties, 2,539 records).
   The current Behnke-indexed goat value of 5,699 is 1.23× high. The sheep value of 4,700 is within 4 %, so it is validated.
7. **KAMIS camels.** These are a by-product of the fetch, not a target: arid, median of 7 county medians 47,500, from 709 records.

## 3. Deflators (extracted by the script)

* **CPI.** KNBS CPI Kenya, Feb 2019 = 100, annual averages (ES2022 Table 3.22 p111; ES2025 Table 3.22 p129). The two editions agree for 2020-21.

  | year | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
  |---|---|---|---|---|---|---|---|---|
  | CPI | 93.59 | 97.98 | 103.16 | 108.69 | 115.33 | 124.16 | 133.69 | 139.69 |

* **KNBS producer prices** (SA2025 Table 7.8, per kg):
  * beef: 381.22 (2018), 448.4 (2021), 465.22 (2022);
  * pig meat: 231.91 (2018), 245.5 (2021).

## 4. Not verifiable / open

* **Dairy.** There is no 2021 farm-gate price for an in-milk crossbred cow or an in-calf heifer with a stated year. KAMIS only shows market-traded dairy females.
* **KAMIS Grade 1-5** has no published definition. **KAMIS collection basis** (enumerator protocol, and whether prices are asking or transacted) is not documented on the site (`cache/kamis_about.html`).
* **Indigenous chicken in rural counties, and commercial (contract) pigs per head.** No cached 2019-23 source.
  * ScienceDirect (Scientific African 2023, indigenous chicken) returned HTTP 403.
  * The ResearchGate broiler-economics paper was not fetched. Its search-snippet figures were **not used**.
* **Donkeys.** The 2021 price level relative to the 2020 ban and its 2021 court reversal is undocumented in cached sources. Highland KAMIS donkey data cover only 2 counties with 10 or more records.
* **Publication.** NDMA values are used only as a gate reference, and their licence is unresolved (see `ndma/README_ndma.md`). KAMIS terms of use were not found.
