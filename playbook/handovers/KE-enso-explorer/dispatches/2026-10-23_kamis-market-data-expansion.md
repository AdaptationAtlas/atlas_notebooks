# KAMIS market data expansion — build note (KE-50)

**Date:** 2026-10-23 · **Build:** v3.11.0 / 3031925 · **For:** Pete, and whoever next touches Figure 4.4 or the
price parquets
**Question:** promote the MoALD KAMIS harvester to a served layer so Figure 4.4 can show camels and sheep, grade,
sex and supply volume alongside the FEWS NET goat and cattle series.
**Answer:** done, as a gated union that leaves the FEWS NET history byte-identical. Two findings from the audit
change how KAMIS should be read: the portal does page (by a path offset), and its first day is a bulk backfill.

Everything marked **[V]** was fetched from this machine on 2026-10-23.

---

## 1. Harvester audit: what the prototype got right and wrong

`hazards_prototype/python/ingest_market_prices_kamis.py` (2026-10-05) was run, not just read **[V]**:

- `--list`: 190 products, 49 counties, pinned ids Cattle 140 · Sheep 167 · Goat 168 · Camel 186 still match.
- `--smoke` (Camel 2024Q1): 12 rows, all six gates pass.
- Full run: on its first busy window it logged
  `Cattle 2021-05-23..2021-05-24: 500 rows == per_page and cannot split further - WINDOW IS TRUNCATED` and
  carried on. That is the mechanism it was built around, and it is the wrong one.

**How the portal actually pages [V].** The results table is a CodeIgniter pagination: the `<ul class="pagination">`
links point at `/site/market_search/<offset>?product[]=140&…&per_page=500` (offsets 500, 1000, 1500 …). The
`page=` *query* parameter is ignored (`page=1` and `page=2` return the same bytes). So one wide HTML request
returns only the first `per_page` rows in date-descending order, which looks like truncation but is page 1.
Two consequences:

1. **`per_page=1` makes the pagination block enumerate every row**, so `max(offset) + 1` is the exact total for
   any query. Totals 2021-01-01 → 2026-10-23: Cattle 43,931 · Sheep 31,430 · Goat 37,725 · Camel 3,548
   (116,634); Cattle moved to 43,935 during the hour as enumerators entered quotes.
