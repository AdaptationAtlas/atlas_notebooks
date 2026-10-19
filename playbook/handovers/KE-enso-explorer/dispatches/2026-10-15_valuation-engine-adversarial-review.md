# Valuation engine (Section 1.2): adversarial review of the first data build

**Date:** 2026-10-15 · **Branch:** `dev/KE-enso-explorer` · **Status:** v2 build done (see §0). Decisions D1–D4 and the camel and goat-milk decisions are taken. The notebook is not wired yet; nothing is committed.
**Build under review:** `data/KE-enso-explorer/_sources/build_valuation_matrix.R` → `economic_valuation_baseline.parquet`,
`economic_valuation_subcounty_weights.parquet`, `economic_valuation_prices.json` (all uncommitted).
**Reviewers (read-only, evidence-bound, role-played):** KNBS agriculture & livestock statistician; county directors of
livestock and agriculture (Marsabit, with a highland dairy county voice); private-sector livestock/grain/dairy trader.

Verdicts: KNBS **no**, county **not as it stands**, trader **partly**.

---

## 0. State after v2 (end of 2026-10-15)

Decisions (Pete): D1 primary-market county prices; D2 NAPR + KPHC fill; D3 Behnke zones; D4 KNBS farmer prices,
then the method, then pins. Camels are valued by herd structure with traceable provenance. Goat milk was
researched and corrected (below).

**KNBS extraction fixed** (`_sources/napr_fix_2026-10-15.md`; backups in `_sources/_backup_2026-10-15/`):
- Sugar is relabelled "Sugar (made)", and county cane is added from NAPR 2024 Annex 12.
- The livestock annex is re-read, so counties now sum to the national tables (camels 4,427,881).
- Product years are corrected: the pages printed "2021" hold 2022 data. No 2021 county milk or meat table exists.
- Suspect rows are flagged. New file: `knbs_napr_national_tables.parquet`.
- **§1.1 of the notebook reads these files, so its figures change. Re-render, then bump the version.**

**Evidence built** (`_sources/valuation_evidence/`):
- KPHC 2019 livestock by county, sub-county and IEBC constituency (IPUMS boundaries; all gates exact).
- NDMA 2019–21 prices from 810 bulletins; licence UNRESOLVED.
- KNBS farmer prices (ES T7.4), FX, Gross County Product agricultural value added, Behnke zone parameters, and the county→zone map.
- SA2013 T64 beef index.
- Camel herd structure (Thiakunu et al. 2024 T3) and class prices (Kuria et al. 2016 T1).
- Field (1985) smallstock milk.
- Price pins.

**Finding: Behnke & Muthami (2011) goat milk has a 10× error.** Field (1985) Table 3 reports 35.1 **ml**/day per
adult female (energy 24.6 kcal confirms it). Behnke used 0.351 L/day, giving 51.2 L per head instead of 5.1. v2
uses 5.125 L (ASAL; highland 0). National goat milk is 0.62× FAO, against 6.2× before. Their sheep figure has the
same slip (17.5 ml). Worth reporting to the authors/IGAD.

**Finding for hazards_prototype:** the nominal-price method's KEN tea value (2,705 USD/t) is a made-tea price
applied to green-leaf tonnage. The published usd tiers overstate Kenyan tea about 4–6×.

**v2 reconciliation** (`_sources/economic_valuation_reconciliation.csv`):

| Check | Ratio |
|---|---|
| Heads vs national tables | 1.00–1.06 |
| Cattle milk volume vs KNBS | 1.27 |
| Cattle milk value vs KNBS | 1.18 |
| Camel milk vs FAO | 0.85 |
| Goat milk vs FAO | 0.62 (gated 0.5–1.2) |
| Cattle offtake vs official slaughter | 1.35 (Behnke: slaughter = 72 % of offtake) |
| Offtake value vs KNBS meat value | 0.60 (farm gate vs retail) |
| County flow vs county agricultural value added, median | 0.46 |

The value-added ratio sits below 1 in highland counties because the NAPR county crop tables omit horticulture,
flowers and estate tea. The UI must present coverage, not a total.

