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
      const errors = [], localFailures = [];
      page.on('pageerror', e => errors.push(e.message));
      page.on('requestfailed', r => { if (r.url().startsWith(url)) localFailures.push(r.url()); });
      page.on('response', r => { if (r.url().startsWith(url) && r.status() >= 400) localFailures.push(r.url()); });
      await page.goto(url, { waitUntil: 'networkidle' });
      await page.getByRole('link', { name: 'Abrir Ramen House' }).click();
      await page.getByRole('button', { name: 'Personalizar Shoyu Ramen' }).click();
      await page.waitForURL('**/producto/');
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      assert.equal(await page.getByRole('heading', { name: 'Shoyu Ramen', exact: true }).count(), 1);
      assert.equal(await page.locator('#totalPriceDisplay').innerText(), '$12.500');
      assert.equal(await page.locator('input[name="ramen_extras"]:checked').count(), 0);
      assert.equal(await page.getByRole('button', { name: 'Disminuir cantidad' }).isDisabled(), true);
      assert.equal(await page.getByRole('button', { name: 'Suave', exact: true }).getAttribute('aria-pressed'), 'true');
      const labeledInput = value => page.locator(`input[value="${value}"]`).locator('xpath=ancestor::label');
      await labeledInput('grande').click();
      await page.waitForFunction(() => getComputedStyle(document.querySelector('input[value="grande"]').nextElementSibling).backgroundColor === 'rgb(173, 44, 0)');
      assert.equal(await page.locator('input[value="regular"]').isChecked(), false);
      assert.equal(await page.locator('#totalPriceDisplay').innerText(), '$15.000');
      assert.equal(await page.getByRole('checkbox', { name: /Huevo Ajitsuke/ }).count(), 1);
      await page.locator('input[value="egg"]').focus();
      await page.keyboard.press('Space');
      assert.equal(await page.locator('input[value="egg"]').isChecked(), true);
      await labeledInput('oil').click();
      await labeledInput('chashu').click();
      assert.equal(await page.locator('input[value="bamboo"]').isDisabled(), true);
      await labeledInput('chashu').click();
      assert.equal(await page.locator('input[value="bamboo"]').isDisabled(), false);
      await labeledInput('bamboo').click();
      await page.getByRole('button', { name: /Medio/ }).click();
      assert.equal(await page.getByRole('button', { name: /Medio/ }).getAttribute('aria-pressed'), 'true');
      await page.getByRole('textbox', { name: /Notas para la cocina/ }).fill('Sin cebollino <b>por favor</b>');
      await page.getByRole('button', { name: 'Aumentar cantidad' }).click();
      assert.equal(await page.locator('#qtyCounter').innerText(), '2');
      assert.equal(await page.locator('#totalPriceDisplay').innerText(), '$36.600');
      const bar = await page.locator('#btnAddToCart').boundingBox();
      const cost = await page.locator('#totalPriceDisplay').boundingBox();
      const label = await page.locator('#btnAddToCart > span:first-child').boundingBox();
      assert.ok(cost.x + cost.width <= width && cost.x >= bar.x, 'Precio visible dentro del botón');
      assert.ok(label.x + label.width <= cost.x, 'Precio y texto del botón no se solapan');
      if (width === 320) {
        await page.locator('#btnQtyPlus').evaluate(el => { for (let i = 0; i < 97; i++) el.click(); });
        assert.equal(await page.locator('#qtyCounter').innerText(), '99');
        assert.equal(await page.locator('#totalPriceDisplay').innerText(), '$1.811.700');
        assert.equal(await page.locator('#btnQtyPlus').isDisabled(), true);
        const longCost = await page.locator('#totalPriceDisplay').boundingBox();
        const longLabel = await page.locator('#btnAddToCart > span:first-child').boundingBox();
        assert.ok(longCost.x + longCost.width <= width && longLabel.x + longLabel.width <= longCost.x);
        await page.locator('#btnQtyMinus').evaluate(el => { for (let i = 0; i < 97; i++) el.click(); });
        assert.equal(await page.locator('#qtyCounter').innerText(), '2');
      }
      await page.locator('#btnAddToCart').click();
      await page.waitForURL('**/comercio/');
      assert.equal(await page.locator('#cartBadge').innerText(), '2');
      assert.equal(await page.locator('#cartTotal').innerText(), '$36.600');
      await page.getByRole('button', { name: 'Añadir Gyozas al carrito' }).click();
      assert.equal(await page.locator('#cartTotal').innerText(), '$43.500');
      await page.getByRole('link', { name: 'Ver Shoyu Ramen' }).click();
      await page.getByRole('link', { name: 'Cerrar y volver al comercio' }).click();
      assert.equal(await page.locator('#cartTotal').innerText(), '$43.500');
      await page.getByRole('button', { name: 'Ver carrito' }).click();
      const details = await page.locator('#cart-content').innerText();
      for (const text of ['2 × Shoyu Ramen', 'Grande', 'Medio', 'Huevo Ajitsuke adicional', 'Aceite picante', 'Brotes tiernos', 'Sin cebollino <b>por favor</b>', '$43.500', 'No incluye domicilio']) assert.ok(details.includes(text), text);
      assert.equal(await page.locator('#cart-content b').count(), 0);
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await page.getByRole('link', { name: 'Volver al inicio' }).click();
      await page.getByRole('button', { name: 'Carrito', exact: true }).click();
      assert.match(await page.locator('#dialog-content').innerText(), /2 × Shoyu Ramen/);
      assert.match(await page.locator('#dialog-content').innerText(), /\$43\.500/);
      await page.getByRole('button', { name: 'Vaciar carrito' }).click();
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await page.getByRole('link', { name: 'Abrir Ramen House' }).click();
      await page.getByRole('link', { name: 'Ver Shoyu Ramen' }).click();
      await page.getByRole('link', { name: 'Cerrar y volver al comercio' }).click();
      assert.equal(await page.locator('#cart-summary').isVisible(), false);
      assert.deepEqual(errors, []);
      assert.deepEqual(localFailures, []);
      console.log(`${width}px: opciones, subtotal, cantidad, retorno y carrito simulado OK`);
    } finally { await browser.close(); }
  }
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH,
    args: ['--no-sandbox', '--single-process', '--no-zygote', '--disable-dev-shm-usage'] });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    await page.addInitScript(() => {
      Storage.prototype.setItem = function () { throw new Error('sessionStorage bloqueado'); };
    });
    await page.goto(new URL('prototipo-stitch/producto/', url).href, { waitUntil: 'networkidle' });
    await page.locator('#btnAddToCart').click();
    assert.match(page.url(), /\/producto\/$/);
    assert.match(await page.locator('#storage-notice').innerText(), /No se pudo guardar/);
    console.log('Almacenamiento bloqueado: no se afirma que la selección se guardó');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