2. **`export=excel` honours `per_page`** (default 10, which is why the scout's export looked tiny) and returns the
   whole window in one OOXML file served with `.xls` headers. One export per species-year is at most 14k rows and
   about 10 s.

The builder therefore pulls Excel per species-year and gates the downloaded count against the per_page=1 total.
Matched exactly on the final run. The prototype in the pipeline repo was **not edited** (pipeline ownership rule);
the served harvester lives in `data/KE-enso-explorer/_sources/kamis_build.py`.

## 2. What the data actually looks like (116,575 priced quotes) [V]

| Fact | Value | What the builder does |
|---|---|---|
| Price column | 99.8% of live-animal quotes are in *Wholesale* (KES/Head); Retail is empty for animals (239 quotes) | served as `price_type = 'Wholesale'`, `unit = 'head'`; Figure 4.4's product filter now admits KAMIS wholesale alongside FEWS retail |
| First day | 2021-05-24 carries 11,079 quotes (10% of the archive); the upload date of a backfill | `qc_flag = launch_day_bulk`; excluded from monthly medians |
| Duplicates | 3,203 exact duplicate submissions | `duplicate` (first kept) |
| County `test` | 345 quotes | `bad_county`; county NULL, raw spelling kept |
| Outliers | 591 quotes x5 or x0.2 vs the same market-day median (>= 3 peers) | `outlier_vs_marketday_median` |
| Non-positive prices | 67 | `nonpositive` |
| County spellings | `Tana-River`, `Homa-bay`, `Muranga`, `Elgeyo-Marakwet` … | canonicalised to `county_key.parquet` (45 of 47 counties present; no Bomet-era gaps: Bomet and Kiambu present, Mombasa and Nyandarua absent) |
| Grade / breed strings | stray whitespace (`"Grade 2 "`, `" Blackhead Persian"`) | trimmed |
| Camel | last quote 2025-11-24 | reported; `.kamis-year-span` is data-driven |
| Reporting volume | ~40k quotes in 2022, ~3.4k in 2025 | noted in caveats; absence is unreported, not zero |
| Coordinates | none | plain parquet |

Grade mix: Grade 1 40k · Grade 2 50k · Grade 3 17k · unstated 5.5k. Sex: Male 70k · Female 45k · Castrate 1.3k.
Top breeds: Mixed, Zebu, East African Goat, Red Maasai, Blackhead Persian, Galla, Somali (camel), Boran.

## 3. Outputs and the union contract

- `market_prices_kamis.parquet` — 116,575 market-day rows, 20 columns, 536 KB zstd. Nothing dropped except the
  302 portal rows with no price in either column. `qc_flag` empty = clean (102,659 clean wholesale quotes).
- `market_prices.parquet` — rebuilt as a union, 35,206 rows:
  - 27,406 FEWS NET rows **preserved byte-for-byte**. The builder pins the FDW subset's row count and a sha256
    content fingerprint (`--pin-fdw`) and refuses to write if either moves.
  - 7,800 KAMIS rows = county x market x species x month **median** of clean wholesale quotes, products
    `Cattle / Sheep / Goats / Camels (Live, all grades)`, `period_date` = month end, new `n_quotes` column
    (NULL on FEWS NET rows).
  - The terms-of-trade legs (`Goats (Local Quality)`, `Maize Grain (White)`) are FEWS NET only and untouched.
- `tools/ci_release_assertions.py` now asserts all of the above on every gate run.
- `tests/test_fig44_kamis_livestock.mjs` drives a headless browser through the picker, Panel A/B/C, the D60 span,
  the provenance key and the Section 6 card (19 checks, zero console errors on 2026-10-23). Note: Figure 4.4
  lives in the `subtab-rangeland` pane, so a test must call `switchImpactSubTab('subtab-rangeland')` after
  `switchTab('tab-impacts')` or the controls stay hidden.
- `_sources/kamis_build_ledger.json` records per-species totals and gate verdicts per run.

Re-run: `/Users/pstewarda/miniforge3/bin/python3 data/KE-enso-explorer/_sources/kamis_build.py` (3 min live;
`--from-cache` offline; `--dry-run` to gate without writing; `--list` to re-verify ids).

## 4. Figure 4.4 — WITHDRAWN to a patch (scope correction, same day)

Pete re-scoped this task to **data + metadata + an update skill**; the notebook is not this track's to
edit. The integration below had already landed in `f51246e`; it was reverted in the next commit and is
preserved, verified, as `dispatches/2026-10-23_kamis-fig44-integration.patch` (`git apply --3way`). The
data is backward compatible with the un-wired notebook: KAMIS rows are `Wholesale`, so the Figure 4.4
Retail filter ignores them, `n_quotes` is unused, and the terms-of-trade legs are FEWS NET only.

What the patch does:

- Commodity picker (was "Retail Item") lists the four KAMIS species for any county with quotes; Panel A titles
  say which source is on screen.
- **Panel C** (KAMIS products only): every clean market-day quote as a dot, colour = grade, symbol = sex, tip
  carries breed, price and animals on offer; KPI strip with clean quotes, markets, grade medians, sex mix and
  total animals on offer; a line stating how many quotes the quality flags withheld. Respects the Markets
  multi-select.
- Card purpose, "why" paragraph, a KAMIS caveat bullet, Primary Sources line, footer `about`, and a
  `KAMIS Livestock Spec` jump button. Figure 4.4B (FEWS XBT trade) is unchanged: it is a cross-border grain
  layer and has no livestock dimension to extend.

## 4b. Fit with the data update system

- Skill: `.agents/skills/update-kamis-market-prices/SKILL.md` (same shape as `harvest-ndma-bulletins` /
  `update-climate-drivers`: when to run, commands, gates, traps, metadata that moves with the data).
- Upstream watch: `kamis_build.py --check` prints a `scripts/check_upstream_sources.py`-shaped record
  (`kind: date`, banked vs portal newest quote date per species) and exits 2 when NEW. The probe is four
  `per_page=1` requests (rows are date-descending, row 1 = newest). Wiring it into the watch is one
  function in that script, which another session is editing right now, so it is left to that session:

  ```python
  def src_kamis():
      sys.path.insert(0, str(SOURCES)); import kamis_build as kb
      b, u = kb.banked_latest(), kb.probe_latest()
      bmax, umax = max(filter(None, b.values()), default=None), max(filter(None, u.values()), default=None)
      return dict(kind="date", banked=bmax, upstream=umax,
                  note=", ".join(f"{k} {b.get(k)}->{v}" for k, v in u.items() if v and (not b.get(k) or v > b[k])) or "current",
                  action="skill update-kamis-market-prices")
  ```
- Sidecars via `meta_build.py`; CDH draft via `provenance_build.py`; CI via `tools/ci_release_assertions.py`.

## 5. Provenance and governance

- CDH v0.3.0 draft record at `data/KE-enso-explorer/_sources/cdh_local/kenya-market-prices-kamis.yaml`.
  `provenance_build.py` now falls back to `_sources/cdh_local/` when neither upstream path has the id, marks the
  entry `state: draft`, `state_basis: local-draft`, and records the gap. Rebuild diff: +1 entry, 0 lines changed
  elsewhere. Drawer key `market_prices_kamis` resolves; Section 6 catalogue card renders automatically.
- **Licence is unstated** on `kamis.kilimo.go.ke`: footer asserts `Copyright © KAMIS 2026`, no terms of use
  anywhere; contact `info@kilimo.go.ke` / +254-20-2718870; About page credits NARIGP (World Bank-funded MoALD
  project) for the system. The portal has a "Members" login, so member terms may exist that the public pages
  do not show. First asks: MoALD Agribusiness and Market Development directorate (owns KAMIS), the NARIGP
  coordination unit, and `info@kilimo.go.ke`. Note the name: it is **KAMIS (MoALD)**, not KIAMIS (KALRO). Posture mirrors D62/D63: display and
  derived medians only, no S3/CDH upload, no bulk download, until MoALD confirms terms.

## 5b. Obfuscated delivery (Pete, same day: "ok for now, as a courtesy to partners")

- DuckDB's own parquet encryption (the GYGA precedent in `hazards_prototype/R/checks/24_severity_sensitivity.R`,
  key from `GYGA_PARQUET_KEY`) **does not work in DuckDB-WASM 1.29.0** [V]: the reader recognises the
  encrypted footer and aborts in the decryptor (`RuntimeError: table index is out of bounds`).
