// BASE points to the static build. Include the hosting path with no trailing slash.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const {chromium} = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.BASE || 'http://127.0.0.1:8791';
const held = Object.keys(JSON.parse(readFileSync(new URL('./RELEASE_AUDIT.json', import.meta.url))).private_sha256);
const cloud = JSON.parse(readFileSync(new URL("../helpers/atlasCloud.js", import.meta.url),"utf8").split("export const assets = ")[1].split(";")[0]);
const failures = [];
const browser = await chromium.launch({executablePath:process.env.CHROME || undefined});
try {
  const page = await browser.newPage({viewport:{width:1280,height:860}});
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (held.some(path => url.pathname.endsWith('/'+path)) || url.hostname.endsWith('github.io')
        || url.hostname === 'raw.githubusercontent.com' || url.hostname === 'github.com') {
      failures.push('Unexpected data request ' + url.pathname);
      return route.abort();
    }
    return route.continue();
  });
  page.on('pageerror', e=>failures.push(e.message));
  page.on('response', r=>{if(r.status() >= 400) failures.push(r.status()+' '+r.url());});
  await page.goto(base+'/index.html');
  const summary=page.locator('#summary');
  await summary.waitFor({timeout:30000});
  assert.match(await summary.innerText(), /Marsabit.*2025/);
  assert.match(await summary.innerText(), /93.2 mm/);
  const trade = page.locator('#trade-summary');
  await trade.waitFor({timeout:30000});
  assert.match(await trade.innerText(), /Avocados.*2024/s);
  assert.match(await trade.innerText(), /100,463.01 t/);
  await page.getByLabel('Commodity',{exact:true}).selectOption({label:'Maize (excluding seed in partner series)'});
  await page.waitForFunction(()=>document.querySelector('#trade-summary')?.innerText.includes('Maize'));
  await page.getByLabel('Trade year',{exact:true}).selectOption({label:'2012'});
  await page.waitForFunction(()=>document.querySelector('#trade-summary')?.innerText.includes('Partner shares unavailable'));
  const controls=page.locator('#atlas-public select');
  const names=await controls.nth(0).locator('option').allTextContents();
  assert.equal(names.length,47);
  assert.equal(await controls.nth(2).locator('option').count(),45);
  for (const county of names) {
    await controls.nth(0).selectOption({label:county});
    await page.waitForFunction(name => ['#summary','#phase-summary'].every(id=>
      document.querySelector(id)?.textContent.includes(name+' ·')),county,{timeout:5000});
  }
  await controls.nth(1).selectOption({label:'Mar–May'});
  await controls.nth(2).selectOption({label:'1981'});
  await page.waitForFunction(()=>document.querySelector('#summary').textContent.includes('Mar–May 1981'));
  await page.setViewportSize({width:390,height:840});
  await page.waitForTimeout(500);
  assert.equal(await page.locator('#atlas-public svg rect title').count(),45);
  assert.equal(await page.locator('#atlas-public svg circle title').count(),45);
  assert.equal(await page.locator('.observablehq--error').count(),0);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1));
  await page.getByRole('link',{name:/Open the full county/}).click();
  const input=page.locator('#atlas-review input');
  await input.waitFor();
  await input.setInputFiles([{name:'unrelated.txt', mimeType:'text/plain',buffer:Buffer.from('test')}]);
  await page.locator('#atlas-review [role=status]').filter({hasText:'complete set'}).waitFor();
  await input.setInputFiles(held.filter(path=>!(path in cloud)).map(path=>({name:path.split('/').pop(),mimeType:'application/octet-stream',buffer:Buffer.from('wrong version')})));
  await page.locator('#atlas-review [role=status]').filter({hasText:'another edition'}).waitFor();
  await page.getByRole('link',{name:/Explore county/}).click();
  await summary.waitFor();
  assert.deepEqual(failures,[]);
  console.log('47 counties, season and year changes, two charts, mobile width and rejected private inputs passed.');
} finally {
  await browser.close();
}
