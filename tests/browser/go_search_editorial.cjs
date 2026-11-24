/* Contratos de Buscar con API/identidad sintéticas; requiere Expo QA local 8087. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { installRoutes } = require('./go_catalog_fixtures.cjs');
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-search-editorial');
fs.mkdirSync(out, { recursive: true });
async function main() {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  const checks = [], errors = [];
  async function open(width = 390, options = {}) {
    const context = await browser.newContext({ viewport: { width, height: 844 }, hasTouch: true, isMobile: true, locale: 'es-CO' });
    const page = await context.newPage(); page.setDefaultTimeout(15000);
    page.on('pageerror', error => errors.push(error.message));
    await installRoutes(page, { ...options, cacheDir: path.join(out, 'photos') });
    await page.goto('http://127.0.0.1:8087/buscar', { waitUntil: 'networkidle', timeout: 120000 });
    await page.getByRole('textbox', { name: 'Buscar comercios, productos y más' }).waitFor();
    await page.evaluate(() => document.fonts.ready);
    return { page, context };
  }
  try {
    const { page, context } = await open();
    await page.screenshot({ path: path.join(out, process.argv.includes('--before') ? 'buscar-before.png' : 'buscar-390.png') });
    if (process.argv.includes('--before')) return;
    const section = page.getByTestId('search-editorial-section');
    assert.equal(await section.count(), 1, 'Buscar vacío debe mostrar sugerencias editoriales');
    assert.equal(await section.getByRole('heading', { name: 'Sugerencias para ti' }).count(), 1);
    assert.equal(await section.getByTestId('editorial-card').count(), 3);
    assert.equal(await section.getByRole('button').count(), 0);
    checks.push('empty query: editorial suggestions, 3 cards, no inner buttons');
    for (const width of [320, 390, 768]) {
      await page.setViewportSize({ width, height: 844 }); await page.waitForTimeout(250);
      const sizes = await section.getByTestId('editorial-card').evaluateAll(elements => elements.map(el => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }));
      const rail = await section.getByTestId('editorial-rail').boundingBox();
      assert(sizes[0].w > 200 && sizes[0].w < rail.width);
      assert(Math.abs(sizes[0].w / sizes[0].h - .75) < .01);
      assert(sizes[1].x < rail.x + rail.width && sizes[1].x + sizes[1].w > rail.x + rail.width);
      assert.equal(sizes[0].y, sizes[1].y);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false);
      await page.screenshot({ path: path.join(out, `buscar-${width}.png`) });
      checks.push(`large 3:4 card and next partially visible; no overflow at ${width}px`);
    }
    await page.setViewportSize({ width: 390, height: 844 }); await page.waitForTimeout(250);
    const rail = section.getByTestId('editorial-rail'); const box = await rail.boundingBox();
    const cdp = await context.newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: box.x + box.width * .9, y: box.y + 100 }] });
    for (let i = 1; i <= 12; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: box.x + box.width * (.9 - .75 * i / 12), y: box.y + 100 }] }); await page.waitForTimeout(16); }
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await page.waitForTimeout(500); await cdp.detach();
    assert(await rail.evaluate(el => el.scrollLeft > 50));
    await page.screenshot({ path: path.join(out, 'buscar-scrolled.png') });
    checks.push('horizontal touch gesture scrolls suggestions');
    await section.getByRole('link', { name: 'Café a tu ritmo', exact: true }).click();
    await page.waitForURL(/\/buscar\?q=/); await page.waitForTimeout(550);
    assert.equal(await section.isVisible(), false); await page.getByRole('tab', { name: /Productos/ }).waitFor();
    checks.push('whole-card navigation starts existing category search; suggestions hidden');
    const input = page.getByRole('textbox', { name: 'Buscar comercios, productos y más' });
    await input.fill('hamburguesa'); await page.waitForTimeout(600);
    await page.getByRole('tab', { name: /Productos/ }).click();
    assert(await page.getByRole('heading', { name: 'Resultados para “hamburguesa”' }).isVisible());
    assert(await page.getByRole('link', { name: /Producto de prueba directo/ }).first().isVisible());
    await page.screenshot({ path: path.join(out, 'buscar-results.png') });
    await page.getByRole('link', { name: /Producto de prueba con opciones/ }).first().click(); await page.waitForURL('**/tienda/1');
    checks.push('typed search, products tab and product destination retained');
    await page.goto('http://127.0.0.1:8087/buscar'); await section.waitFor();
    await input.fill('a'); assert.equal(await section.count(), 0); await page.waitForTimeout(400); assert.equal(await section.count(), 0);
    await page.getByRole('button', { name: 'Limpiar búsqueda' }).click(); await section.waitFor();
    checks.push('single character hides editorial immediately; clear restores it');
    await context.close();
    for (const options of [{ empty: true }, { error: true }, { missingPhotos: true }]) {
      const c = await open(390, options); await c.page.getByTestId('search-editorial-section').waitFor();
      assert.equal(await c.page.getByTestId('editorial-card').count(), 3);
      await c.context.close();
    }
    checks.push('existing editorial content remains usable with unavailable catalogue data');
    assert.deepEqual(errors, []);
  } finally {
    await browser.close(); fs.writeFileSync(path.join(out, process.argv.includes('--before') ? 'baseline.json' : 'contracts.json'), JSON.stringify({ checks, errors }, null, 2));
  }
  console.log(JSON.stringify({ passed: checks.length, checks, errors }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
