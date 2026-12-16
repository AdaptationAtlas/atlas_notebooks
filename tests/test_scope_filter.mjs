const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const PORT = process.env.PORT || 8765;
const BASE_URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;
const ONLY = process.env.ONLY || 'ALL';

const defaultChrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const executablePath = process.env.PLAYWRIGHT_CHROME_PATH || (fs.existsSync(defaultChrome) ? defaultChrome : undefined);
const browser = await chromium.launch({
  headless: true,
  ...(executablePath ? { executablePath } : { channel: 'chrome' })
});

async function runT13() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const tradeReqs = [];
  page.on('request', req => {
    const u = req.url();
    if (/kenya_trade_|kenya_horticulture_|kenya_wdi_fx/.test(u)) tradeReqs.push(u);
  });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(500);

    await page.evaluate(() => window.switchTab('tab-impacts'));
    await page.waitForTimeout(300);

    const sec4Subtabs = await page.evaluate(() => {
      return Array.from(document.querySelectorAll('#stickySubNav .ke-subnav-btn'))
        .filter(b => {
          const cs = window.getComputedStyle(b);
          const r = b.getBoundingClientRect();
          return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0;
        })
        .map(b => b.textContent.trim().replace(/\s+/g, ' '));
    });
    assert.deepEqual(
      sec4Subtabs,
      [
        '4.1 Agricultural Production',
        '4.2 Pasture & Terms of Trade',
        '4.3 Flood Inundation & Asset Exposure',
        '4.4 Humanitarian Appeals'
      ],
      `[T13] County view must have exactly four Section 4 sub-tabs, got ${JSON.stringify(sec4Subtabs)}`
    );

    const bodyScope = await page.evaluate(() => document.body.dataset.scope);
    assert.equal(bodyScope, 'county', `[T13] Default body[data-scope] must be "county", got "${bodyScope}"`);

    // Check every visible tab and sub-tab in County view
    const tabs = ['tab-start', 'tab-profile', 'tab-outlook', 'tab-graphs', 'tab-impacts', 'tab-science', 'tab-methods'];
    for (const t of tabs) {
      await page.evaluate((tabId) => window.switchTab(tabId), t);
      await page.waitForTimeout(250);
    }

    await page.evaluate(() => window.switchTab('tab-impacts'));
    await page.waitForTimeout(250);

    for (const st of ['subtab-production', 'subtab-rangeland', 'subtab-floods', 'subtab-reliefweb']) {
      await page.evaluate((s) => window.switchImpactSubTab(s), st);
      await page.waitForTimeout(250);
      const visibleTradeRoutes = await page.evaluate(() => {
        const els = Array.from(document.querySelectorAll('a, button'));
        return els
          .filter(el => {
            const cs = window.getComputedStyle(el);
            const r = el.getBoundingClientRect();
            if (cs.display === 'none' || cs.visibility === 'hidden' || r.width === 0 || r.height === 0) return false;
            const oc = el.getAttribute('onclick') || '';
            const txt = el.textContent || '';
            return oc.includes('subtab-trade') || /4\.5\s*Kenya-Wide Food Trade/i.test(txt);
          })
          .map(el => el.textContent.trim());
      });
      assert.deepEqual(
        visibleTradeRoutes,
        [],
        `[T13] County view (${st}) must have no visible trade sub-tab, link, or button, found ${JSON.stringify(visibleTradeRoutes)}`
      );
    }

    assert.deepEqual(tradeReqs, [], `[T13] County view must make zero trade requests across all tabs/sub-tabs, got ${JSON.stringify(tradeReqs)}`);
    console.log('[PASS] T13: County view has 4 Section 4 sub-tabs, 0 trade links/buttons, and 0 trade network requests');
  } finally {
    await page.close();
  }
}

