const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
import fs from 'fs';

const ARTIFACT_DIR = process.env.ARTIFACT_DIR || 'test-results';
(await import('node:fs')).mkdirSync(ARTIFACT_DIR, {recursive: true});
const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;

(async () => {
  const launchOpts = process.env.PLAYWRIGHT_CHROME_PATH
    ? { headless: true, executablePath: process.env.PLAYWRIGHT_CHROME_PATH }
    : { headless: true, channel: 'chrome' };
  const browser = await chromium.launch(launchOpts);
  const page = await browser.newPage({ viewport: { width: 1400, height: 1600 } });

  const errors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });
  page.on('pageerror', err => {
    errors.push(err.toString());
  });
  page.on('response', resp => {
    if (!resp.ok()) {
      console.log('HTTP', resp.status(), resp.url());
    }
  });

  console.log('Navigating to', URL);
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForSelector('#btn-tab-profile', { state: 'visible', timeout: 30000 });
  await page.waitForSelector('#heroVersionBadge', { state: 'visible', timeout: 30000 });

  // 1. Verify Global Chrome & Section 1
  console.log('--- 1. Testing Global Chrome & Section 1 ---');
  const stickySubNav = page.locator('#stickySubNav');
  const subnavText = await stickySubNav.innerText();
  if (subnavText.includes('Sub-sections:')) {
    throw new Error('FAIL: Sticky subnav still contains redundant "Sub-sections:" label');
  }
  console.log('PASS: Sticky subnav has clean titles without redundant prefixes.');

  // Check version badge dynamically against release.json
  const heroBadge = page.locator('#heroVersionBadge');
  const badgeText = await heroBadge.innerText();
  console.log('Hero Version Badge:', badgeText);
  const rel = JSON.parse(fs.readFileSync('data/KE-enso-explorer/release.json', 'utf-8'));
  const expectedVer = rel.versionDisplay || `v${rel.version}`;
  if (!badgeText.toLowerCase().includes(expectedVer.toLowerCase())) {
    throw new Error(`FAIL: Hero badge expected ${expectedVer}, got ${badgeText}`);
  }

  // Check Section 1 subtabs & headings
  const tab1 = page.locator('#btn-tab-profile');
  await tab1.click();
  await page.waitForFunction(
    () => (document.querySelector('#tab-profile .enso-section-title')?.textContent || '').includes('Baseline Geography and Human Stakes'),
    { timeout: 20000 }
  );
  const sec1Head = page.locator('#tab-profile .enso-section-title').first();
  const sec1HeadText = await sec1Head.innerText();
  console.log('Section 1 Title:', sec1HeadText);
  if (!sec1HeadText.includes('Baseline Geography and Human Stakes')) {
    throw new Error('FAIL: Section 1 header missing expected de-duplicated text');
  }
  await page.screenshot({ path: `${ARTIFACT_DIR}/v390_sec1_verified.png` });

  // 2. Section 3 Overview & Climatology Unification
  console.log('--- 2. Testing Section 3 Guide Box & County Climatology Baseline Card ---');
  const tab3 = page.locator('#btn-tab-graphs');
  await tab3.click();
  await page.waitForFunction(
    () => document.querySelectorAll('#sec3SubcountyCompareHost div[style*="grid-template-columns"] > div').length === 4,
    { timeout: 30000 }
  );

  const guideCards = page.locator('#sec3SubcountyCompareHost div[style*="grid-template-columns"] > div');
  const guideCount = await guideCards.count();
  console.log(`Section 3 Guide Box Cards: ${guideCount} (expected 4)`);
  if (guideCount !== 4) {
    throw new Error(`FAIL: Expected 4 guide cards, found ${guideCount}`);
  }

  const baselineCard = page.locator('#sec3SubcountyCompareHost');
  if (await baselineCard.count() === 0) {
    throw new Error('FAIL: County Climatological & Hazard Baseline Card host not found!');
  }
  const baselineText = await baselineCard.innerText();
  console.log('Baseline Card Full Text:\n', baselineText);
  if (!baselineText.includes('Marsabit Countywide Climatological & Hazard Baseline')) {
    throw new Error('FAIL: Baseline Card missing title');
  }
  await baselineCard.screenshot({ path: `${ARTIFACT_DIR}/v390_sec3_baseline_card.png` });

  // 3. Figures 3.1 & 3.1B
  console.log('--- 3. Testing Figure 3.1 & 3.1B Sequence View ---');
  await page.waitForFunction(
    () => document.querySelectorAll('#sec31bKpiHost > div > div').length === 3,
    { timeout: 25000 }
  );
  const kpiCards = page.locator('#sec31bKpiHost > div > div');
  const kpiCount = await kpiCards.count();
  console.log(`Figure 3.1B KPI Cards Count: ${kpiCount} (expected 3)`);
  if (kpiCount !== 3) {
    throw new Error(`FAIL: Expected 3 sequence KPI cards, found ${kpiCount}`);
  }
  const kpiText = await page.locator('#sec31bKpiHost').innerText();
  console.log('KPI Cards Content Summary:', kpiText.replace(/\n/g, ' | '));

  // Enable Similar Years to test sequence row highlighting
  const btnToggleSimilar = page.locator('#btnToggleSimilar');
  await btnToggleSimilar.waitFor({ state: 'visible', timeout: 15000 });
  await btnToggleSimilar.click();
  await page.waitForSelector('#plotSequenceHost span:has-text("ANALOGUE")', { timeout: 20000 });

  const analogueBadges = page.locator('#plotSequenceHost span:has-text("ANALOGUE")');
  const analogueCount = await analogueBadges.count();
  console.log(`Figure 3.1B Analogue Rows Highlighted: ${analogueCount}`);
  if (analogueCount === 0) {
    throw new Error('FAIL: Figure 3.1B did not highlight analogue rows when Similar Years enabled');
  }
  await page.locator('#section-consecutive-sequence').screenshot({ path: `${ARTIFACT_DIR}/v390_sec31b_sequence_highlighted.png` });

  // 4. Figure 3.2 & 3.3
  console.log('--- 4. Testing Figure 3.2 Contingency & Figure 3.3 Scatter ---');
  const contingencyHost = page.locator('#plotContingencyHost');
  const contBox = await contingencyHost.boundingBox();
  console.log(`Contingency Plot Bounding Box: height=${contBox.height}px`);

  const insightHost = page.locator('#sec22InsightHost');
  const insightText = await insightHost.innerText();
  if (!insightText.includes('Short Rains (OND)') || !insightText.includes('Long Rains (MAM)')) {
    throw new Error('FAIL: Insight box missing structured dual-season cards');
  }

  // Check Table 3.2 candidate drivers position below scatter plot
  const driverTableHost = page.locator('#sec23DriverTableHost');
  if (await driverTableHost.count() === 0) {
    throw new Error('FAIL: Candidate Ocean Drivers Table host not found below scatter plot');
  }
  await page.locator('#section-driver-scatter').screenshot({ path: `${ARTIFACT_DIR}/v390_sec33_scatter_and_table.png` });

  // 5. Figure 3.5 Flood Controls
  console.log('--- 5. Testing Figure 3.5 Flood Observation Year Formatting ---');
  const floodYearSelect = page.locator('#sec23ControlsHost select').nth(1);
  if (await floodYearSelect.count() > 0) {
    const yearOptions = await floodYearSelect.locator('option').allInnerTexts();
    console.log('Flood Year Options:', yearOptions.join(', '));
    if (yearOptions.some(y => y.includes(','))) {
      throw new Error(`FAIL: Flood year options contain commas: ${yearOptions.join(', ')}`);
    }
  }

  // 6. Section 4 Subtab Bar & Control Bar
  console.log('--- 6. Testing Section 4 Sub-Tabs & In-Card Toolbar ---');
  const tab4 = page.locator('#btn-tab-impacts');
  await tab4.click();
  await page.waitForTimeout(1500);

  const sec4Subtabs = page.locator('#stickySubNav .ke-subnav-btn');
  const sec4SubtabCount = await sec4Subtabs.count();
  console.log(`Section 4 Sub-Tabs Count (County view): ${sec4SubtabCount} (expected 4)`);
  if (sec4SubtabCount !== 4) {
    throw new Error(`FAIL: Expected four Section 4 subtabs in County view (4.1–4.4), found ${await sec4Subtabs.allTextContents()}`);
  }

  const sec4Toolbar = page.locator('#section-production-card #sec4ToolbarHost');
  if (await sec4Toolbar.count() === 0) {
    throw new Error('FAIL: Section 4 production toolbar missing inside #section-production-card');
  }
  await page.locator('#tab-impacts').screenshot({ path: `${ARTIFACT_DIR}/v390_sec4_subtabs_and_card.png` });

  // 6b. Verify Section 4.1 Sector Switching & Data Rendering (Crops, Livestock, Products)
  console.log('--- 6b. Testing Section 4.1 Sector Switching & Non-Empty Renders ---');
  const sec31ContentHost = page.locator('#sec31ContentHost');
  let contentText = await sec31ContentHost.innerText();
  if (contentText.includes('No surveyed production records') || contentText.includes('(no data)')) {
    throw new Error('FAIL: Section 4.1 Crops has no data or blank chart');
  }
  console.log('PASS: Section 4.1 Crops renders data successfully.');

  // Test Livestock sector
  const livestockBtn = page.locator('#sec4ToolbarHost button:has-text("Livestock"), #sec4ToolbarHost label:has-text("Livestock")').first();
  await livestockBtn.click();
  await page.waitForTimeout(2000);
  contentText = await sec31ContentHost.innerText();
  if (contentText.includes('No surveyed production records') || contentText.includes('(no data)')) {
    throw new Error('FAIL: Section 4.1 Livestock has no data or blank chart');
  }
  console.log('PASS: Section 4.1 Livestock renders data successfully.');

  // Test Products sector
  const productsBtn = page.locator('#sec4ToolbarHost button:has-text("Products"), #sec4ToolbarHost label:has-text("Products")').first();
  await productsBtn.click();
  await page.waitForTimeout(2000);
  contentText = await sec31ContentHost.innerText();
  if (contentText.includes('No surveyed production records') || contentText.includes('(no data)')) {
    throw new Error('FAIL: Section 4.1 Products has no data or blank chart');
  }
  console.log('PASS: Section 4.1 Products renders data successfully.');

  // Reset back to Crops
  const cropsBtn = page.locator('#sec4ToolbarHost button:has-text("Crops"), #sec4ToolbarHost label:has-text("Crops")').first();
  await cropsBtn.click();
  await page.waitForTimeout(1000);

  // Switch to Pasture subtab to check Figure 4.2B tercile strip
  await page.evaluate(() => window.switchImpactSubTab ? window.switchImpactSubTab('subtab-rangeland') : null);
  await page.waitForTimeout(1000);
  const pastureCard = page.locator('#subtab-rangeland');
  await pastureCard.screenshot({ path: `${ARTIFACT_DIR}/v390_sec42b_pasture_strip.png` });

  console.log('--- Audit Verification Summary ---');
  const realErrors = errors.filter(e =>
    !e.includes('favicon') &&
    !e.includes('goatcounter') &&
    !e.includes('404 (Not Found)')
  );
  console.log('Real Console errors:', realErrors.length);
  if (realErrors.length > 0) {
    console.error('Console errors:', realErrors);
    throw new Error(`FAIL: Encountered ${realErrors.length} console errors`);
  }

  console.log('[PASS] ALL REMEDIATION VERIFICATION ASSERTIONS PASSED WITH 0 CONSOLE ERRORS!');
  await browser.close();
})();
