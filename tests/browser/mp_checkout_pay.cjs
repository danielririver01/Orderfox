/* Abre el checkout sandbox y espera el pago del comprador de prueba. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = process.env.MP_CHECKOUT_FILE
  || path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const profile = process.env.MP_BUYER_PROFILE
  || path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));

(async () => {
  const context = await chromium.launchPersistentContext(profile, {
    headless: false,
    ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
    viewport: { width: 1280, height: 900 },
    locale: 'es-CO',
  });
  const page = context.pages()[0] || await context.newPage();
  page.setDefaultTimeout(20000);
  console.log('Checkout abierto. Inicia sesión con el comprador 3196858459 y paga con la tarjeta de prueba.');
  await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });

  const deadline = Date.now() + 10 * 60 * 1000;
  while (Date.now() < deadline) {
    const url = page.url();
    if (url.includes('/checkout/success') || url.includes('/checkout/pending') || url.includes('/checkout/failure')) break;
    const body = await page.locator('body').innerText().catch(() => '');
    if (/pago (aprobado|exitoso|realizado)|gracias por tu (compra|pago)/i.test(body)) break;
    await page.waitForTimeout(2000);
  }

  await page.waitForTimeout(2500);
  const result = {
    url: page.url(),
    body: (await page.locator('body').innerText().catch(() => '')).slice(0, 2000),
  };
  fs.writeFileSync(file.replace(/\.json$/, '-result.json'), JSON.stringify(result, null, 2), 'utf8');
  console.log('Resultado del checkout:', result.url);
  console.log(result.body.slice(0, 600));
  await context.close();
})().catch(error => { console.error(error); process.exitCode = 1; });
