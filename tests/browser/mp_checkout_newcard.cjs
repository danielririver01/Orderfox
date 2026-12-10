/* Flujo completo de pago sandbox con tarjeta nueva. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');
const out = name => path.join(shots, name);
const CARD = { number: '5254133674403564', exp: '1130', cvv: '123', holder: 'APRO', doc: '123456789' };
const steps = [];
const errors = [];

const focusVisibleInput = async (page, id) => {
  const handle = await page.locator(`#${id}`).elementHandle();
  const frame = await handle.contentFrame();
  await frame.waitForFunction(() => [...document.querySelectorAll('input')].some(i => i.getBoundingClientRect().width > 10), null, { timeout: 30000 });
  await frame.evaluate(() => {
    const input = [...document.querySelectorAll('input')].find(i => i.getBoundingClientRect().width > 10);
    input.focus();
  });
};

const bodyText = page => page.locator('body').innerText().catch(() => '');
const step = async (page, name) => {
  const entry = { name, url: page.url(), text: (await bodyText(page)).slice(0, 260).replace(/\s+/g, ' ') };
  steps.push(entry);
  await page.screenshot({ path: out(`pay-${steps.length}-${name}.png`), fullPage: true });
  return entry;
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
      if (response.status() >= 400 && !response.url().includes('secure-fields')) {
        errors.push({ status: response.status(), url: response.url().split('?')[0] });
      }
    });

    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(5000);
    await step(page, 'inicio');

    const other = page.getByText('Elegir otro medio de pago', { exact: false }).first();
    if (await other.count()) {
      await other.click();
      await page.waitForTimeout(3000);
      await page.locator('button[aria-labelledby="new_card_row-content"]').first().click();
      await page.waitForTimeout(5000);
      await step(page, 'formulario');

      for (const [id, value] of [['iframe-sf-cardNumber', CARD.number], ['iframe-sf-expirationDate', CARD.exp], ['iframe-sf-securityCode', CARD.cvv]]) {
        await focusVisibleInput(page, id);
        await page.keyboard.type(value, { delay: 60 });
      }
      await page.locator('#cardholderName').fill(CARD.holder);
      await page.locator('#cardholderIdentificationNumber').fill(CARD.doc);
      await page.waitForTimeout(800);
      await step(page, 'tarjeta-llena');
      await page.getByRole('button', { name: /Continuar/i }).first().click();
      await page.waitForTimeout(8000);
      await step(page, 'tras-continuar');
    }

    let text = await bodyText(page);
    if (/cuotas/i.test(text)) {
      const firstOption = page.getByText('1x', { exact: true }).first();
      if (await firstOption.count()) {
        await firstOption.click({ force: true }).catch(() => {});
        await page.waitForTimeout(2000);
      }
      await page.getByRole('button', { name: /Continuar/i }).first().click();
      await page.waitForTimeout(8000);
      await step(page, 'tras-cuotas');
    }

    text = await bodyText(page);
    const pay = page.getByRole('button', { name: /^Pagar$/ }).first();
    if (await pay.count()) {
      await pay.click();
      const deadline = Date.now() + 120 * 1000;
      while (Date.now() < deadline) {
        const url = page.url();
        const current = await bodyText(page);
        if (url.includes('/checkout/success') || url.includes('/checkout/pending') || url.includes('/checkout/failure')) break;
        if (/pago (aprobado|exitoso|realizado|rechazado)|gracias por tu (compra|pago)|pago pendiente|algo anduvo mal|volver a la tienda/i.test(current) && url !== data.checkout_url) break;
        await page.waitForTimeout(2000);
      }
      await page.waitForTimeout(3000);
      await step(page, 'resultado');
    } else {
      await step(page, 'sin-boton-pagar');
    }

    const result = { steps, errors };
    fs.writeFileSync(file.replace(/\.json$/, '-pay-result.json'), JSON.stringify(result, null, 2), 'utf8');
    console.log(JSON.stringify(result, null, 2));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
