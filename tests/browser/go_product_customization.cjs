/* Contratos de personalización: carrito real, catálogo/identidad sintéticos. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { installRoutes, store, products } = require('./go_catalog_fixtures.cjs');
products[0].description = 'Descripción del producto de demostración, servida por la API sintética.';
products[0].modifiers.push({ id: 2, name: 'Salsa de prueba', price: 1000 });
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-customization');
fs.mkdirSync(out, { recursive: true });
async function main() {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  const checks = [], errors = [];
  const readCart = page => page.evaluate(() => JSON.parse(sessionStorage.getItem('velzia-go-cart-v1')));
  const panel = page => page.getByTestId('product-customization');
  async function open(width = 390, height = 844, cart = null, options = {}) {
    const context = await browser.newContext({ viewport: { width, height }, locale: 'es-CO', reducedMotion: 'reduce' });
    const page = await context.newPage(); page.setDefaultTimeout(15000); page.on('pageerror', error => errors.push(error.message));
    await page.addInitScript(cart => { if (cart) sessionStorage.setItem('velzia-go-cart-v1', JSON.stringify(cart)); }, cart);
    await installRoutes(page, { cacheDir: path.join(out, 'photos') });
    if (options.missingPhoto) await page.route('**/api/v1/marketplace/stores/1', route => route.fulfill({ json: { success: true, data: { store, products: products.map(p => ({ ...p, image_url: null })), categories: [] } } }));
    await page.goto('http://127.0.0.1:8087/tienda/1', { waitUntil: 'networkidle', timeout: 120000 });
    await page.getByText(products[0].name, { exact: true }).waitFor(); return { page, context };
  }
  async function customize(page) { await page.getByRole('button', { name: 'Personalizar', exact: true }).first().click(); await panel(page).waitFor(); }
  const submit = page => panel(page).getByRole('button', { name: /^Agregar al carrito/ }).click();
  async function bar(page, units, amount) {
    const link = page.getByRole('link', { name: new RegExp(`^Ver carrito, ${units} `) }); await link.waitFor();
    assert(await link.getByText(amount, { exact: true }).isVisible());
  }
  try {
    const { page, context } = await open();
    await page.screenshot({ path: path.join(out, 'catalog-initial.png') });
    assert.equal(await page.getByRole('checkbox').count(), 0, 'El catálogo no debe mostrar adicionales en línea');
    assert.equal(await page.getByRole('button', { name: 'Personalizar', exact: true }).count(), 1);
    await page.getByRole('button', { name: 'Agregar', exact: true }).first().click(); await bar(page, 1, '$18.000');
    assert.equal(await panel(page).count(), 0); checks.push('clean catalogue: simple product adds directly, customizable product opens detail');
    await customize(page); assert.equal(await panel(page).getByRole('checkbox').count(), 2);
    assert(await panel(page).getByRole('button', { name: 'Disminuir cantidad', exact: true }).isDisabled());
    await page.screenshot({ path: path.join(out, 'detail-initial.png') });
    assert(await panel(page).getByText(products[0].description, { exact: true }).isVisible());
    await panel(page).getByRole('checkbox', { name: /Queso/ }).click();
    await panel(page).getByRole('button', { name: 'Aumentar cantidad', exact: true }).click();
    assert(await panel(page).getByRole('button', { name: /Agregar al carrito.*52\.000/ }).isVisible());
    await panel(page).screenshot({ path: path.join(out, 'detail-options-quantity.png') });
    await submit(page); await bar(page, 3, '$70.000');
    await page.screenshot({ path: path.join(out, 'catalog-customized-cart.png') });
    let cart = await readCart(page); let line = cart.lines.find(line => line.key === '1-1');
    assert.equal(line.quantity, 2); assert.deepEqual(line.modifierIds, [1]); checks.push('description, dynamic price and two customized units retained in existing cart');
    await customize(page); await panel(page).getByRole('checkbox', { name: /Queso/ }).click(); await submit(page);
    cart = await readCart(page); assert.equal(cart.lines.find(line => line.key === '1-1').quantity, 3); assert.equal(cart.lines.length, 2);
    checks.push('same customization merges into canonical line');
    await customize(page); await panel(page).getByRole('checkbox', { name: /Salsa de prueba/ }).click();
    await panel(page).getByRole('checkbox', { name: /Queso/ }).click();
    assert(await panel(page).getByRole('button', { name: /Agregar al carrito.*27\.000/ }).isVisible());
    await panel(page).getByRole('checkbox', { name: /Queso/ }).click();
    assert(await panel(page).getByRole('button', { name: /Agregar al carrito.*25\.000/ }).isVisible()); await submit(page);
    cart = await readCart(page); assert.equal(cart.lines.length, 3); assert.deepEqual(cart.lines.find(line => line.key === '1-2').modifierIds, [2]);
    checks.push('different customization remains a separate cart line');
    await customize(page); await submit(page); cart = await readCart(page); assert.deepEqual(cart.lines.find(line => line.key === '1').modifierIds, []);
    checks.push('optional extras allow a valid empty selection');
    const beforeCancel = JSON.stringify(cart); await customize(page); await panel(page).getByRole('checkbox', { name: /Queso/ }).click();
    await panel(page).getByRole('button', { name: 'Cerrar', exact: true }).click(); assert.equal(JSON.stringify(await readCart(page)), beforeCancel);
    checks.push('cancel discards draft without changing cart'); await context.close();

    for (const [width, height] of [[320, 568], [390, 844], [768, 1024]]) {
      const c = await open(width, height); await customize(c.page); const p = panel(c.page);
      await p.getByRole('checkbox', { name: /Queso/ }).click(); const fixed = p.getByTestId('customization-footer'); const before = await fixed.boundingBox();
      await p.getByRole('checkbox', { name: /Salsa de prueba/ }).scrollIntoViewIfNeeded(); const after = await fixed.boundingBox();
      const last = await p.getByRole('checkbox', { name: /Salsa de prueba/ }).boundingBox();
      assert(Math.abs(before.y - after.y) < 1); assert(last.y + last.height <= after.y); assert(after.y + after.height <= height + 1);
      assert.equal(await c.page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false);
      await c.page.screenshot({ path: path.join(out, `detail-${width}.png`) }); await c.context.close(); checks.push(`fixed total and unobscured options at ${width}x${height}`);
    }
    const cappedCart = { store, lines: [{ key: '1-1', product: products[0], quantity: 98, modifierIds: [1] }] };
    const cap = await open(390, 844, cappedCart); await customize(cap.page); await panel(cap.page).getByRole('checkbox', { name: /Queso/ }).click();
    assert(await panel(cap.page).getByRole('button', { name: 'Aumentar cantidad', exact: true }).isDisabled()); await submit(cap.page);
    assert.equal((await readCart(cap.page)).lines[0].quantity, 99); await customize(cap.page); await panel(cap.page).getByRole('checkbox', { name: /Queso/ }).click();
    assert(await panel(cap.page).getByRole('button', { name: /^Agregar al carrito/ }).isDisabled()); await cap.context.close(); checks.push('remaining quantity respects existing 99-unit cap');
    const full = { store, lines: Array.from({ length: 50 }, (_, i) => ({ key: String(1000 + i), product: { ...products[1], id: 1000 + i }, quantity: 1, modifierIds: [] })) };
    const fullCase = await open(390, 844, full); await customize(fullCase.page); assert(await panel(fullCase.page).getByRole('button', { name: /^Agregar al carrito/ }).isDisabled());
    assert.equal((await readCart(fullCase.page)).lines.length, 50); await fullCase.context.close(); checks.push('new selection cannot exceed existing 50-line limit');
    const foreignCart = { store: { ...store, id: 2, name: 'Otro comercio de prueba' }, lines: [{ key: '2', product: products[1], quantity: 1, modifierIds: [] }] };
    const other = await open(390, 844, foreignCart); await customize(other.page); await submit(other.page); assert.equal((await readCart(other.page)).store.id, 2);
    await panel(other.page).getByRole('button', { name: 'Conservar carrito', exact: true }).click(); assert.equal((await readCart(other.page)).store.id, 2);
    await submit(other.page); await panel(other.page).getByRole('button', { name: /^Vaciar y agregar/ }).click(); await bar(other.page, 1, '$24.000');
    assert.equal((await readCart(other.page)).store.id, 1); await other.context.close(); checks.push('cross-store replacement still requires explicit confirmation');
    const missing = await open(390, 844, null, { missingPhoto: true }); await customize(missing.page); await missing.page.screenshot({ path: path.join(out, 'detail-no-photo.png') });
    assert(await panel(missing.page).getByRole('button', { name: /^Agregar al carrito/ }).isEnabled()); await missing.context.close(); checks.push('missing photo has clean fallback and functional options');
    assert.deepEqual(errors, []);
  } finally { await browser.close(); fs.writeFileSync(path.join(out, 'contracts.json'), JSON.stringify({ checks, errors }, null, 2)); }
  console.log(JSON.stringify({ passed: checks.length, checks, errors }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
