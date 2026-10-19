# County zones, NDMA licence and milk cross-check

Built 2026-10-15 for the KE-ENSO explorer livestock valuation engine. This note covers three loose ends:

1. Which counties are arid and which are semi-arid, according to a text source.
2. Whether NDMA bulletin values can be published.
3. Whether the formula overstates cattle milk in semi-arid counties.

Every quote and number below comes from a cached source listed in `sources_zones_licence_milk.csv`, which gives the id, URL, sha256, access status and pages used.

Rebuild, from this directory:

```bash
P=/Users/pstewarda/miniforge3/bin/python
$P build_zone_map_v2.py          # -> county_zone_map_v2.csv
$P build_milk_bottom_up.py       # runs kphc2019_extract_table223_hh.py, then -> milk_bottom_up_county.csv
$P build_sources_zones_licence_milk.py   # -> sources_zones_licence_milk.csv (re-verifies every sha256)
```

All three builds are deterministic: running each one twice gave byte-identical CSVs (md5 checked). Nothing in this note was committed, and no other file was edited.

---

## 1. County zone map v2

### Sources

| source_id | what it says | type |
|---|---|---|
| `zon_ede_cpf_2015` | **Common Programme Framework for Ending Drought Emergencies** (Republic of Kenya, April 2015; NDMA is the contact). Table 17 (PDF p57, printed 46) lists "Number of counties 5: Turkana, Marsabit, Mandera, Wajir, Garissa" under ARID NORTHERN COUNTIES; "4: Isiolo, Tana River, Baringo, Samburu" under ARID INTERMEDIARY COUNTIES; and "14: West Pokot, Laikipia, Nyeri, Kajiado, Narok, Makueni, Meru, Tharaka Nithi, Embu, Kitui, Lamu, Kilifi, Kwale, Taita Taveta" under SEMI-ARID COUNTIES. The annex table on PDF p83 (printed 72), headed "ARID COUNTIES / SEMI-ARID COUNTIES", agrees for all 23 counties. PDF p138 refers to HSNP in "four arid counties" plus "five non-HSNP arid counties", which also makes 9. | **text, authoritative** |
| `zon_sp8_2012` | **Sessional Paper No. 8 of 2012**, para 2.2.4 (PDF p11). It lists the 23 ASAL counties. It gives **no** county-level arid/semi-arid split and **no** aridity %. The rainfall definition (para 2.2.1) is arid 150-550 mm and semi-arid 550-850 mm. | text |
| `SDDA_StrategicPlan_2018-22` | The SDDA map (PDF p4) shows 29 counties in three bands: arid 85-100 %, semi-arid 30-84 % and semi-arid 10-29 % aridity. It is an image with no text layer; the v1 visual reading was re-checked on a 110 dpi render. | map, visual |
| `zon_ndma_about` | ndma.go.ke says only "28 arid and semi-arid districts (now 23 counties)". There is no list. | text |
| `zon_ndma_nat_2021-06` | The national DEW bulletin covers "23 arid and semi-arid counties" (Annex 2.0). It has no arid/semi-arid split. | text |

Three other sources were blocked and are not relied on: asals.go.ke FAQs, an AgEcon 1996 district-ASAL table, and the ASAL 2019 concept note.

### Authoritative text list (EDE CPF 2015)

* **Arid (9):** Turkana, Marsabit, Mandera, Wajir, Garissa, Isiolo, Tana River, **Baringo**, Samburu.
* **Semi-arid (14):** West Pokot, Laikipia, Nyeri, Kajiado, Narok, Makueni, Meru, Tharaka Nithi, Embu, Kitui, Lamu,
  Kilifi, Kwale, Taita Taveta.

This answers the brief's question. The 9-arid list **includes Baringo**. Tana River and Samburu are arid in every source. No text source with **10** arid counties was found.

One caveat: EDE says its three categories are "determined by the profile of their infrastructure coverage". So "arid intermediary" is an infrastructure grouping as much as a climatic one.

