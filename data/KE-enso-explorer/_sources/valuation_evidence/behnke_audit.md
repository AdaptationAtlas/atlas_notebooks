# Behnke & Muthami (2011) coefficient audit (KE-ENSO explorer valuation engine)

Prepared 2026-10-15. This audit follows `goat_milk_evidence.md`. For each Behnke coefficient used in
`_sources/build_valuation_matrix.R`, it works through three steps:

1. Read the primary source Behnke cites and recompute his number from it.
2. Set it against independent Kenya evidence.
3. Give a verdict.

Companion files:

- `behnke_audit.csv`: one row per coefficient, with a verbatim quote and page.
- `behnke_audit_numbers.csv`: 112 intermediate numbers, each with its source, page and quote.
- `sources_behnke_audit.csv`: the provenance ledger, with sha256 and access status.

Every figure below is produced by `build_behnke_audit.py` from cached files. The script fails if a pattern no longer
matches, and it asserts that "7.9" is absent from Bebe 2008. Rebuild with:

```bash
/Users/pstewarda/miniforge3/bin/python build_behnke_audit.py
```

Units are litres per head of the whole herd per year, milk taken for people, unless stated otherwise. Where a source gives
kg, it is converted at 1.03 kg/L, which is an assumption.

## Headline

- **There is no new 10× error.** The three cattle-milk coefficients can be rebuilt from their primary sources to
  within 1 %. Two need caveats:
  - The highland figure rests on a mislabelled unit, though its arithmetic is right.
  - The arid figure is a per-TLU figure across all species, not a per-cattle figure.
- **New errors found:**
  1. **Camel offtake 1.7 %.** Behnke's sentence does not add up. "0.9 million head of offtake … or 1.7 %" implies
     52.9 M camels. The primary (Agriconsortium 2003) is not online. *The engine does not use 1.7 %*: it uses McCabe's
     5.1–7.5 % midpoint (6.3 %).
  2. **Highland net offtake 7.9 % cannot be traced.** The string "7.9" does not appear anywhere in the paper Behnke
     cites for it (Bebe, LRRD 20(2) 2008).
  3. **Annex II, Kiambu zero-grazing yield.** Behnke prints 2,515 L/cow. Ngigi's Table 18 prints 2,214.97. This row is
     not used in any coefficient.
  4. **Annex II, Taita Taveta lactating ratio.** Behnke uses 0.66. Rege's breeding efficiency is 49.15 %. The other
     three sites match Rege exactly. The effect on the semi-arid mean is about 4 %.
  5. **Annex II, Ngigi row.** Behnke labels "8.83 litres/day" as yield per cow. In Ngigi it is milk harvested per
     *household* per day. 1,733 L/cow appears nowhere in Ngigi; Behnke derived it.
- **2009 live prices: the indexing is the larger risk, not the coefficient.** The source is the MoLD NLIS series and is
  not obtainable, so the prices themselves are WEAK. The engine indexes them by the KNBS beef price for highland
  counties (×2.873). The result is 2.9× the NDMA 2021 ASAL median for cattle and 3.9× for camels.

## Verdicts

