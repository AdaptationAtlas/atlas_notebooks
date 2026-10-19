# Rice: triangulating 2021 county production in Kenya

Built 2026-10-16. Every number below is in `rice_triangulation_evidence.csv` (1,069 rows). Each row has a
verbatim quote and a page reference, and was read by `rice_triangulation_extract.py`. That script anchors a
regex on cached text and stops if an anchor is missing. `rice_triangulation_build.py` then tests 38
identities between sources (`rice_triangulation_gates.csv`, all pass) and builds the outputs listed below.
Neither script types in any figure.

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P rice_triangulation_extract.py   # -> rice_triangulation_evidence.csv, cache/faostat_qcl_rice_ken_2026_05.csv
$P rice_triangulation_build.py     # -> rice_triangulation_gates.csv, rice_mapspam2020_county.csv,
                                   #    cache/mapspam_2020_v1r2_rice_ken.csv, rice_county_2021_recommended.csv,
                                   #    sources_rice_triangulation.csv
```

## Findings

1. **The tonnage is paddy.** AFA's county numbers are NIA *paddy* returns, copied exactly. There is no milled rice anywhere in the chain.
2. **The 9.6 % "excess" is not an error. The national figure is the one that is off.** AFA T68's 2021 "national" 180,890 t is NIA's
   2019/20 scheme-only total, one crop year early. The county table (T69) is built correctly: NIA 2020/21 schemes (186,000 t)
   plus non-NIA county returns (12,256 t), giving 198,256 t.
3. **Recommended national total for 2021: 198,256 t paddy.** Use the AFA T69 county rows as printed. NAPR 2025 T3.4 reprints the same total.
   **High variant: 207,163 t.** This adds the KNBS 2025 revision for the "Ahero expansion" (+8,907 t, all in Kisumu). That revision looks doubtful (see below).
4. **Kirinyaga at 75 % is correct.** It is Mwea exactly (148,670 t paddy). Mwea's share of NIA output is 79.9 %, and ES2022 states "80.0 per cent".
   MapSPAM puts Kirinyaga at 51 %, but it under-allocates Mwea. MapSPAM is not a valid check on the county shares.
5. **One served-data bug.** `afa_production.parquet` has a Bungoma 2021 *Area* row (114 ha) but no *Production* row. As a result,
   `afa_rice.parquet` sums to 197,940 t instead of T69's 198,256 t. The missing 316 t is Bungoma.
6. **Price basis is consistent.** Both candidate prices are paddy prices:
   * The AFA farm-gate price of 49,620 KES/t equals T68 value ÷ T68 tonnes.
   * The KNBS price of 57,104 KES/t equals NIA gross value ÷ NIA paddy tonnes. It is an exact identity in KNBS's own tables.

## The 9.6 % gap, decomposed

| step | t | source |
|---|---:|---|
| AFA T68 "2021" national | 180,890 | AFA p95 T68 |
| = NIA all schemes **2019/20** | 180,890 | ES2021 T7.18, ES2022 T7.18, SA2024/25 T7.12/7.9; also FAOSTAT **2020** |
| + one crop year (NIA 2020/21 − 2019/20) | +5,110 | ES2022 T7.18: 186,000 |
| + non-NIA county returns (9 counties) | +12,256 | AFA T69 |
| = AFA T69 2021 county sum | **198,256** | AFA p95-96 T69 = NAPR 2025 p36 T3.4 |

Other evidence on the lag:

* T68's 2019 and 2020 values (112,605 and 160,585 t) are NIA 2017/18 and 2018/19.
* Its area row (27,383 / 32,324 / 31,591 ha) is NIA's all-scheme cropped area lagged the same way. All six gates pass.
* From 2022 onward, T68 MT equals the T69 total.
* T68's 2021 bag count is MT ÷ 0.09, and its 2021 value is MT × farm-gate price. Both are derived from the lagged MT.

**Year convention.** AFA county year Y is NIA crop year (Y−1)/Y. The gates check this exactly for:

* Kirinyaga 2020, 2021, 2022 and 2023
* Busia 2021 and 2022
* Migori 2021 and 2023
* Kisumu 2021 (Ahero + West Kano + South West Kano + North Kano = 22,491)
* Tana River 2021 (Bura + Tana = 4,328)

FAOSTAT follows the same convention: FAO 2021 is 186,000 t on 32,028 ha, flag A, which is NIA 2020/21.

## Triangulation table (national paddy, t)

| source | 2019 | 2020 | **2021** | 2022 | 2023 | coverage / note |
|---|---:|---:|---:|---:|---:|---|
| AFA T69 county sum (= NAPR25 T3.4) | – | 192,473 | **198,256** | 205,953 | 244,058 | NIA + non-NIA counties |
| NIA all schemes, crop yr (Y−1)/Y, ES2022-24 / SA2024 | 160,585 | 180,890 | **186,000** | 192,299 | 229,064 | schemes only |
| NIA all schemes, revised, SA2025 T7.9 | 160,584 | 180,890 | **194,907** | 206,526 | 229,064 | + "Ahero expansion" |
| NIA all schemes, ES2025 T7.15 | – | 176,484 | 194,447 | 206,526 | 229,064 | Mwea 2019/20 and 2020/21 also revised |
| FAOSTAT QCL "Rice" (paddy), flag A | 160,585 | 180,890 | **186,000** | 192,299 | 229,064 | = NIA, lagged |
| AFA T68 "national" | 112,605 | 160,585 | 180,890 | 205,953 | 244,058 | NIA one year early until 2021 |
| USDA PSD rough (Post), MY Oct–Sep | – | 121,000 (20/21) | 121,000 (21/22) | 144,000 (22/23) | – | milled 80,000 ÷ 0.66 |
| USDA PSD rough (official) | – | 121,000 | 129,000 (21/22) | 136,000 | – | |
| KNBS SA2025 T7.5: paddy sold to boards/millers | 96,400 | 108,500 | 111,600 | 123,900 | 137,400 | marketed only |
| NRDS-2 2018 baseline | 166,099 (2018) | | 465,538 = **target** | | | 146,886 irrigated + 19,212 rain-fed |

Notes on the less direct sources:

* **USDA:** about 35 % below NIA. Its area (30,000 ha) and yield (4.0333 t/ha) are the same in every year, so it is a flat
  Post estimate, not a measurement.
* **NRDS-2:** its 2021 column is a target, not an actual. Its two baseline tables also disagree with each other (T6.1 166,099 t vs T6.2 180,000 t for 2018).
* **Marketed paddy:** at 111.6 kt, it is 56 % of 198,256 t. That is plausible given on-farm and small-mill use.

## (1) Paddy or milled?

The AFA county tonnage is paddy. The evidence:

* **Identity with NIA returns.** NIA tables are titled "Rice Paddy Production of Irrigation Schemes" and the rows are labelled "Mwea-Paddy" and
  "TOTAL PADDY" (ES2021-25, SA "Paddy yields (Tonnes)"). All five T69 scheme counties for 2021 equal those rows exactly. NAPR 2024 T3.6
  gives Mwea 2020/21 as 148,670.3 t, split into main crop 67,919.2, ratoon 55,411.9 and double crop 25,339.2.
* **Yields.** Kirinyaga produced 148,670 t on 25,026 ha of annual cropped area, i.e. 5.9 t/ha per crop, against 10,790 ha of main-crop
  (physical) area (NAPR25 T3.5). That fits NAPR's "32 bags of 80 Kgs of paddy per acre" (about 6.3 t/ha). If the tonnage were milled, the
  paddy equivalent would be about 9 t/ha per crop, which is implausible. The non-NIA counties are at 0.8–5.7 t/ha, in line with NRDS rain-fed
  paddy yields of 1.4–2.2 t/ha and irrigated yields up to about 6.
* **Price pairing.** T68's value ÷ MT is 49,643 KES/t, which equals the 2,481 KES per 50 kg farm-gate price. The wholesale price is 5,000 KES per 50 kg
  (100 KES/kg). USDA's retail price for milled non-aromatic rice is "Ksh 100 per kg". So the farm-gate price is for unmilled paddy.

Caveat: AFA itself never prints the word "paddy". The basis is established by the exact identity above, not by an AFA label.

**Milled equivalent**, if one is needed: at 65 % (the NRDS-2 p50 ratio) or 66 % (USDA), 198,256 t of paddy is 128.9–130.8 kt milled.

## (2) Which national total for 2021?

**198,256 t paddy.** It is the only figure that:

* covers both NIA schemes and non-NIA production,
* uses the right crop year, and
* sums exactly from county rows (gate).

Why not the others:

* **186,000 t (FAOSTAT, ES2022-24):** correct for NIA schemes but scheme-only. It leaves out about 12 kt of non-NIA rice (Siaya, Taita Taveta, Kwale, Homa Bay and others).
* **180,890 t (AFA T68):** the wrong year.
* **207,163 t (high variant, = 198,256 + 8,907):** reflects the 2025 KNBS revision of Ahero 2020/21 from 8,338 to 17,245 t. The revision is
  doubtful: SA2025 gives Ahero 2020/21 as 17,245 t on 1,874 ha (9.2 t/ha), against SA2024's 8,338 t on 1,340 ha (6.2 t/ha). Gross value rose only
  from KES 375 mn to 518 mn, so the implied unit value fell from 45.0k to 30.0k KES/t. Neither AFA T69 nor FAOSTAT has adopted it. Keep it as a sensitivity only.
* **USDA (121–129 kt rough):** a flat Post estimate, about 35 % low.

## (3) County distribution

| county | AFA T69 2021 | share | NIA 2020/21 match | MapSPAM 2020 share |
|---|---:|---:|---|---:|
| Kirinyaga | 148,670 | 75.0 % | Mwea, exact | 51.0 % |
| Kisumu | 22,491 | 11.3 % | Ahero + W/SW/N Kano, exact | 14.7 % |
| Busia | 5,751 | 2.9 % | Bunyala, exact | 5.1 % |
| Migori | 4,760 | 2.4 % | Lower Kuja, exact | 1.2 % |
| Taita Taveta | 4,644 | 2.3 % | non-NIA in 2021 (Taveta clusters first in NIA table 2023/24) | 4.0 % |
| Tana River | 4,328 | 2.2 % | Bura + Tana, exact | 13.9 % |
| Siaya | 4,070 | 2.1 % | non-NIA (Anyiko) | 1.8 % |
| Kwale 1,430; Homa Bay 854; Murang'a 738; Bungoma 316; Kilifi 94; Kakamega 93; Garissa 17 | 3,542 | 1.8 % | non-NIA | 6.1 % (incl. Kilifi 3.5 %) |

The 75 % Kirinyaga share agrees with NIA. The difference from 79.9 % (Mwea ÷ NIA) is only the denominator, which here includes non-NIA output.

MapSPAM 2020 v1r2 is a 2004–2017 allocation reported at old-province level, overlaid here on IEBC counties (300 cells; 12 border cells,
349 t, assigned to the nearest county). It does not test the shares, for three reasons:

* Its Kirinyaga physical area (11,543 ha) matches Mwea's main-crop area (10,790 ha), but it gives that area 7.8 t/ha a year. Mwea gets
  about 13.8 t per physical ha a year from its main, ratoon and double crops.
* It classes all Kisumu and Busia rice as rain-fed (`rice_i` = 0), although these are the Ahero, Kano and Bunyala irrigation schemes.
* It puts 13.9 % in Tana River, where NIA records Bura + Tana at 4,328 t.

## (4) Recommendation

`rice_county_2021_recommended.csv`, 14 counties, 198,256 t paddy. The rule:

* **NIA scheme counties** (Kirinyaga, Kisumu, Busia, Migori, Tana River): use NIA crop-year 2020/21 scheme returns in the
  ES2022-24 / SA2024 vintage. These equal AFA T69 2021, so no scaling is needed.
* **Other counties:** use the MoALD county return as printed in AFA T69 2021. No independent check is available for them.
* **Do not scale to 180,890 t.** Scaling would apply a scheme-only, wrong-year total to a table that is already complete.
* **Fix afa_rice:** add Bungoma (316 t, 114 ha) and record page p95-96 T69 as the source.

**Price pairing.** Both prices are paddy, so either pairs correctly with this tonnage:

* **Default 49,620 KES/t:** AFA farm-gate price. 2021 value = 198,256 × 49,620 = KES 9.84 bn.
* **High 57,104 KES/t:** KNBS SA2025 T7.6. It is exactly NIA's 2020/21 gross value ÷ paddy, 11,130 mn ÷ 194,907 t (gate). The
  SA2022-24 figure of 59,839 KES/t is 11,130 mn ÷ 186,000 t. So the 4.6 % drop between editions comes only from the Ahero revision.
  Value at this price = KES 11.32 bn.

Two cautions on price:

* The KNBS price is a scheme-gate unit value that includes Mwea's aromatic premium. Mwea alone is 9,664 mn ÷ 148,670 = 65.0k KES/t.
  It overstates the price for non-scheme paddy.
* Do not use NAPR 2025 T3.4 "Total Value 5.7 KSh bn" for 2021. It implies 28.8k KES/t, below every price source.

## Unexplained discrepancies

* **Non-NIA output may be too low.** AFA's non-NIA total is 12,256 t, 6.2 % of 198,256 t. NRDS-2's 2018 baseline has 19,212 t rain-fed alone,
  11.6 % of its total. Non-NIA irrigated output (Taita Taveta, Siaya, Kwale, Homa Bay) is in neither figure. If NRDS is right, non-NIA
  output is understated, but there is no county-level source to test against.
* **The Ahero expansion revision** (+8,907 t in 2020/21) has implausible implied yield and unit value. Its source is not documented beyond SA2025 fn2.
* **ES2025 and NAPR25 T3.5 revise Mwea** for 2019/20 (141,920 → 137,514 t) and 2020/21 (148,670 → 148,210 t). SA2025 T7.9 keeps the
  old figures, so the two KNBS 2025 publications disagree.
* **USDA PSD** is about 35 % below NIA in every year and has no stated source.
* **T69 printed totals are off by 1 t** in 2022 (205,953 printed vs 205,952 from rows) and 2024 (290,447 vs 290,446). 2021 is exact.
* **Sources that could not be obtained:**
  * NIA annual reports: nia.or.ke did not respond.
  * MRGM and KNTC 2021 deliveries: not found.
  * The NIA figures used here are KNBS reprints that cite "Source: National Irrigation Authority".