**Open items:**
- NDMA licence.
- Dairy-cow and highland live prices (indexed Behnke 2009; unverified).
- Donkey and poultry prices.
- Semi-arid cattle milk vs KNBS county milk (2–4×).
- The Baringo zone.
- Coffee: gross price vs net farmer price.
- Re-render §1.1 and wire §1.2.

## 0b. v3: evidence round and full provenance (later 2026-10-15)

Pete: "deep research so it is comprehensive, make sure all sources are logged and traceable."

**Provenance machinery** (`_sources/valuation_evidence/`):
- `source_registry.csv` (built by `build_source_registry.py`): 139 sources from 5 logs.
  - 104 cached copies verified by sha256.
  - 33 cited but blocked, paywalled or not found. Listed, never used for a number.
  - 2 derived outputs.
- The build fails on duplicate ids, missing files or hash drift. Each id points at an original document; repo extracts get `derived_*` ids.
- `valuation_parameters.csv` (built by `build_valuation_parameters.py`): 40 parameters. Each has value, low, high, `source_ids`, evidence row and decision. No number is typed in the builder.
- `build_valuation_matrix.R` v3 writes `quantity_source_ids`, `price_source_ids`, `param_source_ids` and `zone_source_ids` on every row. It **fails if any id is missing from the registry**: 40 ids are used, all resolve.

**Evidence round (5 agents):**
- **Behnke audit** (`behnke_audit.md`): no second 10x error.
  - Camel offtake 1.7 % is internally inconsistent (implies 52.9 M camels).
  - Highland offtake 7.9 % is not in the paper it cites.
  - There are three annex slips.
  - Defaults now come from the audit: cattle milk dairy 800 / semi-arid 100 / arid 55; camel 180; offtake cattle 12 % (ASAL) / 8 % (highland), camel 4 %, goat 16 %, sheep 14 %; capital share 75 %.
- **Live prices** (`live_prices_research.md`): KAMIS has 2021 per-head prices.
  - Highland non-dairy cattle 25,000. The indexed Behnke price of 69,108 was 2.8x too high.
  - Dairy females 35,000; highland goat 4,650; sheep 4,500; donkey 8,000.
  - Indigenous chicken 849; layer 424; broiler 361 (FAO 2022).
  - Pig 4,570.
- **Crops** (`crops_research.md`):
  - AFA Yearbook 2021 farm-gate prices are adopted.
  - Coffee: 516,000 KES/t clean (KES 86/kg cherry x 6).
  - HCD county vegetables and fruits 2021 (KES 157 bn) plus AFA macadamia are added.
  - The national-accounts gap is a valuation-basis difference, not mainly missing crops. Keep county agricultural value added (GCP) as context only.
  - Lamu horticulture is flagged suspect.
- **Zones / licence / milk** (`zones_licence_milk.md`):
  - The EDE 2015 Table 17 text list (9 arid incl. Baringo) is used for zones.
  - Model zones: Baringo semi-arid; Migori, Kiambu, Nakuru, Homa Bay and Elgeyo Marakwet highland.
  - NDMA pages are "(c) All Rights Reserved" with no licence. Publish annual county summaries with citation only; a draft permission email is in `ndma_licence_assessment.md`. Meta and README corrected.
  - The dry-county milk overshoot came from the national dairy scaling. ASAL counties are now unscaled; KNBS county milk is implausibly low in Kitui and others.
- **Fixed upstream:**
  - `napr_extract.norm()` dropped "Tharaka - Nithi". Tea rows are patched in; the full-rebuild drift is not adopted.
  - Cache `.gitignore` extended.

**v3 reconciliation:**

| Check | Ratio |
|---|---|
| Cattle milk volume vs NAPR | 1.04 |
| Cattle milk value vs NAPR | 0.97 |
| Camel milk vs FAO | 0.82 |
| Goat milk vs FAO | 0.61 |
| Herd heads vs national tables | 1.00-1.06 |
| Offtake head vs official slaughter | cattle 1.13, goats 0.89, sheep 1.05, camels 1.44 |
| Dairy herd vs NAPR | 0.87 (by design) |