async function runT14() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(400);

    const hasScopeBtn = await page.evaluate(() => Boolean(document.getElementById('btnScopeKenya')));
    assert.equal(hasScopeBtn, true, '[T14] Missing #btnScopeKenya scope control in #globalControlsHost');

    await page.click('#btnScopeKenya');
    await page.waitForTimeout(400);

    const visibleMainTabs = await page.evaluate(() => {
      return Array.from(document.querySelectorAll('#mainTabNav .ke-tab-btn'))
        .filter(b => {
          const cs = window.getComputedStyle(b);
          const r = b.getBoundingClientRect();
          return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0;
        })
        .map(b => b.dataset.tab || b.getAttribute('aria-controls'));
    });
    assert.deepEqual(
      visibleMainTabs,
      ['tab-start', 'tab-outlook', 'tab-impacts', 'tab-science', 'tab-methods'],
      `[T14] Kenya view visible main tabs must exclude Sections 1 and 3, got ${JSON.stringify(visibleMainTabs)}`
    );

    // Check Section 0 cards in Kenya view
    const sec0State = await page.evaluate(() => {
      const isVis = (el) => {
        if (!el) return false;
        const cs = window.getComputedStyle(el);
        const r = el.getBoundingClientRect();
        return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
      };
      const visCards = Array.from(document.querySelectorAll('#tab-start .enso-figure-card'))
        .filter(isVis)
        .map(c => c.id);
      return {
        visCards,
        briefVisible: isVis(document.getElementById('section-executive-brief')),
        stepsVisible: isVis(document.querySelector('#tab-start .start-step-grid')),
        heroBriefBtnVisible: isVis(document.getElementById('btnCountyBrief'))
      };
    });
    assert.deepEqual(sec0State.visCards, ['section-kenya-overview-card'], `[T14] Section 0 visible cards in Kenya view must be ["section-kenya-overview-card"], got ${JSON.stringify(sec0State.visCards)}`);
    assert.equal(sec0State.briefVisible, false, '[T14] County brief must be hidden in Kenya view');
    assert.equal(sec0State.stepsVisible, false, '[T14] Three-step guide must be hidden in Kenya view');
    assert.equal(sec0State.heroBriefBtnVisible, false, '[T14] Hero County Brief button must be hidden in Kenya view');

    // Check Section 2 in Kenya view
    await page.evaluate(() => window.switchTab('tab-outlook'));
    await page.waitForTimeout(400);
    const sec2Subtabs = await page.evaluate(() => {
      return Array.from(document.querySelectorAll('#stickySubNav .ke-subnav-btn'))
        .filter(b => {
          const cs = window.getComputedStyle(b);
          const r = b.getBoundingClientRect();
          return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0;
        })
        .map(b => b.dataset.subtab);
    });
    const sec2VisibleCards = [];
    for (const st of sec2Subtabs) {
      await page.evaluate((s) => window.switchOutlookSubTab(s), st);
      await page.waitForTimeout(250);
      const cards = await page.evaluate(() => {
        return Array.from(document.querySelectorAll('#tab-outlook .enso-figure-card'))
          .filter(el => {
            const cs = window.getComputedStyle(el);
            const r = el.getBoundingClientRect();
            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
          })
          .map(el => el.id);
      });
      for (const c of cards) {
        if (!sec2VisibleCards.includes(c)) sec2VisibleCards.push(c);
      }
    }
    assert.deepEqual(
      sec2VisibleCards,
      ['section-mam-teleconnection', 'section-table-2-2', 'section-table-2-3'],
      `[T14] Section 2 visible figure cards in Kenya view must be ["section-mam-teleconnection", "section-table-2-2", "section-table-2-3"], got ${JSON.stringify(sec2VisibleCards)}`
    );

    // Check Section 4 in Kenya view
    await page.evaluate(() => window.switchTab('tab-impacts'));
    await page.waitForTimeout(500);
    const sec4Subtabs = await page.evaluate(() => {
      return Array.from(document.querySelectorAll('#stickySubNav .ke-subnav-btn'))
        .filter(b => {
          const cs = window.getComputedStyle(b);
          const r = b.getBoundingClientRect();
          return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0;
        })
        .map(b => ({ id: b.dataset.subtab, text: b.textContent.trim().replace(/\s+/g, ' '), active: b.classList.contains('active') }));
    });
    assert.deepEqual(
      sec4Subtabs,
      [
        { id: 'subtab-trade', text: 'Food Trade', active: true },
        { id: 'subtab-rangeland', text: 'Cross-Border Trade', active: false },
        { id: 'subtab-reliefweb', text: 'Humanitarian Appeals', active: false }
      ],
      `[T14] Section 4 sub-tabs in Kenya view must be ["Food Trade", "Cross-Border Trade", "Humanitarian Appeals"] with no number chips and Food Trade default, got ${JSON.stringify(sec4Subtabs)}`
    );

    const sec4CardsBySubtab = {};
    for (const st of ['subtab-trade', 'subtab-rangeland', 'subtab-reliefweb']) {
      await page.evaluate((s) => window.switchImpactSubTab(s), st);
      await page.waitForTimeout(300);
      sec4CardsBySubtab[st] = await page.evaluate(() => {
        return Array.from(document.querySelectorAll('#tab-impacts .enso-figure-card'))
          .filter(el => {
            const cs = window.getComputedStyle(el);
            const r = el.getBoundingClientRect();
            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
          })
          .map(el => el.id);
      });
    }
    assert.deepEqual(
      sec4CardsBySubtab,
      {
        'subtab-trade': ['section-trade-card', 'section-trade-partners-card', 'section-trade-baskets-card', 'section-trade-context-card'],
        'subtab-rangeland': ['section-xbt-trade-card'],
        'subtab-reliefweb': ['section-reliefweb-card']
      },
      `[T14] Section 4 visible cards by sub-tab in Kenya view mismatch: ${JSON.stringify(sec4CardsBySubtab)}`
    );

    console.log('[PASS] T14: Kenya view visible tabs, sub-tabs, and card IDs match A4 and A5');
  } finally {
    await page.close();
  }
}

