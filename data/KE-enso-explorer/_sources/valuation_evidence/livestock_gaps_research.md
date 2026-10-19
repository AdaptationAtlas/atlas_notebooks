# Livestock price gaps, round 2: dairy cows and rural indigenous chicken (2021 KES)

Built 2026-10-16 for the KE-ENSO explorer valuation engine. The basis is farm gate or primary market, in 2021 KES per head.
It follows `live_prices_research.md` (2026-10-15) and closes two gaps that round left open. This note is evidence and a recommendation only.
`economic_valuation_prices.json` and every other existing file are unchanged.

Rebuild:

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P livestock_gaps_fetch.py               # network; keeps cached files unless --refresh
$P livestock_gaps_ndma_chicken_scan.py   # offline, ~4 min; negative search of the 810 cached NDMA bulletins
$P livestock_gaps_build.py               # offline; checks every quoted figure against its cached source, writes the two CSVs
```

| file | what it holds |
|---|---|
| `livestock_gaps_recommended.csv` | the recommended values, with low, high, basis, rationale and source_ids. The layout matches `live_prices_recommended.csv`. |
| `sources_livestock_gaps.csv` | the source log: 17 cached files with sha256, the NDMA bulletin folder (searched, no hit), and 10 blocked, not-found or screened-and-rejected sources |
| `livestock_gaps_build.py` | the calculation. It prints every evidence row, deflator and intermediate number quoted below. |

Reused sources were checked against their sha256 in `source_registry.csv`: KAMIS, Menjo 2024, Ngigi 2005, FAO 2022, Omondi 2022, and KNBS ES2021, ES2022 and ES2025.
The 8 new sources are cached as `cache/<source_id>.html` or `.xml`. `cache/.gitignore` covers only `*.pdf`, so these files would be committed.

## Recommended values

| species | system | 2021 KES | low | high | evidence strength |
|---|---|---|---|---|---|
| cattle | dairy, **in-milk crossbred/exotic cow** (per cow) | **60,000** | 47,000 | 92,900 | moderate: two independent signals agree, neither is a dated transaction survey |
| cattle | **dairy herd average per dairy head** (all classes) | **45,800** | 37,300 | 69,900 | moderate: inherits the cow value, robust to herd structure (45,100-47,800) |
| chicken_indigenous | **rural** kienyeji, mature bird | **760** | 560 | 1,010 | weak to moderate: 7 anchors, no rural per-bird survey for 2019-22 |
| chicken_indigenous | rural kienyeji, **flock average per bird** | **460** | 340 | 600 | weak: the flock structure is sourced, the chick and grower values are partly assumed |
| chicken_indigenous | peri-urban, mature bird (previous default) | 849 | 700 | 1,270 | moderate. The low bound is now deflated (was 527, undeflated). |
| chicken_layer | spent hen | 420 | 420 | 650 | moderate. Omondi 2016 is now deflated, which widens the high bound (was 477). |

The broiler value is unchanged at 361 (350-424). No new broiler evidence was found.

## Deflators (extracted by the script)

* **CPI Kenya** (Feb 2019 = 100, annual average): 2016 86.67 (ES2021 Table 3.23, p97), 2017-2021 from ES2022 Table 3.22, 2022-2023 from ES2025 Table 3.22.
  * Overlap gates pass: ES2021 = ES2022 for 2017-2020, and ES2022 = ES2025 for 2020-2021.
  * Factors to 2021: 2016 ×1.3307, 2019 ×1.1180, 2020 ×1.0611, 2022 ×0.9289, 2023 ×0.8627.
* **KNBS milk producer price**, KSh/L: 2020 33.2, 2021 42.0, 2022 47.2, 2023 50.8. These are used only to bracket the data year of the Menjo study.

## 1. In-milk dairy cow, and value per dairy head

### What the evidence says

1. **KAMIS has no in-milk signal.** It has no age, parity, pregnancy or lactation field.
   * Grade (1-5) is undefined on the site and does not order dairy prices. In 2021 highland dairy-breed females, the medians are Grade 1 38,750, Grade 2 35,000 and Grade 3 40,000.
   * The decisive check is sex. In 2021, highland dairy-breed **males and females have the same median, 35,000** (n = 626 and n = 528), and the same P90, 60,000.
   * So the 35,000 market median prices dairy-breed stock as young stock, culls and meat, not as productive cows. That confirms it is a floor for an in-milk cow.
   * The female distribution in 2021 is P25 25,000, P50 35,000, P75 47,000, P90 60,000. 2022 is almost identical (P75 45,000, P90 55,000).
2. **Menjo et al. 2024** (Nandi and Makueni, ADGG cooperative farms, p10, Table 4) prices an in-calf heifer at 60,000 and a bull calf at 20,000.
   * Both have SD = 0 across 294 and 174 farms. They are **constants of the KDB/KDPA/State Department of Livestock dairy P&L tool** (p5), not observed sales.
   * The data year is not stated. The tool's milk prices, 38 KSh/L in Nandi and 50 KSh/L in Makueni, bracket the KNBS national 2021 (42.0) and 2022 (47.2) producer prices.
     That is *consistent with* 2021-22. It is an inference, not a dated figure.
3. **The two are independent and agree.** The KDB-tool heifer price (60,000) equals the KAMIS 2021 P90 of dairy-breed females (60,000).
4. **Cow versus heifer.** Ngigi 2005 farm budgets, c. 2000, put the capital value per cow at 1.23× the heifer sale price in Kiambu (35,702 / 1.45 cows vs 20,000; pdf p96).
   In Nyandarua it is 1.86× (35,705 / 2.6 cows vs 7,400; p97). So pricing the cow at the in-calf-heifer value is conservative.
5. **High bound.** The Standard (FarmKenya, 2 Apr 2022, vet columnist) says "An in-calf heifer at around six months of pregnancy can fetch between Sh100,000 to Sh250,000".
   This is the commercial heifer-rearing market. Its lower end, deflated (100,000 × 0.9289 = 92,900), is used as the high bound.

### Recommendation: in-milk cow

* **Default 60,000. Low 47,000** (KAMIS P75). **High 92,900.**

### Herd average per dairy head

* **Class values:**
  * cow: 60,000;
  * in-calf heifer: 60,000;
  * yearling, unbred heifer or bull: 35,000 (the KAMIS dairy-breed median, the same for both sexes);
  * calf or weaner: 20,000 (the KDB-tool bull-calf price).
* **Herd structures:**
  * Ngigi 2005 Table 6 (SDP survey): bulls 0.23, cows 1.86, heifers 0.96, male calves 0.22, heifer calves 0.30. Cows are 52 % of the herd.
  * Menjo 2024 Table 4, Nandi and Makueni. The conditional means were converted to per-farm means by multiplying each by its N and dividing by the number of farms, which assumes non-responding farms hold zero of that class. Cows are 60 % and 53 % of the herd.
* **Result:** 45,840 (Ngigi), 47,794 (Nandi) and 45,137 (Makueni). The median is **45,800**. Low and high swap in the low and high cow value: **37,300-69,900**.
* The result barely depends on herd structure. It depends almost entirely on the cow value.

**Engine note.** If the engine values the dairy herd as heads × price, use **45,800 per dairy head**. Use 60,000 only for a count of cows.
The current dairy row (35,000) is low by about 24 % as a herd average. The 69,108 it replaced was too high.

## 2. Rural indigenous chicken

### What the evidence says

* **NDMA bulletins.** These were text-searched with `livestock_gaps_ndma_chicken_scan.py`: 810 PDFs, of which 191 mention chicken or poultry (Newcastle disease, projects). **None gives a chicken price.**
* **Rural per-bird survey.** No 2019-2022 rural survey with a per-bird price was retrievable.
  * Two were blocked: ScienceDirect (Scientific African 2023) and academia.edu (western Kenya productivity).
  * Two were screened and gave no per-bird price: the Kericho PhD thesis (2025) and Europe PMC open-access hits.
* **Anchors, converted to 2021 KES:**

| anchor | as reported | 2021 KES | role |
|---|---|---|---|
| FAO 2022, traders pay farmers, supply mainly Bomet (Oct-Dec 2020), p21 | ~800 | 849 | rural-sourced, urban chain |
| FAO Nairobi trader sale 900-1,000 × Bett 2011 primary/terminal price ratio (183/244 = 0.75) | 950 × 0.75 | 756 | constructed rural equivalent |
| Omondi 2022, Kisumu producers, spent indigenous birds, 2016 | 527 | 701 | medium-city producer |
| KALRO Naivasha, spent improved-IC hens 500 / cocks 700, *subsidised* (Star, 23 May 2022) | 600 mean | 557 | floor |
| KNA, Nakuru farmers, "sells at between sh.800 and sh.1000" (30 Apr 2019) | 900 | 1,006 | improved IC, farmer claim |
| Agcenture blog, improved kienyeji rooster 800 / hen 600 (2020; page modified 2026) | 700 | 743 | low weight |
| KNA, single farmer, hen 800 / cockerel 1,000 (27 Jul 2023) | 900 | 776 | low weight |

Peri-urban context: Omondi Thika 2016 808 → 1,075, and FAO Kiambu producers 800-1,200 → 1,061.

### Recommendation: rural mature bird

* **Default 760** (the median of the seven anchors). **Low 560** (the KALRO subsidised spent-bird price). **High 1,010** (KNA 2019 farmers).
* **Rural vs peri-urban.** Rural is 0.90× the peri-urban 849. This matches Bett's ratio of primary to secondary market price per kg (0.87).
  Bett also documents that indigenous-chicken prices rise from local to terminal markets. Use 760 for rural or ASAL zones and keep 849 for peri-urban counties.

### Flock average

* **Flock structure.** For Kenya, cock : hen : pullet : cockerel : chick = 1:4:4:3:6 (Mujyambere et al. 2022 review). That is 28 % adults, 39 % growers and 33 % chicks.
  * Cross-check: chicks plus growers are 72 % in this ratio, against 69.1 % in Machakos and Busia, Aug 2020-Jul 2021 (Ogali et al. 2022).
* **Class values:**
  * chick: 93-232, central 163 (KALRO day-old 100 and month-old 250, × CPI 2022);
  * grower: the midpoint of a month-old chick and an adult (**an assumption**);
  * adult: 760.
* **Result: 460 per bird** (340-600). That is 0.60× the adult value.
* Use it only where the bird count includes chicks, as census poultry heads do. Otherwise use 760.

**Spent layer.** FAO 2020 gives 424. Omondi 2016, now deflated, gives Thika 422 and Kisumu 649. The median is 424, rounded to **420**.

## 3. Unresolved

* **Dairy.**
  * There is no dated 2021 transaction price for an in-milk cow. The Kenya Dairy Board, KLBO and ASK show auctions, cooperatives (Githunguri, Kinangop), SNV KMDP, Heifer and Land O'Lakes, and the USDA GAIN 2024 reports produced no cached figure.
  * The Menjo data year is inferred only.
  * The Standard figure is one columnist's range.
* **Chicken.**
  * No rural (ASAL) per-bird survey exists in the cache. The anchors lean to improved or peri-urban birds, so the true local-ecotype village price may sit nearer the low bound.
  * Chick and grower values rest on KALRO's subsidised sale prices plus an interpolation.
* **Not used.** An undated FarmBiz page attributes a cockerel and hen price to KALRO; it was not cached or cited.
* **Licences.** News pages (Standard, Star, KNA) and the Agcenture blog are cached for provenance. Their reuse terms were not checked.
