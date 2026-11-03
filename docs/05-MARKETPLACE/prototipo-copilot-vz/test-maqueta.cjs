/* Ejecutar con Playwright disponible en NODE_PATH y un servidor en BASE_URL. */
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const bundledChromium = require('@sparticuz/chromium').default;
const baseURL = process.env.BASE_URL || 'http://127.0.0.1:4173/';

(async () => {
  for (const width of [320, 390, 1440]) {
    // El binario de serverless usa single-process: un navegador por tamaño.
    const browser = await chromium.launch({
      executablePath: await bundledChromium.executablePath(),
      args: bundledChromium.args,
      headless: true,
    });
    const page = await browser.newPage({ viewport: { width, height: 844 } });
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('response', (response) => {
      if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
    });
    await page.goto(baseURL, { waitUntil: 'networkidle' });
    assert.equal(await page.title(), 'Copilot VZ · Propuesta de conversación');
    assert.equal(await page.locator('.product-card').count(), 2);
    assert.equal(await page.locator('.product-image img').evaluateAll(
      (images) => images.every((image) => image.complete && image.naturalWidth > 0)), true);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    const composerBox = await page.locator('#composer').boundingBox();
    assert.ok(composerBox.y >= 0 && composerBox.y + composerBox.height <= 845, 'el campo debe permanecer visible');
    if (width === 390 && process.env.CAPTURE_PATH) {
      await page.screenshot({ path: process.env.CAPTURE_PATH });
    }
    await page.locator('[data-demo-action="Ver almuerzo casero"]').click();
    assert.equal(await page.locator('#demo-dialog').evaluate((dialog) => dialog.open), true);
    await page.getByRole('button', { name: 'Cerrar' }).click();
    assert.equal(await page.locator('#demo-dialog').evaluate((dialog) => dialog.open), false);
    const message = '<img src=x onerror=alert(1)> ¿Hay opciones?';
    await page.locator('#question').fill(message);
    await page.locator('#composer').evaluate((form) => form.requestSubmit());
    assert.equal(await page.locator('.new-user').last().textContent(), message);
    assert.match(await page.locator('.new-assistant').last().textContent(), /maqueta/);
    assert.equal(await page.locator('#new-messages img').count(), 0);
    await page.getByRole('button', { name: 'Ver más opciones' }).click();
    assert.equal(await page.locator('.new-user').count(), 2);
    assert.deepEqual(errors, []);
    console.log(`OK: ${width}px, imágenes, diálogo, entrada y simulación`);
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