async function runT15() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(400);

    // Select Kakamega
    await page.evaluate(() => {
      const sel = document.querySelector('#globalControlsHost select');
      if (sel) {
        const opt = Array.from(sel.options).find(o => o.textContent.trim() === 'Kakamega');
        if (opt) sel.value = opt.value;
        sel.dispatchEvent(new Event('input', { bubbles: true }));
        sel.dispatchEvent(new Event('change', { bubbles: true }));
      }
    });
    await page.waitForTimeout(500);

    const hasScopeBtn = await page.evaluate(() => Boolean(document.getElementById('btnScopeKenya')));
    assert.equal(hasScopeBtn, true, '[T15] Missing #btnScopeKenya button');
    await page.click('#btnScopeKenya');
    await page.waitForTimeout(400);

    const countySelState = await page.evaluate(() => {
      const sel = document.querySelector('#globalControlsHost select');
      const selectedText = sel && sel.selectedIndex >= 0 ? sel.options[sel.selectedIndex].textContent.trim() : '';
      return { disabled: Boolean(sel?.disabled), value: selectedText };
    });
    assert.equal(countySelState.disabled, true, '[T15] County select must be disabled in Kenya view');
    assert.equal(countySelState.value, 'Kakamega', `[T15] Disabled county select must still show "Kakamega", got "${countySelState.value}"`);

    const visibleTabs = ['tab-start', 'tab-outlook', 'tab-impacts', 'tab-science', 'tab-methods'];
    for (const t of visibleTabs) {
      await page.evaluate((tabId) => window.switchTab(tabId), t);
      await page.waitForTimeout(350);
      const subBtns = await page.evaluate(() => {
        return Array.from(document.querySelectorAll('#stickySubNav .ke-subnav-btn'))
          .filter(b => {
            const cs = window.getComputedStyle(b);
            const r = b.getBoundingClientRect();
            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0;
          })
          .map(b => b.dataset.subtab);
      });
      const subList = subBtns.length ? subBtns : [null];
      for (const st of subList) {
        if (st) {
          await page.evaluate((subId) => window.scrollToSubSection(subId), st);
          await page.waitForTimeout(350);
        }
        const leakCheck = await page.evaluate(() => {
          const isVis = (el) => {
            if (!el) return false;
            if (el.closest('details:not([open])') && !el.closest('summary')) return false;
            const cs = window.getComputedStyle(el);
            const r = el.getBoundingClientRect();
            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0;
          };
          const visCountySpans = Array.from(document.querySelectorAll('.county-name-txt'))
            .filter(isVis)
            .map(el => el.textContent.trim());
          const leaks = [];
          const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode())) {
            if (!node.nodeValue || !/Kakamega/i.test(node.nodeValue)) continue;
            const p = node.parentElement;
            if (!p) continue;
            if (p.closest('#globalControlsHost') || p.closest('#stickyMobileSummary')) continue;
            if (isVis(p)) {
              leaks.push(`${p.tagName.toLowerCase()}: "${node.nodeValue.trim().slice(0, 80)}"`);
            }
          }
          return { visCountySpans, leaks };
        });
        assert.deepEqual(
          leakCheck.visCountySpans,
          [],
          `[T15] (${t}/${st}) No .county-name-txt span may be visible in Kenya view, found ${JSON.stringify(leakCheck.visCountySpans)}`
        );
        assert.deepEqual(
          leakCheck.leaks,
          [],
          `[T15] (${t}/${st}) Visible text in Kenya view must not contain "Kakamega" outside the disabled county select, found ${JSON.stringify(leakCheck.leaks)}`
        );
      }
    }
    console.log('[PASS] T15: Zero Kakamega text leaks and zero visible .county-name-txt spans across all Kenya-visible tabs and sub-tabs');
  } finally {
    await page.close();
  }
}

