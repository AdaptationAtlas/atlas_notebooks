# Dispatch — Lazy Tab Query Loading & Reactive Viewport Gating Architecture (KE-48 Tier 3, D61) & GitHub Pages Deployment Sync

**From:** KE-ENSO notebook session, 2026-10-13 · **To:** Pete Steward · **Branch:** `dev/KE-enso-explorer`  
**Issues:** KE-48 (Tier 3) · **Decisions:** D58, D61 · **Live Review Edition:** [https://peetmate.github.io/ke-enso-explorer/](https://peetmate.github.io/ke-enso-explorer/)

---

## 1. Executive Summary & Objective

This work session resolved the primary performance and data optimization milestone identified in the external expert due diligence review (Dr. Aniruddha Ghosh, KE-48 Tier 3) and completed a full production sync to Pete Steward's personal GitHub Pages repository:

1. **Lazy Tab Query Loading & Reactive Viewport Gating (Decision D61, Issue KE-48 Tier 3, commit `7d5193a`):**
   Eliminated eager DuckDB-WASM parquet header sniffing across unvisited tabs. On initial boot, the notebook previously issued 56 range requests downloading metadata for every registered table. By encapsulating DuckDB client instantiations behind reactive `isTabVisited(tabId)` gates, initial parquet requests were slashed from **56 down to 13** (a **77% reduction** in initial dataset network requests), dramatically improving initial load time and bandwidth efficiency for county officers operating on low-bandwidth ASAL connections.
2. **Governance Asset Purge (Decision D58, commit `a4dbb89`):**
   Purged the prohibited legacy `images/gates-foundation-logo.svg` asset and its compiled output in `_site/images/`, strictly enforcing Decision D58 (zero visual logos for the Gates Foundation across the platform and repository).
3. **Personal GitHub Pages Deployment Sync (commit `29c0201` on `peetmate/ke-enso-explorer`):**
   Synchronized the compiled distribution bundle (`_site/`) to `https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html`. The GitHub Actions build passed cleanly (`38374316104`, elapsed 32s).
4. **Live Verification & Zero Console Errors:**
   Automated Playwright test suite against the live deployment URL confirmed:
   - Initial boot fetches strictly the 13 Section 0 parquets.
   - Deferred parquets (e.g., `market_prices.parquet`, `knbs_napr_county_production.parquet`, `reliefweb_county.parquet`) are fetched on-demand only upon active navigation to their respective tabs.
   - Zero console errors and zero runtime exceptions across all tab transitions, subtab navigations, and dynamic county changes (Marsabit $\leftrightarrow$ Turkana).

---

## 2. Technical Architecture: Lazy Tab Query Loading (Decision D61)

### A. The Root Cause: DuckDB-WASM Eager Range Requests
In Observable JS, defining a table client at the top level:
```javascript
dbMarket = DuckDBClient.of({ prices: FileAttachment("market_prices.parquet") })
```
causes Observable to eagerly instantiate the DuckDB client upon script initialization. DuckDB-WASM immediately dispatches HTTP range requests sniffing the parquet footer and dictionary headers, even if downstream queries are wrapped in conditional `if (activeTab === ...)` statements. For a data-dense application serving 17+ core analytical layers, this triggered 56 network requests on initial page load.

### B. Reactive Viewport Gating Pattern
We established a clean architectural pattern decoupling client creation from initial page load:

1. **Reactive Tab Tracker Generator (`viewof tabTracker`):**
   Tracks visited tabs via `window.visitedTabs = new Set(['tab-start'])` and listens to `tabvisited` custom events dispatched by `window.switchTab` and URL hash changes:
   ```javascript
   viewof tabTracker = {
     const state = { visited: window.visitedTabs ? Array.from(window.visitedTabs) : ['tab-start'] };
     const gen = (function* () {
       yield state;
       while (true) {
         yield new Promise(resolve => {
           const handler = (e) => {
             state.visited = e.detail && e.detail.visited ? e.detail.visited : Array.from(window.visitedTabs || []);
             window.removeEventListener('tabvisited', handler);
             resolve(state);
           };
           window.addEventListener('tabvisited', handler);
         });
       }
     })();
     return gen;
   }
   ```

2. **Gated Client Instantiation (`isTabVisited`):**
   Heavy DuckDB clients are wrapped in a reactive gate that returns `null` until the parent tab has been visited by the user:
   ```javascript
   dbMarket = {
     tabTracker; // Reactive dependency
     if (!isTabVisited("tab-impacts")) return null;
     return DuckDBClient.of({ prices: FileAttachment("market_prices.parquet") });
   }
   ```

3. **Defensive Downstream Query Hardening:**
   Downstream reactive queries that query `dbMarket`, `dbNdvi`, `dbRw`, or `dbKnbs` check for client availability before executing SQL:
   ```javascript
   totRows = {
     if (!dbMarket) return [];
     return dbMarket.query(`SELECT ... FROM prices WHERE ...`);
   }
   ```
   This prevents null-reference runtime exceptions during initial boot or when users navigate between tabs.

4. **14 Heavy Datasets Deferred:**
   The following datasets are now deferred until their respective tab is activated:
   * `reliefweb_county.parquet`
   * `market_prices.parquet`
   * `faostat_detrended.parquet`
   * `ipc_county.parquet`
   * `acled_conflict.parquet`
   * `ndvi_county.parquet`
   * `xbt_trade.parquet`
   * `knbs_napr_county_production.parquet`
   * `knbs_napr_livestock.parquet`
   * `knbs_napr_livestock_products.parquet`
   * `harveststat_county_production.parquet`
   * `kmd_cap_county_active.parquet`
   * `chirps_county_monthly.parquet`
   * `gesi_v2.parquet`

---

## 3. Deployment Summary

| Repository | Branch | Commit | Message |
| :--- | :--- | :--- | :--- |
| `atlas_nb-KE-enso` (Working Copy) | `dev/KE-enso-explorer` | `7d5193a` | `perf(lazy-loading): implement lazy tab query loading and reactive viewport gating (KE-48 Tier 3)` |
| `atlas_nb-KE-enso` (Working Copy) | `dev/KE-enso-explorer` | `a4dbb89` | `chore(governance): purge prohibited Gates logo asset per Decision D58` |
| `peetmate/ke-enso-explorer` (Personal Pages) | `main` | `29c0201` | `deploy: sync KE-48 Tier 3 lazy loading, D58 logo purge, and Fig 3.5 OSM overhaul` |

**Deployment Boundary Discipline:**  
Per strict operational guidelines, **zero pushes and zero pull requests were made to `origin` (`AdaptationAtlas/atlas_notebooks`)**. All public review hosting remains isolated to Pete Steward's personal repository.

---

## 4. Verification & Validation Evidence

### A. CI Automated Release Assertions (`tools/ci_release_assertions.py`)
- **Academic DOIs:** All 18 registered Handle/Crossref DOIs validated (rc=0).
- **Parquet Schemas:** All 5 core served parquet schemas, bounds, and date horizons verified.
- **Cross-Tab Value Equality:** 100% passing across Section 0 Brief, Section 2 Outlook, Section 3 Evidence, and Section 4 Impacts.

### B. Live Playwright Test Suite (`scratch/verify_live_deploy.mjs`)
- **Live URL:** `https://peetmate.github.io/ke-enso-explorer/notebooks/KE-enso-explorer/notebook_v3.html`
- **Initial Load:** HTTP 200; Section 0 Executive County Brief rendered with verified Marsabit population (`459,785`) and analogue consensus (`6 of 8 seasons (75%) were Wet`).
- **Parquet Request Count:** Strictly 13 parquets requested on boot (0 deferred parquets fetched).
- **Tab Switching & Lazy Trigger:** Switching to Tab 4 (Impacts) dynamically fetched `market_prices.parquet` and rendered Figure 4.4B cleanly. Total parquets grew to 26 on demand.
- **Dynamic Reactivity:** County switch to Turkana updated Section 0 census headcounts to `926,976` and adjusted baseline climatology and analogues synchronously.
- **Console Errors:** **0 console errors** and 0 unhandled exceptions across the entire session.