### `county_zone_map_v2.csv`

The file has 47 rows. Columns: `county`, `gaul1_code`, `zone`, `aridity_percent_if_given`, `source_id`, `page` and `verbatim`, plus `basis`, `in_sp8_2012_asal_list`, `sdda_map_band`, `zone_v1`, `zone_model_recommended` and `disagreement`.

* **How `zone` is assigned:**
  * For the 23 NDMA counties, `zone` comes from the EDE text.
  * For the 6 counties that only the SDDA map adds (Machakos, Elgeyo Marakwet, Nakuru, Kiambu, Homa Bay, Migori), it comes from the SDDA legend. The legend calls both the 30-84 % and the 10-29 % bands "Semi-Arid Counties".
  * The other 18 counties are non-ASAL.
  * Counts: 9 arid, 20 semi-arid, 18 non-ASAL.
* **`aridity_percent_if_given`** is the SDDA legend band. That is the only aridity % found in any source. No text source gives a county aridity percentage.

### Disagreements

| county | v1 | EDE text | SDDA map | resolution |
|---|---|---|---|---|
| **Baringo** | semi-arid | **arid** (arid intermediary) | 30-84 % | Policy class is **arid**. Keep the **semi-arid livestock coefficients**: see section 3, where the bottom-up estimate matches the formula's non-dairy and goat milk at 108 L/head (ratio 1.08). Switching to the arid 58 L/head would cut Baringo's non-dairy cattle milk by about 21 M L. |
| Migori | semi-arid (Behnke district match) | not listed | 10-29 % | Recommend **highland**: the county is less than 30 % semi-arid and is not an NDMA county. Non-dairy cattle milk does not change, because highland non-dairy cattle already use 108. Offtake and goat-milk rules do change. |
| Elgeyo Marakwet, Homa Bay, Kiambu, Nakuru | highland | not listed | 10-29 % | Keep **highland** and treat them as mixed. These are SDDA additions to the 23-county ASAL list in SP8 and EDE. |
| Machakos | semi-arid | not listed | 30-84 % | Keep semi-arid. This is an SDDA addition, not in SP8 or EDE. |
| Lamu, Narok, Nyeri | semi-arid | semi-arid | 10-29 % | Keep **semi-arid**, as the text says, and flag them as mixed. |

**Recommended model zones:** 8 arid, 16 semi-arid (counting Baringo, whose policy class stays arid) and 23 highland. Relative to v1, the only coefficient-relevant change is Migori moving to highland.

### Within-county mixing: recommendation

**Use sub-county shares, weighted by cattle head and not by land area.** Apply them only to the arid/non-arid split.

* In the formula, semi-arid and highland **non-dairy** cattle both use 108 L/head. So zone mixing changes cattle milk only where part of a county is **arid** (58 L/head), and through the dairy allocation. It also changes offtake and goat milk, because those use ASAL/highland rules.
* The SDDA % is an area share and is only given as a band. Area overweights empty rangeland, while milk scales per head.
* **Method.** Overlay an aridity index on the 2019 census sub-county polygons, which are already cached in `cache_kphc/geo3_ke2019`. The proposed aridity index is CGIAR-CSI Global Aridity Index v3, which has *not* been fetched or verified here. Classify each sub-county's cattle (GLW4 or KPHC Table 2.24 sub-county head, `kphc2019_livestock_subcounty.csv`) as arid, semi-arid or humid. County coefficient = cattle-weighted mean.
* **Priority counties,** where an arid fringe meets a non-arid core:
  * Baringo (Tiaty and East Pokot versus Eldama Ravine)
  * Laikipia (Laikipia North)
  * Kajiado (Magadi and Loitokitok lowlands)
  * West Pokot (Pokot North and Central)
  * Narok (Narok South)
  * Meru and Tharaka Nithi (Igembe and Tharaka lowlands)
  * Samburu (the highland Samburu West, which lies the other way round)
