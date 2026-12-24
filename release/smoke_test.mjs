// Release smoke test for the Kenya ENSO Explorer.
//
// This checks navigation and selected data values. It does not certify full release parity.
// Serves nothing itself: point it at a running static server for _site.
//   python3 -m http.server 8791 --directory _site &
//   BASE=http://localhost:8791 node release/smoke_test.mjs > smoke.json
//
// Visits every main tab and every visible sub-tab in both County and Kenya
// scope, then records failed requests, console errors, OJS error cells and
// the number of visible figure cards. Exit code 1 if any check fails.
// Playwright: `npm i playwright` (or set PLAYWRIGHT_MODULE to its index.mjs).
import {readFileSync} from 'node:fs';

const inventory = JSON.parse(readFileSync('release/RELEASE_AUDIT.json', 'utf8'));
const cloud = JSON.parse(readFileSync('helpers/atlasCloud.js','utf8').split('export const assets = ')[1].split(';')[0]);
const paths = [...Object.keys(inventory.private_sha256).filter(path => !(path in cloud)),
  ...Object.keys(inventory.retired_sha256)];
const pwPath = process.env.PLAYWRIGHT_MODULE || 'playwright';
const { chromium } = await import(pwPath);

const BASE = process.env.BASE || 'http://127.0.0.1:8791';
const URL = `${BASE}/notebooks/KE-enso-explorer/notebook_v3.html`;
const TABS = ['tab-start', 'tab-profile', 'tab-outlook', 'tab-graphs', 'tab-impacts', 'tab-science', 'tab-methods'];
const SETTLE = Number(process.env.SETTLE_MS || 6000);

const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME || undefined });
const results = [];

for (const scope of ['county', 'kenya']) {
  const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
  const failed = [];
  const consoleErrors = [];
  {
    const session = await page.context().newCDPSession(page);
    await session.send("Network.enable");
    await session.send("Network.setBlockedURLs", {urls: ["*://peetmate.github.io/*", "*://raw.githubusercontent.com/peetmate/*", "*://github.com/peetmate/*"]});
  }
  page.on("request", req => {
    if (/peetmate/i.test(req.url())) failed.push("Unexpected personal host request");
    const path = new globalThis.URL(req.url()).pathname;
    if (paths.some(key => path.endsWith("/"+key))) failed.push("Excluded request: "+path);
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
  await page.waitForTimeout(Math.max(7000, SETTLE));

  await page.waitForFunction(()=>document.querySelectorAll('#globalControlsHost select').length>=3,null,{timeout:75000});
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
    await page.waitForFunction(() => !document.querySelector('.observablehq--running'), null, {timeout:90000});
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
      await page.waitForFunction(()=>!document.querySelector('.observablehq--running'),null,{timeout:90000});
      await page.locator('#rasterProgressCount').waitFor({state:'hidden', timeout:90000});
      // The raster grid streams multiple years and can outlast the tab delay.
      if (sub?.startsWith('3.2 ')) {
        await page.waitForFunction(() => window._sec34RawCogCache?.size === 26 &&
          document.querySelectorAll('#section-raster-grid canvas').length >= 27, null, { timeout: 90000 });
      }
      if (sub === 'Food Trade' || sub === 'Cross-Border Trade') {
        const selector = sub === 'Food Trade' ? '#section-trade-card svg' : '#section-xbt-trade-card svg';
        await page.waitForFunction(([css, n]) => document.querySelectorAll(css).length >= n,
          [selector, sub === 'Food Trade' ? 3 : 11], {timeout: 30000}).catch(() => failed.push('Missing chart content: '+sub));
      }
      if (sub?.startsWith('1.3 ')) {
        const valid = await page.evaluate(() => {
          const xml = new DOMParser().parseFromString(window.buildGesiSvg(), 'image/svg+xml');
          return !xml.querySelector('parsererror') && xml.querySelectorAll('text').length > 2;
        });
        if (!valid) failed.push('Malformed or empty gender SVG');
      }
      const expected = sub?.startsWith('3.1 ') ? ['18,332', '4.0%', '2,538.3']
        : sub?.startsWith('3.3 ') ? ['8,574 people exposed', '1.7% of population']
        : sub === 'Cross-Border Trade' ? ['2011 Crisis', '2017 Crisis', '2022 Peak Drought', '82.3%']
        : [];
      if (expected.length) {
        const content = await page.locator('body').innerText();
        for (const value of expected) {
          if (!content.includes(value)) failed.push('Missing value in ' + sub + ' — ' + value);
        }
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
