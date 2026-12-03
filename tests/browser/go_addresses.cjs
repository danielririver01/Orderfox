/* VLZ-52: navegador + backend SQLite real del go_address_server. Solo datos sintéticos. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-addresses-20261203');
fs.mkdirSync(out, { recursive: true });
const api = 'http://127.0.0.1:5999';
const base = 'http://127.0.0.1:8087';
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const readState = async () => (await fetch(api + '/__test__/state')).json();
async function until(check) {
  for (let i = 0; i < 60; i++) { const result = await check(); if (result) return result; await pause(100); }
  throw new Error('No llegó el estado esperado del backend sintético');
}

async function main() {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  const checks = [], errors = [];
  async function open(width = 390, height = 844, signedOut = false) {
    const context = await browser.newContext({ viewport: { width, height }, locale: 'es-CO',
      permissions: ['geolocation'], geolocation: { latitude: 6.259, longitude: -75.57 } });
    const page = await context.newPage(); page.setDefaultTimeout(20000);
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      return url.hostname === '127.0.0.1' && ['8087', '5999'].includes(url.port) ? route.continue() : route.abort();
    });
    await page.addInitScript(signedOut => { globalThis.__GO_QA__ = { signedOut }; }, signedOut);
    await page.goto(base + '/tienda/1', { waitUntil: 'networkidle', timeout: 180000 });
    await page.getByText('Producto sintético', { exact: true }).waitFor();
    await page.evaluate(() => document.fonts.ready);
    return { page, context };
  }
  async function fill(page, label = 'Casa sintética') {
    await page.getByLabel('Etiqueta de la dirección', { exact: true }).fill(label);
    await page.getByRole('textbox', { name: 'Dirección de entrega', exact: true }).fill('Dirección sintética de prueba');
    await page.getByLabel('Latitud del punto de entrega', { exact: true }).fill('6.259');
    await page.getByLabel('Longitud del punto de entrega', { exact: true }).fill('-75.57');
  }
  async function addressFromCart(page) {
    await page.getByRole('button', { name: 'Dirección de entrega', exact: true }).click();
  }
  try {
    assert.equal((await readState()).testing, true);
    assert((await fetch(api + '/api/__test__/reset', { method: 'POST' })).ok);
    const { page, context } = await open();
    await page.getByRole('button', { name: 'Agregar', exact: true }).click();
    await page.getByRole('link', { name: /^Ver carrito,/ }).click();
    await page.waitForURL('**/carrito');
    await addressFromCart(page);
    await page.getByText('Aún no tienes direcciones guardadas', { exact: true }).waitFor();
    await page.screenshot({ path: path.join(out, '01-addresses-empty.png') });
    checks.push('empty address state preserves cart and offers creation');
    await page.getByRole('button', { name: 'Agregar dirección', exact: true }).click();
    await page.getByRole('button', { name: 'Usar esta dirección', exact: true }).click();
    assert(await page.getByRole('alert').isVisible());
    assert.equal((await readState()).addresses.length, 0);
    checks.push('missing fields rejected before persistence');
    await fill(page);
    await page.screenshot({ path: path.join(out, '02-address-form-web.png') });
    await page.getByRole('button', { name: 'Usar esta dirección', exact: true }).click();
    let state = await until(async () => { const s = await readState(); return s.addresses.length === 1 && s.quotes.length >= 1 && s; });
    assert.equal(state.addresses[0].location, 'POINT(-75.57 6.259)');
    const addressId = state.addresses[0].id;
    await page.getByText('$17.000', { exact: true }).first().waitFor();
    await page.screenshot({ path: path.join(out, '03-cart-address-quoted.png') });
    checks.push('real POST persists coordinates and selected address triggers real cart quote');
    await addressFromCart(page);
    await page.getByRole('button', { name: 'Editar Casa sintética', exact: true }).click();
    await page.getByLabel('Latitud del punto de entrega', { exact: true }).fill('6.34');
    const count = (await readState()).quotes.length;
    await page.getByRole('button', { name: 'Usar esta dirección', exact: true }).click();
    state = await until(async () => { const s = await readState(); return s.quotes.length > count && s; });
    assert.equal(state.addresses[0].id, addressId);
    assert.equal(state.addresses[0].location, 'POINT(-75.57 6.34)');
    assert.equal(state.quotes.at(-1).delivery.address_id, addressId);
    assert.equal(state.orders, 0);
    await until(async () => !(await page.getByText('Calculando domicilio…', { exact: true }).count()));
    assert.equal(await page.getByText('$17.000', { exact: true }).count(), 0);
    await page.screenshot({ path: path.join(out, '04-cart-moved-pin.png') });
    checks.push('PATCH same address_id invalidates previous quote and refreshes displayed total; no orders');
    await addressFromCart(page);
    await page.getByRole('button', { name: 'Agregar dirección', exact: true }).click();
    await fill(page, 'Oficina sintética');
    let failed = true;
    await page.route(api + '/api/v1/marketplace/cart/addresses', async route => {
      if (route.request().method() === 'POST' && failed) {
        failed = false;
        return route.fulfill({ status: 503, json: { success: false, message: 'Error sintético de guardado' } });
      }
      return route.continue();
    });
    await page.getByRole('button', { name: 'Usar esta dirección', exact: true }).click();
    await page.getByText('Error sintético de guardado', { exact: true }).waitFor();
    assert.equal((await readState()).addresses.length, 1);
    assert.equal(await page.getByLabel('Etiqueta de la dirección', { exact: true }).inputValue(), 'Oficina sintética');
    await page.screenshot({ path: path.join(out, '05-save-error.png') });
    await page.getByRole('button', { name: 'Usar esta dirección', exact: true }).click();
    await until(async () => (await readState()).addresses.length === 2);
    checks.push('save failure retains inputs; explicit retry succeeds once');
    await addressFromCart(page);
    await page.getByRole('button', { name: 'Agregar dirección', exact: true }).click();
    await page.getByRole('button', { name: 'Usar mi ubicación actual', exact: true }).click();
    await until(async () => (await page.getByLabel('Latitud del punto de entrega', { exact: true }).inputValue()) === '6.259000');
    assert.equal(await page.getByLabel('Longitud del punto de entrega', { exact: true }).inputValue(), '-75.570000');
    checks.push('foreground geolocation requested by explicit action populates coordinates');
    await page.getByRole('button', { name: 'Volver a mis direcciones', exact: true }).click();
    await page.getByRole('button', { name: 'Cerrar', exact: true }).click();
    await context.close();
    for (const [width, height] of [[320, 640], [390, 844], [768, 1024]]) {
      const item = await open(width, height);
      await item.page.goto(base + '/', { waitUntil: 'networkidle' });
      await item.page.getByRole('button', { name: 'Elegir dirección de entrega', exact: true }).click();
      await item.page.getByRole('button', { name: 'Agregar dirección', exact: true }).click();
      await fill(item.page);
      await item.page.screenshot({ path: path.join(out, `06-editor-${width}.png`) });
      const action = await item.page.getByRole('button', { name: 'Usar esta dirección', exact: true }).boundingBox();
      assert(action && action.y >= 0 && action.y + action.height <= height);
      assert(await item.page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await item.context.close();
    }
    checks.push('320/390/768 widths: no horizontal overflow, fixed action visible');
    const signedOut = await open(390, 844, true);
    await signedOut.page.goto(base + '/', { waitUntil: 'networkidle' });
    await signedOut.page.getByRole('button', { name: 'Elegir dirección de entrega', exact: true }).click();
    assert.equal(await signedOut.page.getByRole('button', { name: 'Agregar dirección', exact: true }).count(), 0);
    await signedOut.context.close(); checks.push('signed-out session cannot enter address creation');
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
    fs.writeFileSync(path.join(out, 'contracts.json'), JSON.stringify({ checks, errors }, null, 2));
  }
  console.log(JSON.stringify({ passed: checks.length, checks, errors }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
