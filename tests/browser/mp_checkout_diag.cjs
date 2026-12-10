/* Diagnóstico: carga el checkout con perfil nuevo y registra respuestas HTTP no-2xx. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile-5'),
    {
      headless: true,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  const bad = [];
  try {
    const page = context.pages()[0] || await context.newPage();
    page.setDefaultTimeout(45000);
    page.on('response', response => {
      const status = response.status();
      if (status >= 400) bad.push({ status, url: response.url().split('?')[0].slice(0, 140) });
    });
    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(12000);
    const text = (await page.locator('body').innerText().catch(() => '')).replace(/\s+/g, ' ').slice(0, 600);
    console.log('URL', page.url());
    console.log('BAD', JSON.stringify(bad, null, 2));
    console.log('TEXT', text);
    await page.screenshot({ path: path.join(shots, 'explore-retry.png'), fullPage: true });
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
