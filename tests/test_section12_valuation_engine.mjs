const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');

const ARTIFACT_DIR = process.env.ARTIFACT_DIR || 'test-results';
(await import('node:fs')).mkdirSync(ARTIFACT_DIR, {recursive: true});
const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;

(async () => {
  console.log('=== RUNNING SECTION 1.2 VALUATION ENGINE ACCEPTANCE TEST SUITE ===');
  const launchOpts = process.env.PLAYWRIGHT_CHROME_PATH
    ? { headless: true, executablePath: process.env.PLAYWRIGHT_CHROME_PATH }
    : { headless: true, channel: 'chrome' };
  const browser = await chromium.launch(launchOpts);
  const page = await browser.newPage({ viewport: { width: 1440, height: 1800 } });

  const jsErrors = [];
  page.on('pageerror', err => {
    jsErrors.push(err.toString());
  });
  page.on('console', msg => {
    if (msg.type() === 'error') {
      const text = msg.text();
      // Filter expected 404s for future/unobserved GeoTIFF rasters on S3
      if (!text.includes('404') && !text.includes('ERR_BLOCKED_BY_CLIENT') && !text.includes('favicon')) {
        jsErrors.push(text);
      }
    }
  });

  console.log('Navigating to', URL);
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForTimeout(4000);

  // Switch to Section 1 Tab
  console.log('Switching to Tab 1 (County Profile)...');
  await page.evaluate(() => {
    if (window.switchTab) window.switchTab('tab-profile');
  });
  await page.waitForTimeout(2000);

  // Switch to Sub-tab 1.2 (Valuation Engine)
  console.log('Switching to Sub-tab 1.2 (Economic Valuation Engine)...');
  await page.evaluate(() => {
    if (window.switchProfileSubTab) window.switchProfileSubTab('subtab-profile-12');
  });
  await page.waitForTimeout(2000);

  // --- ACCEPTANCE TEST 7: Beta Disclaimer Banner & No Download Affordances ---
  console.log('\n--- Test 7: Beta Disclaimer Banner & Data Access Governance ---');
  const betaBanner = page.locator('#valBetaBanner');
  const bannerVisible = await betaBanner.isVisible();
  const bannerText = await betaBanner.innerText();
  if (!bannerVisible || !bannerText.includes('Beta') || !bannerText.includes('National Drought Management Authority')) {
    throw new Error('FAIL Test 7: Beta disclaimer banner missing or incorrect text');
  }
  console.log('PASS: Beta disclaimer banner is clearly visible with mandatory NDMA citation.');

  // Assert NO download button in fig12FooterHost
  const footerDlBtn = page.locator('#fig12FooterHost button.plot-table-dl, #fig12FooterHost a[download], #fig12FooterHost button[title*="Download"]');
  const dlCount = await footerDlBtn.count();
  if (dlCount > 0) {
    throw new Error('FAIL Test 7: Found forbidden download button in Section 1.2 footer host');
  }
  console.log('PASS: Zero download buttons or export links in Section 1.2 (conforms strictly to §5b).');

  // --- ACCEPTANCE TEST 2: Defaults match expected totals ---
  console.log('\n--- Test 2: Default KPI Totals (Marsabit Benchmark) ---');
  const kpiStock = await page.locator('#valKpiStockVal').innerText();
  const kpiFlow = await page.locator('#valKpiFlowVal').innerText();
  const kpiPastoral = await page.locator('#valKpiPastoralVal').innerText();
  console.log(`Marsabit KPIs -> Stock: ${kpiStock}, Flow: ${kpiFlow}, Pastoral Share: ${kpiPastoral}`);

  if (!kpiStock.includes('23.41B')) {
    throw new Error(`FAIL Test 2: Expected Marsabit Stock KES 23.41B, got ${kpiStock}`);
  }
  if (!kpiFlow.includes('10.59B')) {
    throw new Error(`FAIL Test 2: Expected Marsabit Flow KES 10.59B, got ${kpiFlow}`);
  }
  console.log('PASS: Marsabit default stock (KES 23.41B) and flow (KES 10.59B) match expected totals.');

  // Take screenshot of default table view
  await page.screenshot({ path: `${ARTIFACT_DIR}/v311_sec12_marsabit_table.png` });
  console.log(`Screenshot saved to ${ARTIFACT_DIR}/v311_sec12_marsabit_table.png`);

  // --- ACCEPTANCE TEST 3: Sub-county Constituency Allocation Sum Identity ---
  console.log('\n--- Test 3: Sub-county Constituency View & Sum Identity ---');
  await page.locator('#btnValViewSubcounty').click();
  await page.waitForTimeout(1000);

  const constRows = page.locator('#valContentHost table.val-table tbody tr');
  const constCount = await constRows.count();
  console.log(`Found ${constCount} constituencies for Marsabit`);
  if (constCount !== 4) {
    throw new Error(`FAIL Test 3: Expected 4 constituencies for Marsabit, found ${constCount}`);
  }

  const footTotalStock = await page.locator('#valContentHost table.val-table tfoot td:nth-child(2)').innerText();
  const footTotalFlow = await page.locator('#valContentHost table.val-table tfoot td:nth-child(3)').innerText();
  console.log(`Constituency Sum Footnote -> Stock: ${footTotalStock}, Flow: ${footTotalFlow}`);

  if (!footTotalStock.includes('23.41B') || !footTotalFlow.includes('10.59B')) {
    throw new Error(`FAIL Test 3: Constituency sum identity mismatch (${footTotalStock}, ${footTotalFlow})`);
  }
  console.log('PASS: Constituency disaggregation strictly preserves county sum identity.');

  // Take screenshot of constituency view
  await page.screenshot({ path: `${ARTIFACT_DIR}/v311_sec12_marsabit_constituencies.png` });
  console.log(`Screenshot saved to ${ARTIFACT_DIR}/v311_sec12_marsabit_constituencies.png`);

  // Switch back to table view
  await page.locator('#btnValViewTable').click();
  await page.waitForTimeout(1000);

  // --- ACCEPTANCE TEST 4: Override Round-Trip ---
  console.log('\n--- Test 4: Parameter Override & Reset Round-Trip ---');
  console.log('Overriding Camels price to 50,000 KES...');
  await page.evaluate(() => {
    window.onValCellChange('Camels', 'price', 50000);
  });
  await page.waitForTimeout(1000);

  const modifiedStock = await page.locator('#valKpiStockVal').innerText();
  const modifiedFlow = await page.locator('#valKpiFlowVal').innerText();
  console.log(`Post-override KPIs -> Stock: ${modifiedStock}, Flow: ${modifiedFlow}`);

  if (modifiedStock === kpiStock || modifiedFlow === kpiFlow) {
    throw new Error('FAIL Test 4: Overriding Camels price did not update KPI cards');
  }
  console.log('PASS: User override updated stock and flow dynamically.');

  console.log('Clicking Reset to Defaults...');
  await page.locator('#btnValReset').click();
  await page.waitForTimeout(1000);

  const resetStock = await page.locator('#valKpiStockVal').innerText();
  const resetFlow = await page.locator('#valKpiFlowVal').innerText();
  console.log(`Post-reset KPIs -> Stock: ${resetStock}, Flow: ${resetFlow}`);

  if (resetStock !== kpiStock || resetFlow !== kpiFlow) {
    throw new Error(`FAIL Test 4: Reset did not restore baseline totals (${resetStock} vs ${kpiStock})`);
  }
  console.log('PASS: Reset to Defaults restored exact expected totals.');

  // --- ACCEPTANCE TEST 6: FX Override Changes USD Only ---
  console.log('\n--- Test 6: FX Rate Override & Currency Toggle ---');
  const kesStockBefore = await page.locator('#valKpiStockVal').innerText();
  
  // Change FX to 130
  await page.evaluate(() => {
    window.onValFxChange(130);
  });
  await page.waitForTimeout(800);

  const kesStockAfter = await page.locator('#valKpiStockVal').innerText();
  if (kesStockAfter !== kesStockBefore) {
    throw new Error(`FAIL Test 6: FX override modified KES value (${kesStockAfter} vs ${kesStockBefore})`);
  }
  console.log('PASS: FX override does not change KES valuation.');

  // Toggle to USD
  await page.locator('#btnValUSD').click();
  await page.waitForTimeout(1000);

  const usdStock130 = await page.locator('#valKpiStockVal').innerText();
  console.log(`USD Stock at FX 130: ${usdStock130}`);
  if (!usdStock130.startsWith('$')) {
    throw new Error(`FAIL Test 6: Expected USD currency symbol, got ${usdStock130}`);
  }

  // Restore FX 109.65 & KES
  await page.evaluate(() => {
    window.onValFxChange(109.65);
    window.setValCurrency('KES');
  });
  await page.waitForTimeout(1000);

  // --- ACCEPTANCE TEST 1: Multiple Counties Load Cleanly ---
  console.log('\n--- Test 1: Testing Multiple Benchmark Counties ---');
  const expectedTotals = {
    'Turkana': { stock: '60.41B', flow: '28.96B' },
    'Kitui': { stock: '17.04B', flow: '22.09B' },
    'Kiambu': { stock: '18.57B', flow: '39.95B' },
    // ES2026 Table 7.4 revises the 2021 sisal quote from 17,374.8 to
    // 15,902.4 KES/100 kg: 2,906 t × 14,724 KES/t = 42,787,944 KES less flow.
    'Nakuru': { stock: '27.89B', flow: '50.18B' },
    'Marsabit': { stock: '23.41B', flow: '10.59B' }
  };

  for (const [cty, exp] of Object.entries(expectedTotals)) {
    console.log(`Testing county: ${cty}...`);
    await page.selectOption('#globalControlsHost select', cty);
    await page.waitForTimeout(2500);

    const cStock = await page.locator('#valKpiStockVal').innerText();
    const cFlow = await page.locator('#valKpiFlowVal').innerText();
    console.log(`  ${cty} -> Stock: ${cStock} (exp ${exp.stock}), Flow: ${cFlow} (exp ${exp.flow})`);

    if (!cStock.includes(exp.stock) || !cFlow.includes(exp.flow)) {
      throw new Error(`FAIL Test 1: ${cty} expected Stock ${exp.stock} / Flow ${exp.flow}, got ${cStock} / ${cFlow}`);
    }
  }
  console.log('PASS: All benchmark counties loaded with exact expected stock and flow totals.');

  // --- ACCEPTANCE TEST 5: No monthly NDMA data present ---
  console.log('\n--- Test 5: Verify Absence of Raw Monthly NDMA Data ---');
  const bodyText = await page.innerText('body');
  if (bodyText.includes('monthly NDMA bulletin') || bodyText.includes('bulletin text')) {
    throw new Error('FAIL Test 5: Raw monthly NDMA bulletin text found in page');
  }
  console.log('PASS: No monthly NDMA text or unapproved bulletin data in page.');

  // Check JavaScript runtime errors
  console.log(`\nTotal JavaScript / Runtime Errors Logged: ${jsErrors.length}`);
  if (jsErrors.length > 0) {
    console.error('JS Errors:', jsErrors);
    throw new Error(`FAIL: Errors detected during test: ${jsErrors.join('; ')}`);
  }
  console.log('PASS: 0 JavaScript runtime errors logged across all test phases.');

  console.log('\n======================================================');
  console.log('ALL 7 ACCEPTANCE TESTS PASSED WITH 100% SUCCESS!');
  console.log('======================================================');

  await browser.close();
})();
