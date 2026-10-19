# Build dispatch: Section 1.2 valuation engine (data ready)

**From:** valuation-data session, 2026-10-16
**To:** the KE-ENSO explorer notebook session (owner of `notebooks/KE-enso-explorer/notebook_v3.qmd`)
**Branch:** `dev/KE-enso-explorer`
**Design:** [`DESIGN_economic_valuation_engine.md`](../DESIGN_economic_valuation_engine.md) and
[`2026-10-13_plan-agricultural-and-pastoral-valuation-engine.md`](2026-10-13_plan-agricultural-and-pastoral-valuation-engine.md)
**Evidence and review trail:** [`2026-10-15_valuation-engine-adversarial-review.md`](2026-10-15_valuation-engine-adversarial-review.md) (§0, §0b, §0c)

The data session did not edit the notebook. Everything below is under `data/KE-enso-explorer/` and `_sources/`.
Build Section 1.2 from these files; do not re-derive prices or parameters in OJS.

---

## 1. What changed against the design brief

The brief's figures are superseded by the evidence round. Do not reuse the brief's numbers in copy.

| Brief said | Data now says | Why |
|---|---|---|
| Marsabit camels "~$200M" | **$108M** (283k head × 41.8k KES herd-average) | NDMA measured sale prices + herd structure (Thiakunu 2024 × Kuria 2016) |
| Marsabit cattle "~$90M+" | stock about **$47M** | NDMA Marsabit cattle 2019-21 median 23.1k; the herd value is 75 % of the sale price |
| Live prices from FEWS NET sentinel markets | **NDMA county bulletins** (ASAL), **KAMIS 2021** (elsewhere) | FEWS covers 3 cattle markets; NDMA covers 23 ASAL counties monthly |
| Milking head × milk yield × milk price | zone coefficients (arid, semi-arid, highland dairy), **audited** | Behnke & Muthami (2011) had a 10× goat-milk error; corrected from Field (1985) |
| FX default 130 | **109.65** (KNBS 2021 annual) | the values are 2021 KES; 130 belongs only behind a user override |
| Nominal price method for crops | KNBS farmer prices + AFA 2021 farm-gate; method only as a cross-check | the method's Kenya tea and coffee bases were wrong |

## 2. Files (the data contract)

| File | Grain | Use |
|---|---|---|
| `economic_valuation_baseline.parquet` (108 KB) | county × year × sector × commodity; 4,360 rows | **the engine table**. Livestock and products are **2021 only**; crops 2019-2024 at constant 2021 prices |
| `economic_valuation_subcounty_weights.parquet` (71 KB) | county × IEBC constituency (290) × commodity | constituency value = county value × `share`; shares sum to 1 per county × commodity |
| `economic_valuation_prices.json` (300 KB) | dictionary | defaults, **low/high ranges**, per-county livestock and milk prices, zones, and a `sources` block with citation, URL and sha256 |
| `economic_valuation_baseline.meta.json`, `economic_valuation_subcounty_weights.meta.json` | | dataset cards (the provenance drawer) |
| `_sources/economic_valuation_expected_totals_2021.csv` | county × sector | **acceptance test**: totals at default parameters |
| `_sources/economic_valuation_reconciliation.csv` | | KNBS / FAO reconciliation (for the methods section) |
| `_sources/valuation_evidence/source_registry.csv` | 266 sources | every `*_source_ids` value resolves here |

Load them with `DuckDBClient` and `FileAttachment` as for the other parquets. They are written by DuckDB `COPY`, so DuckDB-WASM safe.

### Baseline columns that matter to the UI

- **Keys:** `gaul1_code`, `county`, `zone` (model zone: arid / semi-arid / highland), `zone_text` (EDE 2015 text class), `year`, `is_baseline_year`, `sector`, `commodity`.
- **Sectors:**
  - `crop` (27 commodities in 2021, incl. `Rice (paddy)`, `Vegetables (HCD county 2021)`, `Fruits (HCD county 2021)`, `Macadamia (AFA county 2021)`);
  - `livestock` (13 species);
  - `livestock_product` (Eggs, Honey, Wax, Hides, Skins, Poultry meat (allocated)).