Gates: cattle milk 0.9-1.3x NAPR, camel 0.6-1.2x FAO, goat 0.5-1.2x FAO, D1 sub-county identity, provenance.

National 2021: stock USD 7.0 bn, flow USD 10.5 bn. Marsabit: stock $210 M, flow $97 M.

**Still open:**
- NDMA permission.
- Dairy in-milk cow price (only a floor/high range).
- Rural poultry prices.
- Lamu horticulture.
- Macadamia (AFA vs NAPR).
- The NAPR full-rebuild drift (Kilifi, Coconut, Sesame).
- Re-render §1.1, then wire §1.2. Nothing is committed.

## 0c. Round 3 (2026-10-16): crop pricing completed, open issues closed

**Crops** (`minor_crops_research.md`, `minor_crop_price_recommended.csv`):
- Every crop with a 2021 quantity is priced from farm-gate evidence or a KNBS farmer price. The method and KNBS-implied fallbacks are now unused.
- **Rice (paddy)** added from AFA county returns: 197,940 t at 49,620/t (AFA farm-gate) = KES 9.8 bn. KNBS 57,104 is a formal-channel buying price, used as the high bound.
- **Coconut** 63,833/t (AFA/NAPR, MT basis).
- **Barley** 33,511.
- **Pyrethrum** 213,000/t dry flowers.
- **Bambara** 352,688: real, AFA quotes 395-410/kg in 2024.
- **2023-24 only:** sesame 75,923; canola 47,814; sunflower 40,000; cashew 50,143; macadamia 65,464.
- Bixa and castor have 2024 news prices only (low confidence).
- The KNBS-implied outliers were a wrong-year problem (2023 rows), not units.

**Livestock** (`livestock_gaps_research.md`):
- Dairy stock = herd average 45,800 per dairy head. The in-milk cow is 60,000 (47-93k), backed by the KDB P&L tool heifer price and the KAMIS 90th percentile. Offtake stays at the KAMIS traded price of 35,000. No capital-share haircut on dairy.
- Indigenous chicken stock = rural flock average 460 per bird, including chicks (mature rural bird 760; peri-urban 849).
- Spent layer 420.
- Both are moderate / weak-moderate evidence; no dated 2021 transaction survey exists.

**Lamu / macadamia** (`hort_reconcile.md`):
- The Lamu HCD values are printed by HCD and are implausible (watermelon 55 % of the national total, limes 89 %). Central value: CIDP 2013-17 max area x national yield ex-Lamu x HVR price. Fruit 2.46 bn (printed 7.94), vegetables 1.15 bn (2.47). The printed values are kept as the high bound.
- Macadamia: AFA Yearbook and NAPR are the same series; NAPR has cell errors (Busia). The Yearbook value is kept.

**NAPR extraction** (`_sources/napr_fix_2026-10-15.md`, 2026-10-16 sections):
- A full rebuild now reproduces live exactly. The cause was NAPR 2024's broken font ("Kilifi" read as `.iliʢ`; "Total" as `bTotal` / `b7RtaO`), fixed by a glyph map.
- The sugar and Tharaka patches are superseded.
- Pyrethrum area was printed in acres and served as ha; now x0.404686 (verified p64 / p118).
- Sunflower 2023 value: NAPR 2024 p89 is 10x too large (the text says KSh 466.0 million). Gated /10 correction.

**Repo hygiene:**
- `cache/` and `cache_kphc/` are fully git-ignored (third-party copyright; IPUMS terms; public repo).
- The registry's sha256 values identify each copy.

**Registry and gates:**
- 167 sources from 8 logs (118 verified); 57 parameters; 50 source ids in use, all resolved.
- National 2021: stock USD 7.6 bn, flow USD 10.6 bn.

**Remaining open:**
- NDMA written permission (Pete to send the draft in `ndma_licence_assessment.md`).
- No dated 2021 dairy-cow or rural-chicken transaction survey.
- Bambara has no independent check.
- AFA rice county sum is 9.6 % above its national total.
- Coconut per-nut weight is unexplained.

## 1. Defects in the KNBS extractions we already ship (these also affect §1.1)

All four were found by reviewers. Items marked **[V]** were re-checked against the local parquets on 2026-10-15.

