# NDMA county bulletin prices, 2019-2021 (valuation evidence)

County-level, primary-market livestock, milk and maize prices taken from the National Drought
Management Authority (NDMA) county Drought Early Warning (DEW) bulletins. They are evidence for the
KE-ENSO explorer valuation engine, to be turned into annual summary parameters with a citation.

Built 2026-10-15. Index: `../../../ndma_bulletin_index.parquet` (scope = county, ref_year 2019-2021).

## Licence caveat: read before you use this

NDMA's licence terms are **unresolved**. KnowledgeWeb publishes no terms page or licence, and its pages carry
"© 2026. All Rights Reserved. National Drought Management Authority." (corrected 2026-10-15; see
`../ndma_licence_assessment.md` for the publication posture). A missing licence does not grant reuse (see `ndma_bulletin_index.meta.json`). Use this
extraction only as **internal evidence**: derive annual summary parameters from it and cite NDMA. Do not
redistribute the PDFs. `pdf_cache/` is a local cache only, and its `.gitignore` excludes `*.pdf`. Do not
publish the row-level table (`ndma_prices_2019_2021.csv`, which includes text snippets from the
bulletins) until the licence question is settled.

Citation: National Drought Management Authority (NDMA). *<County> Drought Early Warning Bulletin, <Month>
<Year>*. Nairobi, Kenya. The bulletin's `doc_uuid` is its URL key:
`https://knowledgeweb.ndma.go.ke/Library/doclink.aspx?document=<doc_uuid>`.

## Files

| file | what |
|---|---|
| `ndma_download.py` | Downloads the bulletins one at a time, with a 0.8 s delay and 4 retries, checks each file is a PDF, and writes `ndma_download_log.csv` |
| `ndma_extract_prices.py` | Deterministic extractor. Writes `ndma_prices_2019_2021.csv` and `ndma_parse_docstatus.csv` |
| `ndma_validate.py` | Runs the provenance check on every row, writes a 20-row sample (`ndma_validation_sample.csv`), tabulates flags, and writes the coverage table `ndma_coverage_county_year_item.csv` and `ndma_validation_provenance_fails.csv` (currently empty) |
| `ndma_miss_audit.py` | For each bulletin x item with no value, lists any sentence that names the item and prints a KES amount. Writes `ndma_miss_audit.csv` |
| `ndma_summarise.py` | Writes the county x item summary `ndma_county_price_summary.csv` |

Rerun in this order: download, extract, validate, miss_audit, summarise. Python is
`/Users/pstewarda/miniforge3/bin/python`, with PyMuPDF and duckdb.

### `ndma_prices_2019_2021.csv` (one row per bulletin x item)

The requested columns are `county, gaul1_code, ref_year, ref_month, item, value, unit, sta_value,
animal_descriptor, doc_uuid, pdf_page, raw_text_snippet`. Three columns were added:

- `value_std`: for milk this is KES/litre, with `KES/750ml` bottle prices converted by x1000/750. It is
  null for a container of unknown size. For every other item it equals `value`.
- `source_block`: `narrative` (the bulletin text) or `summary_table` (the page-1 indicator table).
- `flags`: semicolon-separated.
  - `out_of_band`: outside the plausibility band. The row is kept, and the summary excludes it.
  - `sta_out_of_band`, `sta_ratio_extreme`: the STA is outside 0.5-2x the value.
  - `range_midpoint`: the bulletin printed a range ("Ksh 60-80 per litre") and `value` is its midpoint.
  - `non_litre_unit`: a milk price per 750 ml bottle.
  - `label_says_per_month`: the table label reads "Ltr/HH/Month" but the value is per day (see below).

Items: `cattle, goat, sheep, camel` (KES/head), `milk_price` (KES/litre or KES/750ml), `maize_kg`
(KES/kg), `milk_production_l_hh_day`, `milk_consumption_l_hh_day` (litres/household/day), and `tot`
(terms of trade, kg of maize per goat sold).

## Method

1. **Download.** 810 county bulletins with ref_year 2019-2021, using the title-derived
   `ref_year`/`ref_month` and not `uploaded_date`. All 810 downloaded, with **0 failures**, and all are
   text PDFs (at least 11k characters each). No OCR was needed.
