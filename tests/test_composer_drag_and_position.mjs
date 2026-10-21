import { chromium } from '/tmp/pw-verify/node_modules/playwright/index.mjs';

const PORT = process.env.PORT || '4333';
const URL = `http://localhost:${PORT}/notebooks/KE-enso-explorer/notebook_v3.html`;

async function testComposerPositionAndDrag() {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  const context = await browser.newContext({ viewport: { width: 1440, height: 800 } });
  const page = await context.newPage();

  console.log(`Navigating to ${URL}...`);
  await page.goto(URL, { waitUntil: 'networkidle', timeout: 60000 });

  // 1. Simulate opening composer with a highlight rect very low on the page (y=720 in an 800px viewport)
  await page.evaluate(() => {
    const lowRect = { x: 300, y: 720, width: 250, height: 60 };
    window.openComposer(null, lowRect, "Low Highlight Test");
  });

  await page.waitForTimeout(400);

  // 2. Check composer position
  const panel = page.locator('#fbComposerPanel');
  const isVisible = await panel.isVisible();
  console.log('Composer panel visible:', isVisible);
  if (!isVisible) throw new Error('Composer panel did not open');

  const panelBox = await panel.boundingBox();
  console.log('Composer bounding box for low highlight:', panelBox);

  // Assert panel bottom does not exceed viewport height (800)
  if (panelBox.y + panelBox.height > 800) {
    throw new Error(`Composer is cut off! Bottom is at ${panelBox.y + panelBox.height}px, viewport height is 800px`);
  }
  if (panelBox.y < 8) {
    throw new Error(`Composer top is clipped! Top is at ${panelBox.y}px`);
  }

  // Verify save buttons are visible
  const saveBtn = page.locator('#fbComposerBtnSavePrimary');
  const saveBtnBox = await saveBtn.boundingBox();
  console.log('Save button bounding box:', saveBtnBox);
  if (saveBtnBox.y + saveBtnBox.height > 800) {
    throw new Error(`Save button is cut off! Bottom is at ${saveBtnBox.y + saveBtnBox.height}px`);
  }

  await page.screenshot({ path: '/Users/pstewarda/.gemini/antigravity/brain/ef0a6d9e-a7e9-4d4b-b638-72992f6f90bf/composer_low_highlight_verified.png' });
  console.log('Saved screenshot of low highlight composer positioning');

  // 3. Test Dragging the composer header
  const header = page.locator('#fbComposerHeader');
  const headerBox = await header.boundingBox();

  const startX = headerBox.x + headerBox.width / 2;
  const startY = headerBox.y + headerBox.height / 2;
  const targetX = startX - 150;
  const targetY = startY - 120;

  console.log(`Dragging header from (${startX}, ${startY}) to (${targetX}, ${targetY})...`);
  await page.mouse.move(startX, startY);
  await page.mouse.down();
  await page.mouse.move(targetX, targetY, { steps: 5 });
  await page.mouse.up();
  await page.waitForTimeout(300);

  const postDragBox = await panel.boundingBox();
  console.log('Composer bounding box after drag:', postDragBox);

  // Verify it moved
  const movedX = Math.abs(postDragBox.x - panelBox.x);
  const movedY = Math.abs(postDragBox.y - panelBox.y);
  console.log(`Panel moved delta: dx=${movedX}px, dy=${movedY}px`);
  if (movedX < 50 && movedY < 50) {
    throw new Error(`Composer did not move sufficiently during drag! dx=${movedX}, dy=${movedY}`);
  }

  await page.screenshot({ path: '/Users/pstewarda/.gemini/antigravity/brain/ef0a6d9e-a7e9-4d4b-b638-72992f6f90bf/composer_dragged_verified.png' });
  console.log('Saved screenshot of dragged composer');

  await browser.close();
  console.log('ALL COMPOSER POSITIONING AND DRAG TESTS PASSED SUCCESSFULLY!');
}

testComposerPositionAndDrag().catch(err => {
  console.error('TEST FAILED:', err);
  process.exit(1);
});
