# Goat milk for human use: coefficient evidence (KE-ENSO explorer, Section 1.2)

Prepared 2026-10-15. Companion table: `goat_milk_evidence.csv` (one row per figure, with URL, page and
verification status). Units: litres per head of the **whole goat flock** per year (L/head/yr), milk
taken for people (after the kids have suckled). Where a source gives kg, it is converted at 1.03 kg/L.
That density is an assumption, not a source figure.

## Headline

**Behnke & Muthami's 51.2 L/head/yr for ASAL goats is a transcription error by a factor of ten.**
Behnke attributes it to "Field n.d." at 0.351 L/day per adult female. Field's own Table 3 gives
**35.1 ml/day**, a year-round average per adult female. Field's energy column confirms the unit:
35.1 ml × 700 kcal/kg = 24.6 kcal, which is the figure printed. Field's per-household Table 5
(590 kcal/day from 61 goats) gives the same answer a second way. Corrected, Field's own coefficient
is **5.1 L/head/yr**. That is close to the 7.5 L/head implied by FAOSTAT 2021, which is the
independent national check. It is not close to 51.2.

## Q1. Is Behnke's coefficient Kenya-specific? How was it derived?

Source: Behnke R. & Muthami D. 2011, IGAD LPI Working Paper 03-11, p.17 §2.2.3 and p.47 Annex IV.
Read from the local copy `cache/Behnke_Muthami_2011.pdf`.

