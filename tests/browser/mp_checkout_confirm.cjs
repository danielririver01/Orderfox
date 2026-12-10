/* Completa el pago sandbox con la tarjeta de prueba guardada. */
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
  try {
    const page = context.pages()[0] || await context.newPage();
    page.setDefaultTimeout(30000);
    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.getByText('¿Cómo quieres pagar?', { exact: true }).waitFor({ timeout: 60000 }).catch(() => {});

    const cvvFrame = page.frameLocator('#iframe-sf-securityCode');
    let cvvInput = cvvFrame.locator('input#securityCode');
    if ((await cvvInput.count()) === 0) cvvInput = cvvFrame.locator('input:visible').first();
    await cvvInput.waitFor({ state: 'visible', timeout: 30000 });
    await cvvInput.fill('123');

    const pay = page.getByRole('button', { name: /^Pagar$/ }).first();
    await pay.waitFor({ timeout: 30000 });
    await pay.click();

    const deadline = Date.now() + 90 * 1000;
    while (Date.now() < deadline) {
      const url = page.url();
      if (url.includes('/checkout/success') || url.includes('/checkout/pending') || url.includes('/checkout/failure')) break;
      const body = await page.locator('body').innerText().catch(() => '');
      if (/pago (aprobado|exitoso|realizado)|gracias por tu (compra|pago)|pago pendiente/i.test(body)) break;
      await page.waitForTimeout(2000);
    }

    await page.waitForTimeout(2500);
    const result = {
      url: page.url(),
      body: (await page.locator('body').innerText().catch(() => '')).slice(0, 3000),
    };
    fs.writeFileSync(file.replace(/\.json$/, '-pay-result.json'), JSON.stringify(result, null, 2), 'utf8');
    console.log(JSON.stringify(result, null, 2));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