| # | Defect | Evidence | Fix |
|---|---|---|---|
| U1 | **"Sugarcane" is sugar** [V] | 2021 sum 700,243 t = KNBS sugar output (ES2022 sugar 700.2 kt; cane 7.78 Mt). Source table is NAPR 2025 T5.3.3 "Sugar Production by County". | Relabel as sugar. Use cane from NAPR 2024 T4.2 (7,659,121 t at KES 3,912/t), split to counties by sugar share. |
| U2 | **Camel and donkey rows missing for whole counties** [V] | 2021 camels exist only for Garissa, Wajir and Marsabit among ASAL counties: no Turkana, Mandera or Isiolo. County sum 2.33M vs NAPR T6.4(a) 4,427,881. Donkeys 0.74M vs 1,393,628. Goats sum *above* the national total (33.37M vs 32.57M). | Add a gate: county sum vs NAPR national tables 6.1–6.4, per species and year. Fill the gaps (see D2). |
| U3 | **2021 milk rows for pastoral counties are broken** [V] | Garissa 1.0M kg (2021) → 217M (2022); Mandera 0.38M → 43M; Marsabit 0.60M → 67M. NAPR T6.6 national total is 4,641.9M kg / KES 236.7 bn, i.e. total production, not marketed milk. | Correct from the PDF, or flag those rows as unusable. |
| U4 | **Product annex possibly one year off** (UNVERIFIED by us) | "2021" honey 19.78M kg and camel meat 24,320 t match NAPR T6.7–6.8 for **2022**. Eggs "2021" 96.8M trays vs T6.8 2021 240.9M trays (KES 91.1 bn). | Re-check `napr_build_products.py` against the PDF pages. |

Also flagged:
- **NAPR herd counts are extension-officer estimates, not a census** (NAPR 2024 ch.2). Turkana cattle are 7.7× KPHC 2019; nationally 1.33×. The DESIGN doc calls them "census"; fix that wording.
- **2022–23 county changes are unreliable.** Garissa 2022 = 2023 exactly. Turkana cattle *rise* through the 2022 drought. National camels rebound +24% in one year.
- **`market_prices.parquet` market→county tags are wrong** [V]: market "Baringo" is tagged Isiolo (Isiolo South) and market "Samburu" is tagged Kiambu (Limuru). This affects the §5.3 terms-of-trade chart.
- **Builder bug** [V]: line 285 `paste(..., collapse=" ")` leaks one species' notes into goats and sheep.

## 2. Parameter evidence (consolidated)

| Item | Current | KNBS reviewer | County reviewer | Trader reviewer |
|---|---|---|---|---|
| Maize KES/t | 35,471 | 30,027 (ES2022 T7.4) | — | 29,000 (NCPB 2,500–2,700/90 kg) |
| Coffee KES/t clean | 85,683 | 658,649 (ES T7.4) | — | ~400,000 (net farmer; Directorate 472/kg) |
| Tea KES/kg leaf | 34.71 | 55.58 (made-tea value per kg leaf) | — | 42.45 (KTDA FY20/21 + FY21/22 mean) |
| Green grams KES/t | 102,200 (wholesale) | — | — | 65,000 farm gate |
| Sunflower KES/t | 36,780 | — | — | 40,000 (Bidco 2021); KNBS 429k = units error |
| Sugarcane | sugar t × cane price | cane 7.66 Mt × 3,912 | — | — |
| Cattle KES/head | 17,650 (young male, 3 arid markets) | 57,433 = meat value per slaughtered head | NDMA 2021 county (Marsabit ~21,900; Turkana 12,850); dairy cow UNVERIFIED | 25,000 herd average; ×1.3–1.5 for herd structure |
| Camel KES/head | 38,560 (derived) | 127,561 meat value per head | county-specific; mature female 70–97k | 60,000 herd average |
| Sheep KES/head | 4,833 (derived) | 7,761 meat value per head | 0.85 × goat (Marsabit ~3,050) | = goat |
| Goat KES/head | 3,800 | 6,498 meat value per head | NDMA county ~3,550–3,685 | keep |
| Donkey | none | — | 8–12k (indicative) | UNVERIFIED |
| Milk KES/kg | 58.8 national | 51.0 (T6.6) or 42/L farm gate | KNBS **county** price (ASAL ~100, Kiambu 48) | cow 40 / camel 80 |
| Milk L per head of herd | 207 cattle everywhere | — | arid 59 / semi-arid 109 / highland 900; camel 186; ASAL goat 51; sheep 0 (Behnke & Muthami 2011) | — |
| Offtake | FAO slaughter/stock (cattle 8.7%, camel 4.3%) | slaughter count reconciles (1.83M vs 2.00M) | ASAL cattle 15%, highland 7.9%; camel 7.5–10% | keep the 2021 median for offtake |
| Representative price | 2021 12-month median | — | 2021 = drought trough; label it | cattle −25% Jan→Dec 2021; use 2019–21 or Jan–Jul 2021 for stock |
| FX | 109.63 (FAO) | 109.65 (ES T6.18) | — | — |
| Sub-county weights | GLW4 + goat/cattle proxies | — | KPHC 2019 sub-county counts (Laisamis cattle 25% vs model 7.5%) | — |

