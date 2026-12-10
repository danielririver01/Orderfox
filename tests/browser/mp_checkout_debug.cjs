/* Captura el error real del checkout sin exponer datos de tarjeta. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const errors = [];
const consoleErrors = [];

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
  try {
    const page = context.pages()[0] || await context.newPage();
    page.on('response', async response => {
      if (response.status() >= 400 && !response.url().includes('secure-fields')) {
        let body = '';
        try { body = (await response.text()).slice(0, 1200); } catch { /* cuerpo no disponible */ }
        errors.push({ status: response.status(), url: response.url().split('?')[0], body });
      }
    });
    page.on('console', message => {
      if (message.type() === 'error') consoleErrors.push(message.text().slice(0, 500));
    });
    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(6000);

    const cvvFrame = page.frameLocator('#iframe-sf-securityCode');
    let cvvInput = cvvFrame.locator('input#securityCode');
    if ((await cvvInput.count()) === 0) cvvInput = cvvFrame.locator('input:visible').first();
    await cvvInput.waitFor({ state: 'visible', timeout: 30000 });
    await cvvInput.fill('123');
    await page.waitForTimeout(1000);
    await page.getByRole('button', { name: /^Pagar$/ }).first().click();
    await page.waitForTimeout(12000);

    const result = {
      url: page.url(),
      body: (await page.locator('body').innerText().catch(() => '')).slice(0, 1500),
      errors,
      consoleErrors,
    };
    fs.writeFileSync(file.replace(/\.json$/, '-debug.json'), JSON.stringify(result, null, 2), 'utf8');
    console.log(JSON.stringify(result, null, 2));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