2. **Text.** PyMuPDF page text, with whitespace collapsed. Spaced thousands after a currency marker
   ("Ksh. 25, 650") are rejoined. Sentences are split on full stops, bullet glyphs (including the
   private-use Wingdings bullets) and numbered headings.
3. **Narrative parser (prices).** Each KES amount in a sentence goes to the nearest preceding item
   keyword: cattle/bull/steer, goat/buck/shoat, sheep, camel, milk, or maize (but not maize meal or
   flour). If there is no keyword, the current section heading is used. A number placed directly after
   the amount ("Ksh 4,070 for a mature goat") also counts. Each amount is then classified from the
   words between it and the previous amount, and the words right after it:
   - `zone`: highest/lowest/least, livelihood zone, sub-county, ward, a named market or place ("Faza Kshs
     13,000", "In Ewuaso ..."), "distributed as follows", "respectively" when markets or zones are
     listed. Ignored.
   - `prev`: previous/preceding/last month, "from Ksh X", "in <another month>", "same month last year".
     Ignored. Exception: "remained stable/the same ... at Ksh X" is current.
   - `delta`: "increased by Ksh 765", "a decrease of Kshs 1,755". Ignored.
   - `sta`: short-/long-term average, LTA, STA, mean, normal, usual, "past N years". Recorded as
     `sta_value`.
   - `cur`: everything else, plus "... to Ksh X", "thus/hence it traded at", "month under review", "in
     <reference month>".

   When months are listed and then matched with "respectively", each amount is mapped to its month.
   Other fixes: "between Ksh 30 to Ksh 60" is merged into a range, a year followed by "Ksh" is
   skipped, and so is chart-axis text (6 or more month abbreviations). The first `cur` amount per item
   per bulletin is the value. The first `sta` amount is `sta_value`.
4. **Summary-table parser.** Reads `Milk Production`, `Milk Consumption` and `Terms of Trade` from the
   page-1 or page-2 "Indicators Value Normal" table. The normal column becomes `sta_value` only when it
   is a single number. Ranges such as "80-120", ">63" or "≥1.8" are not used as an STA. The narrative is
   the fallback, used for 117 milk-production rows, 105 milk-consumption rows and 2 ToT rows.

## Validation

**(a) Provenance, on every row (4,765 rows).** For all 4,765 rows (100%), the snippet is found on the
cited page and the extracted number is printed in the snippet. For midpoints, both ends of the range
are in the snippet. 1,378 of 1,380 `sta_value`s are printed in the bulletin; the other 2 differ only in
number formatting. A random sample of 20 rows, with page context, is in `ndma_validation_sample.csv`.

**Semantic audit** (by reading the snippets): seven rounds of 40 random price rows. Rounds 1-6 found
misclassifications and the parser was fixed after each. The patterns fixed were: a zone price taken as
the county value, a previous-month price taken as current, a change amount ("by Ksh 765") taken as a
price, the water cost per 20 L, chart legends ("Kshs 2018 2019"), decimals dropped ("41.90" read as
41), "usual price" treated as current, and "In January and February ... respectively". **The final
round (audit7, 40 rows, after all fixes) found 40/40 correct.** Expect a residual error rate of a
few percent, so use medians and not single months.

**(b) Plausibility bands** (flagged, never dropped): cattle 5k-80k, goat 1k-12k, sheep 1k-10k, camel
15k-150k, milk 20-250 KES/l. Three price rows are out of band, and all three are typos in the source
bulletins, not parser errors:

- Kwale 2019-05 bull "Kshs 2,060"
- Lamu 2019-07 cattle "Kshs.2,300" (its LTA is 18,700)
- Turkana 2020-09 camel "KSh. 2,490"

The summary excludes them.

**(c) Coverage table:** `ndma_coverage_county_year_item.csv` (county x year x item). Totals for
2019-2021, from 810 bulletins:

| item | rows | counties |
|---|---|---|
| cattle | 707 | 23 |
| goat | 693 | 22 (none in Nyeri, which reports sheep) |
| sheep | 137 | 4 (Mandera, Marsabit, Nyeri, Samburu) |
| camel | 86 | 3 (Mandera, Wajir, Turkana) |
| milk_price | 222 | 9 (Garissa, Kajiado, Lamu, Mandera, Marsabit, Meru, Samburu, Turkana, Nyeri) |
| maize_kg | 694 | 23 |
| milk_production / consumption | 724 / 746 | 23 |
| ToT | 800 | 23 |

### Parser failure rate

- **Download and PDF failures:** 0 of 810. Every bulletin gave at least one item. `n_items=0` is 0 of
  810.
- **Bulletin x item cells with no value:**
  - cattle 103 of 810 (12.7%)
  - goat 117 (14.4%)
  - maize 116 (14.3%)
  - milk price 599 (74%)
  - sheep 673
  - camel 724

  Most of these are **structural gaps, not parser misses**. The county does not report that species or
  milk price, or reports it only in a chart, or only by livelihood zone (Turkana, Narok, Kilifi 2019-20,
  Kwale cattle). `ndma_miss_audit.py` finds a candidate sentence (item named, KES amount printed, price
  verb) in only 25 cattle, 22 goat, 11 sheep, 34 camel, 36 milk and 54 maize cells. In the samples read,
  most of these candidates are correctly declined: zone-only prices, previous-month figures, the
  camel-milk price on the "camel" item, and typos such as "Ksh 3.071". So the **upper bound on true
  parser misses is about 3% of bulletins for cattle and goat** (25/810 and 22/810), and the true rate
  is lower.
- Months with no bulletin (index gaps): Kajiado has 32 of 36 months, Marsabit 33, Isiolo 34. Kwale
  2021-06 is listed twice, and the summary averages the two values.

## Known descriptor and unit differences: read before you pool

- **Cattle.** Counties price different animals. Turkana, Garissa, Wajir, Kilifi and Nyeri report a
  **4-year-old (medium-sized) bull**. Kwale, Meru, Taita Taveta, Embu and Kajiado (mostly) report a
  **3-year-old or mature bull**. Makueni reports a 2-3 year-old animal. Isiolo, Kitui, Laikipia, Lamu,
  Mandera, Tharaka Nithi, Narok and Baringo write "average cattle price" or "medium-sized cattle" without
  naming an age class. `animal_descriptor` holds the phrase in the sentence the number came from. "average
  cattle" is the sentence wording; it is not a definition. The descriptor is only what appears in that
  sentence and can be blank where the class is stated in a heading.
- **Goat.** Kilifi and Kwale report a 3-year-old buck. Garissa, Turkana, West Pokot and Wajir report a
  2-year-old medium goat. Others report a "medium-sized" or unspecified goat. Kilifi and Kwale are
  therefore not like-for-like with the rest.
- **Milk.** Mandera and part of 2019 in Garissa report **KES per 750 ml bottle**; `value_std` converts
  these to per litre. Marsabit, Lamu, Garissa (2020-21) and Samburu often print a **range**, and
  `value` is the midpoint (flagged). Samburu reports camel milk and cow milk separately. The summary
  splits these into `milk_price` and `milk_price_camel`. Kajiado and Garissa sometimes say "farm-gate";
  others say "retail" or "market". Meru reports "at household level".
- **Milk production.** Some summary tables (Baringo, Tana River) label production "Ltr/HH/Month", but
  the narrative of the same bulletins says "per household per day", and the values (about 1-5 L) are
  daily. These rows are flagged `label_says_per_month` and kept as per day.
- **ToT** is kg of maize per goat. A few counties word it as a "cereal/goat price ratio"; the value is
  the same quantity.
- **STA/LTA.** NDMA mixes short-term averages (3-5 previous years, e.g. 2016-2020) with long-term
  averages. `sta_value` is whichever the bulletin printed, and the summary's `sta_median` pools both.

## Summary file `ndma_county_price_summary.csv`

One row per county x item. Columns:

- `median_2021`, `median_jan_jul_2021`, `median_2019_2021`, with their `n_months_*`
- `min_2019_2021` and `max_2019_2021`
- `sta_median` and `n_sta`
- `main_descriptor`
- `flag_lt6_months`: true when fewer than 6 months back the 2019-2021 median. Currently that is Kwale
  cattle (2 months) and Nyeri milk (1 month).

Out-of-band rows are excluded. Milk uses `value_std`.

There are two "ASAL" rows per item:

- **pooled county-months**: the median of all county-month values.
- **median of county medians**: counties with 6 or more months.

Neither is a national price. Both cover only the counties that report the item (NDMA covers 23 ASAL
counties only), and neither is weighted by herd or population.
