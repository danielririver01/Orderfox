/* Pago invitado robusto: tarjeta -> cuotas -> pagar, con captura de la respuesta real de MP. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');
const out = name => path.join(shots, name);
const CARD = {
  number: process.env.MP_CARD_NUMBER || '5254133674403564',
  exp: process.env.MP_CARD_EXP || '1130',
  cvv: process.env.MP_CARD_CVV || '123',
  holder: process.env.MP_CARD_HOLDER || 'APRO',
  doc: process.env.MP_CARD_DOC || '123456789',
};
const steps = [];
const interesting = [];

const bodyText = page => page.locator('body').innerText().catch(() => '');
const step = async (page, name) => {
  const text = (await bodyText(page)).slice(0, 400).replace(/\s+/g, ' ');
  const buttons = await page.locator('button').evaluateAll(list => list.map((el, i) => ({
    i, text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 60), visible: el.offsetParent !== null,
  })).filter(item => item.text && item.visible));
  steps.push({ name, url: page.url(), text, buttons });
  await page.screenshot({ path: out(`g2-${steps.length}-${name}.png`), fullPage: true }).catch(() => {});
  console.log(`STEP ${name} :: ${text.slice(0, 140)} :: BUTTONS ${JSON.stringify(buttons.map(b => b.text))}`);
};

const focusField = async (page, id) => {
  const input = page.frameLocator(`#${id}`).locator('input').first();
  await input.waitFor({ state: 'visible', timeout: 45000 });
  await input.click();
};

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, `Temp/opencode/mp-buyer-guest-${Date.now()}`),
    {
      headless: false,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  const page = context.pages()[0] || await context.newPage();
  try {
    page.setDefaultTimeout(45000);
    page.on('response', async response => {
      const url = response.url();
      if (/\/v1\/payments|card_tokens|checkout\/v1\/api\/flow/.test(url)) {
        let body = '';
        try { body = (await response.text()).slice(0, 20000); } catch { /* sin cuerpo */ }
        interesting.push({ status: response.status(), url: url.split('?')[0], body });
        console.log(`HTTP ${response.status()} ${url.split('?')[0]} :: ${body.replace(/\s+/g, ' ').slice(0, 240)}`);
      }
    });

    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(7000);
    await step(page, 'opciones');

    await page.locator('button').filter({ hasText: /^Tarjeta/ }).first().click({ force: true });
    await page.waitForTimeout(7000);
    await step(page, 'formulario');

    const email = page.locator('input[type="email"], input[name*="email" i], #email');
    if (await email.count()) {
      if (await email.first().isVisible().catch(() => false)) {
        await email.first().fill('comprador.sandbox@velzia.shop');
        console.log('EMAIL_FILLED');
      }
    }

    for (const [id, value] of [['iframe-sf-cardNumber', CARD.number], ['iframe-sf-expirationDate', CARD.exp], ['iframe-sf-securityCode', CARD.cvv]]) {
      await focusField(page, id);
      await page.keyboard.type(value, { delay: 60 });
    }
    await page.locator('#cardholderName').fill(CARD.holder);
    await page.locator('#cardholderIdentificationNumber').fill(CARD.doc);
    await page.waitForTimeout(1500);
    await step(page, 'tarjeta-llena');

    await page.getByRole('button', { name: /Continuar/i }).first().click();
    await page.waitForTimeout(10000);
    await step(page, 'cuotas');

    let text = await bodyText(page);
    if (/cuota/i.test(text)) {
      const one = page.getByText('1x', { exact: true }).first();
      if (await one.count()) {
        await one.click({ force: true }).catch(() => {});
        await page.waitForTimeout(2000);
      }
      const next = page.getByRole('button', { name: /Continuar|Pagar/i }).first();
      if (await next.count()) {
        await next.click();
        await page.waitForTimeout(10000);
        await step(page, 'tras-cuotas');
      } else {
        await step(page, 'sin-boton-en-cuotas');
      }
    }

    const reviewInputs = await page.locator('input').evaluateAll(list => list.map((el, i) => ({
      i, type: el.type, name: el.name, id: el.id, placeholder: el.placeholder,
      visible: el.offsetParent !== null,
    })));
    console.log('REVIEW_INPUTS ' + JSON.stringify(reviewInputs));

    const reviewEmail = page.locator(
      'input[placeholder*="email" i], input[name*="email" i], input[id*="email" i], input[autocomplete="email"]',
    );
    if (await reviewEmail.count()) {
      const field = reviewEmail.last();
      if (await field.isVisible().catch(() => false)) {
        await field.fill(process.env.MP_GUEST_EMAIL || 'comprador.sandbox@velzia.shop');
        await page.waitForTimeout(1200);
        console.log('REVIEW_EMAIL_FILLED');
        await step(page, 'email-review');
      }
    } else {
      await step(page, 'sin-campo-email');
    }

    text = await bodyText(page);
    const pay = page.locator('button').filter({ hasText: /^Pagar/i }).first();
    if (await pay.count()) {
      await pay.click();
      const deadline = Date.now() + 180 * 1000;
      while (Date.now() < deadline) {
        const url = page.url();
        const current = await bodyText(page);
        if (/checkout\/(success|pending|failure)|gracias|aprobad|rechazad|pendiente|algo anduvo mal|error/i.test(url + ' ' + current)) break;
        await page.waitForTimeout(2500);
      }
      await page.waitForTimeout(5000);
      await step(page, 'resultado');
    } else {
      await step(page, 'sin-boton-pagar');
    }

    fs.writeFileSync(out('guest2-result.json'), JSON.stringify({ steps, interesting }, null, 2), 'utf8');
    console.log('DONE');
  } catch (error) {
    fs.writeFileSync(out('guest2-result.json'), JSON.stringify({ steps, interesting, error: String(error).slice(0, 400) }, null, 2), 'utf8');
    console.error(error);
  } finally {
    await page.waitForTimeout(90000).catch(() => {});
    await context.close();
  }
})();
