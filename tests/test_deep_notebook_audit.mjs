// Deep live-DOM consistency audit for notebook_v3 (D64 card contract, cross-tab
// climatology equality, provenance drawer resolution, visible bad tokens, console errors).
// Exits 1 on any failure so it can gate releases.
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
import fs from 'fs';

const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;
const defaultExecPath = undefined;
const executablePath = process.env.PLAYWRIGHT_CHROME_PATH || defaultExecPath;

// Only third-party analytics noise is ignored. Data 404s (e.g. unbaked COG years) MUST fail.
const IGNORED_CONSOLE = [/gc\.zgo\.at/, /count\.js/];

const failures = [];
const fail = (msg) => { failures.push(msg); console.log(`  [FAIL] ${msg}`); };
const pass = (msg) => console.log(`  [PASS] ${msg}`);

async function run() {
  const browser = await chromium.launch({ headless: true, ...(executablePath ? { executablePath } : {}) });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });

  const consoleErrors = [];
  page.on('console', (msg) => {
    if (msg.type() !== 'error') return;
    const txt = msg.text();
    if (!IGNORED_CONSOLE.some((re) => re.test(txt))) consoleErrors.push(txt);
  });
  page.on('pageerror', (err) => consoleErrors.push(`pageerror: ${err.message}`));
  page.on('response', (res) => {
    if (res.status() >= 400 && !IGNORED_CONSOLE.some((re) => re.test(res.url()))) {
      consoleErrors.push(`HTTP ${res.status()} ${res.url()}`);
    }
  });

  await page.goto(URL, { waitUntil: 'networkidle', timeout: 90000 });
  await page.waitForTimeout(3000);

  const subtabs = {
    'tab-profile': ['switchProfileSubTab', ['subtab-profile-11', 'subtab-profile-12', 'subtab-profile-13']],
    'tab-outlook': ['switchOutlookSubTab', ['subtab-outlook-21', 'subtab-outlook-22', 'subtab-outlook-23', 'subtab-outlook-24']],
    'tab-graphs': ['switchClimateSubTab', ['subtab-climate-31', 'subtab-climate-32', 'subtab-climate-33']],
    'tab-impacts': ['switchImpactSubTab', ['subtab-production', 'subtab-rangeland', 'subtab-floods', 'subtab-reliefweb', 'subtab-trade']],
  };
  for (const t of ['tab-start', 'tab-profile', 'tab-outlook', 'tab-graphs', 'tab-impacts', 'tab-science', 'tab-methods']) {
    await page.evaluate((id) => window.switchTab && window.switchTab(id), t);
    await page.waitForTimeout(1200);
    if (subtabs[t]) {
      const [fn, ids] = subtabs[t];
      for (const s of ids) {
        await page.evaluate(([f, id]) => window[f] && window[f](id), [fn, s]);
        await page.waitForTimeout(800);
      }
    }
  }
  await page.waitForTimeout(2500);

  // 1. D64 card contract
  console.log('=== 1. D64 CARD CONTRACT ===');
  const cards = await page.evaluate(() => Array.from(document.querySelectorAll('.enso-figure-card')).map((card, i) => {
    const clone = card.cloneNode(true);
    clone.querySelectorAll('code, pre, .sourceCode, script, style').forEach((n) => n.remove());
    const text = clone.textContent || '';
    return {
      label: `${card.querySelector('.enso-figure-number')?.textContent?.trim() || 'NO_NUM'} (${card.id || `no-id-${i}`})`,
      moreDetails: card.querySelectorAll('details.enso-more-details').length,
      sourceBtn: Boolean(card.querySelector('.enso-source-method-button')),
      headerProvBtn: Boolean(card.querySelector('.enso-figure-header .provenance-link-btn')),
      hasNumber: Boolean(card.querySelector('.enso-figure-number')),
      badTokens: ['NaN', 'undefined', '[object Object]'].filter((tok) =>
        tok === '[object Object]' ? text.includes(tok) : new RegExp(`\\b${tok}\\b`).test(text)),
    };
  }));
  for (const c of cards) {
    const flags = [];
    const isOrientationCard = c.label.includes('(section-kenya-overview-card)');
    if (!isOrientationCard) {
      if (c.moreDetails !== 1) flags.push(`enso-more-details=${c.moreDetails}`);
      const isAdvisoryTable = /Table 2\.(1B|2|3)/.test(c.label);
      if (!c.sourceBtn && !isAdvisoryTable) flags.push('no .enso-source-method-button');
      if (c.headerProvBtn) flags.push('header .provenance-link-btn');
      if (!c.hasNumber) flags.push('no .enso-figure-number');
    }
    if (c.badTokens.length) flags.push(`bad tokens: ${c.badTokens.join(',')}`);
    flags.length ? fail(`${c.label}: ${flags.join('; ')}`) : pass(c.label);
  }

  // 2. Cross-tab climatology equality (Sec 0 strip, Sec 1.1 tile, Sec 3 baseline card)
  console.log('\n=== 2. CROSS-TAB CLIMATOLOGY ===');
  const ct = await page.evaluate(() => ({
    sec0: document.querySelector('.brief-admin-strip')?.innerText || '',
    sec1: document.getElementById('metric-sub-rainfall')?.innerText || '',
    sec3: document.getElementById('sec3SubcountyCompareHost')?.innerText || '',
  }));
  const grab = (txt, re) => { const m = txt.replace(/\s+/g, ' ').match(re); return m ? Math.round(parseFloat(m[1])) : null; };
  const vals = {
    'Sec 0': [grab(ct.sec0, /MAM:\s*([\d.]+)\s*mm/), grab(ct.sec0, /OND:\s*([\d.]+)\s*mm/)],
    'Sec 1.1': [grab(ct.sec1, /MAM:\s*([\d.]+)\s*mm/), grab(ct.sec1, /OND:\s*([\d.]+)\s*mm/)],
    'Sec 3': [grab(ct.sec3, /MAM\) NORMAL\s*([\d.]+)\s*mm/i), grab(ct.sec3, /OND\) NORMAL\s*([\d.]+)\s*mm/i)],
  };
  console.log('  MAM/OND normals:', JSON.stringify(vals));
  const flat = Object.values(vals).flat();
  if (flat.some((v) => v == null)) fail('Could not parse one or more climatology values');
  else if (new Set(Object.values(vals).map((v) => v.join('/'))).size !== 1) fail('Climatology normals disagree across tabs');
  else pass(`Climatology normals identical across tabs (MAM ${vals['Sec 0'][0]} mm / OND ${vals['Sec 0'][1]} mm)`);

  // 3. Provenance drawer keys
  console.log('\n=== 3. PROVENANCE DRAWER ===');
  const drawer = await page.evaluate(() => {
    const keys = new Set();
    document.querySelectorAll('[onclick*="openMethodDrawer"]').forEach((b) => {
      const m = b.getAttribute('onclick').match(/openMethodDrawer\(\s*['"]([^'"]+)['"]\s*\)/);
      if (m) keys.add(m[1]);
    });
    const out = [];
    for (const k of keys) {
      window.openMethodDrawer(k);
      const body = document.getElementById('drawer-body')?.innerText || '';
      out.push({ k, len: body.length, invalid: /DOES NOT VALIDATE|not found|unknown key/i.test(body) });
    }
    window.closeDrawer && window.closeDrawer();
    return out;
  });
  for (const d of drawer) {
    (d.invalid || d.len < 200) ? fail(`drawer '${d.k}' (len=${d.len}, invalid=${d.invalid})`) : pass(`drawer '${d.k}'`);
  }

  // 4. Visible bad tokens outside cards (skip code echo, hidden nodes)
  console.log('\n=== 4. VISIBLE TEXT SCAN ===');
  const bad = await page.evaluate(() => {
    const hits = [];
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      const p = n.parentElement;
      if (!p || p.closest('script, style, code, pre, .sourceCode, .cell-code, details:not([open])')) continue;
      if (!p.getClientRects().length || getComputedStyle(p).visibility === 'hidden') continue;
      if (/\bNaN\b|\bundefined\b|\[object Object\]/.test(n.nodeValue)) {
        hits.push(`${p.closest('[id]')?.id || p.tagName}: ${n.nodeValue.trim().slice(0, 80)}`);
      }
    }
    return hits;
  });
  bad.length ? bad.forEach((b) => fail(`visible token -> ${b}`)) : pass('No visible NaN/undefined/[object Object]');

  // 4b. Review Mode toggle visibility & highlight box fixed-positioning contract
  console.log('\n=== 4b. REVIEW MODE TOGGLE CONTRACT ===');
  const reviewCheck = await page.evaluate(() => {
    localStorage.setItem('ke_enso_feedback_items', JSON.stringify([{ id: 'test-1', comment: 'test note' }]));
    window.loadFeedbackNotes();
    window.toggleReviewMode(true);
    const dispOn = getComputedStyle(document.getElementById('fbFabContainer')).display;
    const hlPos = getComputedStyle(document.getElementById('fbHighlightBox')).position;
    window.toggleReviewMode(false);
    const dispOff = getComputedStyle(document.getElementById('fbFabContainer')).display;
    localStorage.removeItem('ke_enso_feedback_items');
    window.loadFeedbackNotes();
    return { dispOn, dispOff, hlPos };
  });
  (reviewCheck.dispOn === 'flex' && reviewCheck.dispOff === 'none' && reviewCheck.hlPos === 'fixed')
    ? pass(`Review Mode toggle (${reviewCheck.dispOn}/${reviewCheck.dispOff}) & highlight box (${reviewCheck.hlPos}) verified`)
    : fail(`Review Mode mismatch: on=${reviewCheck.dispOn}, off=${reviewCheck.dispOff}, hlPos=${reviewCheck.hlPos}`);

  // 5. Console / network errors
  console.log('\n=== 5. CONSOLE & NETWORK ===');
  consoleErrors.length ? consoleErrors.forEach((e) => fail(e)) : pass('0 console/page/HTTP errors');

  await browser.close();
  console.log(`\n${failures.length ? `DEEP AUDIT FAILED: ${failures.length} issue(s)` : 'DEEP AUDIT PASSED'}`);
  process.exit(failures.length ? 1 : 0);
}

run().catch((e) => { console.error(e); process.exit(1); });
