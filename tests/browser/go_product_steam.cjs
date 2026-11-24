/* Vapor A1: API sintética, productos seleccionados explícitamente, sin backend. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { installRoutes, products } = require('./go_catalog_fixtures.cjs');
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-steam');
fs.mkdirSync(out, { recursive: true });
// ID 5 está seleccionado; ID 7 no lo está aunque su nombre diga «caliente».
products.splice(0, products.length,
  { ...products[0], id: 5, name: 'Plato seleccionado · prueba', modifiers: [] },
  { ...products[1], id: 7, name: 'Producto caliente sin seleccionar · prueba',
    image_url: 'https://images.unsplash.com/photo-1509042239860-f550ce710b93?q=85&w=900&h=1200&auto=format&fit=crop&crop=center' },
  { ...products[2], id: 8, name: 'Segundo plato seleccionado · prueba',
    image_url: 'https://images.unsplash.com/photo-1555939594-58d7cb561ad1?q=85&w=900&h=1200&auto=format&fit=crop&crop=center' });

async function main() {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  const checks = [], errors = [];
  async function open(reducedMotion = 'no-preference', missingPhotos = false, video = false) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1,
      reducedMotion, ...(video ? { recordVideo: { dir: path.join(out, 'recordings'), size: { width: 390, height: 844 } } } : {}) });
    const page = await context.newPage(); page.setDefaultTimeout(18000);
    page.on('pageerror', error => errors.push(error.message));
    await installRoutes(page, { missingPhotos, cacheDir: path.join(out, 'photos') });
    await page.goto('http://127.0.0.1:8087/explorar', { waitUntil: 'networkidle', timeout: 120000 });
    await page.getByRole('link', { name: /^Destacado:/ }).waitFor();
    return { page, context };
  }
  const steamImages = page => page.locator('img[src*="wisp-"]');
  const selected = page => page.getByRole('link', { name: /^Destacado: Plato seleccionado/ });
  async function waitFirst(page) { await selected(page).waitFor(); }
  try {
    const { page, context } = await open();
    await waitFirst(page); assert.equal(await steamImages(page).count(), 3); checks.push('explicitly selected hot product mounts three PNG layers');
    const sample = () => page.getByTestId('product-steam').evaluate(el => Array.from(el.children).map(child => ({ opacity: getComputedStyle(child).opacity, transform: getComputedStyle(child).transform })));
    const before = await sample(); await page.waitForTimeout(350); const after = await sample();
    assert.notDeepEqual(before, after); assert(await steamImages(page).evaluateAll(images => images.every(image => image.complete && image.naturalWidth > 0)));
    const circle = page.getByTestId('showcase-product-circle');
    const envelope = page.getByTestId('steam-envelope');
    assert.equal(await envelope.evaluate(el => getComputedStyle(el).overflow), 'hidden');
    for (const width of [320, 390, 768]) {
      await page.setViewportSize({ width, height: 844 });
      await page.waitForTimeout(150); await envelope.waitFor({ state: 'visible' });
      const a = await circle.boundingBox(), b = await envelope.boundingBox();
      assert(Math.abs(a.x - b.x - 12) < .5 && Math.abs(a.y - b.y - 12) < .5);
      assert(Math.abs(b.width - a.width - 24) < .5 && Math.abs(b.height - a.height - 24) < .5);
      assert.equal(await envelope.evaluate(el => getComputedStyle(el).borderRadius), '50%');
    }
    await page.setViewportSize({ width: 390, height: 844 });
    checks.push('PNG layers move; circular envelope limits escape to 12px at 320/390/768px');
    await page.evaluate(() => { for (const el of document.querySelectorAll('div')) if (getComputedStyle(el).overflowY === 'auto' && el.scrollHeight > el.clientHeight + 100) el.scrollTop = el.scrollHeight; });
    await page.waitForTimeout(450);
    assert.equal(await steamImages(page).count(), 0, 'El vapor debe detenerse al salir del viewport'); checks.push('offscreen product has no running steam');
    await page.evaluate(() => { for (const el of document.querySelectorAll('div')) if (getComputedStyle(el).overflowY === 'auto') el.scrollTop = 0; });
    await waitFirst(page); await page.waitForTimeout(250); assert.equal(await steamImages(page).count(), 3); checks.push('steam resumes when selected product is visible again');
    await page.getByRole('link', { name: /^Destacado: Producto caliente sin seleccionar/ }).waitFor();
    assert.equal(await steamImages(page).count(), 0); checks.push('unselected product stays steam-free despite name containing caliente');
    await page.getByRole('link', { name: /^Destacado: Segundo plato seleccionado/ }).waitFor();
    assert.equal(await steamImages(page).count(), 3); checks.push('next explicitly selected product gets its own layers');
    await context.close();
    const reduced = await open('reduce'); await waitFirst(reduced.page); assert.equal(await steamImages(reduced.page).count(), 0);
    await reduced.page.waitForTimeout(4200); assert(await selected(reduced.page).isVisible()); await reduced.context.close(); checks.push('initial reduced motion disables steam and automatic product changes');
    const changed = await open(); await changed.page.emulateMedia({ reducedMotion: 'reduce' });
    await changed.page.waitForTimeout(200); assert.equal(await steamImages(changed.page).count(), 0); await changed.context.close(); checks.push('runtime reduced-motion preference removes steam');
    const absent = await open('no-preference', true); assert.equal(await steamImages(absent.page).count(), 0); await absent.context.close(); checks.push('missing product photograph does not display steam');

    products[0].name = 'Hamburguesa · demo'; products[1].name = 'Café · demo'; products[2].name = 'Parrilla · demo';
    const recording = await open('no-preference', false, true);
    await recording.page.getByRole('link', { name: /^Destacado: Hamburguesa/ }).waitFor(); await recording.page.waitForTimeout(14500);
    await recording.page.screenshot({ path: path.join(out, 'explorar-steam.png') });
    const video = recording.page.video(); await recording.context.close(); await video.saveAs(path.join(out, 'explorar-vapor-raw.webm'));
    checks.push('recorded live product transitions and steam without compositing');
    assert.deepEqual(errors, []);
  } finally { await browser.close(); fs.writeFileSync(path.join(out, 'contracts.json'), JSON.stringify({ checks, errors }, null, 2)); }
  console.log(JSON.stringify({ passed: checks.length, checks, errors }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
