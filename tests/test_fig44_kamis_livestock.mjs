import { chromium } from '/tmp/pw-verify/node_modules/playwright/index.mjs';
import fs from 'fs';

// Figure 4.4 — MoALD KAMIS live-animal expansion (KE-50).
// Verifies in a real headless browser that:
//   1. the Commodity picker offers the four KAMIS species for a pastoral county,
//   2. selecting Camels renders Panel A from the union parquet and Panel C from the
//      market-day parquet (grade / sex KPI strip + dot plot),
//   3. the D60 `.kamis-year-span` is data-driven (not the static fallback),
//   4. the FEWS NET terms-of-trade panel still renders for the default goat/maize legs,
//   5. the provenance drawer resolves `market_prices_kamis`,
//   6. zero console errors across the whole flow.
// Run after `quarto render` with `_site/` served on PORT (default 4333).

const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;
const defaultExecPath = '/Users/pstewarda/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell';
const executablePath = process.env.PLAYWRIGHT_CHROME_PATH || (fs.existsSync(defaultExecPath) ? defaultExecPath : undefined);

const KAMIS_PRODUCTS = ['Cattle (Live, all grades)', 'Sheep (Live, all grades)', 'Goats (Live, all grades)', 'Camels (Live, all grades)'];

async function selectByText(page, selectHandle, text) {
  // Observable Inputs.select option values are INDICES; pick by visible text.
  await page.evaluate(([sel, t]) => {
    const opt = [...sel.options].find((o) => o.textContent.trim() === t);
    if (!opt) throw new Error(`option "${t}" not found`);
    sel.value = opt.value;
    sel.dispatchEvent(new Event('input', { bubbles: true }));
    sel.dispatchEvent(new Event('change', { bubbles: true }));
  }, [selectHandle, text]);
}

async function run() {
  console.log(`Figure 4.4 KAMIS livestock suite at ${URL}`);
  const browser = await chromium.launch({ headless: true, ...(executablePath ? { executablePath } : {}) });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const consoleErrors = [];
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', (e) => consoleErrors.push(`pageerror: ${e.message}`));
  let failures = 0;
  const check = (ok, msg) => { console.log(`${ok ? '  ✓' : '  ✗'} ${msg}`); if (!ok) failures++; };

  try {
    await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(5000);

    // --- open Section 4 (impacts tab) and let the gated price client load ---------
    await page.evaluate(() => { if (typeof window.switchTab === 'function') window.switchTab('tab-impacts'); });
    await page.waitForTimeout(1500);
    // Figure 4.4 lives in the "Pasture & Terms of Trade" sub-tab pane (#subtab-rangeland)
    await page.evaluate(() => { if (typeof window.switchImpactSubTab === 'function') window.switchImpactSubTab('subtab-rangeland'); });
    await page.waitForSelector('#sec32ControlsHost select', { timeout: 90000 });
    await page.waitForFunction(() => {
      const h = document.querySelector('#plotPricesHost');
      return h && h.querySelector('svg');
    }, { timeout: 120000 });

    // County is Marsabit by default: goat/maize ToT legs + KAMIS species should all be offered.
    const productSel = await page.$('#sec32ControlsHost select');
    const options = await page.evaluate((s) => [...s.options].map((o) => o.textContent.trim()), productSel);
    console.log(`  Commodity options: ${options.join(' | ')}`);
    for (const p of KAMIS_PRODUCTS) check(options.includes(p), `picker offers "${p}"`);
    check(options.includes('Goats (Local Quality)') && options.includes('Maize Grain (White)'), 'FEWS NET ToT legs still offered');

    // --- Panel B (ToT) present for the default product ----------------------------
    const hostTextDefault = await page.$eval('#plotPricesHost', (el) => el.textContent);
    check(/Terms of Trade/i.test(hostTextDefault), 'Panel B terms-of-trade renders for the default FEWS NET product');
    check(!/Market-Day Quotes Behind the Medians/i.test(hostTextDefault), 'Panel C absent for a FEWS NET product');

    // --- D60 span is data-driven ---------------------------------------------------
    const kamisSpan = await page.$eval('.kamis-year-span', (el) => el.textContent.trim());
    check(/^20\d\d–20\d\d$/.test(kamisSpan) && kamisSpan.startsWith('2021'), `.kamis-year-span data-driven ("${kamisSpan}")`);

    // --- select Camels -> Panel A from union + Panel C from market-day parquet --------
    await selectByText(page, productSel, 'Camels (Live, all grades)');
    await page.waitForFunction(() => /Market-Day Quotes Behind the Medians/i.test(document.querySelector('#plotPricesHost')?.textContent || ''), { timeout: 60000 });
    const hostText = await page.$eval('#plotPricesHost', (el) => el.textContent);
    check(/MoALD KAMIS/.test(hostText), 'Panel A title names MoALD KAMIS as the source');
    check(/Clean quotes/.test(hostText) && /Markets/.test(hostText), 'Panel C KPI strip (clean quotes, markets) present');
    check(/Grade \d median/.test(hostText), 'Panel C grade medians present');
    check(/Sex mix/.test(hostText), 'Panel C sex mix present');
    const svgCount = await page.$$eval('#plotPricesHost svg', (els) => els.length);
    check(svgCount >= 2, `Panel A + Panel C plots rendered (${svgCount} svg)`);
    const dotCount = await page.$$eval('#plotPricesHost svg circle, #plotPricesHost svg path', (els) => els.length);
    check(dotCount > 50, `Panel C carries market-day quote marks (${dotCount} mark nodes)`);
    const footerAbout = await page.$eval('#fig44FooterHost', (el) => el.textContent);
    check(/KAMIS/.test(footerAbout), 'footer methodology note mentions KAMIS');

    // --- Sheep too (second species the FEWS NET series lacks) ------------------------
    await selectByText(page, productSel, 'Sheep (Live, all grades)');
    await page.waitForTimeout(2500);
    const sheepText = await page.$eval('#plotPricesHost', (el) => el.textContent);
    check(/Sheep \(Live, all grades\)/.test(sheepText) && /Market-Day Quotes/.test(sheepText), 'Sheep renders Panel A + Panel C');

    // --- provenance drawer key resolves --------------------------------------------
    const resolved = await page.evaluate(() => window.provenanceDrawer && window.provenanceDrawer.resolveKey('market_prices_kamis'));
    check(resolved === 'kenya-market-prices-kamis', `provenance key market_prices_kamis -> ${resolved}`);
    const catalogueCard = await page.$('#card-kenya-market-prices-kamis');
    check(!!catalogueCard, 'Section 6 catalogue card for KAMIS exists');

    check(consoleErrors.length === 0, `zero console errors (${consoleErrors.length})`);
    if (consoleErrors.length) console.log(consoleErrors.slice(0, 8).map((e) => `    ${e.slice(0, 200)}`).join('\n'));
  } catch (e) {
    failures++;
    console.log(`  ✗ exception: ${e.message}`);
  } finally {
    await browser.close();
  }
  console.log(failures ? `\nFAIL: ${failures} check(s) failed` : '\nPASS: Figure 4.4 KAMIS livestock suite');
  process.exit(failures ? 1 : 0);
}

run();
