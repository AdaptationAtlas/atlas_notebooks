# KPHC 2019 livestock by county, census sub-county and IEBC constituency

Evidence tables for the KE-ENSO explorer valuation engine. All values come from **2019 Kenya
Population and Housing Census, Volume IV, Table 2.24** ("Distribution of Livestock Population by
Type, Fish Ponds and Fish Cages by County and Sub County"), **PDF pages 389-399**. The extraction is
deterministic: no number was typed by hand or by a model.

## Files

| File | What it holds |
|---|---|
| `kphc2019_extract_table224.py` | PDF -> `kphc2019_table224_raw.csv` (wide, one row per table row, with `pdf_page`) |
| `kphc2019_build_tables.py` | raw -> long county / sub-county tables + gates G1, G2 (`kphc2019_gates.csv`) |
| `kphc2019_crosscheck_openafrica.py` | compares the extract with the open.africa CSV (`kphc2019_crosscheck_openafrica.csv` lists mismatches) |
| `kphc2019_crosswalk.R` | census sub-county -> IEBC constituency crosswalk, allocation, gate G3 (`kphc2019_iebc_gate.csv`) |
| `kphc2019_livestock_county.csv` | 47 counties x 16 columns, long |
| `kphc2019_livestock_subcounty.csv` | 345 census sub-counties x 16 columns, long |
| `kphc_subcounty_to_iebc_crosswalk.csv` | 609 rows, many-to-many, allocation fractions per weighting layer |
| `kphc2019_livestock_iebc.csv` | 290 constituencies x 16 columns, long |
| `cache_kphc/` | downloaded inputs (git-ignored; URLs and sha256 below) |

Rerun, from this directory:

```bash
PY=/Users/pstewarda/miniforge3/bin/python
$PY kphc2019_extract_table224.py "<path>/2019-Kenya-population-and-Housing-Census-Volume-4-Distribution-of-Population-by-Socio-Economic-Characteristics.pdf" .
$PY kphc2019_build_tables.py . ../../county_key.parquet
$PY kphc2019_crosscheck_openafrica.py .
Rscript kphc2019_crosswalk.R . <common_data>/hazards_prototype/Data/GLW4_2020
```

## Sources

- **KPHC 2019 Vol IV PDF.** The local copy is in the D409 OneDrive `RCMRD/ENSO explorer/KNBS/2019 Census/`
  folder, sha256 `56d36d0929299d422249bc843156bb9990a5d29b87dd50e017322a627d492ab2`. Table 2.24 runs
  from PDF p.389 to p.399. Table 2.23 on pp.379-388 is *households* rearing livestock, which is a
  different table.
- **open.africa CSV of Table 2.24**, used as a cross-check only. It is dataset
  `9b94fe50-9d75-4b92-be00-6354c6e6cc88`, resource `bf994988-4fe3-4443-bace-6513f35c44ed`, sha256
  `51b2c20e...9809`, and it is cp1252-encoded.
- **IPUMS-International GEO3_KE2019** gives the 2019 census sub-county polygons. It is at
  `https://international.ipums.org/international/resources/gis/geo3_ke2019.zip`, sha256
  `598a1c05...0dcc`, and has 332 units plus Waterbodies. `SUBC2019` = KNBS county code x 100 +
  the within-county order, which is the same order as Table 2.24.
- **IEBC COD-AB adm2**, full resolution, 290 constituencies, from
  `digital-atlas.s3.amazonaws.com/domain=boundaries/type=admin/source=iebc-codab/region=kenya/processing=analysis-ready/level=adm2/ken_adm2.geojson`,
  sha256 `cc28cf32...a6c`. `gaul1_code` is taken from `../../ken_adm2_iebc_simple.topojson`.
- **GLW4 2020** `{Ct,Sh,Gt,Pg,Ch}_2020_Da.tif` (head/km2, 5 arcmin), from hazards_prototype common_data.

## Extraction method (Table 2.24)

PyMuPDF word tokens are used. Each numeric token goes to the column whose header word has the
nearest right edge, because every column is right-aligned. Tokens more than 4 pt off-grid stop the
script. A row's level is read from its label indent: KENYA at 18.6 pt, county at 24.4 pt,
sub-county at 28.3 pt. Names alone cannot be used, because several sub-counties share their
county's name (Kwale > SAMBURU, TANA RIVER > TANA RIVER, GARISSA > GARISSA). A `-` in the table is
zero. Every row must carry all 16 values. The result is 1 national row, 47 county rows and 345
sub-county rows.

There are 16 columns. They go into `species`, with `unit` saying what each one counts:
`farming_households` (households), `exotic_cattle_dairy`, `exotic_cattle_beef`,
`indigenous_cattle`, `sheep`, `goats`, `camels`, `donkeys`, `pigs`, `indigenous_chicken`,
`exotic_chicken_layers`, `exotic_chicken_broilers`, `rabbits` (head), `beehives` (hives),
`fish_ponds` (ponds) and `fish_cages` (cages).

County names join to `county_key.parquet` after normalisation to letters only, e.g.
`THARAKA - NITHI` -> Tharaka Nithi, `ELGEYO/MARAKWET`, `TAITA/TAVETA`, `MURANG'A`. All 47 match.

## Gates

| Gate | Checks | Result |
|---|---|---|
| G1: sum of sub-counties == county row, per county x column | 752 | **0 non-zero residuals** |
| G2: sum of counties == KENYA row, per column | 16 | **0 non-zero residuals** |
| Cross-check: PDF extract vs the open.africa CSV, value by value | 393 rows x 16 = 6,288 | **0 mismatches** (after repairing 117 CSV rows, see below) |
| G3: sum of constituencies == KPHC county row, per county x column | 752 | **0 non-zero residuals** on the integer `head`; at most 1.2e-10 on the float `head_exact` |

In the open.africa CSV, a "-" was merged with the next value in 117 rows (e.g. `-    11,940`,
`-1,080`). Every later column in those rows is shifted left by one. The cross-check splits the
merged cell before comparing. If a user takes the CSV as it is, they get wrong camels, donkeys,
pigs and chicken values for much of the Rift Valley and western Kenya. That is why the PDF stays
the primary source.

## Crosswalk method (census sub-county -> IEBC constituency)

KNBS census sub-counties are administrative sub-counties, not IEBC constituencies. Marsabit, for
example, has 7 census sub-counties: Loiyangalani, Marsabit Central/North/South, Moyale, North Horr
and Sololo. It has 4 constituencies: Laisamis, Moyale, North Horr and Saku. **There is no Laisamis
census sub-county in Table 2.24.**

1. **Join KPHC rows to IPUMS polygons** on (KNBS county code, order within county). Names are then
   checked after normalisation, and the script stops on any unexpected mismatch. Two exceptions are
   accepted and written into the basis:
   - IPUMS labels code 1209 "Tigania West", a duplicate of 1211. By position it is **TIGANIA CENTRAL**.
   - IPUMS merges **MUMONI + THAGICU** (Kitui) into one polygon, 1510. Both KPHC rows use the
     fractions of the combined polygon, so their confidence is `low`.
2. **The 12 forest and national-park census units have no IPUMS polygon**, because IPUMS absorbed
   them into neighbouring units. They are Mt. Kenya Forest x5, Aberdare Forest x2, Aberdare NP, Meru
   NP, Mau Forest, Kakamega Forest (listed under Vihiga) and Mt. Elgon Forest. Two rules apply, and
   both give confidence `low`:
   - **Name match.** If the name stem matches a constituency in the same county, the unit goes
     there. Only MT. ELGON FOREST -> Mt. Elgon matches.
   - **County fallback.** Otherwise the unit is spread by county-wide GLW4 constituency shares. All
     of these units are small. Outside Mt. Elgon Forest (up to 9,394 sheep), the largest single
     value is Meru's Mt. Kenya Forest at 516 indigenous chicken; every other unit is at most 70.
3. **Overlay.** Every IPUMS polygon is intersected with every IEBC constituency, on a planar
   lon/lat intersection with areas in EPSG:6933. Each piece is weighted with exactextractr by GLW4
   head (density x cell km2, coverage-fraction weighted) for Ct, Sh, Gt, Pg and Ch, and by land area.
   - Only pieces inside the sub-county's own county are kept and renormalised. This keeps county
     totals inside the county, which is what makes gate G3 exact.
   - `in_county_share_area` reports how much of the polygon lay inside its IEBC county. It is at
     least 0.868 for every sub-county except KALAMA (Machakos), at 0.72.
4. **Slivers.** A piece is dropped when its area share *and* every weight share are below 3 % of
   the sub-county. The remaining fractions are then renormalised. KNBS and IEBC lines were digitised
   separately, so the 1-3 % pieces were boundary noise, scattering e.g. Githunguri over 6
   constituencies. The largest share removed from any sub-county on any layer was 6.4 %. 606 of
   1,149 in-county pieces were dropped. Set `SLIVER` in the script to change the threshold.
5. **Fractions per weighting layer.** Each row carries `frac_area`, `frac_Ct`, `frac_Sh`,
   `frac_Gt`, `frac_Pg` and `frac_Ch`, and each set sums to 1 per sub-county. If a sub-county has
   zero GLW4 weight for a layer, that layer falls back to the area share.
6. **Layer for each column**, the same mapping as `economic_valuation_subcounty_weights`:

   | Columns | Layer |
   |---|---|
   | All cattle classes | Ct |
   | Sheep | Sh |
   | Goats | Gt |
   | Pigs | Pg |
   | All chicken classes | Ch |
   | Camels | Gt (**proxy**) |
   | Donkeys | Ct (**proxy**) |
   | Rabbits | Ch (**proxy**) |
   | Farming households, beehives, fish ponds, fish cages | land area |

7. **Allocation.** For each sub-county x column, head x fraction is rounded by largest remainder.
   Integer `head` therefore reproduces each sub-county total exactly. `head_exact` keeps the
   unrounded value.

### Confidence

Each row has a `confidence`, and each sub-county has a `subcounty_confidence`:

| Level | Row (`confidence`) | Sub-county (`subcounty_confidence`) |
|---|---|---|
| high | The sub-county is ≥90 % (by area) inside this constituency, or maps to one constituency only | Its sub-county maps to one constituency, or ≥90 % nested |
| medium | One piece of a genuinely split sub-county. The fraction depends on boundary alignment and the GLW4 distribution | Genuinely split |
| low | Forest/park unit, merged Mumoni/Thagicu, or <80 % of the polygon inside its IEBC county (Kalama) | Any of its rows is low |

| Sub-counties | Count |
|---|---|
| high | 268 |
| medium | 62 |
| low | 15 (12 forest/park, Mumoni, Thagicu, Kalama) |

| Crosswalk rows | Count |
|---|---|
| high | 268 |
| medium | 273 |
| low | 68 (64 of them county-fallback rows for 11 forest/park units) |

### Validation: Marsabit

Fractions of each census sub-county, from `kphc_subcounty_to_iebc_crosswalk.csv`:

| Census sub-county | Constituency (area share) | Agrees with ward geography? |
|---|---|---|
| Marsabit Central | Saku (0.99) | Yes, Saku = Marsabit town |
| Marsabit South | Laisamis (1.0) | Yes, Korr/Logologo are in Laisamis |
| Loiyangalani | Laisamis (0.93), North Horr (0.07) | Yes, Loiyangalani ward is in Laisamis |
| Marsabit North | North Horr (0.91), Laisamis (0.09) | Yes |
| North Horr | North Horr (1.0) | Yes |
| Moyale | Moyale (1.0) | Yes |
| Sololo | Moyale (0.99) | Yes, Sololo ward is in Moyale |

Turkana, Mandera, Kiambu and Nakuru sub-counties nest mostly ≥90 % in the same-named
constituency. The genuine splits are Turkana West (to Turkana North and Loima) and Gatundu North
(to Gatundu South and Lari). See the crosswalk for full fractions.

## Caveats

- **This is a floor.** The census enumerates livestock kept by *households*. Ranch, company,
  institutional, government and other non-household herds are not counted. Livestock away with
  mobile herders at enumeration may also be under-counted, a pastoral-county risk (Aug 2019
  enumeration).
- `farming_households` is a count of households, not animals. Beehives, fish ponds and fish cages
  are counts of hives, ponds and cages.
- The crosswalk uses IPUMS-harmonised polygons for the 2019 census sub-counties, not an official
  KNBS shapefile. The positional join and the name checks are exact, but the line work can differ
  from KNBS's own.
- Splits inside a sub-county follow the GLW4 2020 modelled distribution at 5 arcmin, about 9 km.
  This is coarse for small urban sub-counties such as those in Nairobi and Mombasa. Camels, donkeys
  and rabbits use proxy layers.
- Constituency totals are exact at county level by construction. Below county level they are
  model-allocated whenever a sub-county is split (medium/low rows).
