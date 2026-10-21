import { chromium } from '/tmp/pw-verify/node_modules/playwright/index.mjs';
import fs from 'fs';

const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;
const defaultExecPath = '/Users/pstewarda/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell';
const executablePath = process.env.PLAYWRIGHT_CHROME_PATH || (fs.existsSync(defaultExecPath) ? defaultExecPath : undefined);

const fail = (msg) => { console.error(`  [FAIL] ${msg}`); process.exit(1); };
const pass = (msg) => console.log(`  [PASS] ${msg}`);

async function run() {
  console.log('=== TRACK B: DATASET CITATION & METADATA TEST SUITE ===');
  const browser = await chromium.launch({ headless: true, ...(executablePath ? { executablePath } : {}) });
  const context = await browser.newContext({ permissions: ['clipboard-read', 'clipboard-write'] });
  const page = await context.newPage({ viewport: { width: 1440, height: 960 } });

  const consoleErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error' && !msg.text().includes('count.js')) consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => consoleErrors.push(err.message));

  console.log(`Navigating to ${URL}...`);
  await page.goto(URL, { waitUntil: 'networkidle', timeout: 90000 });
  await page.waitForTimeout(3000);

  // 1. Verify window functions exist
  console.log('\n--- 1. Testing Global Citation Functions ---');
  const hasFns = await page.evaluate(() => ({
    copy: typeof window.copyDatasetCitation === 'function',
    format: typeof window.formatDatasetCitation === 'function',
    drawerCopy: typeof window.provenanceDrawer?.copyCitation === 'function',
  }));
  if (!hasFns.copy || !hasFns.format || !hasFns.drawerCopy) {
    fail(`Global citation functions missing: ${JSON.stringify(hasFns)}`);
  }
  pass('Global window.copyDatasetCitation and window.formatDatasetCitation exist');

  // 2. Verify formatting for Section 1 datasets
  console.log('\n--- 2. Testing Citation Formatting from Metadata ---');
  const citations = await page.evaluate(() => {
    const napr = window.provenanceDrawer?.formatCitation(window.provenanceDrawer?.resolve('knbs_napr'));
    const census = window.provenanceDrawer?.formatCitation(window.provenanceDrawer?.resolve('knbs_census'));
    const gesi = window.provenanceDrawer?.formatCitation(window.provenanceDrawer?.resolve('knbs_gesi'));
    return { napr, census, gesi };
  });

  console.log('  KNBS NAPR citation:', citations.napr);
  console.log('  KNBS Census citation:', citations.census);
  console.log('  KNBS GESI citation:', citations.gesi);

  if (!citations.napr || !citations.napr.includes('National Agricultural Production Reports')) {
    fail('NAPR citation missing expected title');
  }
  if (!citations.census || !citations.census.includes('2019 Kenya Population and Housing Census')) {
    fail('Census citation missing expected title');
  }
  if (!citations.gesi || !citations.gesi.includes('County Gender Data Sheets')) {
    fail('GESI citation missing expected title');
  }
  if (!citations.napr.includes('Accessed') || !citations.napr.includes('https://www.knbs.or.ke/')) {
    fail('NAPR citation missing access date or URL');
  }
  pass('All Section 1 dataset citations correctly format APA string with access date & URL');

  // 3. Switch to Section 1 and test interactive citation buttons
  console.log('\n--- 3. Testing Section 1 Interactive Citation Buttons ---');
  await page.evaluate(() => window.switchTab && window.switchTab('tab-profile'));
  await page.waitForTimeout(1000);

  // Table 1.1 summary button
  const tbl11Btn = page.locator('#section-subcounty-profile summary .enso-citation-btn').first();
  await tbl11Btn.waitFor({ state: 'visible' });
  await tbl11Btn.click();
  await page.waitForTimeout(300);
  const tbl11Text = await tbl11Btn.innerText();
  if (!tbl11Text.includes('Copied')) fail(`Table 1.1 summary button text did not change to Copied: got "${tbl11Text}"`);
  pass('Table 1.1 summary Copy Citation button triggered visual feedback');

  // Open Table 1.1 foldout to check fold-citation-bar
  await page.evaluate(() => {
    const d = document.querySelector('#section-subcounty-profile details.enso-more-details');
    if (d) d.open = true;
  });
  await page.waitForTimeout(500);
  const tbl11BarBtn = page.locator('#section-subcounty-profile .fold-citation-bar .enso-citation-btn').first();
  if (await tbl11BarBtn.count() === 0) fail('Table 1.1 fold-citation-bar button not found');
  pass('Table 1.1 foldout citation bar rendered with Copy Citation button');

  // Figure 1.1 summary button
  const fig11Btn = page.locator('.sec11-plot-card summary .enso-citation-btn').first();
  await fig11Btn.click();
  await page.waitForTimeout(300);
  const fig11Text = await fig11Btn.innerText();
  if (!fig11Text.includes('Copied')) fail(`Figure 1.1 button text did not change to Copied: got "${fig11Text}"`);
  pass('Figure 1.1 summary Copy Citation button triggered visual feedback');

  // Switch to Sub-tab 1.2 Valuation
  console.log('\n--- 4. Testing Section 1.2 Valuation Citation Button ---');
  await page.evaluate(() => window.switchProfileSubTab && window.switchProfileSubTab('subtab-profile-12'));
  await page.waitForTimeout(800);
  const valBtn = page.locator('#section-vop-card summary .enso-citation-btn').first();
  await valBtn.waitFor({ state: 'visible' });
  await valBtn.click();
  await page.waitForTimeout(300);
  const valText = await valBtn.innerText();
  if (!valText.includes('Copied')) fail(`Valuation button text did not change to Copied: got "${valText}"`);
  pass('Section 1.2 Valuation summary Copy Citation button triggered visual feedback');

  // Switch to Sub-tab 1.3 GESI
  console.log('\n--- 5. Testing Figure 1.3 GESI Citation Button ---');
  await page.evaluate(() => window.switchProfileSubTab && window.switchProfileSubTab('subtab-profile-13'));
  await page.waitForTimeout(800);
  const gesiBtn = page.locator('#section-gesi summary .enso-citation-btn').first();
  await gesiBtn.waitFor({ state: 'visible' });
  await gesiBtn.click();
  await page.waitForTimeout(300);
  const gesiText = await gesiBtn.innerText();
  if (!gesiText.includes('Copied')) fail(`GESI button text did not change to Copied: got "${gesiText}"`);
  pass('Figure 1.3 GESI summary Copy Citation button triggered visual feedback');

  // Open Figure 1.3 foldout to check fold-citation-bar
  await page.evaluate(() => {
    const d = document.querySelector('#section-gesi details.enso-more-details');
    if (d) d.open = true;
  });
  await page.waitForTimeout(500);
  const gesiBarBtn = page.locator('#section-gesi .fold-citation-bar .enso-citation-btn').first();
  if (await gesiBarBtn.count() === 0) fail('Figure 1.3 fold-citation-bar button not found');
  pass('Figure 1.3 foldout citation bar rendered with Copy Citation button');

  // 6. Test Provenance Drawer Citation Copy Button
  console.log('\n--- 6. Testing Provenance Drawer Citation Button ---');
  await page.evaluate(() => window.openMethodDrawer('knbs_napr'));
  await page.waitForTimeout(800);
  const drawerBtn = page.locator('#provenance-drawer .enso-citation-btn').first();
  await drawerBtn.waitFor({ state: 'visible' });
  await drawerBtn.click();
  await page.waitForTimeout(300);
  const drawerText = await drawerBtn.innerText();
  if (!drawerText.includes('Copied')) fail(`Drawer citation button did not show Copied: got "${drawerText}"`);
  pass('Provenance Drawer Copy Dataset Citation button triggered visual feedback');
  await page.evaluate(() => window.closeDrawer && window.closeDrawer());
  await page.waitForTimeout(500);

  // 7. Test Section 6 Catalogue Cards Copy Citation Buttons
  console.log('\n--- 7. Testing Section 6 Catalogue Cards Citation Buttons ---');
  await page.evaluate(() => window.switchTab && window.switchTab('tab-methods'));
  await page.waitForTimeout(1000);
  const catBtn = page.locator('#datasetCatalogGrid .enso-citation-btn').first();
  if (await catBtn.count() === 0) fail('Section 6 catalogue card citation button not found');
  await catBtn.click();
  await page.waitForTimeout(300);
  const catText = await catBtn.innerText();
  if (!catText.includes('Copied')) fail(`Catalogue card citation button did not show Copied: got "${catText}"`);
  pass('Section 6 dataset catalogue card Copy Citation button triggered visual feedback');

  // Screenshot proof
  await page.evaluate(() => {
    window.switchTab('tab-profile');
    window.switchProfileSubTab('subtab-profile-11');
    const d = document.querySelector('#section-subcounty-profile details.enso-more-details');
    if (d) d.open = true;
  });
  await page.waitForTimeout(800);
  const screenshotPath = '/Users/pstewarda/.gemini/antigravity/brain/ef0a6d9e-a7e9-4d4b-b638-72992f6f90bf/track_b_citations_verified.png';
  await page.screenshot({ path: screenshotPath, fullPage: false });
  console.log(`Saved screenshot to ${screenshotPath}`);

  if (consoleErrors.length) {
    fail(`Console errors detected: ${consoleErrors.join('; ')}`);
  }
  pass('0 console errors logged across entire test sequence');

  await browser.close();
  console.log('\n======================================================');
  console.log('ALL TRACK B CITATION SYSTEM TESTS PASSED SUCCESSFULLY!');
  console.log('======================================================');
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
