// Requiere playwright-core, Chromium y el servidor de la maqueta.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const url = process.env.VELZIA_URL || 'http://127.0.0.1:4176/';
(async () => {
  for (const width of [320, 390, 1440]) {
    const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH,
      args: ['--no-sandbox', '--single-process', '--no-zygote', '--disable-dev-shm-usage'] });
    try {
      const page = await browser.newPage({ viewport: { width, height: 844 } });
      const errors = [];
      const localFailures = [];
      page.on('pageerror', e => errors.push(e.message));
      page.on('requestfailed', r => { if (r.url().startsWith(url)) localFailures.push(r.url()); });
      page.on('response', r => { if (r.url().startsWith(url) && r.status() >= 400) localFailures.push(r.url()); });
      await page.goto(url, { waitUntil: 'networkidle' });
      const card = page.getByRole('link', { name: 'Abrir Ramen House' });
      await card.focus();
      await page.keyboard.press('Enter');
      await page.waitForURL('**/comercio/');
      assert.equal(await page.getByRole('heading', { name: 'Ramen House', exact: true }).count(), 2);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      assert.equal(await page.locator('#cart-summary').count(), 1);
      assert.equal(await page.locator('#cart-summary').isVisible(), false);
      assert.equal(await page.getByRole('button', { name: 'Ver carrito' }).count(), 0);
      const favorite = page.getByRole('button', { name: 'Añadir a favoritos' });
      await favorite.click();
      assert.equal(await favorite.getAttribute('aria-pressed'), 'true');
      await favorite.click();
      assert.equal(await favorite.getAttribute('aria-pressed'), 'false');
      await page.locator('#category-nav').getByRole('button', { name: 'Ramen', exact: true }).click();
      assert.equal(await page.locator('[data-product-card]:visible').count(), 3);
      assert.equal(await page.locator('#menu-count').innerText(), '3 opciones');
      await page.locator('#category-nav').getByRole('button', { name: 'Sushi & Rolls' }).click();
      assert.equal(await page.locator('[data-product-card]:visible').count(), 0);
      assert.equal(await page.locator('#menu-empty').isVisible(), true);
      await page.locator('#category-nav').getByRole('button', { name: 'Popular' }).click();
      assert.equal(await page.locator('[data-product-card]:visible').count(), 4);
      await page.getByRole('button', { name: 'Añadir Shoyu Ramen al carrito' }).click();
      assert.equal(await page.locator('#cart-summary').isVisible(), true);
      assert.equal(await page.locator('#cartBadge').innerText(), '1');
      assert.equal(await page.locator('#cartTotal').innerText(), '$12.500');
      await page.getByRole('button', { name: 'Añadir Shoyu Ramen al carrito' }).click();
      await page.getByRole('button', { name: 'Añadir Gyozas al carrito' }).click();
      assert.equal(await page.locator('#cartBadge').innerText(), '3');
      assert.equal(await page.locator('#cartTotal').innerText(), '$31.900');
      await page.getByRole('button', { name: 'Ver carrito' }).click();
      assert.match(await page.locator('#cart-content').innerText(), /2 × Shoyu Ramen/);
      assert.match(await page.locator('#cart-content').innerText(), /No incluye domicilio/);
      await page.getByRole('button', { name: 'Vaciar carrito' }).click();
      assert.equal(await page.locator('#cart-summary').isVisible(), false);
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await page.waitForFunction(() => document.activeElement?.getAttribute('aria-label') === 'Volver al inicio');
      await page.getByRole('button', { name: 'Añadir Shoyu Ramen al carrito' }).click({ clickCount: 2 });
      await page.getByRole('button', { name: 'Añadir Gyozas al carrito' }).click();
      await page.reload({ waitUntil: 'networkidle' });
      assert.equal(await page.locator('#cart-summary').isVisible(), true);
      assert.equal(await page.locator('#cartTotal').innerText(), '$31.900');
      await page.getByRole('link', { name: 'Volver al inicio' }).click();
      await page.getByRole('button', { name: 'Carrito', exact: true }).click();
      assert.match(await page.locator('#dialog-content').innerText(), /2 × Shoyu Ramen/);
      assert.match(await page.locator('#dialog-content').innerText(), /\$31\.900/);
      await page.getByRole('button', { name: 'Vaciar carrito' }).click();
      assert.match(await page.locator('#dialog-content').innerText(), /carrito de ejemplo está vacío/i);
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await page.goBack({ waitUntil: 'networkidle' });
      assert.equal(await page.locator('#cart-summary').isVisible(), false);
      assert.equal(await page.getByRole('button', { name: 'Ver carrito' }).count(), 0);
      assert.deepEqual(errors, []);
      assert.deepEqual(localFailures, []);
      console.log(`${width}px: navegación, categorías, favoritos y carrito simulado OK`);
    } finally { await browser.close(); }
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