* **Alternative.** NDMA livelihood zones (pastoral, agro-pastoral, mixed farming) are reported in the bulletins. Their polygons were not located.

---

## 2. NDMA licence

This section summarises `ndma_licence_assessment.md`, which has the full evidence, the statute extracts, the precedent, the citation block and a draft permission email.

**Findings**

* NDMA publishes **no** licence, terms of use, disclaimer or open-data statement for the bulletins. That was checked on all 50 ndma.go.ke pages and on all 810 PDFs.
* KnowledgeWeb pages *do* carry "© 2026. All Rights Reserved. National Drought Management Authority." (cached: `lic_kw_countybulletins`). The existing claims of "no copyright notice" in `ndma_bulletin_index.meta.json` and `ndma/README_ndma.md` are therefore wrong and need correcting. Those files were not edited here.

**Kenyan law** (this is not legal advice):

* **Copyright Act Cap 130.** Government works are protected and vest in the Government. Fair dealing for scientific research is allowed, and there is no database right.
* **Access to Information Act 2016.** It gives a right of access and imposes proactive-disclosure duties, but says nothing about reuse.
* **NDMA Act 2016.** It obliges NDMA to disseminate drought information. That supports public use but is not a licence.

**Posture**

1. **Publish** derived annual county statistics, such as medians and n-months, with the citation block and deep links.
2. **Publish** `doc_uuid` and page pointers without values.
3. **Hold** the row-level monthly values until NDMA gives written permission.
4. **Never** publish the PDFs or `raw_text_snippet`.

`milk_bottom_up_county.csv` contains only NDMA **annual means** per county, so it falls under item 1.

---

## 3. Cattle milk: bottom-up check against the formula and KNBS NAPR

### What the NDMA milk series measures

The figure comes from monthly field monitoring of *sampled* households at sentinel sites (`zon_ndma_nat_2021-06`, Annex 2.0). The bulletins describe it as follows:

* Laikipia, June 2021, p6: "The sampled households recorded an average milk production of 4.1 litres per household per day ... largely obtained from cattle".
* Baringo, June 2021, p6: "mainly from cattle and goats".
* Narok, May 2020: production reported by pastoral, agro-pastoral and mixed-farming zone.
* Baringo, June 2021, p9: "no milk consumed by households" in the fishing zone. So the sample includes non-livestock livelihood zones.

It is therefore an **average over rural households in drought-prone livelihood zones**, mixing species and including zeros. It is **not** a per-cow or per-keeper yield. Sentinel sites are not placed in commercial dairy zones; the Nyeri figures, for example, are for Kieni.

### Assumptions

These are stated, not measured.

* **Daily rate.** Annual volume = NDMA **mean** of the 2021 monthly values (Turkana has 4 months; the rest have 10-12) x **365 days**.
* **Household base**, from KPHC 2019 Vol IV **Table 2.23 "Households Rearing Livestock"**. This was newly extracted here (PDF p379-388). Two gates passed: county sums equal the KENYA row for 7 columns, and farming households equal Table 2.24 in 47/47 counties.
  * **low**: cattle-keeping households, lower bound = max(exotic-dairy, exotic-beef, indigenous-cattle households). In arid counties it is the max over cattle, camel and goat households.
  * **central**: all **farming** households. This is the consistent base for a per-sampled-household average.
  * **high**: all 2019 households, including urban ones.
* **Species.** The NDMA figure mixes species, so the main comparator is the formula's **cattle + camel + goat** milk. The share of households keeping milking stock is set implicitly by the base: between about 20 % (Kilifi, Lamu) and 63 % (Narok) of farming households keep cattle in the semi-arid counties, which is the low/central gap.
* **Vintages.** Households are from 2019, the formula is for 2021 and NAPR is for 2022. NAPR 'suspect' rows are kept but marked.

### Results (M litres/yr; full table in `milk_bottom_up_county.csv`)