- What works [V]: AES-256-GCM over the parquet bytes, decrypted with WebCrypto in the page and registered
  with DuckDB as a buffer. Full file decrypts in ~3 ms; 116,575 rows query normally.
- Built: `kamis_build.py` now writes `market_prices_kamis.parquet.enc` (KEP1 container; raw key from a
  git-ignored keyfile, or `--password` → PBKDF2 mode so nothing secret sits in the page); the plain parquet
  and key are git-ignored and never copied to `_site`; `helpers/encryptedParquet.js` is the browser side
  (both modes browser-tested; wrong password rejected). CI decrypts via the builder when the plain copy is
  absent and skips the market-day assertions cleanly without a key.
- Honest framing for partners: this stops casual download and crawlers and signals respect for the
  Ministry's unstated terms. It is **not access control** — a static page must hold whatever decrypts.
  Say "the explorer displays derived monthly medians and does not offer the market-day quotes for
  download", not "the data is protected".

## 6. Open

1. Letter to MoALD (KAMIS team) asking for terms of use; the record cannot leave `draft` without it.
2. Move `cdh_local/kenya-market-prices-kamis.yaml` into `hazards_prototype/metadata/cdh/` (pipeline session).
3. Market coordinates: the KAOP ward gazetteer (`https://kaop.co.ke/weather_api/wards`) is the one open option.
4. The scout's `ingest_market_prices_kamis.py` should be retired or rewritten around offsets if the pipeline repo
   wants its own copy.
