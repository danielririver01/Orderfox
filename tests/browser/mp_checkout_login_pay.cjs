/* Flujo completo con comprador nuevo: espera login manual y paga con tarjeta de prueba. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');
const out = name => path.join(shots, name);
const statusFile = out('login-pay-status.json');
const CARD = { number: '5254133674403564', exp: '1130', cvv: '123', holder: 'APRO', doc: '123456789' };
const steps = [];
const errors = [];

const bodyText = page => page.locator('body').innerText().catch(() => '');
const setStatus = payload => fs.writeFileSync(statusFile, JSON.stringify({ at: new Date().toISOString(), payload }, null, 2), 'utf8');
const step = async (page, name) => {
  const text = (await bodyText(page)).slice(0, 400).replace(/\s+/g, ' ');
  steps.push({ name, url: page.url(), text });
  await page.screenshot({ path: out(`lp-${steps.length}-${name}.png`), fullPage: true }).catch(() => {});
  setStatus({ phase: name, steps });
  console.log(`STEP ${name} :: ${page.url()} :: ${text.slice(0, 160)}`);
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
    page.setDefaultTimeout(60000);
    page.on('response', async response => {
      if (response.status() >= 400 && !response.url().includes('secure-fields')) {
        errors.push({ status: response.status(), url: response.url().split('?')[0] });
        setStatus({ phase: 'http-error', steps, errors });
      }
    });

    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(4000);
    await step(page, 'abierto');

    setStatus({ phase: 'esperando-login', steps });
    console.log('Esperando a que inicies sesión y llegues al formulario de tarjeta (máx 15 min)...');
    const loginDeadline = Date.now() + 15 * 60 * 1000;
    let ready = false;
    while (Date.now() < loginDeadline) {
      const text = await bodyText(page);
      if (/Completa los datos de tu tarjeta|Elegir otro medio de pago/i.test(text)) {
        ready = true;
        break;
      }
      await page.waitForTimeout(3000);
    }
    if (!ready) throw new Error('No se completó el inicio de sesión a tiempo');
    await page.waitForTimeout(3000);
    await step(page, 'logueado');

    let text = await bodyText(page);
    if (!/Completa los datos de tu tarjeta/i.test(text)) {
      await page.getByText('Elegir otro medio de pago', { exact: false }).first().click();
      await page.waitForTimeout(3000);
      await page.locator('button[aria-labelledby="new_card_row-content"]').first().click();
      await page.waitForTimeout(5000);
      await step(page, 'formulario');
    }
    await step(page, 'formulario-listo');

    for (const [id, value] of [['iframe-sf-cardNumber', CARD.number], ['iframe-sf-expirationDate', CARD.exp], ['iframe-sf-securityCode', CARD.cvv]]) {
      await focusVisibleInput(page, id);
      await page.keyboard.type(value, { delay: 60 });
    }
    await page.locator('#cardholderName').fill(CARD.holder);
    await page.locator('#cardholderIdentificationNumber').fill(CARD.doc);
    await page.waitForTimeout(1000);
    await step(page, 'tarjeta-llena');

    await page.getByRole('button', { name: /Continuar/i }).first().click();
    await page.waitForTimeout(9000);
    await step(page, 'tras-continuar');

    text = await bodyText(page);
    if (/cuotas/i.test(text)) {
      const option = page.getByText('1x', { exact: true }).first();
      if (await option.count()) {
        await option.click({ force: true }).catch(() => {});
        await page.waitForTimeout(2000);
      }
      await page.getByRole('button', { name: /Continuar/i }).first().click();
      await page.waitForTimeout(9000);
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

    fs.writeFileSync(file.replace(/\.json$/, '-login-pay-result.json'), JSON.stringify({ steps, errors }, null, 2), 'utf8');
    setStatus({ phase: 'terminado', steps, errors });
    console.log('RESULT ' + JSON.stringify({ steps, errors }, null, 2));
    await page.waitForTimeout(240000);
  } finally {
    await context.close();
  }
})().catch(error => {
  setStatus({ phase: 'error', message: String(error).slice(0, 500), steps, errors });
  console.error(error);
  process.exitCode = 1;
});
