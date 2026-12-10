const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const STATES = ['ready', 'opening', 'pending', 'confirmed', 'failure', 'uncertain', 'unavailable'];

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const captures = path.join(__dirname, 'capturas');
  fs.mkdirSync(captures, { recursive: true });
  const errors = [];
  const requests = [];
  let checks = 0;
  try {
    for (const width of [360, 390, 448, 1100]) {
      const page = await browser.newPage({ viewport: { width, height: 1200 }, reducedMotion: 'reduce' });
      page.on('pageerror', error => errors.push(error.message));
      await page.route(/^https?:/, route => { requests.push(route.request().url()); return route.abort(); });
      await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
      await page.evaluate(() => document.fonts.ready);
      assert(await page.evaluate(() => document.fonts.check('700 16px Jakarta')), 'Jakarta no cargó');
      checks++;

      const phone = page.locator('#primary-phone');
      for (const state of STATES) {
        await page.locator('#preview-state').selectOption(state);
        assert.equal(await phone.getAttribute('data-state'), state);
        checks++;
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
          `Desborde ${width}/${state}`);
        checks++;
        const heights = await phone.locator('button').evaluateAll(buttons =>
          buttons.filter(button => button.offsetParent !== null).map(button => button.getBoundingClientRect().height));
        assert(heights.every(height => height >= 44), `Objetivos táctiles ${width}/${state}: ${heights}`);
        checks++;
        const title = await phone.locator('[data-field="title"]').textContent();
        assert(title.trim().length > 3, `Título vacío ${state}`);
        checks++;
        if (state === 'opening') {
          assert(await phone.locator('[data-action="main"]').isDisabled(), 'Abriendo debe deshabilitar el CTA');
          checks++;
        }
        if (state === 'uncertain' || state === 'pending' || state === 'failure') {
          const notice = await phone.locator('[data-field="notice"]').textContent();
          assert(/no (vuelvas|repitas)|sigue sin pagar/i.test(notice), `Aviso preventivo en ${state}`);
          checks++;
        }
        if (width === 1100) await phone.screenshot({ path: path.join(captures, state + '.png') });
      }

      // El ancho elegido se aplica solo a los botones de la maqueta.
      if (width === 1100) {
        await page.locator('.widths button[data-width="360"]').click();
        assert.equal(await phone.evaluate(node => Math.round(node.getBoundingClientRect().width)), 360);
        checks++;
        await page.locator('.widths button[data-width="390"]').click();
      }

      // Recorrido: por pagar → abriendo; fallo → reintento.
      await page.locator('#preview-state').selectOption('ready');
      await phone.locator('[data-action="main"]').click();
      assert.equal(await phone.getAttribute('data-state'), 'opening');
      checks++;
      assert(await phone.locator('[data-action="main"]').isDisabled());
      checks++;
      await page.locator('#preview-state').selectOption('failure');
      await phone.locator('[data-action="main"]').click();
      assert.equal(await phone.getAttribute('data-state'), 'ready');
      checks++;
      assert.match(await page.locator('#preview-message').textContent(), /No se envía ninguna solicitud|reintentar/i);
      checks++;

      if (width === 1100) {
        await page.locator('#preview-state').selectOption('ready');
        await page.evaluate(() => { document.getElementById('preview-message').textContent = ''; });
        await page.screenshot({ path: path.join(captures, 'propuesta-c10.png'), fullPage: true });
      }
      if (width === 360) await page.screenshot({ path: path.join(captures, 'responsive-360.png'), fullPage: true });
      await page.close();
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(requests, []);
    checks += 2;
    console.log(JSON.stringify({ checks, page_errors: errors.length, external_requests: requests.length, screenshots: captures }));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
