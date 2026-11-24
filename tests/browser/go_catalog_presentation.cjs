/* Contratos de la misión: Expo web local con proveedor de identidad sintético. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { installRoutes, store, products } = require('./go_catalog_fixtures.cjs');
const artifacts = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-catalog');
fs.mkdirSync(artifacts, { recursive: true });

async function main() {
  const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
  const checks = [], errors = [];
  async function open(width = 390, options = {}, route = '/') {
    const context = await browser.newContext({ viewport: { width, height: 844 }, hasTouch: true, isMobile: true, locale: 'es-CO', reducedMotion: 'reduce' });
    const page = await context.newPage(); page.setDefaultTimeout(15000);
    page.on('pageerror', error => errors.push(error.message));
    await installRoutes(page, { ...options, cacheDir: path.join(artifacts, 'photos') });
    await page.goto('http://127.0.0.1:8087' + route, { waitUntil: 'domcontentloaded', timeout: 120000 });
    if(route==='/')await page.getByTestId('home-promo-carousel').waitFor();
    await page.waitForTimeout(1100); await page.evaluate(() => document.fonts.ready);
    return { page, context };
  }
  async function swipe(page, direction, target = 'home-promo-carousel') {
    const pager = page.getByTestId(target); const box = await pager.boundingBox();
    const client = await page.context().newCDPSession(page);
    const start = box.x + box.width * (direction === 'left' ? .85 : .15), end = box.x + box.width * (direction === 'left' ? .15 : .85), y = box.y + 48;
    await client.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: start, y }] });
    for (let step = 1; step <= 12; step++) { await client.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: start + (end - start) * step / 12, y }] }); await page.waitForTimeout(16); }
    await client.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await page.waitForTimeout(750); await client.detach();
  }
  async function position(page, index) {
    const pager = page.getByTestId('home-promo-carousel');
    await page.waitForFunction(({ index }) => { const el = document.querySelector('[data-testid="home-promo-carousel"]'); const card = el?.querySelector('[data-testid="home-promo-slide"]'); return card && Math.abs(el.scrollLeft / (card.getBoundingClientRect().width + 12) - index) < .02; }, { index });
    assert.equal(await page.getByRole('button', { name: `Ver tarjeta ${index + 1} de 4`, exact: true }).getAttribute('aria-pressed'), 'true');
    const size = await page.getByTestId('home-promo-slide').first().boundingBox(); assert(Math.abs(size.width / size.height - 1.25) < .01);
  }
  try {
    const { page, context } = await open();
    await page.screenshot({ path: path.join(artifacts, 'home-initial.png') });
    assert.equal(await page.getByTestId('home-promo-slide').count(), 4, 'Inicio debe tener exactamente cuatro tarjetas promocionales');
    await position(page, 0); await page.waitForTimeout(2200); await position(page, 0); checks.push('4 independent cards; 5:4; no autoplay');
    await swipe(page, 'left'); await position(page, 1); await page.screenshot({ path: path.join(artifacts, 'carousel-2.png') });
    await swipe(page, 'left'); await position(page, 2); await page.screenshot({ path: path.join(artifacts, 'carousel-3.png') });
    await swipe(page, 'left'); await position(page, 3); await page.screenshot({ path: path.join(artifacts, 'carousel-4.png') });
    await swipe(page, 'right'); await position(page, 2);
    await swipe(page, 'right'); await position(page, 1); checks.push('touch gestures 1→2→3→4→3→2; snapping and indicators');
    await page.setViewportSize({ width: 320, height: 844 }); await position(page, 1);
    await page.setViewportSize({ width: 768, height: 844 }); await position(page, 1); checks.push('active position preserved on resize');
    await page.getByRole('button', { name: 'Ver tarjeta 1 de 4', exact: true }).click(); await position(page, 0);
    await page.getByRole('button', { name: 'Ver tarjeta 3 de 4', exact: true }).click(); await position(page, 2); checks.push('indicator navigation');
    const editorial = page.getByTestId('home-editorial-section');
    const hierarchy = await page.evaluate(() => {const a=document.querySelector('[data-testid="home-promo-section"]');const b=document.querySelector('[data-testid="home-editorial-section"]');return a.nextElementSibling===b;});assert.equal(hierarchy,true);
    assert.equal(await editorial.getByTestId('editorial-card').count(),3);assert.equal(await editorial.getByRole('button').count(),0);checks.push('independent editorial rail immediately under upper carousel; no inner buttons');
    const categorySlide = page.getByTestId('home-promo-slide').nth(2); await categorySlide.click(); await page.waitForURL(/\/buscar\?q=/); checks.push('category campaign opens search');
    await page.goto('http://127.0.0.1:8087/'); await page.waitForTimeout(800); await page.getByRole('button', { name: 'Ver tarjeta 2 de 4', exact: true }).click(); await position(page, 1);
    await page.getByTestId('home-promo-slide').nth(1).click(); await page.waitForURL('**/tienda/1'); checks.push('featured store campaign opens real store ID');
    await page.goto('http://127.0.0.1:8087/'); await page.waitForTimeout(800); await page.getByRole('button', { name: 'Ver tarjeta 4 de 4', exact: true }).click(); await position(page, 3);
    await page.getByTestId('home-promo-slide').nth(3).click(); await page.waitForURL(/\/buscar\?q=Postres/); checks.push('fourth card opens existing dessert search'); await context.close();

    for (const width of [320, 390, 768]) {
      const c = await open(width); await c.page.getByTestId('editorial-card').first().waitFor();
      const photos = await c.page.getByTestId('editorial-card').evaluateAll(elements => elements.map(el => { const r = el.getBoundingClientRect(); return { width: r.width, height: r.height }; }));
      assert.equal(photos.length,3); for (const photo of photos) { assert(Math.abs(photo.width / photo.height - .75) < .01); assert(photo.width >= 135 && photo.width <= 150); }
      const overflow = await c.page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1); assert.equal(overflow, false);
      const cards = c.page.getByTestId('home-promo-slide'); assert.equal(await cards.count(), 4);
      const a = await cards.nth(0).boundingBox(), b = await cards.nth(1).boundingBox(), viewport = await c.page.getByTestId('home-promo-carousel').boundingBox();
      assert(Math.abs(a.width / a.height - 1.25) < .01); assert(Math.abs(b.x - a.x - a.width - 12) < .5);
      assert(Math.abs(a.x - viewport.x) < .5); assert(b.x < viewport.x + viewport.width && b.x + b.width > viewport.x + viewport.width);
      assert.equal(await cards.first().evaluate(el => getComputedStyle(el).borderRadius), '16px');
      await c.page.screenshot({ path: path.join(artifacts, `home-${width}.png`) }); await c.context.close(); checks.push(`3:4 editorial cards; no page overflow at ${width}px`);
    }
    const search = await open(390, {}, '/buscar?q=producto'); await search.page.getByRole('tab', { name: /Productos/ }).click();
    await search.page.getByRole('link', { name: new RegExp(products[0].name) }).first().click(); await search.page.waitForURL('**/tienda/1'); await search.context.close(); checks.push('informative search result keeps store navigation');
    const explore = await open(390, {}, '/explorar'); await explore.page.getByRole('button', { name: `Agregar ${products[1].name}`, exact: true }).click();
    const cart = await explore.page.evaluate(() => JSON.parse(sessionStorage.getItem('velzia-go-cart-v1'))); assert.equal(cart.store.id, store.id); assert.equal(cart.lines[0].product.id, 2); assert.equal(cart.lines[0].quantity, 1);
    await explore.page.getByRole('button', { name: `Ver opciones para ${products[0].name}`, exact: true }).click(); await explore.page.waitForURL('**/tienda/1'); await explore.context.close(); checks.push('quick add and product-options route retained');
    const editorialNav = await open();
    const rail = editorialNav.page.getByTestId('editorial-rail');
    const overflowing = await rail.evaluate(el => el.scrollWidth > el.clientWidth); assert(overflowing);
    await swipe(editorialNav.page, 'left', 'editorial-rail'); assert(await rail.evaluate(el => el.scrollLeft > 20));
    await editorialNav.page.screenshot({ path: path.join(artifacts, 'editorial-scrolled.png') });
    await editorialNav.page.getByRole('link', { name: 'Un toque dulce', exact: true }).click();
    await editorialNav.page.waitForURL(/\/buscar\?q=Postres/); await editorialNav.context.close(); checks.push('editorial touch scrolling and whole-card navigation');
    for (const options of [{ empty: true }, { error: true }, { missingPhotos: true }]) {
      const c = await open(390, options); assert.equal(await c.page.getByTestId('home-promo-slide').count(), 4); await c.page.getByRole('button', { name: 'Ver tarjeta 4 de 4', exact: true }).click(); await position(c.page, 3); await c.context.close();
    } checks.push('empty/error/missing-photo data retain 4 usable cards');
    assert.deepEqual(errors, []);
  } finally { await browser.close(); fs.writeFileSync(path.join(artifacts, 'contracts.json'), JSON.stringify({ checks, errors }, null, 2)); }
  console.log(JSON.stringify({ passed: checks.length, checks, errors }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
