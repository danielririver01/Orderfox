/* Requiere Playwright, Chromium y la carpeta 05-MARKETPLACE servida en BASE_URL. */
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const bundledChromium = require('@sparticuz/chromium').default;
const baseURL = process.env.BASE_URL || 'http://127.0.0.1:4173/';

(async () => {
  for (const width of [320, 390, 768, 846]) {
    const browser = await chromium.launch({
      executablePath: await bundledChromium.executablePath(),
      args: bundledChromium.args,
      headless: true,
    });
    const page = await browser.newPage({ viewport: { width, height: 844 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('response', response => {
      if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
    });
    await page.goto(new URL('prototipo-stitch/busqueda/', baseURL).href, { waitUntil: 'networkidle' });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.equal(await page.locator('.result-card:visible').count(), 3);
    const copilot = page.getByRole('link', { name: 'Pedir ayuda a Copilot VZ para buscar' });
    assert.equal(await copilot.evaluate(el => getComputedStyle(el).position), 'fixed');
    assert.equal(await copilot.locator('svg path').count(), 4);
    assert.equal(await copilot.locator('svg').evaluate(el => getComputedStyle(el).fill), 'rgb(255, 255, 255)');
    const copilotBox = await copilot.boundingBox();
    assert.ok(Math.abs(copilotBox.y + copilotBox.height / 2 - 844 / 2) < 1, 'Copilot debe flotar a media altura');
    const navigationBox = await page.locator('.bottom-nav').boundingBox();
    assert.ok(copilotBox.y + copilotBox.height <= navigationBox.y, 'Copilot no debe tapar la navegación');
    await page.locator('#search-input').fill('ramen');
    assert.equal(await page.locator('.result-card:visible').count(), 2);
    await page.getByRole('button', { name: 'Productos', exact: true }).click();
    assert.equal(await page.locator('.result-card:visible').count(), 1);
    await page.getByRole('link', { name: 'Pedir ayuda a Copilot VZ para buscar' }).click();
    await page.waitForURL(/prototipo-copilot-vz\/\?origen=busqueda$/, { waitUntil: 'load' });
    assert.equal(await page.title(), 'Copilot VZ · Propuesta de conversación');
    await page.locator('#question').fill('Busco un producto');
    await page.locator('#composer').evaluate(form => form.requestSubmit());
    assert.match(await page.locator('.new-assistant').last().textContent(), /maqueta/);
    await page.getByRole('button', { name: 'Volver a Buscar' }).click();
    assert.match(page.url(), /prototipo-stitch\/busqueda\/$/);
    assert.equal(await page.locator('.sparkle').textContent(), 'star');
    assert.deepEqual(errors, []);

    // Simular una hoja antigua que aún no contiene estilos de Copilot.
    await page.route('**/busqueda.css*', route => route.fulfill({
      status: 200, contentType: 'text/css', body: 'body { margin: 0; }',
    }));
    await page.reload({ waitUntil: 'networkidle' });
    const fallback = page.getByRole('link', { name: 'Pedir ayuda a Copilot VZ para buscar' });
    const fallbackBox = await fallback.boundingBox();
    const fallbackSvg = await fallback.locator('svg').boundingBox();
    assert.equal(await fallback.evaluate(el => getComputedStyle(el).position), 'fixed');
    assert.equal(await fallback.evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(236, 121, 12)');
    assert.equal(await fallback.locator('svg').evaluate(el => getComputedStyle(el).fill), 'rgb(255, 255, 255)');
    assert.equal(fallbackBox.width, 56);
    assert.equal(fallbackSvg.width, 32);
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    assert.equal((await fallback.boundingBox()).y, fallbackBox.y, 'Copilot debe seguir flotando');
    console.log(`OK ${width}px: búsqueda, acceso, regreso y hoja antigua`);
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
