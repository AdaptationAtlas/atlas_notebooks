# Dairy cattle values, round 2 (2021 KES per head)

Built 2026-10-16 for the KE-ENSO explorer valuation engine. It follows `livestock_gaps_research.md`, which found no dated 2021 transaction price for an in-milk cow.
This note is evidence and a recommendation only. No existing file was changed.

Rebuild:

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P dairy_round2_fetch.py     # network; caches new sources to cache/<source_id>.<ext>, keeps existing files; falls back to Wayback id_ copies
$P dairy_round2_build.py     # offline; checks every quote verbatim in its cached source, re-checks sha256 of reused sources, writes the CSVs
$P dairy_round2_kamis.py     # offline; prints the full KAMIS tables quoted in section 3
```

| file | what it holds |
|---|---|
| `dairy_round2_recommended.csv` | 6 recommended values (same columns as `livestock_gaps_recommended.csv`) |
| `dairy_round2_evidence.csv` | 37 rows: every price observation with date, county, class, tier, basis, nominal value, deflator, 2021 value, source, page, verbatim quote, and use (central, bound, context or rejected) |
| `sources_dairy_round2.csv` | 97 rows: 67 cached files with sha256 (including 4 duplicate copies), 7 reused sources, 12 not-found or blocked targets, and 11 search-target log rows |
| `dairy_round2_fetch.py`, `dairy_round2_fetch_extra.json` | the fetch list. `cache/dairy_round2_fetch_log.tsv` records the HTTP status and whether each file came live or from the Wayback Machine. |
| `dairy_round2_text.py` | text extraction (fitz for PDF, tag-stripping for HTML) and the verbatim quote check |
| `dairy_round2_kamis.py`, `dairy_round2_build.py` | the calculations |

Deflator: KNBS CPI (Feb 2019 = 100), extracted exactly as in `livestock_gaps_build.py`, with the same overlap gates.
The factors to 2021 are: 2017 ×1.2323, 2018 ×1.1771, 2019 ×1.1180, 2020 ×1.0611, 2022 ×0.9289, 2023 ×0.8627, 2024 ×0.8256.
A fiscal year (July-June) uses the mean of its two calendar-year factors. No 2025 CPI is cached, so 2025 figures stay nominal.

## Recommended values

| item | 2021 KES | low | high | evidence strength | previous round |
|---|---|---|---|---|---|
| **(a) in-milk crossbred/exotic cow**, national smallholder mix | **84,600** | 55,700 | 94,800 | moderate for the two price tiers; weak for the mix weight | 60,000 (47,000-92,900) |
| **(b) in-calf heifer** | **84,600** | 55,700 | 94,800 | moderate | (priced equal to the cow) |
| **(c) dairy herd average per dairy head**, all classes | **53,200** | 40,400 | 67,800 | moderate: the herd structure is official, the young-stock values are market proxies | 45,800 (37,300-69,900) |
| **offtake (sale) price**, dairy-breed cattle, primary market | **34,500** | 23,200 | 45,000 | moderate: n = 3,409 KAMIS records | 35,000 (2021 median) |
| optional county override: quality-tier cow (certified or selected in-calf animal) | 145,200 | 100,000 | 167,700 | moderate to strong: 6 dated transactions, 4 of them official | - |
| optional county override: local-tier cow (ward-scheme crossbred) | 55,700 | 43,100 | 60,000 | moderate | - |

**Engine note.** Use 53,200 when the engine multiplies dairy heads by a price. Use 84,600 only for a count of cows. Use 34,500 for the value of animals sold (offtake).
The herd figure is much less sensitive than the cow figure. Across six herd structures it moves only from 52,700 to 62,000.

## 1. What is new: dated, independent prices for productive dairy females

The previous round had one undated tool constant (KDB, 60,000) and market percentiles. This round found **nine dated 2019-2023 observations** used in the tiers.
Five are official (county governments and the Auditor-General).

### Quality tier: certified or selected in-calf animals

| date | county | what | nominal per head | 2021 KES | source |
|---|---|---|---|---|---|
| 29 Mar 2021 | Busia | 26 in-calf heifers "worth Sh2.6 million" (Ward Development Fund) | 100,000 | 100,000 | KNA |
| 12 Apr 2021 | Kisumu | 45 dairy cows for Ksh 6.75M ("one of the distributed Friesian cows has already calved") | 150,000 | 150,000 | County Government of Kisumu |
| FY2019/20 | Siaya | Kshs 2,448,000 for "19 dairy cows in calf" (Auditor-General, Vol. I, pdf p381) | 128,842 | 140,378 | OAG |
| FY2021/22 (10 May 2022) | Migori | 139 in-calf dairy heifers, "over Sh.24 million" | ≥172,662 | 166,522 | KNA |
| 15 Oct 2022 | Nyeri | a broker buying heifers from farmers: "go for between Sh120,000 and Sh150,000" | 135,000 | 125,399 | Daily Nation |
| 27 Nov 2019 | Embu | a breeder sold heifers "at Sh150,000 each" | 150,000 | 167,696 | The Standard |

**Median 145,189** (range 100,000-167,696).

* County procurement prices include delivery, veterinary certification and confirmed pregnancy. That makes them replacement cost at the top of the market, not the price of an average cow.

### Local tier: ward schemes buying locally, and the market upper tail

| date | county | what | nominal | 2021 KES |
|---|---|---|---|---|
| 18 Mar 2019 | Elgeyo Marakwet | 261 heifers, "worth Ksh13 million" | 49,808 | 55,684 |
| 1 Jun 2019 | Embu (Kirimari ward) | 18 Friesian cows "acquired at between Sh40,000 and Sh50,000" | 45,000 | 50,309 |
| 9 Nov 2023 | Elgeyo Marakwet | 120 dairy cows, "Sh6 million towards the purchase" | 50,000 | 43,133 |
| (c. 2021-22) | Nandi, Makueni | KDB/KDPA P&L tool in-calf heifer (reused) | 60,000 | 60,000 |
| 2021 | all KAMIS counties | KAMIS dairy-breed female P90 | 60,000 | 60,000 |

**Median 55,684.**

* Corroborating but not used: the Elgeyo Marakwet CIDP 2018-22 budgets 200 heifers at 10,000,000 (50,000 each). North Uyoma, Siaya, paid 190 heifers for Sh10 million in March 2025 (52,632, nominal).

The two tiers are real and both are dated. In the same county and year, Embu (2019) bought Friesian cows at 40,000-50,000 while a local breeder sold heifers at 150,000.

### Why the cow value is a mix, and how the mix is set

* **The formula.** Cow = *w* × quality tier + (1 − *w*) × local tier.
* ***w* = 0.323.** This is the intensive (zero-grazing) share of national dairy cows in the State Department for Livestock Tier 2 GHG inventory for 2021 (Table 6, pdf p14): 634,221 of 1,961,290 cows.
* **This weight is an assumption.** It treats the share of quality-grade cows as equal to the zero-grazing share. No source measures the grade mix of the national herd. Embu shows that both tiers coexist inside a zero-grazing county.
* **Result.** The weight gives 84,627, which rounds to **84,600**.
* **Bounds.**
  * The low bound, 55,700, assumes no quality-grade cows.
  * The high bound, 94,800, is the weight applied to the maximum of each tier.
  * Valuing all cows at the quality tier (145,200) is the outer bound. It is not a plausible herd average.
* **In-calf heifer.** It takes the same value. Four of the six quality-tier observations are in-calf animals.
  * A Kiambu breeder (KNA, Jul 2024) quotes 150,000 for a cow 6+ months pregnant and 120,000 for one that is not.
  * Ngigi 2005 budgets value cows above heifers.
  * So cow = in-calf heifer is a compromise between those two signals, not a measured equality.

### Rejected or context only (all in the evidence CSV with reasons)

* **Kilifi FY2018/19.** The Auditor-General reports Kshs.18,774,460 for 81 in-calf heifers *and* 4,999 semen straws. The heifer cost cannot be separated, so 231,783 per heifer is an upper bound only.
* **Kisumu 17 Feb 2022.** The release says "38 cows ... at a cost of 16M". Read per batch, that is 421,053 per cow, which is implausible. Read as the fiscal-year total across all 105 cows, it is 152,381. The referent is ambiguous, so it is not used.
* **Migori.** Two figures are inconsistent with the county's own FY2021/22 price of 172,662:
  * "800 grade dairy cattle ... more than Sh16 million" is a cumulative, cost-shared total (20,000 each);
  * "84 high-breed cats ... over Sh97 million" (2024) gives 1.15 million each, probably a typo.
* **Kisumu May 2017.** 136,900 per cow (county records, Citizen 2019). It is outside the window but consistent with the quality tier, at 168,700 in 2021 KES.
* **Insurance.** Only illustrative values were found:
  * Business Daily (Sep 2025): "A high-yielding dairy cow valued at say Sh150,000";
  * The Standard (Jan 2026): "If the value of an animal is Sh200, 000".
  * The IRA 2024 total dairy cover of Sh2.73 billion has no head count, so no sum insured per cow can be derived.
* **Credit.** Juhudi Kilimo's 2013 loan ceiling was KSh 65,000 for a dairy cow. It is outside the window and not deflated.
* **Elite herd.** A show-winning Machakos farmer (We Effect, May 2021) gives 100,000-180,000 for mature Friesian cows. That herd is not representative.
* **Pastoral.** A Kitengela heifer at 60,000-80,000 (KNA, Nov 2023) and an IBLI slide's "cow ... around KES 75,000" (Mar 2024) are pastoral, not dairy.

## 2. Herd structure

| structure | cows | heifers | adult males | growing males | calves | herd average |
|---|---|---|---|---|---|---|
| **Tier 2 inventory 2021, national (used)** | 0.391 | 0.222 | 0.053 | 0.099 | 0.235 | **53,174** |
| Tier 2 2021, intensive | 0.410 | 0.184 | 0.061 | 0.107 | 0.238 | 53,760 |
| Tier 2 2021, semi-intensive | 0.384 | 0.240 | 0.047 | 0.096 | 0.233 | 52,986 |
| Tier 2 2021, extensive | 0.378 | 0.236 | 0.056 | 0.096 | 0.234 | 52,719 |
| Wanjala & Njehia 2014, western Kenya (survey Jul-Oct 2013, 995 animals) | 0.483 | 0.170 | 0.026 | 0.049 | 0.271 | 56,653 |
| Ngigi 2005, SDP (c. 2000) | 0.521 | 0.269 | 0.064 | 0 | 0.146 | 61,985 |

* **About the Tier 2 inventory.**
  * The State Department for Livestock report is titled "Inventory of GHG emissions from dairy cattle in Kenya 1995-2021" and is dated October 2020.
  * It states: "From 2018 to 2021, herd structure was estimated using linear extrapolation of the trend from 2015-2017".
  * Its 2021 head counts sum to 5,017,992; Table 4 prints 5,017,991.
  * Heifers pregnant = 0.2 in every system (Table 12).
* **Cross-check.** The ILRI herd-health baseline (2024) gives lactating shares of 32.5 % (Kakamega), 44.2 % (Nyandarua) and 34.2 % (Uasin Gishu). These are consistent with Tier 2 cows of 0.38-0.41 once dry cows are added.
* **Class values used.**
  * cows: 84,627;
  * heifers: 0.2 × cow + 0.8 × the KAMIS dairy-breed female median (35,000), which is the market young-stock price;
  * adult males: the KAMIS dairy-breed male P75 (45,000). The castrate median is 45,258.
  * growing males: the KAMIS male median (30,653);
  * calves: the KDB-tool bull calf (20,000).
* **Bounds.** Low and high swap in the cow low and high and take the minimum and maximum across all six structures: **40,400-67,800**.

## 3. KAMIS re-analysis: what it can and cannot say

The data are 3,409 de-duplicated dairy-breed records (Friesian, Ayrshire, Guernsey, Jersey and Exotic), May 2021-Dec 2023. Each is deflated by its own year.
The cached file has no 2019-2020 cattle rows: 2021 starts in May.

| (2021 KES, pooled 2021-23) | n | P25 | P50 | P75 | P90 | P99 |
|---|---|---|---|---|---|---|
| females | 1,689 | 25,080 | 35,000 | 45,721 | 55,000 | 73,907 |
| males | 1,670 | 19,881 | 30,653 | 45,000 | 60,000 | 80,000 |
| castrates | 50 | 38,205 | 45,258 | 49,000 | 54,000 | 55,000 |

**What it can say.**

1. **Price level of dairy-breed animals that pass through primary markets.** This is the right basis for offtake: median 34,500.
2. **Breed premium.** Dairy-breed females sell at a median 1.55× Zebu females in the same county and year (16 county-years, range 0.97-2.19).
3. **Stability.** Monthly female medians stay within 30,000-45,000 throughout 2021-23, except one 6-record month (Sep 2023, 20,273). There is no seasonal or drought-year signal large enough to matter at this resolution.
4. **Grade.** Grade does not order prices (Grade 1 median 32,511, Grade 2 38,820, Grade 3 35,000), so it cannot isolate better animals.
5. **Highest-priced counties and markets.** Machakos (Masii, median 46,444, n = 203), Bungoma (Kimilili, 49,586) and Nandi (Serem, 45,000).

**What it cannot say.**

1. **It cannot isolate in-milk cows.** There is no age, parity, pregnancy or lactation field.
   * The female upper tail is not heavier than the male tail. P90 is 55,000-60,000 for females and 60,000-70,000 for males.
   * Only 1.1 % (2021), 0.2 % (2022) and 2.3 % (2023) of female records reach 80,000. Just 5 dairy-breed records in three years reach 100,000.
   * The quality tier (100,000-170,000) is essentially absent. Productive cows change hands farm to farm, through brokers or through county procurement, not at primary markets.
2. **It barely covers the core zero-grazing counties.**
   * Kiambu and Nyandarua have no dairy-breed records. Nyeri has 39 and Murang'a 68, and Murang'a's female median is low.
   * The largest samples are Kisii, Trans-Nzoia, Nandi, Kakamega and Machakos.
3. **Its upper percentiles are a floor.** They bound the local tier from above and cannot price a good cow.

## 4. What remains unverifiable

* **The grade mix of the national dairy herd.** That is, the share of cows at quality-tier value. It drives the cow figure: 55,700 with no quality share, 84,600 at *w* = 0.32.
  The Tier 2 zero-grazing share is a proxy, not a measurement.
* **No 2019-2023 household survey with a per-animal dairy cow or heifer value was found.** This covers CGSpace (discovery API), KU, Kabianga, Tegemeo, IFAD SDCP microdata (counts only) and ILRI reports.
  The KDB/Tegemeo cost-of-milk reports (2021, 2024) are not public.
* **No per-cow sum insured.** All insurance figures found are illustrations or aggregates without head counts.
* **No priced county scheme was found for Nyandarua, Nyeri, Kiambu, Bomet, Nandi, Kericho, Uasin Gishu or Meru.** Their pages describe distributions without costs.
  The Auditor-General volumes for 2020/21 and 2022/23 (Vol. I) have no heifer entries.
* **County procurement versus farm-gate.** Procurement includes supplier margin and delivery. The single farm-gate quality observation (the Nyeri broker, 125,399) sits slightly below the procurement median.
* **Pregnant versus open.** The price of a pregnant animal relative to an open one rests on one breeder quote (0.80).
* **Data-quality caveats.**
  * 23 of the 67 cached files came from Wayback Machine copies (flagged in the source log), mainly because kenyanews.go.ke timed out.
  * The Standard (Embu 2019) is paywalled after the lead paragraph; the quoted figure is in the free lead.
  * Licences of news pages were not checked. The ILRI herd-health report is CC BY 4.0.
  * The OAG PDFs are covered by `cache/.gitignore` (`*.pdf`).

## 5. Search log (summary; full rows in `sources_dairy_round2.csv`, `search_01`-`search_11`)

* **County schemes and tenders.**
  * 18 counties were searched, through KNA, county sites and news.
  * Priced hits: Busia, Kisumu, Siaya, Migori, Elgeyo Marakwet and Embu.
  * The Kisumu 2021 tender (CGK/IDEAS/LVST/2021/011) was found, but no award price.
  * The Vihiga project page is dead.
* **Auditor-General.** County Executives Vol. I for 2018/19, 2019/20, 2020/21 and 2022/23 were cached and text-searched. There are two hits: Kilifi and Siaya.
* **Insurance.** Searches covered KLIP, APA, UAP, Jubilee, CIC, ACRE, IRA and AKI. Only illustrative values were found.
* **Credit.** Searches covered Juhudi Kilimo, Equity, KCB and KWFT. Only a 2013 loan ceiling was found; a KWFT "120,000 per cow" claim was not found in any retrievable source.
* **Academic.** Searches covered Bebe, Lukuyu, Kibiego, Odero-Waitituh, Migose, Omore, Baltenweck and Staal, CGSpace, and the university repositories.
  * Herd structure was found (Wanjala & Njehia 2014; ILRI 2024).
  * No dated animal prices were found.
* **Programmes.** SNV KMDP (2 reports), Land O'Lakes KDDP, Heifer EADD, TechnoServe, Send a Cow, IFAD SDCP and DGEA: no animal prices.
* **ASK shows, KLBO and breed societies.** No dated 2019-2023 auction price.
* **News.** Three dated farm-gate or breeder prices: Nation (Oct 2022), The Standard (Nov 2019) and KNA (Jul 2024).