- **Physical:** `quantity`, `quantity_unit`, `dairy_head` (cattle only), `offtake_head`, `milk_l`, `head_source`, `kphc_head`.
- **Prices:** `price_kes` (sale price: livestock offtake price / crop farm-gate per t), `stock_price_kes` (value per head standing), `milk_price_kes_l`, `price_status`.
- **Values (KES, 2021 default):** `stock_kes`, `flow_offtake_kes`, `flow_milk_kes`, `flow_kes`, plus `stock_usd` and `flow_usd` at 109.65.
- **Use only rows with `in_totals = true`.** False rows are excluded processed products (Lint, Sugar (made)) or unpriced species (Ducks, Geese, Turkeys, Rabbits).
- **Provenance:** `quantity_source_ids`, `price_source_ids`, `param_source_ids`, `zone_source_ids` (`;`-separated registry ids).

## 3. Computation (reactive recompute under user overrides)

At defaults the baseline already holds every value. With overrides, recompute row by row:

```
crops:      flow = quantity × crop_price                        (horticulture rows: flow_kes as given; no unit price to edit)
livestock:  stock = quantity × stock_price
            flow  = offtake_head' × sale_price + milk_l' × milk_price
            where offtake_head' = quantity × offtake_rate        (rate from parameters; default reproduces offtake_head)
                  milk_l'       = milk_l × (coef'/coef)           (scale if the user edits a milk coefficient)
cattle:     stock_price = (dairy_head × dairy_stock + (quantity − dairy_head) × nondairy_stock) / quantity
            sale price  = same weighting of the two sale prices
            components per county: prices.json → livestock_county_prices[county].Cattle_dairy / .Cattle_nondairy
products:   flow_kes as given (KNBS quantity × KNBS national unit value)
USD:        KES / fx (default 109.65; user may override)
sub-county: constituency value = county value × share (subcounty_weights, same sector + commodity)
```

**Parameter defaults and ranges** live in `prices.json → parameters` (60 entries: `value`, `low`, `high`, `unit`, `source_ids`, `evidence`). Use `low` and `high` as slider or input bounds. Most useful to expose:

- **Offtake rates:** `offtake_cattle_asal` 12 % (7-18), `offtake_cattle_highland` 8 % (5-12), `offtake_camel` 4 % (2-8), `offtake_goat` 16 %, `offtake_sheep` 14 %.
- **Herd value:**
  - `capital_share` 75 % (65-85): the herd value as a share of the sale price, for cattle, goats and sheep.
  - `price_cattle_dairy_herd` 53,200 (40.4-67.8k).
- **Milk:** `milk_cattle_dairy` 800, `milk_cattle_semiarid` 100, `milk_cattle_arid` 55, `milk_camel` 180, `milk_goat_asal` 5.1 L/head/yr.
- **Crop prices:** `price_crop_*` entries, all KES/t farm-gate.
- **Recommended new input:** the high-grade share of dairy cows (default **0.323**). It drives the cow value: 0.323 × 145,200 + 0.677 × 55,700. It is the single largest unmeasured assumption, and county officers know their herd mix.

**Reset to defaults** = reload the baseline values (no recompute needed).

## 4. Cards (design §4.2), defaults for 2021

- **Card 1: standing capital stock** = Σ `stock_kes` (livestock only; crops carry no stock).
- **Card 2: annual production flow** = Σ `flow_kes` (crop + livestock + livestock_product).
- **Card 3: pastoral share** = livestock (+ products) flow ÷ total flow; also show the stock-to-flow ratio.
- **National check values:** stock KES 869.3 bn ($7.93 bn); flow 1,157.2 bn ($10.55 bn): crop 597.8, livestock 408.5, products 150.9.

