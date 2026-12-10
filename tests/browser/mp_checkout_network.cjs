/* Registra las llamadas del checkout y sus respuestas (sin datos de tarjeta). */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const events = [];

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
    page.on('request', request => {
      const url = request.url();
      if (request.method() !== 'GET' && !url.includes('secure-fields')) {
        events.push({ kind: 'request', method: request.method(), url: url.split('?')[0] });
      }
    });
    page.on('requestfailed', request => {
      events.push({ kind: 'failed', url: request.url().split('?')[0], error: request.failure()?.errorText });
    });
    page.on('response', async response => {
      const url = response.url();
      if (/payments|preferences|process|card|checkout|review/i.test(url) && !url.includes('secure-fields')) {
        let body = '';
        try { body = (await response.text()).slice(0, 1500); } catch { /* sin cuerpo */ }
        events.push({ kind: 'response', status: response.status(), url: url.split('?')[0], body });
      }
    });

    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(6000);
    const cvvFrame = page.frameLocator('#iframe-sf-securityCode');
    let cvvInput = cvvFrame.locator('input#securityCode');
    if ((await cvvInput.count()) === 0) cvvInput = cvvFrame.locator('input:visible').first();
    await cvvInput.waitFor({ state: 'visible', timeout: 30000 });
    await cvvInput.fill('123');
    await page.getByRole('button', { name: /^Pagar$/ }).first().click();
    await page.waitForTimeout(15000);

    const result = {
      url: page.url(),
      body: (await page.locator('body').innerText().catch(() => '')).slice(0, 1200),
      events,
    };
    fs.writeFileSync(file.replace(/\.json$/, '-network.json'), JSON.stringify(result, null, 2), 'utf8');
    console.log(JSON.stringify(result, null, 2));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
