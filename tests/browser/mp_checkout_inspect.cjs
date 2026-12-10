/* Inspecciona la página actual del checkout sin pagar. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile'),
    {
      headless: false,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  const page = context.pages()[0] || await context.newPage();
  await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForTimeout(8000);
  const result = {
    url: page.url(),
    title: await page.title().catch(() => ''),
    body: (await page.locator('body').innerText().catch(() => '')).slice(0, 3000),
  };
  fs.writeFileSync(file.replace(/\.json$/, '-inspect.json'), JSON.stringify(result, null, 2), 'utf8');
  await page.screenshot({ path: file.replace(/\.json$/, '-inspect.png') });
  console.log(JSON.stringify(result, null, 2));
  await context.close();
})().catch(error => { console.error(error); process.exitCode = 1; });