async function runT16() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(500);

    const briefBefore = await page.evaluate(() => document.getElementById('sec0ExecutiveBriefHost')?.innerText.trim() || '');
    assert.ok(briefBefore.includes('Marsabit'), '[T16] Initial brief must be for Marsabit');

    const hasScopeBtn = await page.evaluate(() => Boolean(document.getElementById('btnScopeKenya')));
    assert.equal(hasScopeBtn, true, '[T16] Missing #btnScopeKenya button');

    const reqsDuringSwitch = [];
    const listener = req => reqsDuringSwitch.push(req.url());
    page.on('request', listener);

    await page.click('#btnScopeKenya');
    await page.waitForTimeout(400);
    await page.click('#btnScopeCounty');
    await page.waitForTimeout(400);

    page.off('request', listener);
    assert.deepEqual(reqsDuringSwitch, [], `[T16] Scope change alone must make zero network requests, got ${JSON.stringify(reqsDuringSwitch)}`);

    const briefAfter = await page.evaluate(() => document.getElementById('sec0ExecutiveBriefHost')?.innerText.trim() || '');
    assert.equal(briefAfter, briefBefore, '[T16] Marsabit county brief must be identical before and after a visit to the Kenya view');
    console.log('[PASS] T16: Marsabit county brief is identical after round-trip to Kenya view, with 0 network requests');
  } finally {
    await page.close();
  }
}

