import { chromium } from '/tmp/pw-verify/node_modules/playwright/index.mjs';

const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;

async function testSection0ReferencePills() {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  console.log(`Navigating to ${URL}...`);
  await page.goto(URL, { waitUntil: 'networkidle', timeout: 60000 });

  // 1. Verify reference pills exist in Section 0
  const pills = await page.locator('.brief-ref-pill');
  const count = await pills.count();
  console.log(`Found ${count} .brief-ref-pill elements in Section 0.`);
  if (count < 10) throw new Error(`Expected at least 10 reference pills, found ${count}`);

  // 2. Check tooltip title of first pill
  const firstTitle = await pills.first().getAttribute('title');
  console.log('First pill tooltip:', firstTitle);
  if (!firstTitle || !firstTitle.includes('Section 6')) {
    throw new Error(`Expected tooltip to mention Section 6, got: ${firstTitle}`);
  }

  // 3. Test clicking pill [5] (Copernicus GFM)
  const pill5 = page.locator('.brief-ref-pill[data-ref-id="5"]').first();
  await pill5.click();
  await page.waitForTimeout(600);

  // Verify tab-methods is active
  const isMethodsActive = await page.evaluate(() => {
    const pane = document.getElementById('tab-methods');
    return pane && pane.classList.contains('active');
  });
  console.log('tab-methods active after click:', isMethodsActive);
  if (!isMethodsActive) throw new Error('Clicking reference pill did not activate tab-methods');

  // Verify floating return pill is visible
  const returnPill = page.locator('#briefRefReturnPill');
  const isReturnPillVisible = await returnPill.isVisible();
  console.log('Floating return pill visible:', isReturnPillVisible);
  if (!isReturnPillVisible) throw new Error('#briefRefReturnPill is not visible');

  // 4. Test clicking return pill to go back to Section 0
  const btnBack = returnPill.locator('.btn-back-brief');
  await btnBack.click();
  await page.waitForTimeout(600);

  const isStartActive = await page.evaluate(() => {
    const pane = document.getElementById('tab-start');
    return pane && pane.classList.contains('active');
  });
  console.log('tab-start active after returning:', isStartActive);
  if (!isStartActive) throw new Error('Clicking Return to Executive Brief did not activate tab-start');

  // 5. Verify Page 2 footer reference grid
  const footerGrid = page.locator('.brief-footer-refs-grid');
  const footerGridCount = await footerGrid.locator('.brief-footer-ref-item').count();
  console.log(`Found ${footerGridCount} items in .brief-footer-refs-grid`);
  if (footerGridCount !== 8) throw new Error(`Expected 8 items in .brief-footer-refs-grid, got ${footerGridCount}`);

  // Take screenshot of Section 0 with pills
  await page.screenshot({ path: '/Users/pstewarda/.gemini/antigravity/brain/ef0a6d9e-a7e9-4d4b-b638-72992f6f90bf/sec0_reference_pills_verified.png' });
  console.log('Screenshot saved to sec0_reference_pills_verified.png');

  await browser.close();
  console.log('TEST PASSED: Section 0 reference pills navigation and return verified!');
}

testSection0ReferencePills().catch(err => {
  console.error('TEST FAILED:', err);
  process.exit(1);
});
