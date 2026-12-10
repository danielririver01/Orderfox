/* Paga usando el saldo disponible del comprador de prueba. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');
const out = name => path.join(shots, name);
const steps = [];
const errors = [];

const bodyText = page => page.locator('body').innerText().catch(() => '');
const step = async (page, name) => {
  steps.push({ name, url: page.url(), text: (await bodyText(page)).slice(0, 300).replace(/\s+/g, ' ') });
  await page.screenshot({ path: out(`bal-${steps.length}-${name}.png`), fullPage: true });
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
    await page.waitForTimeout(6000);
    await step(page, 'inicio');

    const rows = await page.getByRole('button').evaluateAll(list => list.map(el => ({
      text: (el.innerText || '').trim().slice(0, 60), labelledby: el.getAttribute('aria-labelledby'),
    })).filter(item => item.text));
    console.log('ROWS ' + JSON.stringify(rows, null, 2));

    const wallet = page.getByText('Dinero disponible', { exact: false }).first();
    if (await wallet.count()) {
      await wallet.click({ force: true }).catch(() => {});
      await page.waitForTimeout(4000);
      await step(page, 'saldo');
    }

    const cont = page.getByRole('button', { name: /Continuar/i }).first();
    if (await cont.count()) {
      await cont.click();
      await page.waitForTimeout(8000);
      await step(page, 'tras-continuar');
    }

    const pay = page.getByRole('button', { name: /^Pagar$/ }).first();
    if (await pay.count()) {
      await pay.click();
      const deadline = Date.now() + 120 * 1000;
      while (Date.now() < deadline) {
        const url = page.url();
        const current = await bodyText(page);
        if (/checkout\/(success|pending|failure)/.test(url)) break;
        if (/pago (aprobado|exitoso|realizado|rechazado)|gracias por tu (compra|pago)|pago pendiente|algo anduvo mal/i.test(current)) break;
        await page.waitForTimeout(2000);
      }
      await page.waitForTimeout(3000);
      await step(page, 'resultado');
    }

    fs.writeFileSync(file.replace(/\.json$/, '-balance-result.json'), JSON.stringify({ steps, errors }, null, 2), 'utf8');
    console.log(JSON.stringify({ steps, errors }, null, 2));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