async function runT17() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(400);

    // From County view, hash-link to #section-trade-card must switch to Kenya view
    await page.evaluate(() => { window.location.hash = '#section-trade-card'; });
    await page.waitForTimeout(600);
    const afterTradeHash = await page.evaluate(() => {
      const card = document.getElementById('section-trade-card');
      const r = card?.getBoundingClientRect();
      return {
        scope: document.body.dataset.scope,
        cardVisible: Boolean(card && r && r.width > 0 && r.height > 0 && window.getComputedStyle(card).display !== 'none')
      };
    });
    assert.equal(afterTradeHash.scope, 'kenya', `[T17] #section-trade-card in county view must switch scope to "kenya", got "${afterTradeHash.scope}"`);
    assert.equal(afterTradeHash.cardVisible, true, '[T17] #section-trade-card must be visible after hash navigation');

    // From Kenya view, hash-link to #section-production-card must switch to County view
    await page.evaluate(() => { window.location.hash = '#section-production-card'; });
    await page.waitForTimeout(600);
    const afterProdHash = await page.evaluate(() => {
      const card = document.getElementById('section-production-card');
      const r = card?.getBoundingClientRect();
      return {
        scope: document.body.dataset.scope,
        cardVisible: Boolean(card && r && r.width > 0 && r.height > 0 && window.getComputedStyle(card).display !== 'none')
      };
    });
    assert.equal(afterProdHash.scope, 'county', `[T17] #section-production-card in Kenya view must switch scope to "county", got "${afterProdHash.scope}"`);
    assert.equal(afterProdHash.cardVisible, true, '[T17] #section-production-card must be visible after hash navigation');
    console.log('[PASS] T17: Hash links switch scope both ways (#section-trade-card -> kenya, #section-production-card -> county)');
  } finally {
    await page.close();
  }
}

async function runT18() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const tradeReqs = [];
  page.on('request', req => {
    const u = req.url();
    if (/kenya_trade_|kenya_horticulture_|kenya_wdi_fx/.test(u)) tradeReqs.push(u);
  });
  try {
    await page.goto(`${BASE_URL}?scope=kenya`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(1000);

    const initScope = await page.evaluate(() => document.body.dataset.scope);
    assert.equal(initScope, 'kenya', `[T18] ?scope=kenya must initialize body[data-scope] to "kenya", got "${initScope}"`);
    await page.waitForSelector('#section-kenya-overview-card', { timeout: 20000 });
    assert.deepEqual(tradeReqs, [], `[T18] Kenya view on Section 0 must make zero trade requests, got ${JSON.stringify(tradeReqs)}`);

    for (const t of ['tab-outlook', 'tab-science', 'tab-methods']) {
      await page.evaluate((tabId) => window.switchTab(tabId), t);
      await page.waitForTimeout(300);
    }
    assert.deepEqual(tradeReqs, [], `[T18] Kenya view on Sections 2, 5, 6 must make zero trade requests, got ${JSON.stringify(tradeReqs)}`);

    await page.evaluate(() => window.switchTab('tab-impacts'));
    await page.waitForFunction(() => {
      const el = document.getElementById('fig47KpisHost');
      return el && el.innerText.trim().length > 0;
    }, { timeout: 30000 });

    assert.ok(tradeReqs.length >= 3, `[T18] Trade requests must start when Food Trade is first opened, got ${tradeReqs.length}`);
    console.log('[PASS] T18: Kenya view on Section 0 makes 0 trade requests; trade requests start when Food Trade opens');
  } finally {
    await page.close();
  }
}

