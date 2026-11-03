/* Playwright y Chromium deben estar disponibles en NODE_PATH. */
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const bundledChromium = require('@sparticuz/chromium').default;
const url = process.env.BASE_URL || 'http://127.0.0.1:4173/prototipo-copilot-vz/recomendacion/';

(async () => {
  for (const width of [320, 390, 1440]) {
    const height = width === 320 ? 700 : 844;
    const isMobile = width < 500;
    const browser = await chromium.launch({
      executablePath: await bundledChromium.executablePath(),
      args: bundledChromium.args,
      headless: true,
    });
    const page = await browser.newPage({ viewport: { width, height }, isMobile, hasTouch: isMobile });
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('response', (response) => { if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`); });
    await page.goto(url, { waitUntil: 'networkidle' });
    assert.equal(await page.title(), 'Copilot VZ · Propuesta de recomendación');
    assert.equal(await page.locator('.hero img').evaluate((image) => image.complete && image.naturalWidth > 0), true);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    const footer = await page.locator('.recommendation-footer').boundingBox();
    assert.ok(footer.y >= 0 && footer.y + footer.height <= height + 1, 'la acción debe permanecer visible');
    if (width === 390 && process.env.CAPTURE_PATH) await page.screenshot({ path: process.env.CAPTURE_PATH });
    const help = page.locator('#open-help');
    if (isMobile) await help.tap(); else await help.click();
    assert.equal(await page.locator('#help-dialog').evaluate((dialog) => dialog.open), true);
    await page.getByRole('button', { name: 'Entendido' }).click();
    assert.equal(await help.evaluate((button) => document.activeElement === button), true);
    await page.locator('#view-product').click();
    assert.equal(await page.locator('#demo-dialog').evaluate((dialog) => dialog.open), true);
    await page.getByRole('button', { name: 'Cerrar' }).click();
    await page.locator('#back-button').click();
    await page.waitForURL('**/prototipo-copilot-vz/');
    assert.equal(await page.title(), 'Copilot VZ · Propuesta de conversación');
    assert.deepEqual(errors, []);
    console.log(`OK: ${width}px, imagen, ayuda, simulación y regreso a conversación`);
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
