// Release smoke test for the Kenya ENSO Explorer.
//
// Serves nothing itself: point it at a running static server for _site.
//   python3 -m http.server 8791 --directory _site &
//   BASE=http://localhost:8791 node release/smoke_test.mjs > smoke.json
//
// Visits every main tab and every visible sub-tab in both County and Kenya
// scope, then records failed requests, console errors, OJS error cells and
// the number of visible figure cards. Exit code 1 if any check fails.
// Playwright: `npm i playwright` (or set PLAYWRIGHT_MODULE to its index.mjs).
const pwPath = process.env.PLAYWRIGHT_MODULE || 'playwright';
const { chromium } = await import(pwPath);

const BASE = process.env.BASE || 'http://localhost:8791';
const URL = `${BASE}/notebooks/KE-enso-explorer/notebook_v3.html`;
const TABS = ['tab-start', 'tab-profile', 'tab-outlook', 'tab-graphs', 'tab-impacts', 'tab-science', 'tab-methods'];
const SETTLE = Number(process.env.SETTLE_MS || 6000);

const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME || undefined });
const results = [];

for (const scope of ['county', 'kenya']) {
  const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
  const failed = [];
  const consoleErrors = [];
  page.on('requestfailed', r => failed.push((r.failure()?.errorText || "failed") + " " + r.url()));
  page.on('response', r => { if (r.status() >= 400) failed.push(`${r.status()} ${r.url()}`); });
  page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 300)); });
  page.on('pageerror', e => consoleErrors.push(`pageerror: ${String(e).slice(0, 300)}`));

  await page.goto(`${URL}${scope === 'kenya' ? '?scope=kenya' : ''}`, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(SETTLE);

  for (const tab of TABS) {
    const shown = await page.evaluate(t => {
      const btn = document.querySelector(`[data-tab="${t}"]`);
      if (!btn) return false;
      const cs = getComputedStyle(btn);
      return cs.display !== 'none' && cs.visibility !== 'hidden';
    }, tab);
    if (!shown) { results.push({ scope, tab, hidden: true }); continue; }
    await page.evaluate(t => window.switchTab && window.switchTab(t), tab);
    await page.waitForTimeout(SETTLE);
    const subs = await page.evaluate(() => Array.from(document.querySelectorAll('#stickySubNav .ke-subnav-btn'))
      .filter(b => { const r = b.getBoundingClientRect(); return getComputedStyle(b).display !== 'none' && r.width > 0; })
      .map(b => b.textContent.trim().replace(/\s+/g, ' ')));
    const targets = subs.length ? subs : [null];
    for (const sub of targets) {
      if (sub) {
        await page.evaluate(label => {
          const b = Array.from(document.querySelectorAll('#stickySubNav .ke-subnav-btn'))
            .find(x => x.textContent.trim().replace(/\s+/g, ' ') === label);
          b && b.click();
        }, sub);
        await page.waitForTimeout(SETTLE);
      }
      // The raster grid streams multiple years and can outlast the tab delay.
      await page.locator('#rasterProgressCount').waitFor({ state: 'hidden', timeout: 90000 });
      const state = await page.evaluate(() => {
        const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
        const errs = Array.from(document.querySelectorAll('.observablehq--error')).filter(vis)
          .map(e => e.textContent.trim().slice(0, 160));
        const cards = Array.from(document.querySelectorAll('.enso-figure-card')).filter(vis).length;
        return { errs, cards };
      });
      results.push({ scope, tab, sub, visibleCards: state.cards, ojsErrors: state.errs });
    }
  }
  results.push({ scope, failedRequests: [...new Set(failed)], consoleErrors: [...new Set(consoleErrors)].slice(0, 60) });
  await page.close();
}
await browser.close();
const bad = results.some(r => (r.ojsErrors && r.ojsErrors.length) || (r.failedRequests && r.failedRequests.length));
console.log(JSON.stringify(results, null, 2));
process.exit(bad ? 1 : 0);