async function runT19() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(`${BASE_URL}?scope=kenya`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(1000);
    await page.evaluate(() => {
      window.switchTab('tab-impacts');
      if (typeof window.switchImpactSubTab === 'function') window.switchImpactSubTab('subtab-trade');
    });
    await page.waitForFunction(() => {
      const el = document.getElementById('fig47KpisHost');
      return el && el.innerText.trim().length > 0;
    }, { timeout: 25000 });
    await page.waitForTimeout(500);

    const cardText = await page.evaluate(() => document.getElementById('section-trade-card')?.innerText || '');
    assert.ok(
      cardText.includes('Harvest and imports'),
      `[T19] Figure 4.7 for maize must show "Harvest and imports" view toggle by default`
    );

    // B4 summary numbers for 1990-2024
    const requiredSnippets = [
      '7 shortfall years in 6 episodes',
      '1990', '1993', '1996', '2008', '2009', '2017', '2022',
      '18% to 38%',
      'five of the six episodes',
      '1994', '1997',
      'zero maize imports in 1990 and 1991',
      '22 years outside these windows',
      '6.1%',
      '15.9%',
      '2000',
      '0 of 11 El Niño years',
      '2 of 10 neutral years',
      '5 of 14 La Niña years',
      'Imports also move with prices, policy and stocks. This view shows timing, not cause.'
    ];
    for (const snip of requiredSnippets) {
      assert.ok(cardText.includes(snip), `[T19] Maize view missing required B4 summary text "${snip}". Got:\n${cardText}`);
    }

    // Check data table / index values: 81.5 (2008), 83.9 (2009), 88.7 (2017), 86.0 (2022), 112.3 (2024)
    const tableCheck = await page.evaluate(() => {
      const card = document.getElementById('section-trade-card');
      const details = card?.querySelector('#fig47FooterHost details.plot-caption-details');
      if (details) details.open = true;
      const tblText = card?.querySelector('.plot-data-table')?.innerText || '';
      const titles = Array.from(card?.querySelectorAll('svg title') || []).map(t => t.textContent);
      return { tblText, titles };
    });
    for (const [yr, idxStr] of [['2008', '81.5'], ['2009', '83.9'], ['2017', '88.7'], ['2022', '86.0'], ['2024', '112.3']]) {
      const inTableOrTip = tableCheck.tblText.includes(idxStr) || tableCheck.titles.some(t => t.includes(yr) && t.includes(idxStr));
      assert.ok(inTableOrTip, `[T19] Expected maize harvest index ${idxStr} for ${yr}`);
    }

    // Check windows 2008 to 2010 and 2022 to 2023
    const hasWindows = tableCheck.tblText.includes('2008–2010') || tableCheck.titles.some(t => t.includes('2008–2010')) || cardText.includes('2008–2010') || cardText.includes('2008 to 2010');
    const hasWin22 = tableCheck.tblText.includes('2022–2023') || tableCheck.titles.some(t => t.includes('2022–2023')) || cardText.includes('2022–2023') || cardText.includes('2022 to 2023');
    assert.ok(hasWindows && hasWin22, '[T19] Maize view must identify response windows 2008–2010 and 2022–2023');

    // Check no bar before 1966 ("no baseline" for 1961-1965)
    const pre1966Check = await page.evaluate(() => {
      return typeof window.computeMaizeHarvestSeries === 'function'
        ? window.computeMaizeHarvestSeries().filter(d => d.year < 1966)
        : [];
    });
    assert.equal(pre1966Check.length, 5, '[T19] Expected 5 pre-1966 maize years (1961..1965)');
    assert.ok(
      pre1966Check.every(d => d.harvest_index == null && d.harvest_class === 'no baseline'),
      `[T19] Years 1961-1965 must have null harvest_index and "no baseline", got ${JSON.stringify(pre1966Check)}`
    );

    // Switch to wheat -> toggle must be absent
    await page.evaluate(() => {
      const sel = document.querySelector('#tradeSharedControlsHost select');
      if (sel) {
        sel.value = 'wheat';
        sel.dispatchEvent(new Event('input', { bubbles: true }));
        sel.dispatchEvent(new Event('change', { bubbles: true }));
      }
    });
    await page.waitForTimeout(400);
    const wheatHasHarvestToggle = await page.evaluate(() => {
      const btns = Array.from(document.querySelectorAll('#fig47HeaderControls button'));
      return btns.some(b => {
        const cs = window.getComputedStyle(b);
        const r = b.getBoundingClientRect();
        return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && /Harvest and imports/i.test(b.textContent || '');
      });
    });
    assert.equal(wheatHasHarvestToggle, false, '[T19] "Harvest and imports" view toggle must be absent for wheat');
    console.log('[PASS] T19: Maize "Harvest and imports" view verified against all B4/T19 oracles');
  } finally {
    await page.close();
  }
}

