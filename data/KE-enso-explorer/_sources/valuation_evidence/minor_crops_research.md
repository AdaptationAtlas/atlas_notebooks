# Minor crops: 2021 farm-gate prices and unit checks

Built 2026-10-16. All values are 2021 KES per tonne unless a row says otherwise. Every number is read by
`minor_crops_extract.py`, which anchors each regex on verbatim text in a cached page and stops if an anchor
is missing. Defaults, lows and highs are then looked up by key in `minor_crops_build.py`. No price is
typed into either script.

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P minor_crops_extract.py   # -> minor_crop_price_evidence.csv (77 rows, each with a verbatim quote)
$P minor_crops_build.py     # -> minor_crop_price_recommended.csv, sources_minor_crops.csv (with sha256)
```

## Summary

* **The AFA Yearbook 2025 covers almost everything.** It prints a 2021 national table of production and value
  for pyrethrum, coconut, cashew, macadamia, bambara nut, sesame, canola, barley and rice. For sunflower, castor
  and bixa it prints only 2023 or 2024 figures.
* **NAPR repeats AFA.** NAPR's minor-crop tables are AFA reprints ("Source: AFA-Nuts and Oil Crops Directorate").
  So the AFA value divided by AFA production is on exactly the same tonnage basis as the NAPR quantities the
  builder multiplies.
* **Most of the "KNBS implied" prices were the wrong year, not wrong units.** The builder took sesame, canola,
  cashew and macadamia from 2023 NAPR rows. Sesame and canola prices rose sharply in 2023.
* **Real KNBS errors.** Sunflower is a 10× error in NAPR 2024's value column. Castor's value column cannot be
  used. Bambara is *not* an error.

## Recommended prices

| crop | default | low | high | year | basis | status vs builder |
|---|---|---|---|---|---|---|
| Barley | 33,511 | 33,511 | 39,843 | 2021 | AFA T66 farm-gate 3,016/90 kg | replaces method 39,843 (−16 %) |
| Pyrethrum | 213,000 | 211,078 | 250,000 | 2021 | dry flowers, 213 KES/kg (AFA T16 = NAPR25 T5.6.2) | new (was no price) |
| Bambara nut | 352,688 | 352,688 | 410,000 | 2021 | AFA T39/T40 value/production | confirmed, same as builder |
| Sesame | 75,923 | 73,005 | 100,000 | 2021 | AFA T41 216 mn / 2,845 t | +4 % vs FAO 73,005; KNBS 148,676 is 2023 |
| Canola | 47,814 | 43,199 | 55,571 | 2021 | AFA T42 690 mn / 14,431 t | replaces method 43,199; KNBS 82,935 is 2023 |
| Sunflower | 40,000 | 36,892 | 49,498 | 2021 | Bidco contract, Apr 2021 | pin confirmed |
| Cashew nut | 50,143 | 50,006 | 65,000 | 2021 | AFA T30/T31 raw nuts | = builder (that was 2023, coincidentally equal) |
| Macadamia | 65,464 | 58,000 | 98,000 | 2021 | AFA T33/T34 nuts in shell | replaces 2023 59,995 (+9 %) |
| Bixa | 45,000 | 45,000 | 70,000 | 2024 | news, KES 45–70/kg seed | new, low confidence, no county tonnage |
| Castor | 35,000 | 30,000 | 40,000 | 2024 | AFA text, "KES 30–40" | new, low confidence |
| Coconut | 63,833 | 45,795 | 84,935 | 2021 | AFA T27/T28 5,525 mn / 86,554 t | replaces method 74,387 (= KNBS implied) |
| Rice paddy | 49,620 | 49,620 | 59,839 | 2021 | AFA T68 farm-gate 2,481/50 kg | builder 57,104 confirmed as printed; see below |

How low and high were set: they come from the nearest independent figure on the same basis. That is an
adjacent-year AFA value, FAOSTAT PP, the hazards method, or an AFA 2023–24 farm-gate narrative. Where a bound is
a 2023 or 2024 nominal figure, the CSV rationale says so.

## Unit findings, by crop

* **Barley.**
  * NAPR 2024 T3.12 gives 33,038 t for 2021. AFA T66 gives 33,117 MT, and AFA T67's county sum is 33,038. All
    are grain tonnes.
  * AFA's value / MT (1.11 bn / 33,117 = 33,518) reproduces the bag price.
  * No dated EABL or KBL 2021 contract price was found.
* **Pyrethrum.**
  * NAPR 2025's county tonnage (500.564 t) is AFA T15's *kg of dry flowers* ÷ 1000, so the price must be per kg
    dry flowers.
  * KNBS SA T7.6 "pyrethrum extract" (25,000,000 KES/t) is refined extract (AFA T18, KES 25,000/kg). **Never apply
    it to flower tonnage.**
* **Bambara nut.** Not a units error.
  * The NAPR 2024 T5.5 header reads "Production (Tonnes) | Value (KSh Million)": 164.0 mn / 465 t.
  * AFA prints the same figures.
  * The implied price is 339k–405k/t in every year from 2020 to 2024. AFA states a 2024 farm-gate price of KES
    395–410/kg (market 450–500).
  * The price is 3.2× groundnut, and no market series exists to test it. The value is confirmed as published,
    but its plausibility rests on AFA alone.
* **Sesame and canola.**
  * NAPR 2025 T6.6 and T6.7 tonnes equal AFA's.
  * Both crops had 2023 price jumps: sesame 75.9k → 148.7k, canola 47.8k → 82.9k. The builder's KNBS-implied
    prices were 2023 values.
* **Sunflower.** KNBS 429,369 is a typo in NAPR 2024.
  * The 2023 table's "Value (Ksh Million)" column totals 4,658, while the text on the same page says "valued at
    KSh 466.0 million".
  * At county level, Homa Bay is 768 in NAPR against 76.8 in AFA T43.
  * NAPR 2025 T6.8 corrects 2023 to 490.7 mn / 10,745.7 t = 45,665.
  * The parquet `knbs_napr_county_production` still carries the NAPR 2024 2023 value. Its cross-edition rebase
    did not apply here.
  * AFA's 2023 farm-gate price is KES 35/kg. Both points support the 40,000 pin.
* **Cashew and macadamia.** AFA's value / MT matches its own farm-gate narrative:
  * cashew 2024: 61.5k/t against KES 60–65/kg for raw nuts;
  * macadamia 2023: 60.0k/t against KES 58/kg nuts in shell.

  So value / production is a farm-gate price on the nut-in-shell / raw-nut basis that NAPR uses.
* **Coconut.**
  * NAPR 2024 T5.2 reprints AFA's "Quantity(MT)", and its text says "quantity of nuts produced … 71.7 thousand
    tonnes". The basis is MT as printed, and 63,833 is exact for that tonnage.
  * **Per-nut check fails.** AFA's 2023 farm-gate price is KES 18/piece. At that price, the 2023 value / MT
    implies 0.157 kg per nut.
  * Either AFA's MT column is not a true whole-nut weight, or its value is not nuts × farm-gate price.
  * Use 63,833 only with the AFA/NAPR quantities. Never pair it with FAO tonnage, and never build a price from
    KES/nut × a nut weight.
* **Castor.** Unusable in NAPR.
  * NAPR 2024 T5.9 (2023) gives 501.7 t with "Value (Ksh Million)" 84,006. As printed that is impossible.
    Read as KSh '000 it gives 167 KES/kg, which is 4–5× AFA's price.
  * Tonnage also conflicts between editions: AFA 2024 T44 gives 12,573 t, against NAPR 2023's 501.7 t.
* **Bixa.** NAPR has county *area* only. Seed quantities are national and start in 2022. A price cannot be
  applied at county level until a quantity is built.
* **Rice.**
  * AFA T68's MT row equals the 90-kg bags × 0.09 (2,009,889 → 180,890). Value / MT is 49,643, which equals the
    2,481/50 kg farm-gate price.
  * **The builder's 57,104 is confirmed as printed** in SA2025 T7.6 "Rice paddy". SA2022–24 printed 59,839 for
    2021.
  * Its source line is "Marketing Boards, Millers and Ginneries", so it is a formal-channel buying price. For
    maize, the equivalent ES price was set as the high and AFA farm-gate as the default.
  * **Recommendation: default 49,620, high 59,839.** That is −13 % against the builder. Keeping 57,104 is
    defensible only as a "formal-channel" basis.
  * KNTC's KES 85/kg (directive of Feb 2020) was a support price, not a market average.
  * Caveats:
    * AFA does not label the product "paddy" explicitly.
    * AFA T69's county sum for 2021 (198,256 t) is 9.6 % above its T68 national total (180,890 t).

## Unresolved

* A coconut nut-weight source could not be fetched: APCC returned DNS failure, and USDA AH-697 returned a
  challenge page. The AFA tonnage basis is therefore unexplained.
* No official 2021 price exists for bixa or castor. There is also no EABL/KBL 2021 barley contract price.
* Bambara's high price has no independent market check.
* The castor tonnage conflict (NAPR 2023 at 502 t vs AFA 2024 at 12,573 t) is unexplained.
* The rice "paddy" basis in AFA T68 is inferred, not stated.
