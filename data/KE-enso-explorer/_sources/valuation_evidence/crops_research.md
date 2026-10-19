# Crop-side gaps in the 2021 county valuation: coverage and farm-gate prices

Built 2026-10-15. All values are 2021 KES. Every number below is read from a cached source
(`cache/`, ledger `sources_crops.csv`) by a script; nothing was typed in by hand.

Rebuild, in this order:

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P crops_kamis_fetch.py          # KAMIS 2021 crop records -> cache/kamis_crops_2021.csv (slow; resumable from cache/kamis_crops_raw)
$P crops_build_horticulture.py   # -> horticulture_county_2021.csv, crops_horticulture_gates.csv
$P crops_coverage_gap.py         # -> coverage_gap_analysis.csv
$P crops_build_prices.py         # -> crop_price_evidence.csv, crop_price_recommended.csv
$P crops_sources.py              # -> sources_crops.csv (sha256 of every cached file)
```

`crops_svgtable.py` is a shared helper. It splits the positioned-text SVG pages of the HCD report into table cells.

## Summary

* **Sources found.** The key one is the **AFA-HCD Horticulture Validated Report 2022**. It prints 2021 and 2022
  county tables of area, quantity and farm-gate value for vegetables (T15) and fruits (T71). The **AFA Yearbook of
  Statistics 2025** gives 2021 farm-gate and wholesale prices for every staple, plus macadamia value by county.
* **The gap closes only modestly.** Adding these sources moves the national county-sum ratio of flow to GVA from
  **0.435 to 0.500**. Adding the national-only items as well (cut flowers, unallocated horticulture, unallocated fish)
  takes it to **0.558**.
* **Most counties gain little.** Meru goes from 0.18 to 0.28, Murang'a 0.27 to 0.41, Nyandarua 0.26 to 0.38, and
  Kisii 0.18 to 0.23. Nyeri (0.21 to 0.25) and Vihiga (0.21 to 0.22) barely move.
* **Missing commodities are not the main cause of the gap.** Most of it is structural:
  * KNBS "Growing of crops" GVA for 2021 is KES 1,845 bn.
  * Our 2021 crop flow is KES 482 bn. Adding horticulture, flowers and macadamia brings it to about KES 0.75 tn.
  * The recommended farm-gate prices (part B) *lower* the staple and coffee flow by a further KES 47 bn.
  * The livestock and products flow is KES 641 bn, while "Animal production" GVA is KES 432 bn.
  * So national accounts value crop output on a different and much larger basis than farm-gate × NAPR production.
    Treat GCP as a ceiling or context figure, not as a target to calibrate to.
* **Estate tea is *not* omitted.** NAPR 2025 Table 5.2.1(c) green leaf by county is smallholder plus estates: its
  2021 total of 2,285.8 M kg equals 4.25 × the made-tea total of smallholder plus estates.
* **One real bug.** **Tharaka-Nithi** (17.45 M kg green leaf in 2021) is missing from the current tea flow, which has
  16 of 17 tea counties. At the current price that is KES 0.74 bn. It is included in `added_tea_fix`.

## A. Coverage gap

### A1. Sources and usability

| source | what it gives | county × crop × value? | basis | 2021? | used |
|---|---|---|---|---|---|
| HCD Horticulture Validated Report 2022 (`hcd_hvr_2022`) | T15 vegetables by county (exotic, ALV, aromatic and Asian, combined); T71 fruits by county; T16–T69 and T73–T91 per-crop county tables; T70 and T92 farm-gate prices | **yes**: area, quantity and value, 41 counties each | farm-gate. T92 × quantity reproduces the value; banana 13.59 KES/kg × 1,984,282 t = 26.96 bn | 2021 and 2022 columns | **yes** |
| AFA Yearbook 2025 (`afa_yearbook_2025`) | county fruits, vegetables and herbs (T90, T95, T96) | yes, but **2023–2024 only** | farm-gate | no | no; used only for macadamia T34 and the staple prices |
| AFA Yearbook 2025 T34 | macadamia value by county, 2019–2024 | yes, value only | nuts in shell, farm-gate | yes | **yes** |
| NAPR 2024 T5.1 | macadamia by county, 2019–2023 | yes | – | yes | cross-check only. **The editions disagree**: Murang'a 2021 is 577.3 in NAPR 2024 vs 774.0 in Yearbook 2025 (KES mn) |
| NAPR 2025 T4.1 and T4.2 | horticulture by category, national, 2019–2024 | no | AFA values | yes | national cross-check (gate H6) |
| NAPR 2025 T5.2.1(a)–(c) and T5.2.2 (Tea Board) | made tea and green leaf by county, smallholder plus estates | quantity only | – | yes | already in the current flow, except Tharaka-Nithi |
| KNBS SA2022 T8.4 (Kenya Fisheries Service) | fish landed by water body; marine fish, crustaceans and molluscs by coastal county | partly | landed value | 2021 provisional | **yes**, for county-attributable rows |
| Miraa (AFA-MPOICD; NAPR 2025 p117, Yearbook p42) | 2024 national total of 32.0 kt and KES 13.1 bn; acreage shares (Meru + Embu = 88.4 %) | no | – | no | not added |
| Cut flowers (HVR T1; NAPR 2025 T4.2) | national only: export value KES 110.8 bn in HVR, 123.2 bn in NAPR | no; only lists of producing counties | FOB export | yes | national-only row |

The HVR 2022 was found only as a Calameo e-book. It was uploaded 2025-09-25 by a personal account, but its content
carries "Source: AFA-HCD" lines. Its pages were retrieved through Calameo's public viewer API. The signed SVG pages
carry the text layer and the JPGs give the rendered page. Both are cached: `hcd_hvr_2022.pdf` (images) and
`hcd_hvr_2022_svg.zip` (text). **Printed page = PDF page − 2.**

### A2. Extraction gates (`crops_horticulture_gates.csv`)

| gate | check | result |
|---|---|---|
| H1 | T15 county sum, vegetables 2021, vs T2 (exotic + ALV + aromatic + Asian) | 81.01 / 89.83 bn = **0.902**. T15 has no "Others" row. Garissa, Marsabit, Samburu, Tharaka Nithi, Turkana and Wajir are absent. The residual of 8.82 bn is kept as an UNALLOCATED row |
| H2 | T71 county sum, fruits 2021, vs T72 TOTAL | 75.86 / 82.45 bn = **0.920**. Isiolo, Marsabit, Mombasa, Samburu, Turkana and Wajir are absent. The residual of 6.58 bn is UNALLOCATED |
| H3 | Yearbook T34 macadamia: county rows + Others vs Total | 2,786.3 = 2,786.3 (PASS) |
| H4 | SA2022 T8.4: marine, crustacean and mollusc county rows vs section totals; all rows vs grand total | sections exact; all rows 1.0004 (KNBS rounding) |
| H5 | every county name resolves to `county_key.parquet` | PASS |
| H6 | HVR vs NAPR 2025 T4.2 (independent edition, 2021) | fruits 0.985; vegetables + aromatics vs vegetables + MAPs 1.002; flowers 0.900 |

### A3. Gap closed (`coverage_gap_analysis.csv`)

`current_flow` is the 2021 `in_totals` rows of `economic_valuation_baseline.parquet`. `gva_2021` is the preferred
GCP2024 Annexe III. `added_by_new_sources` = HVR vegetables + HVR fruits + Yearbook macadamia + county-attributable
fish + the Tharaka-Nithi tea fix.

| | GVA bn | current bn | added bn | ratio before → after |
|---|---|---|---|---|
| Kenya (county sum) | 2,583.2 | 1,123.1 | 169.0 | 0.435 → **0.500** |
| … plus national-only rows (flowers 110.8, unallocated horticulture 15.4, unallocated fish 21.8) | | | 317.0 | → **0.558** |
| Meru | 211.0 | 37.6 | 20.6 | 0.18 → 0.28 |
| Murang'a | 109.6 | 29.5 | 15.5 | 0.27 → 0.41 |
| Nyandarua | 112.3 | 29.2 | 13.7 | 0.26 → 0.38 |
| Kirinyaga | 58.8 | 15.6 | 7.0 | 0.27 → 0.38 |
| Kiambu | 100.3 | 37.5 | 6.7 | 0.37 → 0.44 |
| Nakuru | 160.8 | 52.2 | 6.4 | 0.32 → 0.36. Flowers would add most here, but there are no county values |
| Kisii | 91.2 | 16.6 | 4.6 | 0.18 → 0.23 |
| Nyeri | 87.1 | 18.6 | 2.9 | 0.21 → 0.25 |
| Nyamira | 59.6 | 15.2 | 3.4 | 0.25 → 0.31 |
| Vihiga | 35.7 | 7.5 | 0.15 | 0.21 → 0.22 |
| Lamu | 9.6 | 6.4 | 11.9 | 0.66 → **1.91** (see the flag below) |

**Flags**

* **Lamu.** HVR gives Lamu fruit at KES 7.9 bn and vegetables at 2.5 bn. Its fish landings are 1.5 bn. Together these
  exceed Lamu's entire agriculture GVA (9.6 bn). Treat the Lamu HVR rows as suspect. Makueni (0.63 → 0.91) and Taita
  Taveta (0.47 → 0.79) are plausible.
* **Macadamia.** The 2021 county values differ between AFA Yearbook 2025 and NAPR 2024, by up to 34 % (Murang'a). The
  Yearbook rows also contain implausible entries: Busia 0.297 KES mn, and Trans Nzoia jumping from 3 to 167 KES mn
  in 2021. The national total is small (KES 2.8 bn), so this hardly matters.
* **Tharaka-Nithi tea.** Patch the NAPR tea parser for the row printed "Tharaka - Nithi".

**Why the gap stays large.** These are the national GVA shares for 2021 (ES2025 Table 2.1):

| component | share | KES bn |
|---|---|---|
| growing of crops | 71.4 % | 1,844.7 |
| animal production | 16.7 % | 431.7 |
| support activities | 1.0 % | 27.0 |
| forestry and logging | **7.7 %** | 199.0 |
| fishing and aquaculture | **3.1 %** | 80.7 |

* **Forestry.** No county forestry value was found. SA Table 8.3 gives only national state-forest sales.
* **Fishing.** Fish landed in 2021 was worth KES 30.4 bn (SA2022 T8.4), against KES 80.7 bn of fishing GVA. Of the
  30.4 bn, only 8.6 bn can be placed in a county (coast, Turkana, Naivasha, Baringo, Jipe, Kanyaboli, Kenyatta).
  Lake Victoria (14.1 bn) and aquaculture (6.7 bn) have no county split.
* **Crops.** Even with full horticulture, the farm-gate crop flow is about 40 % of crop GVA. The cause is valuation
  basis, not a missing commodity list. KNBS *recorded marketed* crop output is only KES 365 bn (ES T7.2).

The county ratio is therefore a coverage diagnostic. It should not be read as an accuracy score.

## B. Crop prices, 2021 farm-gate (`crop_price_recommended.csv`, evidence in `crop_price_evidence.csv`)

| crop | default KES/t | low | high | current | change | basis / source |
|---|---|---|---|---|---|---|
| Maize | 28,889 | 28,889 | 30,267 | 30,027 | −3.8 % | AFA Yearbook T62 farm-gate 2,600/90 kg; high is the AFA wholesale price. ES 30,027 lies between them |
| Dry beans | 70,456 | 70,456 | 88,178 | 74,181 | −5.0 % | AFA T74 6,341/90 kg; high is AFA wholesale |
| Cowpeas | 59,489 | 42,446 | 93,633 | 42,443 | +40.2 % | AFA T76 5,354/90 kg; low is FAOSTAT |
| Green grams | 72,356 | 72,356 | 110,278 | 65,000 | +11.3 % | AFA T78 6,512/90 kg. Replaces the single-news pin |
| Sorghum | 35,811 | 35,811 | 49,944 | 41,874 | −14.5 % | AFA T70 3,223/90 kg |
| Millet | 76,111 | 51,514 | 91,222 | 51,510 | +47.8 % | AFA T72 6,850/90 kg (finger millet dominates the price) |
| Pigeon peas | 56,789 | 56,789 | 65,311 | 59,187 | −4.1 % | AFA T80 5,111/90 kg |
| Irish potato | 21,000 | 21,000 | 35,760 | 31,178 | −32.6 % | AFA T86 KES 21/kg. 2021 was a low-price year: 24.8 in 2020, 35.8 in 2022 |
| Sweet potato | 30,000 | 30,000 | 39,102 | 36,029 | −16.7 % | AFA T82 2,940/98 kg. A one-year-offset row was rejected (see the notes) |
| Cassava | 33,660 | 33,660 | 43,919 | 53,756 | −37.4 % | AFA T84 3,366/100 kg (fresh) |
| Groundnut | 110,925 | 109,387 | 110,925 | 109,389 | +1.4 % | AFA T37 value / T36 production. Matches the NAPR-implied 110,941 |
| Coffee (clean) | **516,000** | 468,101 | 658,649 | 658,649 | −21.7 % | net farmer receipts: KES 86/kg cherry in 2020/21 (MoALD Coffee Strategy) × 6 kg cherry per kg clean |
| Tea (green leaf) | 42,445 | 34,710 | 55,163 | 42,445 | 0 | KTDA total payment, mean of FY20/21 (34.71) and FY21/22 (50.18). Both values were re-read from the cached PDF |

Notes:

* **Low and high.**
  * *low* = min(AFA farm-gate, FAOSTAT producer price). Where AFA is the lowest independent figure, *low* = *default*.
  * *high* = the AFA 2021 average wholesale price. That is a ceiling on farm-gate.
  * The FAOSTAT and "method" prices are 2019–2023 medians converted at 2021 FX. They agree with each other because
    the method *is* FAO GPV-implied, so they are not independent of each other.
* **AFA staple prices pass an internal check.** In each AFA table, total value / MT reproduces the farm-gate row to
  within rounding. For example, maize gives 95.8 bn / 3,314,430 t = 28,904 KES/t, against 2,600/90 kg = 28,889.
  The check is printed in each evidence row's note.
  * Sweet potato T82 also prints an unlabelled "Price (KES)" row shifted by one year. The "Average Farm gate (98 kg bag)"
    row is the one consistent with total value / MT (20 bn / 674,348 t).
* **Coffee.**
  * ES Table 7.4's 658,649 is close to the 2020/21 combined auction and direct sale price of USD 294.46/50 kg × 109.65
    = 645,751, which is 2 % lower. Auction alone is 616,387 and direct sales 716,431 (Yearbook T6). So 658,649 is a
    **gross sale price**, before milling, marketing, levies and society costs.
  * The MoALD strategy gives the national average farmer earning for 2020/21 as KES 86/kg cherry. Its wording is
    "KES 86/kg of clean cherry", which is read as per kg cherry.
  * The cherry : clean benchmark is 6 : 1, from the Nairobi Coffee Exchange benchmark quoted in The Standard,
    27 Aug 2026. That is a news source. Factory outturns vary between about 5 and 7 : 1, so the range is wide.
  * 516,000 is 78 % of the gross price. The processing cost alone averages KES 14.29/kg cherry (strategy Table 2-3).
* **Tea.**
  * The pin's FY2021/22 value of 50.18, previously "not independently re-read", is now confirmed from the cached KTDA
    PDF's AVERAGE/GRAND TOTAL row.
  * The high value is ES black tea (234,444/t made) ÷ 4.250 kg green leaf per kg made (NAPR 2025 T5.2.1, 2021).
    It includes factory value added.
  * FAOSTAT's 259,048 is on a made-tea basis and is not comparable.
* **Maize.** AFA farm-gate (28,889) < ES gross to farmers (30,027) < AFA wholesale (30,267) < FEWS NET wholesale
  median (32,911; 83 obs, 10 markets). The ordering is consistent.
* **Flow impact.** Applying all the defaults changes the 2021 flow of these 13 crops from 424.1 bn to **377.0 bn
  (−47 bn)**. The biggest moves are Irish potato −21.5, cassava −14.3, coffee −4.5 and sweet potato −4.0, against
  cowpeas +2.1 and millet +1.6.
* **Market cross-checks (KAMIS, FEWS NET).** These are wholesale or retail prices, so they are upper bounds, not
  farm-gate. KAMIS 2021 has 57,788 records over 25 product ids, fetched county by county where a national query
  needed paging. The kg-priced medians are below; each is followed by the AFA farm-gate default ÷ the KAMIS median:

  | crop | KAMIS wholesale median (KES/kg) | default ÷ KAMIS |
  |---|---|---|
  | maize | 31.1 | 0.93 |
  | sorghum | 45 | 0.80 |
  | millet | 85 | 0.90 |
  | beans | 83.9 | 0.84 |
  | cowpeas | 90 | 0.66 |
  | green grams | 105 | 0.69 |
  | pigeon peas | 75.6 | 0.75 |
  | Irish potato | 30 | 0.70 |
  | sweet potato | 35 | 0.86 |
  | cassava, fresh | 40 | 0.84 |
  | groundnut | 150 | 0.74 |

  * Every AFA farm-gate default sits below the KAMIS wholesale median. That ordering is what a farm-gate price should
    show.
  * The FEWS NET wholesale medians agree: beans 100, cowpeas 82.5, green grams 111, cassava 50 and maize 32.9 KES/kg.
  * KAMIS tea and coffee rows are too few (105 and 15) and are priced per MT, so they were not used.

## Blocked or not found

* **HCD Horticulture Validated Report, 2021 edition.** Not located. Not needed, because the 2022 report prints 2021.
* **County flower values.** Not published in HVR, the AFA Yearbook or NAPR, which only list producing counties.
  Flowers are worth KES 110.8 bn and are kept national-only. Nakuru (Naivasha) is the dominant producer, but no
  share is published.
* **Miraa by county for 2021.** Only the 2024 national figure exists.
* **Lake Victoria and aquaculture by county.** Not split in SA2022.
* **County forestry value.** None found.
* **RATIN/EAGC.** The site is reachable, but the price data sits behind its dashboard and was not fetched. KAMIS and
  FEWS NET were used instead.
* **AFA Yearbook 2025 online URL.** Not located. The cache copy comes from the project OneDrive.