| County (KES bn) | Stock | Crop flow | Livestock flow | Products |
|---|---|---|---|---|
| Marsabit | 23.41 | 0.02 | 10.48 | 0.09 |
| Turkana | 60.41 | 0.17 | 27.82 | 0.97 |
| Kitui | 17.04 | 9.71 | 6.60 | 5.78 |
| Kiambu | 18.57 | 22.77 | 10.48 | 6.70 |
| Nakuru | 27.89 | 32.55 | 14.32 | 3.36 |

## 5. Mandatory display rules

1. **Coverage, not a total.** County flow ranges 0.19-3.73× KNBS county agriculture GVA (median 0.48).
   - It is low in crop counties: national accounts value crops on a wider basis, and some commodities are national-only (cut flowers KES 111 bn; fish).
   - It is high in pastoral counties: the national accounts carry less livestock value than the herd-based estimate.

   Label the flow "valued commodities", and do not present it as county agricultural GDP.
2. **NDMA attribution and limits.**
   - NDMA pages carry "(c) All Rights Reserved" and no licence.
   - Show only the **annual county medians** already in `prices.json`, with the citation: "Prices: NDMA County Drought Early Warning Bulletins 2019-2021, annual medians derived by the Adaptation Atlas" and a link to KnowledgeWeb.
   - **Never** show monthly NDMA values, bulletin text or PDFs. Monthly files are git-ignored locally and must not be shipped.
   - A permission request to NDMA is pending with Pete (`_sources/valuation_evidence/ndma_licence_assessment.md`).
3. **Year label.** Livestock and products are a **2021 snapshot** (2021-22 drought; stock uses pre-distress 2019-21 prices). The 2022-23 county livestock series is unreliable and not served.
4. **Low-confidence flags** to surface as tooltips:
   - The dairy cow value depends on the high-grade share assumption.
   - Rural chicken uses a flock average (460) and is weak-moderate.
   - Lamu horticulture is HCD's print replaced by a CIDP-area estimate (`price_status` says so; HCD's print is the high bound).
   - Bambara has no independent check.
   - Bixa and castor carry 2024 prices.
   - Rice outside the irrigation schemes is unverified.
   - KPHC-filled herds: `head_source` is `kphc2019_fill_*`.
   - `head_source = knbs_napr_gt5x_census` means KNBS is more than 5× the 2019 census.
5. **Currency.** Default 109.65 (2021). A 130 override must be labelled "current rate, not the 2021 basis".

## 5b. Beta status and data access (Pete, 2026-10-19)

