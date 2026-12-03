/* Carrito compacto: se ejercita CartProvider real; identidad y API sintéticas. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { installRoutes, store, products } = require('./go_catalog_fixtures.cjs');
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-store-cart');
fs.mkdirSync(out, { recursive: true });
async function main() {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  const checks = [], errors = [];
  async function open({ width = 390, height = 844, cart = null, closed = false } = {}) {
    const context = await browser.newContext({ viewport: { width, height }, locale: 'es-CO', reducedMotion: 'reduce', hasTouch: true });
    const page = await context.newPage(); page.setDefaultTimeout(15000);
    page.on('pageerror', error => errors.push(error.message));
    await page.addInitScript(cart => { if (cart) sessionStorage.setItem('velzia-go-cart-v1', JSON.stringify(cart)); }, cart);
    await installRoutes(page, { cacheDir: path.join(out, 'photos') });
    await page.route('http://127.0.0.1:5999/api/v1/marketplace/stores/2', route => route.fulfill({ json: { success: true, data: {
      store: { ...store, id: 2, name: 'Segundo comercio de prueba' },
      products: [{ ...products[1], id: 101, price: 10000 }, { ...products[2], id: 102 }], categories: [],
    } } }));
    if (closed) await page.route('http://127.0.0.1:5999/api/v1/marketplace/stores/1', route => route.fulfill({ json: { success: true, data: { store: { ...store, is_open_now: false }, products, categories: [] } } }));
    await page.goto('http://127.0.0.1:8087/tienda/1', { waitUntil: 'networkidle', timeout: 120000 });
    await page.getByText(products[0].name, { exact: true }).waitFor();
    await page.evaluate(() => document.fonts.ready);
    return { page, context };
  }
  const bar = page => page.getByRole('link', { name: /^Ver carrito, / });
  const add = async (page, index = 0) => {
    const personalize = page.getByRole('button', { name: 'Personalizar', exact: true });
    if (await personalize.count()) {
      if (index === 0) {
        await personalize.first().click(); const panel = page.getByTestId('product-customization');
        await panel.getByRole('checkbox', { name: /Queso/ }).click();
        await panel.getByRole('button', { name: /^Agregar al carrito/ }).click(); return;
      }
      return page.getByRole('button', { name: 'Agregar', exact: true }).nth(index - 1).click();
    }
    return page.getByRole('button', { name: 'Agregar', exact: true }).nth(index).click();
  };
  async function summary(page, quantity, subtotal) {
    await bar(page).waitFor();
    assert(await bar(page).getByText(`${quantity} ${quantity === 1 ? 'unidad' : 'unidades'}`, { exact: true }).isVisible());
    assert(await bar(page).getByText(subtotal, { exact: true }).isVisible());
  }
  const seed = (quantity = 2) => ({ store, lines: [{ key: '1-1', product: products[0], quantity, modifierIds: [1] }] });
  try {
    const { page, context } = await open();
    assert.equal(await bar(page).count(), 0); await page.screenshot({ path: path.join(out, '01-empty.png') }); checks.push('empty cart hides compact bar');
    await add(page);
    await page.screenshot({ path: path.join(out, '02-first-product.png') });
    await summary(page, 1, '$26.000'); checks.push('first product shows one unit and real subtotal including selected extra');
    await add(page); await add(page, 1); await summary(page, 3, '$70.000');
    await page.waitForTimeout(4500); await summary(page, 3, '$70.000'); await page.screenshot({ path: path.join(out, '03-multiple.png') });
    checks.push('multiple units/lines update immediately; bar persists beyond old confirmation timeout');
    await bar(page).click(); await page.waitForURL('**/carrito');
    await page.getByRole('button', { name: `Agregar uno de ${products[0].name}`, exact: true }).click();
    await page.getByRole('button', { name: 'Agregar más productos', exact: true }).click(); await page.waitForURL('**/tienda/1');
    await summary(page, 4, '$96.000'); checks.push('existing cart navigation and quantity increase propagate back to store');
    await bar(page).click(); await page.waitForURL('**/carrito');
    await page.getByRole('button', { name: `Quitar uno de ${products[0].name}`, exact: true }).click();
    await page.getByRole('button', { name: `Quitar uno de ${products[1].name}`, exact: true }).click();
    await page.getByRole('button', { name: 'Agregar más productos', exact: true }).click(); await page.waitForURL('**/tienda/1');
    await summary(page, 2, '$52.000'); checks.push('decreasing units and removing a line update subtotal through real cart controls');
    await bar(page).click(); await page.waitForURL('**/carrito');
    await page.getByRole('button', { name: `Quitar uno de ${products[0].name}`, exact: true }).click();
    await page.getByRole('button', { name: `Quitar uno de ${products[0].name}`, exact: true }).click();
    await page.getByRole('heading', { name: 'Tu carrito está vacío' }).waitFor();
    await page.goBack(); await page.waitForURL('**/tienda/1'); assert.equal(await bar(page).count(), 0);
    checks.push('last-unit removal hides bar automatically without restarting app');
    await add(page, 1); await summary(page, 1, '$18.000');
    await page.goto('http://127.0.0.1:8087/tienda/2'); await page.getByText('Segundo comercio de prueba', { exact: true }).waitFor();
    assert.equal(await bar(page).count(), 0); await add(page);
    await page.getByRole('button', { name: 'Conservar carrito', exact: true }).click(); assert.equal(await bar(page).count(), 0);
    assert.equal(await page.evaluate(() => JSON.parse(sessionStorage.getItem('velzia-go-cart-v1')).store.id), 1);
    await page.screenshot({ path: path.join(out, '04-other-store.png') });
    await add(page); await page.getByRole('button', { name: 'Vaciar y agregar', exact: true }).click(); await summary(page, 1, '$10.000');
    assert.equal(await page.evaluate(() => JSON.parse(sessionStorage.getItem('velzia-go-cart-v1')).store.id), 2);
    await page.screenshot({ path: path.join(out, '05-replaced-store.png') }); checks.push('other-store cart hidden; keep/replace restrictions and destination remain intact');
    await context.close();

    for (const [width, height] of [[320, 568], [390, 844], [768, 1024]]) {
      const c = await open({ width, height, cart: seed() }); await summary(c.page, 2, '$52.000');
      const initial = await bar(c.page).boundingBox(); const last = c.page.getByRole('button', { name: 'Agregar', exact: true }).last();
      await last.scrollIntoViewIfNeeded(); const end = await last.boundingBox(), fixed = await bar(c.page).boundingBox();
      assert(Math.abs(initial.y - fixed.y) < 1); assert(end.y + end.height <= fixed.y);
      assert(fixed.x >= 15 && fixed.x + fixed.width <= width - 15); assert(fixed.height >= 44);
      assert.equal(await c.page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false);
      await c.page.screenshot({ path: path.join(out, `store-${width}.png`) }); await c.context.close(); checks.push(`fixed bar and unobscured last product at ${width}x${height}`);
    }
    const limit = await open({ cart: seed(99) }); await summary(limit.page, 99, '$2.574.000');
    await limit.page.getByRole('button', { name: 'Personalizar', exact: true }).click();
    const limitPanel = limit.page.getByTestId('product-customization'); await limitPanel.getByRole('checkbox', { name: /Queso/ }).click();
    assert(await limitPanel.getByRole('button', { name: /^Agregar al carrito/ }).isDisabled());
    await limitPanel.getByRole('button', { name: 'Cerrar', exact: true }).click();
    await summary(limit.page, 99, '$2.574.000'); await limit.context.close(); checks.push('existing 99-unit cap retained');
    const closed = await open({ cart: seed(), closed: true }); await summary(closed.page, 2, '$52.000');
    assert.equal(await closed.page.getByRole('button', { name: 'Agregar', exact: true }).count(), 0); await closed.context.close(); checks.push('closed-store restriction retained while existing cart stays accessible');
    assert.deepEqual(errors, []);
  } finally { await browser.close(); fs.writeFileSync(path.join(out, 'contracts.json'), JSON.stringify({ checks, errors }, null, 2)); }
  console.log(JSON.stringify({ passed: checks.length, checks, errors }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
