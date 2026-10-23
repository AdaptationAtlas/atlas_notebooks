---
name: update-kamis-market-prices
description: Refresh the MoALD KAMIS live-animal market prices (cattle, sheep, goats, camels with breed, grade, sex and supply volume) from kamis.kilimo.go.ke into market_prices_kamis.parquet and the KAMIS monthly-median rows of market_prices.parquet, without touching the FEWS NET history. Use when the upstream watch reports KAMIS as NEW, monthly after the first week, when a species stops reporting, or when the harvest breaks after a portal change. Covers the portal's real paging (path offset, not page=), the Excel export, the 2021-05-24 bulk-backfill day, the QC flags, the FEWS NET fingerprint gate, the licence posture and the _site sync.
metadata:
  type: extractor
---

# update-kamis-market-prices — MoALD KAMIS livestock quotes

Builds two things and must never alter a third:

| File | What | Rows (2026-10-23) |
|---|---|---|
| `data/KE-enso-explorer/market_prices_kamis.parquet.enc` (served) ← `market_prices_kamis.parquet` (local, git-ignored) | one row per market-day quote: county (canonical) + `county_raw`, market, species, product label, breed (`classification`), grade, sex, `price_type`, `value_kes` (KES per head), `supply_volume`, `qc_flag`. Served only as a KEP1 AES-256-GCM container | 116,575 |
| KAMIS rows inside `data/KE-enso-explorer/market_prices.parquet` | county x market x species x month **median** of clean wholesale quotes; `source = 'MoALD KAMIS kamis.kilimo.go.ke'`, `price_type = 'Wholesale'`, `unit = 'head'`, `n_quotes` | 7,800 |
| FEWS NET rows inside `market_prices.parquet` | **untouched** — gated on row count 27,406 and a sha256 fingerprint | 27,406 |

Engine: `data/KE-enso-explorer/_sources/kamis_build.py`. Run with
`/Users/pstewarda/miniforge3/bin/python3` (needs `pyarrow`, `pandas`, `openpyxl`). No auth, no key.

**Name trap:** this is **KAMIS** (Kilimo AgriMarkets Market Information System, MoALD,
`kamis.kilimo.go.ke`), not **KIAMIS** (KALRO farmer registry, no prices). Both the CDH record and
every ask to the Ministry must say KAMIS.

## When to run

1. `scripts/check_upstream_sources.py` reports the KAMIS probe as **NEW**, or directly:
   ```sh
   /Users/pstewarda/miniforge3/bin/python3 data/KE-enso-explorer/_sources/kamis_build.py --check
   ```
   exit 2 = portal has quotes newer than the banked `period_date` for at least one species;
   0 = current; 1 = probe failed (not evidence of freshness).
2. Monthly, after the first week (enumerators post with a lag of days, not months).
3. When a species goes quiet (camels stopped 2025-11-24 at the first pull): confirm with `--check`
   before calling it a data gap in the notebook.

## Run

```sh
cd /Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso
PY=/Users/pstewarda/miniforge3/bin/python3
$PY data/KE-enso-explorer/_sources/kamis_build.py --list        # ids still Cattle 140 / Sheep 167 / Goat 168 / Camel 186?
$PY data/KE-enso-explorer/_sources/kamis_build.py --dry-run     # fetch + every gate, write nothing (~3 min)
$PY data/KE-enso-explorer/_sources/kamis_build.py               # writes plain (local) + .enc (served) + ledger
$PY data/KE-enso-explorer/_sources/meta_build.py                # refresh .meta.json sidecars (see churn note)
cp data/KE-enso-explorer/market_prices.parquet data/KE-enso-explorer/market_prices_kamis.parquet.enc \
   data/KE-enso-explorer/market_prices*.meta.json _site/data/KE-enso-explorer/   # render does NOT copy parquets
rm -f _site/data/KE-enso-explorer/market_prices_kamis.parquet                    # never serve the plain file
$PY tools/ci_release_assertions.py                              # FEWS history + union + market-day assertions
python3 tools/bump_version_build.py --auto-build --note "Refresh MoALD KAMIS livestock quotes to <date>"
```

`--from-cache` replays the OOXML snapshots in `_sources/.kamis_cache/` (git-ignored) for an offline
re-run; `--skip-portal-total` drops the live row-count gate when offline. `--pin-fdw` prints the FEWS
NET fingerprint; **only** re-pin it after a deliberate FEWS NET re-pull, never to make a red gate green.

**Obfuscated delivery.** The market-day file is served only as `market_prices_kamis.parquet.enc`:
`KEP1 | mode | salt(16) | iv(12) | AES-256-GCM(parquet)`. Key = `KAMIS_PARQUET_KEY` env or
`_sources/.kamis_parquet_key` (git-ignored, generated on first run, **back it up**; losing it only
costs a 3-minute rebuild). `--password <pw>` writes a PBKDF2 container (mode 1) so the page needs a
reviewer password instead of a key constant. `--encrypt-only` re-wraps the local plain file after a key
change; `--decrypt OUT` round-trips. Browser side: `helpers/encryptedParquet.js`
(`decryptedAttachment(FileAttachment(".../market_prices_kamis.parquet.enc"), {keyHex}|{password})`
returns a FileAttachment-like object for `DuckDBClient.of`). Agreed 2026-10-23 as a courtesy to MoALD
and what we tell partners we do. **It is obfuscation, not access control** (a static page must hold
whatever decrypts); never describe it to the Ministry as protection. The plain parquet and the key must
never be committed or copied into `_site`.

`meta_build.py` rewrites every sidecar; revert the ones you did not mean to touch
(`git checkout -- data/KE-enso-explorer/<other>.meta.json`) so the diff is only `market_prices*.meta.json`.

## How the portal actually pages (this is what the first scout got wrong)