async function runT20() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(400);

    // Select Kakamega then switch to Kenya view
    await page.evaluate(() => {
      const sel = document.querySelector('#globalControlsHost select');
      if (sel) {
        const opt = Array.from(sel.options).find(o => o.textContent.trim() === 'Kakamega');
        if (opt) sel.value = opt.value;
        sel.dispatchEvent(new Event('input', { bubbles: true }));
        sel.dispatchEvent(new Event('change', { bubbles: true }));
      }
    });
    await page.waitForTimeout(300);

    const hasScopeBtn = await page.evaluate(() => Boolean(document.getElementById('btnScopeKenya')));
    assert.equal(hasScopeBtn, true, '[T20] Missing #btnScopeKenya button');
    await page.click('#btnScopeKenya');
    await page.waitForTimeout(300);

    await page.evaluate(() => window.switchTab('tab-impacts'));
    await page.waitForTimeout(400);

    for (const [subId, cardId] of [['subtab-rangeland', 'section-xbt-trade-card'], ['subtab-reliefweb', 'section-reliefweb-card']]) {
      await page.evaluate((s) => window.switchImpactSubTab(s), subId);
      await page.waitForTimeout(800);
      // Both sources have unclear redistribution rights: the chart stays, data export is disabled.
      const csvState = await page.evaluate((cId) => {
        const card = document.getElementById(cId);
        if (!card) return 'missing-card';
        const items = Array.from(card.querySelectorAll('.cdm-split-group button[role="menuitem"]'));
        const csvItem = items.find(el => /CSV/i.test(el.textContent || ''));
        return !csvItem ? 'absent' : (csvItem.disabled ? 'disabled' : 'enabled');
      }, cardId);
      assert.ok(csvState === 'absent' || csvState === 'disabled', `[T20] (${cardId}) CSV export must be disabled for unclear-rights data, got: ${csvState}`);
    }
    console.log('[PASS] T20: Figures 4.4B and 4.6 in Kenya view offer no data (CSV) export');
  } finally {
    await page.close();
  }
}

async function runT21() {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#sec0ExecutiveBriefHost .brief-wrapper', { timeout: 30000 });
    await page.waitForTimeout(400);
    await page.evaluate(() => window.switchTab('tab-impacts'));
    await page.waitForTimeout(400);

    const metrics = await page.evaluate(() => {
      const hasScope = Boolean(document.getElementById('scopeToggleGroup'));
      const shell = document.getElementById('stickyShell');
      const topRow = shell?.querySelector('.ke-sticky-top-row');
      const modeRow = shell?.querySelector('.ke-sticky-mode-row');
      const topItems = [
        document.getElementById('scopeToggleGroup'),
        ...Array.from(document.querySelectorAll('#globalControlsHost form'))
      ].filter(Boolean);
      const topRects = topItems.map(el => el.getBoundingClientRect());
      const topMinTop = Math.min(...topRects.map(r => r.top));
      const topMaxBottom = Math.max(...topRects.map(r => r.bottom));

      const modeItems = [
        document.getElementById('audienceModeToggle'),
        document.getElementById('similarYearsGroup')
      ].filter(Boolean);
      const modeRects = modeItems.map(el => el.getBoundingClientRect());
      const modeMinTop = modeRects.length ? Math.min(...modeRects.map(r => r.top)) : 0;
      const modeMaxBottom = modeRects.length ? Math.max(...modeRects.map(r => r.bottom)) : 0;
      return {
        hasScope,
        topItemCount: topItems.length,
        rowSpan: Math.round(topMaxBottom - topMinTop),
        topRowHeight: Math.round(topRow?.getBoundingClientRect().height || 0),
        modeItemCount: modeItems.length,
        modeRowSpan: Math.round(modeMaxBottom - modeMinTop),
        modeRowPresent: Boolean(modeRow),
        shellHeight: Math.round(shell?.offsetHeight || 0)
      };
    });
    assert.equal(metrics.hasScope, true, '[T21] #scopeToggleGroup must be present in .ke-sticky-top-row');
    assert.equal(metrics.topItemCount, 4, `[T21] Expected 4 global selector controls in .ke-sticky-top-row, got ${metrics.topItemCount}`);
    assert.ok(metrics.rowSpan <= 42, `[T21] Global selector controls at 1280px must sit on one row (rowSpan <= 42px), got ${metrics.rowSpan}px`);
    assert.equal(metrics.modeRowPresent, true, '[T21] .ke-sticky-mode-row must be present');
    assert.equal(metrics.modeItemCount, 2, `[T21] Expected 2 controls (Mode + Similar years) in .ke-sticky-mode-row, got ${metrics.modeItemCount}`);
    assert.ok(metrics.modeRowSpan <= 42, `[T21] Mode + Similar years row at 1280px must sit on one row (modeRowSpan <= 42px), got ${metrics.modeRowSpan}px`);
    assert.ok(metrics.shellHeight <= 236, `[T21] Sticky shell at 1280px in county view must be <= 236px tall, got ${metrics.shellHeight}px`);
    console.log(`[PASS] T21: Desktop 1280 top row (${metrics.topItemCount} controls, rowSpan=${metrics.rowSpan}px), mode row (${metrics.modeItemCount} controls, rowSpan=${metrics.modeRowSpan}px), stickyShell=${metrics.shellHeight}px <= 236px`);
  } finally {
    await page.close();
  }
}

