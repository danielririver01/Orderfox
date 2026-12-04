/* Usa exclusivamente Playwright y Chromium ya instalados. No llama al backend. */
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const output = path.resolve(__dirname, 'capturas');
fs.mkdirSync(output, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const failures = [];
  let checks = 0;
  try {
    for (const width of [320, 390, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 950 }, reducedMotion: 'reduce' });
      page.on('pageerror', (error) => failures.push(error.message));
      page.on('request', (request) => {
        if (/^https?:/.test(request.url())) failures.push('Petición externa: ' + request.url());
      });
      await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
      await page.evaluate(() => document.fonts.ready);
      assert.equal(await page.title(), 'Velzia Hub · Propuesta de alta');
      assert.equal(await page.locator('.hero img').evaluate((img) => img.complete && img.naturalWidth > 0), true);
      for (let i = 0; i < 5; i++) {
        if (width === 1440) await page.locator(`[data-jump="${i}"]`).click();
        else {
          // Recorrido completo por las acciones de la pantalla, no solo el selector.
          if (i === 2) {
            await page.locator('#next').click();
            assert.match(await page.locator('#notice').innerText(), /cuatro documentos/);
            await page.locator('#fill').click();
          }
          if (i === 3) {
            assert.equal(await page.locator('#next').isDisabled(), true);
            await page.locator('#consent').check();
            await page.locator('#send-code').click();
            await page.locator('#otp').fill('123456');
            await page.locator('#next').click();
            assert.match(await page.locator('#notice').innerText(), /000000/);
            await page.locator('#otp').fill('000000');
          }
        }
        assert.equal(await page.locator(`[data-screen="${i}"]`).isVisible(), true);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
        assert.equal(await page.locator('#viewport').evaluate((el) => el.scrollWidth <= el.clientWidth), true);
        assert.equal(await page.locator('#next').evaluate((el) => el.getBoundingClientRect().bottom <= innerHeight), true);
        if (width === 1440) await page.locator('.phone').screenshot({ path: path.join(output, `M0${i + 1}.png`) });
        checks++;
        if (width !== 1440 && i < 4) await page.locator('#next').click();
      }
      await page.locator('#state').selectOption('offline');
      assert.equal(await page.locator('#next').isDisabled(), true);
      assert.match(await page.locator('#notice').innerText(), /sin conexión/);
      await page.locator('#state').selectOption('observed');
      assert.match(await page.locator('#status-title').innerText(), /corregir/);
      await page.locator('#next').click();
      assert.equal(await page.locator('[data-screen="2"]').isVisible(), true);
      if (width === 1440) await page.locator('[data-jump="3"]').click();
      else await page.locator('#next').click();
      await page.locator('#state').selectOption('contract');
      assert.equal(await page.locator('#next').isDisabled(), true);
      assert.equal(await page.locator('#send-code').isDisabled(), true);
      await page.locator('#state').selectOption('normal');
      if (width === 1440) await page.locator('[data-jump="4"]').click();
      else await page.locator('#next').click();
      await page.locator('#receipt').click();
      assert.equal(await page.locator('#receipt-dialog').evaluate((dialog) => dialog.open), true);
      await page.keyboard.press('Escape');
      assert.equal(await page.locator('#receipt-dialog').evaluate((dialog) => dialog.open), false);
      checks += 4;
      await page.close();
    }
    assert.deepEqual(failures, []);
    console.log(JSON.stringify({ checks, widths: [320, 390, 1440], errors: failures, externalRequests: 0 }));
  } finally { await browser.close(); }
})().catch((error) => { console.error(error); process.exitCode = 1; });
