/* Pago como invitado: Sin cuenta de Mercado Pago -> Tarjeta. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');
const out = name => path.join(shots, name);
const statusFile = out('guest-pay-status.json');
const CARD = { number: '5254133674403564', exp: '1130', cvv: '123', holder: 'APRO', doc: '123456789' };
const steps = [];
const errors = [];

const bodyText = page => page.locator('body').innerText().catch(() => '');
const setStatus = payload => fs.writeFileSync(statusFile, JSON.stringify({ at: new Date().toISOString(), payload }, null, 2), 'utf8');
const step = async (page, name) => {
  const text = (await bodyText(page)).slice(0, 500).replace(/\s+/g, ' ');
  steps.push({ name, url: page.url(), text });
  await page.screenshot({ path: out(`gp-${steps.length}-${name}.png`), fullPage: true }).catch(() => {});
  setStatus({ phase: name, steps });
  console.log(`STEP ${name} :: ${page.url()} :: ${text.slice(0, 200)}`);
};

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
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile-3'),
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
      if (response.status() >= 400 && !response.url().includes('secure-fields')) {
        errors.push({ status: response.status(), url: response.url().split('?')[0] });
        setStatus({ phase: 'http-error', steps, errors });
      }
    });

    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(6000);
    await step(page, 'opciones');

    const buttons = await page.locator('button').evaluateAll(list => list.map((el, index) => ({
      index, text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 70),
    })).filter(item => item.text));
    console.log('BUTTONS ' + JSON.stringify(buttons));

    const target = buttons.find(item => /tarjeta/i.test(item.text) && !/cuenta/i.test(item.text));
    if (!target) throw new Error('No encontré la opción de tarjeta sin cuenta');
    await page.locator('button').nth(target.index).click({ force: true });
    await page.waitForTimeout(6000);
    await step(page, 'formulario');

    const emailField = page.locator('input[type="email"], input[name*="email" i], #email');
    if (await emailField.count()) {
      const visible = await emailField.first().isVisible().catch(() => false);
      if (visible) {
        await emailField.first().fill('comprador.sandbox@velzia.shop');
        console.log('email invitado rellenado');
      }
    }

    for (const [id, value] of [['iframe-sf-cardNumber', CARD.number], ['iframe-sf-expirationDate', CARD.exp], ['iframe-sf-securityCode', CARD.cvv]]) {
      await focusVisibleInput(page, id);
      await page.keyboard.type(value, { delay: 60 });
    }
    await page.locator('#cardholderName').fill(CARD.holder);
    await page.locator('#cardholderIdentificationNumber').fill(CARD.doc);
    await page.waitForTimeout(1000);
    await step(page, 'tarjeta-llena');

    await page.getByRole('button', { name: /Continuar/i }).first().click();
    await page.waitForTimeout(10000);
    await step(page, 'tras-continuar');

    let text = await bodyText(page);
    if (/cuotas/i.test(text)) {
      const option = page.getByText('1x', { exact: true }).first();
      if (await option.count()) {
        await option.click({ force: true }).catch(() => {});
        await page.waitForTimeout(2000);
      }
      await page.getByRole('button', { name: /Continuar/i }).first().click();
      await page.waitForTimeout(10000);
      await step(page, 'tras-cuotas');
    }

    const pay = page.getByRole('button', { name: /^Pagar$/ }).first();
    if (await pay.count()) {
      await pay.click();
      const deadline = Date.now() + 150 * 1000;
      while (Date.now() < deadline) {
        const url = page.url();
        const current = await bodyText(page);
        if (/checkout\/(success|pending|failure)/.test(url)) break;
        if (/pago (aprobado|exitoso|realizado|rechazado)|gracias por tu (compra|pago)|pago pendiente|algo anduvo mal/i.test(current)) break;
        await page.waitForTimeout(2500);
      }
      await page.waitForTimeout(4000);
      await step(page, 'resultado');
    } else {
      await step(page, 'sin-pagar');
    }

    fs.writeFileSync(file.replace(/\.json$/, '-guest-result.json'), JSON.stringify({ steps, errors }, null, 2), 'utf8');
    setStatus({ phase: 'terminado', steps, errors });
    console.log('RESULT ' + JSON.stringify({ steps, errors }, null, 2));
    // Mantener la ventana abierta 3 minutos para revisar el resultado en pantalla.
    await page.waitForTimeout(180000);
  } catch (error) {
    setStatus({ phase: 'error', message: String(error).slice(0, 400), steps, errors });
    console.error(error);
    await page.waitForTimeout(120000);
  } finally {
    await context.close();
  }
})();
