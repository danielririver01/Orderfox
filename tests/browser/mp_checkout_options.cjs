/* Inspecciona las opciones de pago del checkout sin cuenta. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile-2'),
    {
      headless: false,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  try {
    const page = context.pages()[0] || await context.newPage();
    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(6000);
    const rows = await page.locator('button').evaluateAll(list => list.map(el => ({
      text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 80),
      labelledby: el.getAttribute('aria-labelledby'),
      id: el.id,
    })).filter(item => item.text));
    const links = await page.getByRole('link').evaluateAll(list => list.map(el => ({
      text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 60), href: el.getAttribute('href'),
    })).filter(item => item.text));
    console.log(JSON.stringify({ url: page.url(), rows, links }, null, 2));
    await page.screenshot({ path: path.join(process.env.LOCALAPPDATA, 'Temp/opencode/lp-opciones.png'), fullPage: true });
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
