import { chromium } from '/tmp/pw-verify/node_modules/playwright/index.mjs';

const PORT = process.env.PORT || '8765';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;

async function testProvenanceDrawerCommentFix() {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  console.log(`Navigating to ${URL}...`);
  await page.goto(URL, { waitUntil: 'networkidle', timeout: 60000 });

  // 1. Enable Review Mode and reset notes
  await page.evaluate(() => {
    if (!window.isReviewMode()) {
      window.toggleReviewMode();
    }
    localStorage.removeItem('ke_enso_feedback_items');
  });
  await page.waitForTimeout(400);

  // 2. Switch to Section 6
  console.log('Switching to Section 6 (tab-methods)...');
  await page.evaluate(() => window.switchTab('tab-methods'));
  await page.waitForTimeout(800);

  // 3. Open Provenance Drawer
  console.log('Opening provenance drawer for knbs_napr...');
  await page.evaluate(() => window.openMethodDrawer('knbs_napr'));
  await page.waitForTimeout(500);

  const isDrawerOpen = await page.locator('#provenance-drawer.open').isVisible();
  if (!isDrawerOpen) throw new Error('Provenance drawer failed to open');
  console.log('Provenance drawer is open: PASS');

  // 4. Test Comment Mode on element inside Provenance Drawer
  console.log('Activating Comment mode and clicking inside provenance drawer...');
  await page.click('#fabCommentBtn');
  await page.waitForTimeout(200);

  const drawerBox = await page.locator('#provenance-drawer').boundingBox();
  console.log('Drawer bounding box:', drawerBox);
  await page.mouse.click(drawerBox.x + 80, drawerBox.y + 100);
  await page.waitForTimeout(400);

  const isComposerOpen = await page.locator('#fbComposerPanel').isVisible();
  if (!isComposerOpen) throw new Error('Composer panel did not open after clicking inside provenance drawer');
  console.log('Composer opened successfully on provenance item: PASS');

  const composerTitle = await page.locator('#fbComposerTitle').textContent();
  console.log('Composer title:', composerTitle);
  if (!composerTitle.toLowerCase().includes('provenance')) {
    throw new Error(`Composer title expected to contain 'Provenance', but got: "${composerTitle}"`);
  }

  // 5. Fill and Save Note with Screengrab
  await page.fill('#fbComposerText', 'Audited observation on KNBS NAPR rangeland parameters.');
  console.log('Saving note with screengrab...');
  await page.click('#fbComposerBtnSavePrimary');
  await page.waitForTimeout(2000);

  // 6. Verify Note in localStorage
  const notes = await page.evaluate(() => {
    return JSON.parse(localStorage.getItem('ke_enso_feedback_items') || '[]');
  });
  console.log('Total notes in localStorage:', notes.length);
  if (notes.length !== 1) throw new Error(`Expected 1 note in localStorage, but found: ${notes.length}`);

  const savedNote = notes[0];
  console.log('Saved note title:', savedNote.title);
  console.log('Saved note tabId:', savedNote.tabId);
  console.log('Saved note datasetKey:', savedNote.datasetKey);
  console.log('Has screenshot:', !!savedNote.screenshot);
  if (savedNote.screenshot) {
    console.log('Screenshot length (bytes):', savedNote.screenshot.length);
    if (!savedNote.screenshot.startsWith('data:image/jpeg')) {
      throw new Error('Expected screenshot to be compressed JPEG');
    }
  }

  if (savedNote.tabId !== 'tab-methods') throw new Error(`Expected tabId 'tab-methods', got '${savedNote.tabId}'`);
  if (savedNote.datasetKey !== 'knbs-napr') throw new Error(`Expected datasetKey 'knbs-napr', got '${savedNote.datasetKey}'`);

  // 7. Verify Review Notes Dashboard displays note
  console.log('Opening Review Notes Dashboard (#fbNotesDrawer)...');
  await page.click('#fabNotesBtn');
  await page.waitForTimeout(500);

  const isNotesDrawerOpen = await page.locator('#fbNotesDrawer.open').isVisible();
  if (!isNotesDrawerOpen) throw new Error('Review Notes Drawer did not open');

  const cardCount = await page.locator('.fb-note-card').count();
  console.log('Rendered note cards in dashboard:', cardCount);
  if (cardCount !== 1) throw new Error(`Expected 1 rendered note card in dashboard, but found: ${cardCount}`);

  const noteCardText = await page.locator('.fb-note-card').first().textContent();
  console.log('Note card text preview:', noteCardText.slice(0, 150));
  if (!noteCardText.includes('Provenance:')) throw new Error('Note card does not mention Provenance');

  // 8. Test "Jump to element ->" re-opens the provenance drawer
  console.log('Testing "Jump to element ->" on provenance note...');
  await page.click('.fb-note-card button:has-text("Jump to element")');
  await page.waitForTimeout(600);

  const isDrawerReopened = await page.locator('#provenance-drawer.open').isVisible();
  if (!isDrawerReopened) throw new Error('Provenance drawer was not reopened by Jump to element');
  console.log('Provenance drawer re-opened via Jump to element: PASS');

  // Save screenshot of verified dashboard
  await page.click('#fabNotesBtn');
  await page.waitForTimeout(500);
  await page.screenshot({ path: '/Users/pstewarda/.gemini/antigravity/brain/ef0a6d9e-a7e9-4d4b-b638-72992f6f90bf/provenance_comment_registered_verified.png' });
  console.log('Saved screenshot of verified Review Notes Dashboard with provenance note');

  await browser.close();
  console.log('ALL PROVENANCE DRAWER REVIEW COMMENT TESTS PASSED SUCCESSFULLY!');
}

testProvenanceDrawerCommentFix().catch(err => {
  console.error('TEST FAILED:', err);
  process.exit(1);
});
