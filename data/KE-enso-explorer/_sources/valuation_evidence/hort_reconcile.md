# Horticulture reconciliation, 2021: Lamu and macadamia

Built 2026-10-16. Every number below was printed by one of the two scripts from a cached source. New sources are listed
in `sources_hort_reconcile.csv` (one new: `lamu_cidp_2018_2022`). The original `horticulture_county_2021.csv` is
unchanged.

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P hort_reconcile_lamu.py        # -> horticulture_county_2021_v2.csv; prints the Lamu tables (§1) and the county screen (§3)
$P hort_reconcile_macadamia.py   # -> macadamia_reconcile.csv; prints the tables in §2
```

## 1. Lamu: what HCD prints, not an extraction error

**Verdict.** The extraction is correct. HCD itself prints a Lamu horticulture value that is implausible. The value is
**kept** in v2 with `review_status = flag_hcd_printed_implausible`, and a lower replacement is **proposed** in
`proposed_value_kes`.

### 1.1 The extraction is correct

* **Page images.** HVR PDF p51 (T71) and p19 (T15) were rendered to PNG and read by eye. They print:

  | table | Lamu 2021 area | quantity | value |
  |---|---|---|---|
  | fruits (T71) | 20,801 ha | 437,130 t | KES 7,944,790,000 |
  | vegetables (T15) | 5,893 ha | 61,231 t | KES 2,466,090,000 |

  The SVG text layer gives the same digits, and so does `horticulture_county_2021.csv`.
* **Not a column shift.** The 2022 columns hold different numbers (fruit 22,819 ha, 326,542 t, 8,289,945,000).
* **Not a wrong county row.** Lamu is row 3 of T71. The narrative above the table says "Murang'a … followed by Meru
  (12%) and Lamu (10%)".
* **Not a units problem.** The table prints KSHS. Lamu's implied price is 18.2 KES/kg.
* **Not double counting.**
  * The Lamu fruit row is exactly the sum of its per-crop rows: 10 crops (T73–T87), 20,801 ha / 437,130 t /
    7,944,790,000.
  * The vegetable per-crop rows sum to 2,410.3 mn against 2,466.1 mn in T15. The residual of 55.8 mn sits in tables
    without a Lamu row.
  * HVR has no coconut or cashew table; the text layer contains no "coconut" or "cashew".
  * Coconut and cashew are AFA-NOCD crops, reported separately (Yearbook T28: Lamu coconut 2021 = 446.7 mn; T31:
    cashew = 150.60 mn). So mango and coconut are not double counted. Coconut is already in the current flow through
    NAPR.

### 1.2 Where the Lamu value comes from (HVR per-crop tables, 2021)

| crop (table, PDF p) | Lamu ha | Lamu t | Lamu KES mn | Lamu t/ha | national excl. Lamu t/ha | Lamu share of national t | Lamu CIDP max ha, 2013–17 |
|---|---|---|---|---|---|---|---|
| Water melon (T77, p56) | 8,515 | 212,875 | 4,257.5 | 25.0 | 19.2 | **55 %** | 2,167 |
| Mango (T74, p54) | 6,248 | 136,576 | 1,698.6 | **21.9** | 11.9 | 18.5 % | 2,819 |
| Tomato (T20, p22) | 1,274 | 31,800 | 1,588.8 | 25.0 | 22.1 | 4.6 % | 288 |
| Lime (T79, p58) | 2,490 | 41,090 | 779.3 | 16.5 | 9.1 | **89 %** | 562 |
| Banana (T73, p53) | 1,845 | 19,000 | 496.0 | 10.3 | 29.7 | 1.0 % | 1,995 |
| Pawpaw (T78) | 515 | 5,915 | 285.7 | 11.5 | 13.7 | 7.9 % | 957 |
| Leaf amaranth (T44) | 1,330 | 8,305 | 205.7 | 6.2 | 9.6 | 21 % | – |
| Kales (T22) | 725 | 7,743 | 189.4 | 10.7 | 18.4 | 1.1 % | 328 |
| Lemons (T83) | 397 | 5,894 | 155.1 | 14.8 | 8.0 | 27 % | 288 |
| 14 other per-crop rows + 55.8 mn vegetable residual | | | 699.0 + 55.8 | | | | |

The full table is in the script output.

Four crops make up 8.3 bn of Lamu's 10.4 bn: water melon, mango, tomato and lime. All four are physically
implausible.

* **Water melon.**
  * HCD has Lamu holding 49 % of national water-melon area and 55 % of national quantity. The T77 narrative confirms
    this: "Lamu … 57 … percent of the national value" (2022).
  * The county's own Department of Agriculture reported **551 to 2,167 ha** in 2013–2017 (Lamu CIDP 2018–22 T10),
    with a value of **0.38 to 0.82 bn** (T9).
* **Mango.** The yield of 21.9 t/ha is 1.7 × the HVR national mango yield (T92: 13.03 t/ha). Lamu's implied price is
  12.4 KES/kg, against 16.59 nationally.
* **Lime.** Lamu is 89 % of national lime quantity on 2,490 ha. CIDP reports at most 562 ha.
* **Tomato.** Lamu's own 2022 row falls to 8,334 t, from 31,800 t in 2021. CIDP reports at most 288 ha, against 1,274
  ha here.
* **Horticulture area against field crops.** HVR's Lamu horticulture area is 26.7 kha. NAPR 2021 gives Lamu maize
  16,820 ha, green grams 6,450, cowpeas 5,100 and coconut 9,864 ha. CIDP says Lamu has about 11,000 small-scale
  farmers at 4 ha each, about 44 kha. A horticulture area 60 % the size of the whole smallholder estate, in a drought
  year (NAPR 2021 maize yield 0.28 t/ha), is not credible.

### 1.3 The Lamu figure persists in AFA reporting, so it is a reporting-chain feature, not a one-off misprint

* HVR 2022, 2022 column: Lamu fruit 8.29 bn and water melon 5.37 bn.
* AFA Yearbook 2025 T90 (p130): Lamu fruit **11.33 bn in 2023** (27,556 ha) and 4.83 bn in 2024.
* HVR 2021 (the 2020–21 edition) was again not located, so no earlier HCD year could be checked (see
  `source_registry.csv`, `hcd_hvr_2021`).
* NAPR 2024 and 2025 carry no county fruit or vegetable tables, so they give no independent county check.

### 1.4 GVA context: part of the gap is on the GCP side

KNBS GCP agri GVA for Lamu is volatile across years and editions:

| year | edition | KES bn |
|---|---|---|
| 2017 | GCP2019 | 18.7 |
| 2018 | GCP2021 | 7.9 |
| 2021 | GCP2023 and GCP2024 | **9.6** |
| 2023 | GCP2024 | 19.0 |
| 2023 | GCP2025 | 17.4 |

* So 9.6 bn in 2021 is a low point.
* GVA is value added, and gross output can legitimately exceed it.
* Even with the proposed replacement below, Lamu's flow / GVA is **1.20**, against 0.66 before horticulture.
* The ratio should be read as a flag, not a gate.

### 1.5 Proposed replacement (in `proposed_value_kes`; `value_kes` unchanged)

**Rule.** Apply this per crop, only where the HVR Lamu area exceeds the county's own maximum reported area in
2013–2017 (CIDP T10):

> min(HVR area, CIDP max area) × HVR national yield excluding Lamu × Lamu's own HVR price

All other Lamu rows stay at HVR values, including the vegetable residual.

**Capped crops:**
* Fruits: water melon, mango, lime, lemons.
* Vegetables: tomato, kales.

| Lamu 2021 | HVR printed | proposed |
|---|---|---|
| fruits | 7,944.8 mn | **2,464.4 mn** |
| vegetables | 2,466.1 mn | **1,153.9 mn** |
| horticulture total | 10,410.9 mn | **3,618.3 mn** |
| flow / GVA (current 6.38 bn + hort + fish 1.52 bn) | 1.91 | **1.20** |

This is a judgement estimate. It uses 2013–2017 county areas, so it is likely **low** if the area has genuinely
expanded since then. Recommendation:
* Use the proposed value as the central Lamu estimate.
* Keep the HVR value as the high bound.
* Note the flag in the dashboard metadata.

## 2. Macadamia: AFA Yearbook 2025 vs NAPR 2024 (`macadamia_reconcile.csv`)

**Sources.**
* Yearbook 2025: T33 area and production (PDF p53) and T34 value (PDF p53–54).
* NAPR 2024: T5.1 (PDF p82, printed p65).

**The two are the same series.** Both carry the source line "AFA-Nuts and Oil Crops Directorate".

**There is no basis difference.**
* **Quantity.** Both are raw nuts in shell (NIS). Yearbook p52: "raw nuts in shell (RNI) … value of nuts in shell
  (NIS) at the farm gate". NAPR 2024 p81: "thousand tonnes (nut-in shell)".
* **Year.** Both are calendar years (2019–2024 columns).
* **Not export value.** Exports are in a separate table (Yearbook T46).
* **2021 quantities are identical in every county except Machakos** (850 vs 819 t; area 139 vs 244 ha). Totals are
  42,562 vs 42,531 t.

**The disagreement is entirely in the value column**, which means a different implied price.

| county (2021) | t NIS | Yearbook KES mn | KES/kg | NAPR 2024 KES mn | KES/kg | NAPR vs YB |
|---|---|---|---|---|---|---|
| Murang'a | 11,546 | 774.0 | 67.0 | 577.3 | 50.0 | −25.4 % (YB = 1.34 × NAPR) |
| Meru | 6,992 | 489.0 | 69.9 | 461.5 | 66.0 | −5.6 % |
| Kiambu | 5,080 | 345.0 | 67.9 | 309.8 | 61.0 | −10.2 % |
| Kirinyaga | 4,300 | 279.0 | 64.9 | 249.4 | 58.0 | −10.6 % |
| Taita Taveta | 454 | 30.0 | 66.1 | 23.1 | 50.9 | −23.0 % |
| Baringo | 509 | 31.0 | 60.9 | 25.4 | 49.9 | −18.1 % |
| Busia | 5 | 0.297 | 59.4 | **245.0** | **49,000** | NAPR error |
| Trans Nzoia | 2,988 | 167.0 | 55.9 | 158.3 | 53.0 | −5.2 % |
| **Total** | 42,562 | **2,786.3** | 65.5 | **2,712.1** | 63.8 | −2.7 % |

The remaining 9 rows are in the CSV.

* **Yearbook.**
  * Every 2021 county price lies between 50.6 and 69.9 KES/kg.
  * County rows + Others equal the Total exactly.
  * The "implausible" entries noted in `crops_research.md` are not errors:
    * **Busia** (0.297 mn) is 5 t at 59.4 KES/kg.
    * **Trans Nzoia's** jump (3 to 167 mn) follows its area (50 to 490 ha) and production (59 to 2,988 t), and NAPR
      prints the same jump.
* **NAPR 2024.**
  * Several counties sit at about 50 KES/kg (Murang'a 50.0, Baringo 49.9, Makueni 50.8, Taita Taveta 50.9).
  * It carries visible defects:
    * Busia: 245.0 mn for 5 t.
    * Garbled 2019–2020 cells: Tharaka-Nithi 2020 value "73,654.0", Nyandarua 2019 value 907.0, Others 2019 value
      "26,866.0".
    * The 2019–2020 area columns are 2.47 × the Yearbook's (consistent with acres under a ha header). 2021 is not
      affected.
  * Its county rows sum to its TOTAL (2,712.1) **only because they include the Busia 245 mn error**. Without it, NAPR
    would total about 2.47 bn.
* **Yearbook defect, not relevant to 2021.** The T33 **2024** production column is in T32's row order, so 8 counties
  are misaligned. The 2021 columns agree with NAPR.

**Rule (implemented in `hort_reconcile_macadamia.py`).**
* **Quantity:** AFA Yearbook 2025 T33, nuts in shell.
* **Value:** Yearbook 2025 T34, unless its implied price is outside 0.5–1.5 × the Yearbook national price (65.46 KES/kg).
  * Then use quantity × the NAPR 2024 implied price, if that price is inside the band.
  * Otherwise use quantity × the national price.
* **Result for 2021:** all 16 counties and Others pass. The recommended value is the Yearbook value everywhere, total
  KES 2,786.3 mn. This is the series already in `horticulture_county_2021.csv`, so no change is needed.
* **Reasons:** the Yearbook is AFA's own and later publication, it is internally consistent, it has no out-of-band
  prices, and NAPR has demonstrable cell errors.
* **Spread for metadata:** NAPR 2024 serves as the low bound wherever its value is below the Yearbook (every county except Embu and Elgeyo Marakwet; Busia excluded as an error).

## 3. Other counties: horticulture / GCP agri GVA 2021 > 0.8

The ratio is HVR vegetables + fruits for 2021, divided by GCP agri GVA (2021, `is_preferred`). **No county other than
Lamu (1.08) exceeds 0.8.**
* The next highest is Taita Taveta at 0.31. Adding fish and macadamia still gives 0.32.
* All others are below 0.3.

For the record, the counties whose *total* flow / GVA exceeds 0.8 in `coverage_gap_analysis.csv` are not driven by
horticulture.
* **Pastoral counties** were already above 0.8 before HVR, from livestock: Mandera 2.78, Nairobi 3.76, Isiolo 1.97,
  Wajir 1.43, Samburu 1.28, Garissa 1.03, Turkana 0.81.
* **Kajiado** goes from 1.47 to 1.74, with vegetables at 3.37 bn (hort / GVA 0.26).
* **Makueni** goes from 0.63 to 0.91, with mango at 4.16 bn (hort / GVA 0.28).

The HVR values for these two counties are kept unflagged. Their per-crop yields were not tested here.

In v2, only Lamu's 2021 and 2022 fruit and vegetable rows are flagged. Every 2021 county row carries `gva_2021_kes`,
and every HVR county row carries `hort_to_gva_ratio`.