| county | zone v2 | NDMA L/hh/d | BU low / **central** / high | formula all spp | formula cattle (of which dairy) | NAPR 2022 | formula / BU | NAPR / BU |
|---|---|---|---|---|---|---|---|---|
| Kitui | semi-arid | 0.99 | 32.0 / **77.9** / 95.1 | 83.9 | 77.1 (23.8) | 6.8 | 1.08 | **0.09** |
| Kajiado | semi-arid | 2.55 | 43.3 / **90.8** / 294.3 | 158.4 | 151.9 (75.6) | 56.4 | 1.74 | 0.62 |
| Baringo | arid (EDE) | 1.34 | 22.4 / **49.2** / 69.8 | 142.9 | 135.4 (89.5) | 34.2 | 2.90 | 0.70 |
| Narok | semi-arid | 3.37 | 140.9 / **223.3** / 296.3 | 299.5 | 294.1 (145.8) | 154.6 | 1.34 | 0.69 |
| West Pokot | semi-arid | 1.59 | 30.1 / **52.2** / 67.5 | 165.9 | 159.2 (107.8) | 178.8 | 3.18 | 3.43 |
| Embu | semi-arid | 1.14 | 13.3 / **54.3** / 75.8 | 154.1 | 152.2 (135.7) | 162.1 | 2.84 | 2.98 |
| Tharaka Nithi | semi-arid | 0.85 | 6.9 / **26.6** / 34.1 | 97.3 | 96.1 (89.1) | 37.8 | 3.66 | 1.42 |
| Kilifi | semi-arid | 2.33 | 28.5 / **137.3** / 254.2 | 52.5 | 50.9 (29.4) | 25.4 | 0.38 | 0.19 |
| Makueni | semi-arid | 2.15 | 76.1 / **151.9** / 192.0 | 54.1 | 49.5 (25.2) | 22.2 | 0.36 | 0.15 |
| Laikipia | semi-arid | 4.10 | 52.5 / **135.8** / 223.4 | 82.6 | 76.5 (47.0) | 36.4 | 0.61 | 0.27 |
| Turkana | arid | 1.38 | 26.5 / **30.7** / 82.6 | 254.7 | 172.2 (25.9) | 228.6 | 8.29 | 7.44 |
| Wajir | arid | 1.83 | 38.1 / **42.4** / 85.5 | 300.0 | 63.4 (11.5) | 237.2 | 7.08 | 5.60 |

**Where the formula falls relative to the bottom-up range, semi-arid counties (14):**

* **In range: 7** (Kajiado, Kilifi, Kitui, Kwale, Laikipia, Nyeri, Taita Taveta).
* **Above: 6** (Embu, Lamu, Meru, Narok, Tharaka Nithi, West Pokot).
* **Below: 1** (Makueni).

**Where NAPR falls, same counties:** in range 4, **below the low bound 5** (Kitui, Kilifi, Kwale, Laikipia, Makueni), above 3, and suspect 2.

### Verdict

1. **Semi-arid non-dairy coefficient (108 L/head): no downward adjustment is warranted.**
   * Where the formula exceeds the bottom-up estimate, the excess is almost all in the **dairy** component. The formula's non-dairy + camel + goat milk over BU central is:

     | county | ratio |
     |---|---|
     | Baringo | 1.08 |
     | Kajiado | 0.91 |
     | West Pokot | 1.11 |
     | Kitui | 0.77 |
     | Narok | 0.69 |
     | Embu | 0.34 |
     | Tharaka Nithi | 0.31 |

   * On the central base, the implied non-dairy yield is 82-160 L/head in Lamu, West Pokot, Kajiado, Kitui and Narok, which brackets 108.
   * In the coastal and south-eastern counties (Kilifi, Kwale, Makueni, Laikipia, Taita Taveta), the bottom-up estimate is *above* the formula.