| Coefficient | Behnke | Primary (as read) | Verdict | Independent Kenya evidence | Default (range) |
|---|---|---|---|---|---|
| Cattle milk, highland dairy | 900 | Ngigi 2005 T6: 8.83 L/hh/day; 1.86 cows of 3.58 head → 900.3 (harvest), 861.5 (consumed + sold) | CONFIRMED arithmetic; unit mislabelled | Dairy Master Plan 2010 T24: 810; official 2021 milk ÷ dairy herd: 925 (all milk) or 740 (80 % dairy share) | **800** (650–950) |
| Cattle milk, semi-arid | 108.67 | Rege 2001 T8 × T9: annual extracted × mature-female share → 106.1 | CONFIRMED (minor errors) | Bekure 1991 Kajiado 52; DMP zebu 50 (national); official × 20 % ÷ non-dairy: 57 | **100** (50–130) |
| Cattle milk, arid | 59 | Doss & McPeak 2005 T1: mean of 44.6 and 72.6 L **per TLU, all species** → 58.6 | CONFIRMED arithmetic; WEAK basis | Same paper, cattle-only from medians: 41 / 66; DMP zebu 50 | **55** (35–80) |
| Camel milk | 186 | Musinga 2008: **not found** | WEAK; arithmetic 0.34 × 547 checks | Behnke Annex III Kenyan mean 175; Thiakunu 2024: 18–29 % in milk, about 81–105 L/head; FAOSTAT 2021: 226; DMP 353 | **180** (100–250) |
| Cattle offtake, ASAL | 15 % | McPeak et al. 2012: **paywalled** | WEAK | Bekure net voluntary offtake 5–22 %, long-run sales 5–12 %; FAO/NAPR slaughter ÷ stock 2019–23: 7.3–14.8 % | **12 %** (7–18) |
| Cattle offtake, highland (net) | 7.9 % | Bebe 2008: **value absent** | NOT TRACEABLE | Bebe 2008 T2: female net sales 3.7–4.5 % of herd (males not reported) | **8 %** (5–12) |
| Camel offtake | 1.7 % (engine uses 6.3 %) | Agriconsortium 2003: **not found** | ERROR (internally inconsistent) | FAO/NAPR slaughter ÷ stock 2.3–5.2 %; Kuria 2016 Isiolo about 15 % (commercial) | **4 %** (2–8) |
| Goat offtake | 13.7 % | Agriconsortium: not found | WEAK | FAO/NAPR 15.2–21.0 %; Bekure net smallstock 3–16 % | **16 %** (10–20) |
| Sheep offtake | 13.2 % | Agriconsortium: not found | WEAK; independent agrees | FAO/NAPR 12.3–21.0 % (13.7 % in 2021) | **14 %** (10–18) |
| Capital value ÷ sale price | 75 % | Behnke's own assumption, no source | WEAK → independently CONFIRMED for cattle | Bekure herd-average ÷ market mean: 0.65 (mature) to 0.80 (all classes); camels 1.17 × mature-male price | **75 %** (65–85); camels keep the herd-structure ratio |
| 2009 sale prices (cattle 24,057 / goat 1,984 / sheep 1,636 / camel 38,570) | Table 2 | MoLD NLIS: **not found** | WEAK | KNBS beef 2009 156.09 KSh/kg → 154 kg carcass; camel +68 % in 2009, a drought year | Do not index for stock value (see below) |
| Goat milk, ASAL (prior audit) | 51.2 | Field 1985: 35.1 ml/day | ERROR (10×) | FAOSTAT 7.5 | 6 (3–15), already applied |

## Notes per coefficient

**Highland dairy, 900 L/head.**

- Ngigi (2005) Table 6 is SDP survey data. Mean dairy herd: 1.86 cows out of 3.58 head. Milk harvest: 8.83 L per
  household per day, of which 1.84 is consumed and 6.61 marketed.
- Behnke's 1,733 L/cow is 8.83 × 365 ÷ 1.86. It counts dry cows, so it is per cow-year, not per lactation. Multiplied
  by 52 % (= 1.86 ÷ 3.58) it gives 900.3. The arithmetic is exact, but the Annex II label ("8.83 litres/day" per cow) is
  wrong.
- "Harvest" is larger than what was consumed plus sold. The human-use figure is 861.5.
- Independent checks:
  - The Dairy Master Plan (MoLD 2010, Table 24, 2010 row): 3,403,000 dairy cattle, of which 1,531,350 are lactating, at
    1,800 L each. That is 810 L per head.
  - KNBS NAPR 2021 national milk, 4,641.9 M L, divided by the NAPR dairy herd of 5,017,991 gives 925 L per head. That
    is an upper bound, because it assigns all cattle milk to the dairy herd. FAOSTAT's 2021 "milk animals" equals the
    NAPR dairy herd exactly.
  - DMP p.74 says the dairy herd produces 80 % of milk. On that share the figure is 740.
- **Recommended default: 800 (650–950).** The engine already applies it to the NAPR dairy herd only, which is how the
  coefficient was built.

**Semi-arid, 108.67 L/head.**

- Rege et al. (2001) report "extracted" milk, which is human offtake: the "milked out" total minus the calf's share
  (p.37). Values are in kg.
- Behnke's site inputs match Rege as follows:
  - Mature-female shares (29.02 / 43.13 / 40.37 / 39.31 %) match Table 8.
  - Lactation yields (464.52 / 410.40 / 276.74 / 362.85) match Table 9.
  - Lactating-to-cow ratios equal Rege's breeding efficiency, **except Taita Taveta** (Behnke 0.66, Rege 49.15 %).
- 108.67 is mean(lactating %) × mean(yield), with the yield rounded: 28.75 % × 378.
- Rebuilding from Rege's own *annual* extracted yield (lactation × 365 ÷ calving interval) × mature-female share gives
  **106.1** (by site: 107, 125, 71, 121).
