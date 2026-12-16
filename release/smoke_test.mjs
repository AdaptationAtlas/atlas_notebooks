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
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
const inventory = JSON.parse(readFileSync('release/RELEASE_AUDIT.json', 'utf8'));
const cloud = JSON.parse(readFileSync('helpers/atlasCloud.js','utf8').split('export const assets = ')[1].split(';')[0]);
const paths = Object.keys(inventory.private_sha256).filter(path => !(path in cloud));
const folder = process.env.REVIEW_ROOT;
const pwPath = process.env.PLAYWRIGHT_MODULE || 'playwright';
const { chromium } = await import(pwPath);

const BASE = process.env.BASE || 'http://127.0.0.1:8791';
if (folder && !['127.0.0.1', 'localhost'].includes(new globalThis.URL(BASE).hostname)) {
  throw Error('Run automated file selection only against your local static build.');
}
const URL = `${BASE}/notebooks/KE-enso-explorer/notebook_v3.html`;
const TABS = ['tab-start', 'tab-profile', 'tab-outlook', 'tab-graphs', 'tab-impacts', 'tab-science', 'tab-methods'];
const SETTLE = Number(process.env.SETTLE_MS || 6000);

const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME || undefined });
const results = [];

for (const scope of ['county', 'kenya']) {
  const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
  const failed = [];
  const consoleErrors = [];
  await page.route('**/*', route => {
    const url = new globalThis.URL(route.request().url());
    if (folder && (paths.some(path => url.pathname.endsWith('/' + path)) ||
        route.request().postDataBuffer()?.length > 0)) {
      failed.push('Unexpected input request or outbound payload: ' + url.pathname);
      return route.abort();
    }
    if (url.hostname.endsWith('github.io') || url.hostname === 'raw.githubusercontent.com'
        || url.hostname === 'github.com') {
      failed.push('Unapproved runtime dependency: ' + url.href);
      return route.abort();
    }
    return route.continue();
  });
  const cancelledTiles = [];
  page.on('requestfailed', r => {
    const reason = r.failure()?.errorText;
    if (reason === 'net::ERR_ABORTED' && r.url().startsWith('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/')) {
      cancelledTiles.push(r.url());
    } else failed.push((reason || 'failed') + ' ' + r.url());
  });
  page.on('response', r => { if (r.status() >= 400) failed.push(`${r.status()} ${r.url()}`); });
  page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 300)); });
  page.on('pageerror', e => consoleErrors.push(`pageerror: ${String(e).slice(0, 300)}`));

  await page.goto(`${URL}${scope === 'kenya' ? '?scope=kenya' : ''}`, { waitUntil: 'load', timeout: 120000 });
  if (folder) {
    const picker = page.locator('#atlas-review input');
    await picker.setInputFiles(paths.map(path => join(folder, path)));
    await picker.waitFor({state:'detached', timeout:15000});
  }
  await page.waitForTimeout(Math.max(7000, SETTLE));

  await page.waitForSelector('#globalControlsHost select', {state: 'attached', timeout: 30000});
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
      if (sub?.startsWith('3.2 ')) {
        await page.waitForFunction(() => window._sec34RawCogCache?.size === 26 &&
          document.querySelectorAll('#section-raster-grid canvas').length >= 27, null, { timeout: 90000 });
      }
      if (sub === 'Food Trade' || sub === 'Cross-Border Trade') {
        const selector = sub === 'Food Trade' ? '#section-trade-card svg' : '#section-xbt-trade-card svg';
        await page.waitForFunction(([css, n]) => document.querySelectorAll(css).length >= n,
          [selector, sub === 'Food Trade' ? 3 : 11], {timeout: 30000});
      }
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
  results.push({ scope, cancelledTiles, failedRequests: [...new Set(failed)], consoleErrors: [...new Set(consoleErrors)].slice(0, 60) });
  await page.close();
}
await browser.close();
const bad = results.filter(r => 'sub' in r).length !== 50 ||
  results.some(r => (r.consoleErrors && r.consoleErrors.length) || (r.ojsErrors && r.ojsErrors.length) || (r.failedRequests && r.failedRequests.length));
console.log(JSON.stringify(results, null, 2));
process.exit(bad ? 1 : 0);