2. **KNBS NAPR county milk is the implausible series in the ASAL semi-arid counties, not the formula.**
   * Kitui NAPR (6.8 M kg) is a fifth of the **lowest** bottom-up bound (32 M L). That works out to about 13-20 L per head of cattle per year. Kitui's 11x ratio is therefore a NAPR problem.
   * NAPR is also below the BU floor in Kilifi, Kwale, Laikipia and Makueni. It looks like recorded or marketed milk, not production.
   * Do not calibrate to NAPR county milk in these counties.
3. **The real overshoot is the dairy allocation.**
   * The formula sets dairy head = head x min(1, KPHC exotic-dairy share x k_d). It uses one national k_d, so that the dairy herd matches NAPR T6.1 (5.02 M head against 2.21 M KPHC exotic dairy). Each dairy head is then valued at the **highland 900 L**.
   * In ASAL counties this lifts the dairy herd to 1.3-3.7x its KPHC count, and in Turkana to 13x, because Turkana's head total comes from NAPR (2.51 M) and not KPHC (0.32 M).
   * This uplift drives the formula/NAPR excess in Baringo, Embu, Tharaka Nithi, West Pokot, Lamu, Elgeyo Marakwet (177 M of its 204 M L is dairy) and Kajiado.
4. **Arid counties: the bottom-up check is not informative.**
   * NDMA's homestead figure misses milk taken at satellite camps and mobile herds. In Garissa, Isiolo, Mandera, Marsabit, Turkana and Wajir, even the high base (25-90 M L) is far below the formula (97-436 M L, all species). Samburu and Tana River fall within or near the range.
   * Where NAPR is non-suspect, it sides with the formula: Turkana 228.6 M versus 254.7 M L, and Wajir 237.2 M versus 300.0 M L. NAPR county milk in arid counties appears to include camel milk; this is inferred from the magnitudes and is not stated by NAPR.
   * The arid 58 L/head should stay.

### Recommended adjustment

* **Do (scenario A in the script).** In the 29 ASAL counties, set dairy head = head x KPHC exotic-dairy share, with **no k_d uplift**. Leave non-ASAL counties unchanged.
  * National cattle milk goes from 5.916 to **5.114 bn L**.
  * Against NAPR T6.6 cow milk (4.642 bn kg), the ratio goes from 1.27 to about **1.10**.
  * County ratios to NAPR fall: Baringo 3.96 -> 3.01, Kajiado 2.69 -> 2.20, Elgeyo Marakwet 3.29 -> 2.27, Migori 4.72 -> 3.85, Tharaka Nithi 2.54 -> 1.69.
  * Formula-in-BU-range counts in the semi-arid group improve to 9 in range, 4 above and 1 below.
  * Cost: the national dairy herd no longer equals NAPR T6.1. That should be stated in the engine's metadata.
* **Do not** re-solve k_d over the non-ASAL counties to restore the national dairy herd (scenario B). It pushes western highland counties to 2.3-4.8x NAPR (Kisii 4.76, Nyamira 4.66, Mombasa 4.63).
* **Keep** the non-dairy coefficients: arid 58, semi-arid and highland non-dairy 108.
* **Keep Baringo on semi-arid coefficients**, even though its EDE class is arid.
* **Unresolved.**
  * Migori (3.85x after scenario A) and Elgeyo Marakwet are not NDMA counties, so no bottom-up check is possible. Their remaining gap is non-dairy head x 108 against a low NAPR.
  * Kitui stays at 10x NAPR. This is expected, given point 2 of the verdict.

### Limitations

* The bottom-up range is wide. The high/low ratio is 2-10x in semi-arid counties, so it can falsify a large error but cannot tune a coefficient precisely.
* Sentinel sites are not a probability sample of county households.
* Several 2021 bulletins read for this note report milk production below the long-term average (for example Baringo and Kajiado in June 2021, and Meru). This biases the bottom-up estimate low relative to a normal year.
* The 2021 formula, 2019 households and 2022 NAPR are different vintages.