Section 1.2 ships as a **beta** while NDMA permission is sought (hazards_prototype #51). The data may be
**used in the notebook**, but must not be released as open-access data:

- **No CGIAR Data Hub record** for `economic_valuation_*`. Do not add them to `cdh_provenance.json` or any CDH dataset entry.
- **No upload to the Atlas S3 filestore** (`s3://digital-atlas`) or any other public data store.
- **No download links or "get the data" buttons** for these files. The provenance drawer may cite NDMA and the method, linking to the NDMA bulletins, not to our files.
- The files carry `license: "BETA, NOT FOR REDISTRIBUTION …"` in their `.meta.json` and in `prices.json → provenance.licence_caveat`. Surface that text in the drawer.
- **Technical limit, so nobody over-claims:** anything the deployed page loads can be fetched by a visitor, because GitHub Pages is public. The rules above keep the data out of open-access channels. They do not make it confidential.
  - **Decision (Pete, 2026-10-19):** host the beta publicly but **unpromoted**. No password protection at this stage: do not announce it, link it from public Atlas pages or share it beyond reviewers.  - Do not describe the beta as "restricted".
- If NDMA declines, the data session will rebuild with KAMIS prices (fallback in #51) and re-issue the files. Keep NDMA-specific copy isolated so it can be removed cleanly.

**Disclaimer text** (draft; place as a banner at the top of Section 1.2 and repeat in the methods note):

> **Beta.** This valuation is a beta-testing version for review. Livestock and milk prices for Kenya's arid
> and semi-arid counties are annual county medians derived from the National Drought Management
> Authority's County Drought Early Warning Bulletins (2019-2021). We are seeking NDMA's permission to
> publish these figures. They are shown here for review only and are not released as open data. Please do
> not copy or redistribute them. Figures are 2021 values in Kenya shillings and may change as evidence is
> updated.

Short tooltip variant for NDMA-priced values:

> Price derived from NDMA County Drought Early Warning Bulletins (2019-2021 annual median). Permission to
> publish is being sought; beta, not for redistribution.

## 6. Provenance in the UI

- Each row's `*_source_ids` resolve in `prices.json → sources` (citation, URL, DOI, sha256, pages), which covers the ids used.
- The full registry is `_sources/valuation_evidence/source_registry.csv`.
- Suggested pattern: the existing provenance drawer, listing the ids for the row's price, quantity and parameters.

## 7. Section 1.1 knock-on (render and check before release)

These source parquets changed under §1.1 (backups in `_sources/_backup_2026-10-15/` and `_backup_2026-10-16/`; ledger `_sources/napr_fix_2026-10-15.md`):

- **`knbs_napr_county_production.parquet`:**
  - "Sugarcane" rows were sugar made. They are now `Sugar (made)`, and cane is added.
  - Tharaka-Nithi tea added (17 counties).
  - Pyrethrum `area_ha` was acres; now converted (×0.4047).
  - Sunflower 2023 value was printed 10× too large by NAPR 2024; now corrected.
- **`knbs_napr_livestock.parquet`:**
  - Missing county rows recovered (camels 4.43 M nationally; Mandera 1.77 M).
  - Rows are not filtered for plausibility.
- **`knbs_napr_livestock_products.parquet`:**
  - Years corrected: pages printed "2021" hold 2022 data.
  - New `year_printed`, `suspect` and `suspect_reason` columns.
  - New products (poultry and rabbit meat).
  - 2021 rows carry quantity only.
- **`afa_rice.parquet`:** Bungoma 2021 added (316 t); the 2021 sum = AFA T69 198,256 t (paddy).
- **New:** `knbs_napr_national_tables.parquet`.
- **`ndma_bulletin_index.meta.json`:** licence text corrected.

The §1.1 product and livestock views should therefore filter `suspect = false` and must not show 2021 county milk or meat (none exists).

## 8. Acceptance tests (proposed)

1. All 47 counties load in both currencies with zero console errors.
2. At defaults, per county × sector, Σ `stock_kes` and Σ `flow_kes` over `in_totals` equal `economic_valuation_expected_totals_2021.csv` (relative error < 1e-9).
3. Sub-county: Σ over constituencies of (county value × share) equals the county value for every commodity.
4. Override round-trip: change one price, the cards update, Reset restores the expected totals exactly.
5. No NDMA monthly value or bulletin text is present in the rendered HTML or deployed data.
6. FX override changes USD only; KES is unchanged.
7. The beta disclaimer banner is visible in Section 1.2. No download link, CDH entry or S3 path exists for `economic_valuation_*`.

## 9. Not for the notebook session to do

- Do not edit the builder or evidence files. Ask the data session: rebuild with `Rscript data/KE-enso-explorer/_sources/build_valuation_matrix.R` (the parameter table first: `valuation_evidence/build_valuation_parameters.py`).
- Do not sum `in_totals = false` rows, and do not add `knbs_napr_livestock_products` meat or milk on top of livestock flow (that double counts offtake and milk).

## 10. Release housekeeping (yours)

- The repo's version and build bump rule applies to the Section 1.2 release (AGENTS.md: a new section is a version bump).
- Log the valuation-engine decision in `DECISIONS.md` under the **next free number**. D62 was taken by the SERVIR-gap entry on 2026-10-16.
- Commit-trailer and deployment constraints as in the design §6.
- **Data commit status:** the data and evidence files are **not committed yet**. Pete decides the commit; the data session will commit them in logical pieces on request.