- `GET /site/market_search?product[]=<id>&start=YYYY-MM-DD&end=YYYY-MM-DD&per_page=<n>` returns an HTML
  table, **date-descending**, of the first `per_page` rows. Paging is a CodeIgniter **offset in the URL
  path**: `/site/market_search/500?…`, `/1000?…`. The `page=` query parameter is **ignored** — `page=1`
  and `page=2` return identical bytes. That is why a single wide request looks "truncated".
- `per_page=1` makes the pagination block enumerate every row; `max(offset) + 1` is the **exact total**
  for the query. The builder uses this as an independent row-count gate per species.
- `export=excel` honours `per_page` (default 10) and returns the **whole window in one OOXML file**
  served as `Content-Type: application/vnd.ms-excel`, `filename="Market Prices.xls"`, magic bytes `PK`.
  Read with `openpyxl`, never `xlrd`. One export per species-year (<= 14k rows, ~10 s) is what the
  builder does; `per_page=500000` is fine.
- Columns: `Market | Commodity | Classification | Grade | Sex | Wholesale | Retail | Supply Volume |
  County | Date`. Prices carry the unit inline (`37000.00/Head`); `-` means absent. The builder fails
  loud on any header drift.
- The portal is a live data-entry system: totals can move by a handful of rows between the export and
  the count. The gate tolerates `0 <= drift <= max(5, 0.1%)`; anything larger means a real loss.

## Data facts the QC encodes (observed, not assumed)

| Fact | Flag / handling |
|---|---|
| 99.8% of live-animal quotes sit in the **Wholesale** column (per-head price at the livestock market); Retail is empty for animals | served as `price_type = 'Wholesale'`; the 239 Retail quotes stay in the market-day file only |
| **2021-05-24** is the history floor **and** an 11,079-quote bulk backfill carrying the upload date | `launch_day_bulk`; excluded from medians. Never present it as a market day |
| 3,203 exact duplicate submissions | `duplicate` (first kept) |
| A county literally named `test` (345 quotes) | `bad_county`; `county` NULL, `county_raw` kept |
| x5 / x0.2 vs the same market-day median (>= 3 peers) | `outlier_vs_marketday_median` (591) |
| Non-positive prices (67) | `nonpositive` |
| Hyphenated / variant county spellings (`Tana-River`, `Homa-bay`, `Muranga`, `Elgeyo-Marakwet`) | canonicalised to `county_key.parquet` by letters-only key; 45 of 47 counties present (no Mombasa, no Nyandarua) |
| Grade / breed strings with stray whitespace (`"Grade 2 "`, `" Blackhead Persian"`) | trimmed; grade is an enumerator judgement with **no published standard** |
| Reporting volume ~40k quotes in 2022 → ~3.4k in 2025; camels stop 2025-11-24 | absence = unreported, never zero |
| No coordinates | plain parquet, not GeoParquet |

Nothing is dropped except the ~300 rows with no price in either column. `qc_flag == ''` is the clean
set; the monthly medians and any analysis must filter on it.

## Gates (all must pass or nothing is written)

`portal-total-<species>` · `non-empty` · `window` · `history-floor` (>= 2021) · `qc-share` (< 25%) ·
`unit-head` · `county-map` (only `test` unmapped) · `wholesale-dominant` (> 90%) · `fdw-rows` (27,406) ·
`fdw-fingerprint` · `union-monthly` (all >= 2021) · `union-species` (4 products). Verdicts land in
`_sources/kamis_build_ledger.json` (per-run, committed).

**Do not "fix" a failed `fdw-fingerprint` by re-pinning.** It means something else rewrote the FEWS NET
rows; find out what.

## Metadata that must move with the data

- CDH v0.3.0 draft record: `data/KE-enso-explorer/_sources/cdh_local/kenya-market-prices-kamis.yaml`
  (notebook-local until it moves into `hazards_prototype/metadata/cdh/`; `provenance_build.py` reads
  `_sources/cdh_local/` as state `draft` / `local-draft`). Update `updated:`, the row counts in
  `data[].description` and `note` when they change materially, then rebuild:
  `/Users/pstewarda/miniforge3/bin/python3 data/KE-enso-explorer/_sources/provenance_build.py`.
- Keymap entry `kenya-market-prices-kamis` (aliases `market_prices_kamis`, `kamis`) in
  `_sources/provenance_keymap.json`; `DATA.md` §8 (union note) and §20.
- Sidecars `market_prices.meta.json`, `market_prices_kamis.meta.json` via `meta_build.py`.

## Licence posture (D62/D63 analogue)

The portal footer asserts `Copyright © KAMIS` with the Ministry contact (`info@kilimo.go.ke`,
+254-20-2718870, Cathedral Road, Nairobi) and publishes **no licence or terms of use**; the About page
credits NARIGP (World Bank-funded MoALD project). Copyright without a grant is a reservation. Until MoALD
confirms terms: display and derived monthly medians only, **no S3 / CDH upload, no bulk CSV download**.
The CDH record is shaped as a **federated** source (locations point at the portal; `processing.harvest`
points at `kamis_build.py` so anyone with rights can re-acquire and transpose). Asks go to the MoALD
Agribusiness and Market Development directorate / NARIGP coordination unit, naming **KAMIS**.

## Notebook

Not this skill's job. The data is backward compatible with the un-wired notebook: KAMIS rows are
`Wholesale`, so the Figure 4.4 Retail filter ignores them, `n_quotes` is unused, and the terms-of-trade
legs are FEWS NET only. A verified integration (Panel C by grade and sex, D60 span, browser test) is held
as a forward patch in
`playbook/handovers/KE-enso-explorer/dispatches/2026-10-23_kamis-fig44-integration.patch` for whoever
owns `notebook_v3.qmd`.