- Rege's districts are milk-oriented agro-pastoral areas. Wider evidence is lower:
  - Bekure (Kajiado, 1981–83): 36.1 % cows × 58 % calving × 257 kg = 52 L. This is Semenye's *potential* offtake.
  - DMP: zebu cattle 50 L per head nationally.
  - NAPR × 20 % ÷ non-dairy herd: 57.
- **Recommended default: 100 (50–130).** The engine also uses this coefficient for highland zebu herds. That is
  reasonable, but it sits at the top of the range.

**Arid, 59 L/head.**

- Doss & McPeak (2005, Yale EGC DP 906) is the working paper behind the AJAE 2006 article Behnke cites as "McPeak and
  Doss 2004". The AJAE version is blocked. Its Table 1 gives:
  - Chalbi: 5.21 L per household per day, 42.67 TLU.
  - Dukana: 3.71 L per household per day, 18.66 TLU.
  - That is 44.6 and 72.6 L per TLU per year; the mean is **58.6**.
- Footnote 10 confirms this is milk for human consumption.
- The figure is per TLU of all species, where 1 TLU = 1 cattle = 0.7 camels = 10 shoats. Behnke's annex itself says
  "(assumes 59 litres/yr/head of cattle)".
- Cattle supplied only 5 % (Chalbi) and 26 % (Dukana) of median household milk. A cattle-only figure from the same
  paper's medians is 41 and 66 L per head of cattle (indicative only). That brackets 59, so the number holds up, but
  its basis is weak.
- McCabe (1987), the source of the 81 L alternative, is blocked. Behnke's annex arithmetic (12.72 % × 635 = 80.8)
  checks.
- **Recommended default: 55 (35–80).**

**Camel, 186 L/head.**

- Musinga et al. (2008) could not be obtained: the ebpdn link is dead and the Wayback Machine holds only a 301
  redirect. The arithmetic (34 % × 547 = 186) checks.
- Independent evidence:
  - Thiakunu et al. (2024, 388 households) put milking camels at 29 % of the herd in Isiolo and 18 % in Marsabit
    (22 % overall). Musinga's 34 % is high.
  - Thiakunu's banded herd yields imply about 105 L per head in Isiolo and under 81 in Marsabit. These are indicative.
  - Behnke's seven Kenyan Annex III rows average 175 (117–241).
  - FAOSTAT 2021 gives 1.57 M milk animals × 657 kg ÷ 4.43 M stock = 226 L per head. Flags are not in the snapshot.
  - The DMP's 353 L rests on a camel stock of 1.13 M, about a third of the census figure.
- **Recommended default: 180 (100–250).** At 186, national camel milk is 0.82× FAOSTAT.

**Offtake.**

- *ASAL cattle, 15 %.* The primary is a paywalled book. Bekure (Kajiado) gives:
  - Net voluntary cattle offtake of 17 / 7 / 5 % (poor / medium / rich households) in a normal year at Olkarkar.
  - 11 / 22 / 15 % at Mbirikani in a drought year.
  - Long-run simulated *sales* offtake of 12 % (poor and medium) and 5 % (rich).

  FAO/NAPR national cattle slaughter ÷ stock was 14.8, 7.3, 8.8, 8.6 and 8.7 % for 2019–23. These figures include
  slaughtered imports and exclude live exports. Behnke's 15 % with 7.9 % in the highlands gives 12.8 % nationally,
  above the 2020–23 official ratio. **Recommended: 12 % (7–18).**
- *Highland net, 7.9 %.* The figure does not appear in the cited source.
  - Bebe 2008 Table 2 gives female net disposals (sales minus purchases) of 3.7, 4.5 and 3.7 % of the herd under free,
    semi-zero and zero grazing.
  - Male exits are not reported, so 7.9 % is *consistent* with the data but cannot be derived from it.
  - Bebe et al. 2003 (Livestock Production Science 82:211) may be the real source. It is paywalled.

  **Recommended: 8 % (5–12).**
- *Camels.* The 1.7 % is unusable as printed.
  - FAO/NAPR slaughter ÷ stock was 2.3–5.2 % for 2019–23. That covers domestic slaughter only; live exports are not
    counted.
  - Kuria et al. 2016 report about 15 % in commercialised Isiolo in 2014, an upper bound.
  - The engine's 6.3 % (McCabe, Turkana drought cycle) is high but inside the range.

  **Recommended: 4 % (2–8).**
- *Goats 13.7 % and sheep 13.2 %.* Agriconsortium is not online, and Behnke himself says it "does not provide evidence
  for its offtake estimates". FAO/NAPR slaughter ÷ stock for 2019–23 is 15.2–21.0 % for goats (18.7 % in 2021) and
  12.3–21.0 % for sheep (13.7 % in 2021). **Recommended: goats 16 % (10–20), sheep 14 % (10–18).**