- **Kenya-specific, but rests on a single study.** The ASAL figure comes from one source, "Field, C.R.
  n.d. The importance to Rendille subsistence pastoralists of sheep and goats in northern Kenya.
  UNESCO, Kenya". The paper is Field (1985), in Wilson & Bourzat (eds), *Small Ruminants in African
  Agriculture*, ILCA conference, Addis Ababa, 30 Sep–4 Oct 1985
  (https://www.fao.org/4/x5464b/x5464b12.htm). It is UNESCO-IPAL work in Western Marsabit:
  - Experimental herds of at least 100 animals per species, monitored fortnightly for smallstock
    over 1979–82, under traditional and health-programme regimes.
  - Plus 150 household surveys among Rendille, Ariaal and Samburu.
  - Flock survey: 40 % of sheep and goats are adult females.
  - Typical household: 61 goats, of which 24 are milk producers. Milk "contributes little to the
    Rendille diet".
- **Behnke's arithmetic (Annex IV):** 0.351 L/day per adult female × 365 = 128 L per adult female
  per year; × 40 % = 51.2 L/head (5,120 L per 100 head). Applied to 25,250,865 ASAL goats, this gives
  1.293 bn L, valued at 34.50 KSh/L, which is 44.6 bn KSh.
- **What Field actually reports:** Table 3 gives "Milk (ml/d)" for goats as 35.1, under both regimes.
  It is a "year round average daily yield… per adult female". The milk feeds the household energy and
  protein budgets, so it is **human offtake after suckling, averaged over the whole year**. It
  already counts does that are dry or not milked.
- **The 365-day multiplication is therefore correct only when used with Field's figure.** Using
  0.351 L/day, a lactating test-day level, with 365 days and 100 % of adult females in milk stacks
  three generous assumptions. Behnke also assumes all ASAL goats are milked.
- **Correct Field-based coefficient:** 0.0351 × 365 × 0.40 = **5.12 L/head/yr**. The cross-check
  from Table 5 is 590 kcal ÷ 700 kcal/kg = 0.843 kg/day per household; × 365 ÷ 61 goats = 5.0 kg,
  or 4.9 L.
- **Sheep:** Behnke's annex has the same slip, 0.175 L/day against Field's 17.5 ml/day. The corrected
  figure is 2.56 L/head of sheep flock per year.
- **Highland figure (footnote 1, not applied):** 60 L per lactation × 50 % adult females × 65 %
  kidding = 19.5. Behnke rounds 32.5 % to 32 %, giving 19.2. The footnote also wrongly says "5120 lit
  per 100 head"; Annex IV has 1,920. The source "Onim n.d." matches Table 5 of Semenye et al. 1992
  (https://www.fao.org/4/x5520b/x5520b1i.htm): improved dual-purpose crosses on 150 SR-CRSP project
  farms in Siaya, Kisumu and Kakamega, with 60 kg milk offtake and 65 % kidding. Indigenous East
  African goats in the same programme gave 88.9 g/day (Table 1). The 19.2 describes project dairy
  crosses, not ordinary highland goats.
- **Peacock (2008), "ASAL goats twice as productive as humid"** is used in Behnke as a plausibility
  check only. No Kenyan data sits behind it.

## Q2. Independent Kenya field evidence

All figures are converted to L per head of flock per year where possible. Full rows, with
assumptions, are in the CSV.

| Evidence | Site / system | As reported | L/head/yr |
|---|---|---|---|
| Field 1985 Table 3 | W. Marsabit, Rendille pastoral, 1979–82 | 35.1 ml/d per adult female, year-round | **5.1** |
| Field 1985 Table 5 | same, typical household of 61 goats | 590 kcal/d goat milk | **4.9** |
| Hary 2003, J Agric Sci 140:357 | Isiolo research station, simulated pastoral management, 1984–88 | 46–48 kg per doe to weaning (~60 kg to 28 wk), taken alongside kid suckling | ≤14.6 (assumes 0.8 lactations/doe/yr; upper bound) |
| Warui et al. 2008 (Tropentag) | Marsabit, Rendille/Gabra, 2006 test-day | Rendille wet season: homestead 486 ml/d (n=19), satellite 114 ml/d (n=53); Gabra 621 / 261 ml/d | not convertible (lactating does only, total milkable yield); illustrative ≤12.6 before kid share |
| Mutua 2019 MSc (SEKU) | Mwala, Machakos, semi-arid mixed farming, n=120 | 80 % of households <1 L/d, 20 % 1–2 L/d; 8 local + 3 improved goats | ~8–10 (low confidence) |
| NDMA Samburu bulletin, Jun 2021 | Samburu sentinel households | 1.6 L/HH/d, 53 % from goats | single wet-season month; not an annual figure (ceiling ~19) |
| NDMA Isiolo bulletin, Nov 2021 | Isiolo, drought | "cattle and goats produced no milk at all" | 0 in drought months |
| Coppock et al. 1982, via Wilson 1991 Table 13 (FAO APH 88, p.31) | South Turkana | goats + sheep supply 43 % (wet) / 20 % (dry) of household milk | shares only |
| Bekure et al. 1991, *Maasai Herding*, p.103 | Kajiado Maasai | "cows provide almost all of the milk… Goats may be milked by herders during the day, by poorer households and during drought… Sheep are almost never milked" | qualitative, low |
| Semenye et al. 1992 Table 5 | western Kenya dual-purpose project farms | 60 kg offtake, 65 % kidding | 18.9 (project crosses) |
| Ogola et al. 2010, LRRD 22(1) | exotic dairy goats, 108 farmers (Kwale, Nyanza, Bomet) | 323 L per lactation; 1.4 L/d consumed + 0.7 L/d sold | ~143 per head of **dairy** flock |
| Bahta et al. 2023 (IFPRI) Table 3.5, citing KNBS/MoDP/MoALFI county data, 2014 | Turkana 221,000 t; Garissa 8,000; Laikipia 2,200; Samburu 1,163; Mandera 166 | Turkana ≈ 36; others 0.04–8 kg/head | unusable: a 100× spread between counties |

What the evidence shows:

- **Every direct pastoral measurement of milk taken for people is in single digits per head of flock.**
  The highest credible pastoral bound (Hary) is a research station with all does milked.
- **Ordinary highland goats:** there is no Kenyan evidence that they are milked. The ~200,000 dairy
  goats are (Mutunga et al. 2023, AJFAND, citing Mbindyo et al. 2018), at about 300 L per lactation.
- **County statistics are internally inconsistent.** Turkana's 2014 figure on its own roughly equals
  FAO's national total, and Mandera's is about 1/1000 of it per head.
- **Sources not obtained:**
  - Coughenour et al. 1985 (Science 230:619): species milk energy for South Turkana. UNVERIFIED, not
    read.
  - Galvin's and McCabe's dietary datasets: not read.
  - Fratkin, Roth & Nathan papers: opened (Fratkin–Nathan–Roth, Cornell SAGA); no goat-milk
    quantities found.
  - KIHBS 2015/16: its livestock-output module reportedly codes "Indigenous Goat Milk" and "Exotic
    Goat Milk" in litres. UNVERIFIED; the DataFirst page returned 404. **This is the best route to a
    KNBS-owned, county-level goat-milk number.**
  - NDMA bulletins: 810 cached PDFs scanned. Only one quantifies the species share (Samburu, Jun
    2021). The rest are qualitative: "mainly goats and camels" in Samburu, Turkana and Mandera, and
    "mainly from cattle and goats" in Baringo and Taita Taveta.
- **No goat-milk figures were found in the national plans or assessments searched:** a Kenya Livestock
  Master Plan, IGAD/LSIPP, or State Department for Livestock annual reports with goat-milk quantities.
  Mark these as not found, not as nonexistent.

## Q3. The FAOSTAT Kenya goat-milk series (QCL item "Raw milk of goats", bulk file dated 2025-12-23)

- **Flags:**
  - Production: 1985–94 "I" (imputed); **1995–2013 "A" (official, i.e. reported by Kenya's livestock
    ministry)**; 2014–18 "E" (FAO estimate, round numbers 245,000–260,000 t); **2019–24 "I"**
    (imputed).
  - Yield per milk animal is almost always "E" (50–78 kg). Milk animals are "E" or "I".
- **2021:** 251,302 t (I); 4,725,120 milk animals (I); 53 kg per animal (E); goat stocks 32.57 M (A).
  That is 7.72 kg, or **7.5 L per head of flock**.
- **Structural break:** official production went from 135,945 t in 2008 to 257,729 t in 2009 while
  stocks stayed flat (28.95 M to 27.74 M). Milk animals doubled at the same time (2.28 M to 4.44 M).
  So per head of flock: 4.6 L in 2008, 9.0 L in 2009. The level after 2009 is a ministry re-basing,
  probably on the 2009 census, not measured output growth. FAO has carried it forward by imputation
  since 2019.
- **Coverage:** FAO "production" is milk taken for people (suckled milk excluded). The ministry series
  is built from county livestock-officer estimates of animals in milk × yield, so in principle it
  includes home consumption. Its method is undocumented in anything we could open, so how well it
  covers pastoral home consumption is UNVERIFIED.
- **Plausibility:** the implied 14.5 % of goats "in milk" at 53 kg each is compatible with about 40 %
  adult females, about a third of them milked in a year, and ~50 kg per lactation. FAO is an
  **upper-middle** reference for a national per-head coefficient, not a measurement.
- **Contrast:** Mutunga et al. 2023 quote 6.3 Mkg/yr for national goat milk, about 40× below FAO.
  This is almost certainly dairy-goat or marketed milk only.

## Q4. Seasonality

- Field's 35.1 ml/day is already a **year-round average**, so the annual coefficient needs no further
  seasonal adjustment.
- The seasonal pattern is not "goats mainly in the dry season" everywhere:
  - In South Turkana, smallstock supplied 43 % of household milk in the wet season and 20 % in the
    dry season.
  - Goats peak with kidding after the rains (Hary 2003: initial yields of 450–550 g/day at the onset
    of the long rains).
  - Their *share* rises when cattle or camels are moved to distant dry-season grazing, as in the
    Samburu June 2021 bulletin (53 % from goats while "cattle migrated").
  - Among the Maasai, goats matter mostly in drought and recovery (Bekure).
  - In a deep drought, goat milk also collapses (Isiolo, Nov 2021: zero).
- **For an annual valuation:** keep a single annual coefficient. For an ENSO/drought module:
  - Do **not** assume goat milk is drought-buffered.
  - Apply the same proportional drought loss as for other milk, or a larger one. Goats recover faster
    after the rains (kidding about 5 months after browse greens up; Wilson 1991 p.28).

## Q5. Recommendation

| Zone | Default (L/head of flock/yr) | Plausible range | Basis |
|---|---|---|---|
| (a) Arid | **6** | 3–15 | Field 5.1 (directly measured, arid, year-round); FAO-implied 7.5 national; Hary ≤14.6 is a station upper bound |
| (b) Semi-arid | **8** | 3–20 | More sedentary, agro-pastoral milking; Mutua ~8–10; dairy-goat projects in Machakos/Kitui/Makueni; FAO 7.5 |
| (c) Highland | **5** | 0–15 | Indigenous goats rarely milked (Behnke assumes 0). About 200k dairy goats at ~300 L per lactation, spread over ~1.9 M highland goats (KPHC 2019), give roughly 5–15; 19.2 is a project-cross ceiling |

**National reconciliation (KPHC 2019 goats by `county_zone_map.csv` zone):**

| Zone | Goats | × coefficient | Litres |
|---|---|---|---|
| Arid | 17.03 M | 6 | 102 M L |
| Semi-arid | 9.09 M | 8 | 73 M L |
| Highland | 1.90 M | 5 | 9.5 M L |
| **Total** | **28.0 M** | | **≈185 M L ≈ 190 kt** |

That is 6.6 L per head nationally: about 76 % of FAO 2021 in volume, or 88 % per head. It sits inside
FAO's envelope. Behnke's 51.2 gives about 1.34 bn L on the same goats, 5.5× FAO.

Recommended gate, stated as an invariant: the national goat-milk total implied by the zone coefficients
should lie between about 0.5× and 1.2× FAOSTAT for the same year. It should never exceed FAO by more
than that, since FAO's number already contains the 2009 re-basing.

**Sheep milk:** keep it at **zero** by default.
- Bekure: "Sheep are almost never milked" (Maasai).
- Field: 17.5 ml/day per ewe, which is 2.6 L/head/yr in the camel-dominant Rendille system, where
  milk "contributes little".
- Behnke also assumes zero.
- FAO does carry 95,722 t of sheep milk for 2021 (I), about 3.7 L per head of sheep flock. If a
  sensitivity case is wanted, use 2.5 L/head in arid counties only.

**Dashboard methods note (suggested):**
> Goat milk is valued at 6, 8 and 5 litres per goat per year in arid, semi-arid and highland counties.
> This is milk taken for people after kids have suckled, averaged over the year and across the whole
> flock. The arid rate comes from year-round milk measurements in Rendille flocks in Marsabit (Field
> 1985, 35 ml per adult female per day). It is checked against FAOSTAT's national goat-milk series,
> which implies about 7.5 litres per goat. The highland rate reflects Kenya's roughly 200,000 dairy
> goats; ordinary highland goats are rarely milked. We do not use the 51 L/goat figure in Behnke &
> Muthami (2011), because it is ten times Field's measured value. Sheep milk is not valued.

**Two further points:**
- **Price:** Behnke's 1.22× cow-milk price multiple comes from Ogola et al. 2010, which studied dairy
  goats on project farms. Samburu NDMA (Oct 2021) reports goat and cow milk retailing at the same
  60–70 KSh/L. A 1.0× multiple is the more defensible pastoral default (out of scope here; flagged).
- **Next steps for KNBS defensibility:**
  1. Tabulate KIHBS 2015/16 indigenous and exotic goat milk by county from the microdata.
  2. Read Coughenour et al. 1985 for South Turkana.
