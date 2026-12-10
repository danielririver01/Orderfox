/* Depura el clic en Continuar del formulario de tarjeta (solo URLs y estados). */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const log = [];

const focusVisibleInput = async (page, id) => {
  const handle = await page.locator(`#${id}`).elementHandle();
  const frame = await handle.contentFrame();
  await frame.waitForFunction(() => [...document.querySelectorAll('input')].some(i => i.getBoundingClientRect().width > 10), null, { timeout: 30000 });
  await frame.evaluate(() => {
    const input = [...document.querySelectorAll('input')].find(i => i.getBoundingClientRect().width > 10);
    input.focus();
  });
};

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
    page.setDefaultTimeout(40000);
    page.on('response', async response => {
      const url = response.url();
      if (response.status() >= 400 || /\/(v1|cash|checkout\/v1\/api)\//.test(url)) {
        let body = '';
        try { body = (await response.text()).slice(0, 600); } catch { /* sin cuerpo */ }
        log.push({ kind: 'response', status: response.status(), url: url.split('?')[0], body });
      }
    });
    page.on('request', request => {
      const url = request.url();
      if (request.method() !== 'GET' && /\/(v1|checkout\/v1\/api)\//.test(url)) {
        log.push({ kind: 'request', method: request.method(), url: url.split('?')[0] });
      }
    });
    page.on('requestfailed', request => {
      log.push({ kind: 'failed', url: request.url().split('?')[0], error: request.failure()?.errorText });
    });
    page.on('console', message => {
      if (message.type() === 'error') log.push({ console: message.text().slice(0, 400) });
    });
    page.on('pageerror', error => log.push({ pageerror: String(error).slice(0, 400) }));

    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(5000);
    await page.getByText('Elegir otro medio de pago', { exact: false }).first().click();
    await page.waitForTimeout(3000);
    await page.locator('button[aria-labelledby="new_card_row-content"]').first().click();
    await page.waitForTimeout(5000);

    for (const [id, value] of [['iframe-sf-cardNumber', '5254133674403564'], ['iframe-sf-expirationDate', '1130'], ['iframe-sf-securityCode', '123']]) {
      await focusVisibleInput(page, id);
      await page.keyboard.type(value, { delay: 60 });
    }
    await page.locator('#cardholderName').fill('APRO');
    await page.locator('#cardholderIdentificationNumber').fill('123456789');
    await page.waitForTimeout(1500);

    await page.getByRole('button', { name: /Continuar/i }).first().click();
    await page.waitForTimeout(15000);
    log.push({ after: page.url(), text: (await page.locator('body').innerText()).slice(0, 500) });
    console.log(JSON.stringify(log, null, 2));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