**Capital value, 75 % of sale price.** This is Behnke's own assumption ("We have no data…", p.24).

- An independent check uses Bekure Table 7.1 (Kajiado herd structure) and Table 9.6 (Emali prices by sex and age,
  1981–84). Herd-average value divided by the mean price of all cattle traded is **0.80**. Divided by the mean price of
  mature cattle it is **0.65**.
- Both are lower bounds, because cows are priced at the cull-cow price. Behnke's NLIS price excludes immature animals,
  so the right comparator sits between the two figures, and 0.75 falls inside that range.
- For camels the herd average is 1.17 × the mature-male price (Kuria 2016 × Thiakunu 2024). The engine already
  replaces the 75 % for camels.

**2009 sale prices (Table 2).** The NLIS/MoLD series is not online, and the 2010–12 Statistical Abstracts on disk are
image-only scans. The 2009 ALRMP district bulletins on ReliefWeb are blocked (HTTP 403). The coherence checks are:

- Cattle: 24,057 ÷ the KNBS 2009 beef producer price of 156.09 KSh/kg gives a 154 kg carcass. FAO carcass weights are
  107–125 kg, so this is a terminal-market slaughter animal, not an average herd animal.
- Camel: up 68 % from 2008 to 2009, a drought year, while beef rose 1.8 %. Implausible.
- Ratios against NDMA 2021 ASAL medians:
  - Sheep to goat is 0.825 in Behnke and 0.722 in NDMA.
  - Camel to cattle is 1.60 in Behnke and 1.19 in NDMA.
- **Engine risk:** in highland counties the engine prices stock and offtake at Behnke 2009 × 2.873 (the beef index).
  That gives 69,100 KSh per head of cattle, 2.9× the NDMA 2021 ASAL median of 23,975. Part of the gap is genuine:
  highland and dairy animals are heavier, and the NLIS average excludes immature stock. But it is a large lever on the
  stock value.
- **Recommendation:** use a current observed price for highland counties, for example KAMIS or NAPR county unit
  values. If the index is kept, report it as a sensitivity case.

## National gate (invariant, not an exact figure)

The check takes:

- NAPR 2021 dairy herd × the dairy coefficient;
- plus the non-dairy herd (NAPR total minus dairy, split by KPHC 2019 zone shares) × the zone coefficient, with
  highland zebu on the semi-arid coefficient;
- compared against official 2021 cattle milk of 4,641.9 M L (NAPR, equal to FAOSTAT).

Results:

- Behnke's coefficients give 5,990 M L, **1.29×** the official figure.
- The recommended 800 / 100 / 55 give 5,375 M L, **1.16×**.

Official milk statistics probably undercount pastoral home consumption, so a ratio above 1 is expected.

**Suggested gate:** the engine's national cattle milk should lie between 0.9× and 1.3× NAPR milk for the same year, and
camel milk between 0.6× and 1.2× FAOSTAT. Behnke's 186 gives 0.82×.

## Sources not obtained

| Source | Status | Used instead |
|---|---|---|
| McPeak & Doss 2006, AJAE | blocked (publisher) | Doss & McPeak 2005, EGC DP 906 (same data) |
| McCabe 1987, Human Ecology | blocked (Springer bot wall) | Behnke annex arithmetic only |
| Musinga et al. 2008 | not_found | Thiakunu 2024, FAOSTAT, Annex III |
| McPeak, Little & Doss 2012 (book) | paywalled | Bekure 1991, FAO/NAPR |
| Bebe et al. 2003, LPS | paywalled | Bebe 2008, Table 2 |
| Agriconsortium 2003 | not_found | FAO/NAPR slaughter ratios, Kuria 2016 |
| MoLD NLIS 2009 prices | not_found | KNBS SA2013 T64, NDMA 2021 |
| ALRMP 2009 bulletins (ReliefWeb) | blocked (403) | none; no number cited |

## Suggested engine changes (not made)

1. Change the milk coefficients:
   - Highland dairy: 900 → 800.
   - Semi-arid: 108 → 100.
   - Arid: 59 → 55.
   - Camel: 186 → 180.
2. Change offtake:
   - Camel: 6.3 % → 4 %.
   - Goat: 13.7 % → 16 %.
   - ASAL cattle: 15 % → 12 %.
   - Report all of them with ranges.
3. Replace the beef-indexed Behnke 2009 price for highland stock with an observed price.
4. Add the national milk gate.