async function runT22() {
  // Run audit_notebook_consistency.py and verify Check 12 (scope declaration audit) exists and passes,
  // and fails when a card lacks data-scope (using a temporary copy in os.tmpdir(), never mutating the repo file)
  const out = execFileSync('python3', ['tools/audit_notebook_consistency.py'], { encoding: 'utf-8' });
  assert.ok(
    out.includes('Check 12:') && out.includes('scope declarations verified'),
    `[T22] audit_notebook_consistency.py must include Check 12 scope declaration audit. Output:\n${out}`
  );
  const qmdPath = 'notebooks/KE-enso-explorer/notebook_v3.qmd';
  const orig = fs.readFileSync(qmdPath, 'utf-8');
  const tmpPath = path.join(os.tmpdir(), `notebook_v3_t22_${process.pid}_${Date.now()}.qmd`);
  try {
    const mutated = orig.replace('id="section-trade-card" data-scope="kenya"', 'id="section-trade-card"');
    assert.notEqual(mutated, orig, '[T22] Expected section-trade-card to carry data-scope="kenya"');
    fs.writeFileSync(tmpPath, mutated, 'utf-8');
    let failedAsExpected = false;
    try {
      execFileSync('python3', ['tools/audit_notebook_consistency.py', '--qmd', tmpPath], { encoding: 'utf-8', stdio: 'pipe' });
    } catch (err) {
      failedAsExpected = true;
    }
    assert.equal(failedAsExpected, true, '[T22] audit_notebook_consistency.py --qmd must fail when a card has no data-scope attribute');
  } finally {
    if (fs.existsSync(tmpPath)) fs.unlinkSync(tmpPath);
  }
  console.log('[PASS] T22: Audit Check 12 fails on temp copy lacking data-scope (source untouched) and passes on the finished notebook');
}

const runners = { T13: runT13, T14: runT14, T15: runT15, T16: runT16, T17: runT17, T18: runT18, T19: runT19, T20: runT20, T21: runT21, T22: runT22 };

try {
  if (ONLY !== 'ALL') {
    await runners[ONLY]();
  } else {
    for (const [id, fn] of Object.entries(runners)) {
      await fn();
    }
  }
} finally {
  await browser.close();
}