## 3. Central disagreement

**Livestock price basis.** The KNBS figures are meat value ÷ slaughtered head, which includes butcher and trader margin.
They are about 2–3× what herders receive at primary markets (NDMA/FEWS/trader). For a farm-gate VoP consistent with the
crop side, the primary-market live price is the coherent basis. The KNBS meat value serves as a reconciliation ceiling.

## 4. Decisions needed (Pete)

- D1 Livestock price basis (primary-market live price by county, or KNBS meat value per head)
- D2 Headcount base and gap fill (NAPR + KPHC fill, or a KPHC-structure redistribution)
- D3 Zone-specific milk and offtake parameters (Behnke & Muthami)
- D4 Crop price source: ES2022 T7.4 farm prices where published, method/FAO otherwise; or the method throughout
- D5 Fix the upstream KNBS extractions (U1–U4) first; they also change §1.1

## 5. Reviewer source list (as reported; spot-check before citing)

- KPHC 2019 Vol IV (T2.24): https://www.knbs.or.ke/wp-content/uploads/2023/09/2019-Kenya-population-and-Housing-Census-Volume-4-Distribution-of-Population-by-Socio-Economic-Characteristics.pdf
- Economic Survey 2022: https://www.knbs.or.ke/wp-content/uploads/2023/09/2022-Economic-Survey.pdf
- KPHC 2019 livestock by sub-county (CSV): open.africa dataset 9b94fe50-9d75-4b92-be00-6354c6e6cc88
- Behnke & Muthami 2011, IGAD LPI WP 03-11: https://cgspace.cgiar.org/items/0a642a3f-f5d3-4b44-be69-d96983bb584d
- Kuria et al. 2016 (camel prices, offtake): https://lrrd.org/lrrd28/12/kuri28229.html
- KALRO ELRP appendices (drought mortality): https://www.kalro.org/elrp/feed/contentfiles/6-0-Appendices.pdf
- Marsabit CIDP 2023–27: https://repository.kippra.or.ke/items/c8222b82-c140-45f6-8cb5-db80956213ca
- NDMA 2021 bulletins (Marsabit Mar/Jun, Turkana/Garissa/Wajir Jun): knowledgeweb.ndma.go.ke doclinks via `ndma_bulletin_index.parquet`
- KTDA bonus 2022: https://ktdateas.com/docs/Bonus_ad_2022_Final_Version.pdf
- NCPB Dec 2021: https://www.the-star.co.ke/news/2021-12-31-ncpb-gives-maize-farmers-better-prices
- Milk prices 2021: https://www.the-star.co.ke/news/2021-02-08-milk-prices-have-stabilised-at-sh37-says-munya/
- Camel prices 2021: https://www.the-star.co.ke/news/big-read/2021-09-16-breeding-the-somali-camel-to-boost-milk-production
- ACAPS Kenya drought 2022: https://www.acaps.org/sites/acaps/files/products/files/20221207_acaps_thematic_report_horn_of_africa_impact_of_drought_in_kenya_0.pdf
