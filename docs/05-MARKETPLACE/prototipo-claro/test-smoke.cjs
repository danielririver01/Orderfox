/* Prueba opcional: requiere playwright-core, Chromium y el servidor estático. */
'use strict';
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_EXECUTABLE || undefined,
    headless: true,
    args: process.env.CHROMIUM_ARGS ? process.env.CHROMIUM_ARGS.split(' ') : [],
  });
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const errors = [];
  const failed = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('response', (response) => { if (response.status() >= 400) failed.push(response.url()); });
  await page.goto(process.env.PROTOTYPE_URL || 'http://127.0.0.1:4173/prototipo-claro/', { waitUntil: 'networkidle' });
  const versions = await page.locator('script[src], link[rel="stylesheet"]').evaluateAll((elements) =>
    elements.map((element) => new URL(element.src || element.href).searchParams.get('v')));
  assert.equal(versions.length, 8);
  assert.ok(versions[0] && versions.every((version) => version === versions[0]));
  await page.locator('.launch-screen').waitFor({ state: 'hidden' });
  assert.equal(await page.locator('#app').getByText(/bienvenido a tu ciudad|hola, vecino|velzia/i).count(), 0);
  assert.equal(await page.locator('.review-intro, .stage-heading, .review-caption').count(), 0);
  assert.equal(await page.locator('.market-category').count(), 4);
  assert.equal(await page.locator('#search-form').count(), 0);
  assert.equal(await page.locator('.header-search').count(), 1);
  assert.equal(await page.locator('.featured-track .shop-card').count(), 5);
  assert.ok(await page.locator('.featured-track').evaluate((element) => element.scrollWidth > element.clientWidth));
  await page.locator('[data-action="all-shops"]').click();
  await page.waitForFunction(() => {
    const section = document.querySelector('#home-shops').getBoundingClientRect();
    const scroller = document.querySelector('.phone-scroll').getBoundingClientRect();
    return section.top >= scroller.top && section.top < scroller.bottom;
  });
  await page.locator('.header-search').click();
  assert.equal(await page.locator('#search-form').count(), 1);
  await page.locator('.bottom-nav [data-page="home"]').click();
  assert.equal(await page.locator('.hero-slide').count(), 4);
  assert.equal(await page.locator('.hero-dot').count(), 4);
  assert.match(await page.locator('.hero-slide').first().innerText(), /Cupón no redimible/);
  assert.match(await page.locator('.hero-slide').nth(1).innerText(), /Día de la Madre/);
  assert.equal(await page.locator('.promo-card').count(), 4);
  assert.match(await page.locator('.promo-card').first().innerText(), /18\.500/);
  await page.locator('[data-action="coupon"]').click();
  assert.match(await page.locator('[role="dialog"]').innerText(), /no se puede redimir/i);
  await page.getByRole('button', { name: 'Entendido' }).click();
  await page.locator('.hero-dot').nth(1).click();
  await page.waitForFunction(() => document.querySelectorAll('.hero-dot')[1].getAttribute('aria-pressed') === 'true');
  await page.locator('.hero-dot').nth(3).click();
  await page.waitForFunction(() => document.querySelectorAll('.hero-dot')[3].getAttribute('aria-pressed') === 'true');
  await page.locator('.promo-card').first().click();
  assert.match(await page.locator('[role="dialog"]').innerText(), /Almuerzo de la casa/);
  assert.match(await page.locator('[role="dialog"]').innerText(), /18\.500/);
  await page.locator('[data-action="close"]').first().click();
  await page.locator('[data-action="go"][data-page="home"]').first().click();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  assert.match(await page.locator('.featured-track .shop-card').nth(0).innerText(), /La Mesa/);
  assert.match(await page.locator('.featured-track .shop-card').nth(1).innerText(), /Mercado de la Plaza/);

  for (const category of ['Comida', 'Mercado', 'Farmacia', 'Tiendas', 'Panadería', 'Bebidas', 'Mascotas']) {
    await page.locator('[data-action="more"]').click();
    assert.equal(await page.locator('.category-menu-list button').count(), 7);
    await page.locator(`.category-menu-list [data-category="${category}"]`).click();
    assert.ok(await page.locator('.discover-product').count() > 0, category);
    await page.locator('[data-action="go"][data-page="home"]').first().click();
  }
  await page.locator('[data-action="more"]').click();
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('.category-menu').count(), 0);

  await page.locator('.market-category[data-category="Comida"]').click();
  await page.locator('.discover-product[data-store="mesa"]').first().click();
  assert.equal(await page.locator('[data-action="add-product"]').isDisabled(), true);
  await page.getByLabel('Arroz blanco').check();
  await page.getByLabel(/Aguacate extra/).check();
  assert.match(await page.locator('[data-action="add-product"]').innerText(), /21\.000/);
  await page.locator('[data-action="add-product"]').click();
  await page.locator('[data-action="go"][data-page="category"]').click();
  await page.locator('.discover-product[data-store="patio"]').click();
  assert.match(await page.locator('[role="dialog"]').innerText(), /Comercio cerrado/);
  await page.getByRole('button', { name: 'Entendido' }).click();
  await page.locator('[data-action="go"][data-page="home"]').first().click();
  await page.locator('.market-category[data-category="Mercado"]').click();
  await page.locator('.discover-product').first().click();
  page.once('dialog', (dialog) => dialog.dismiss());
  await page.locator('[data-action="add-product"]').click();
  assert.equal(await page.locator('[role="dialog"]').count(), 1);
  await page.locator('[data-action="close"]').first().click();
  await page.locator('[data-action="go"][data-page="category"]').click();
  await page.locator('[data-action="open-cart"]').click();
  assert.match(await page.locator('.cart-line').innerText(), /Almuerzo de la casa/);
  assert.match(await page.locator('.summary').innerText(), /26\.300/);
  await page.locator('[data-action="go"][data-page="checkout"]').click();
  await page.locator('[data-action="location"]').click();
  await page.locator('#demo-address').fill('<img src=x onerror=alert(1)>');
  await page.locator('#location-form button').click();
  assert.equal(await page.locator('.location-card img').count(), 0);
  await page.locator('[data-action="simulate"]').click();
  assert.match(await page.locator('body').innerText(), /No se envió ningún pedido/);
  await page.locator('[data-action="finish"]').click();
  await page.locator('.bottom-nav [data-action="nav"][data-page="search"]').click();
  await page.locator('input[name="q"]').fill('jabon');
  await page.locator('#search-form').evaluate((form) => form.requestSubmit());
  assert.match(await page.locator('.discover-product').first().innerText(), /Jabón/);
  await page.locator('.discover-product').first().click();
  await page.locator('[data-action="add-product"]').click();
  await page.locator('[data-action="go"][data-page="cart"]').click();
  await page.locator('[data-action="go"][data-page="checkout"]').click();
  await page.locator('[data-action="simulate"]').click();
  await page.locator('[data-action="finish"]').click();
  assert.equal(await page.locator('.home-shops .shop-card').count(), 9);
  assert.equal(await page.locator('.market-category').first().getAttribute('data-category'), 'Farmacia');
  assert.equal(await page.locator('#search-form').count(), 0);
  await page.locator('.bottom-nav [data-action="nav"][data-page="search"]').click();
  assert.match(await page.locator('.recent-search').first().innerText(), /jabon/);
  await page.locator('.recent-search').first().click();
  assert.match(await page.locator('.discover-product').first().innerText(), /Jabón/);
  await page.locator('[data-action="reset"]').click();
  await page.locator('[data-action="clear-history"]').click();
  await page.locator('[data-action="nav"][data-page="home"]').click();
  assert.equal(await page.locator('.market-category').first().getAttribute('data-category'), 'Comida');
  await page.reload({ waitUntil: 'networkidle' });
  assert.equal(await page.locator('.market-category').first().getAttribute('data-category'), 'Comida');
  const smallPage = await browser.newPage({ viewport: { width: 320, height: 568 } });
  await smallPage.goto(process.env.PROTOTYPE_URL || 'http://127.0.0.1:4173/prototipo-claro/', { waitUntil: 'networkidle' });
  await smallPage.locator('.launch-screen').waitFor({ state: 'hidden' });
  const heroLayout = await smallPage.locator('.hero-slide').evaluateAll((slides) => {
    const dotsTop = document.querySelector('.hero-dots').getBoundingClientRect().top;
    return slides.map((slide) => ({ title: slide.querySelector('h2').textContent, buttonBottom: slide.querySelector('button').getBoundingClientRect().bottom, dotsTop }));
  });
  for (const slide of heroLayout) assert.ok(slide.buttonBottom <= slide.dotsTop, `Banner solapado: ${slide.title}`);
  await smallPage.close();
  assert.deepEqual(errors, []);
  assert.deepEqual(failed, []);
  console.log('Maqueta: categorías, búsqueda, tienda cerrada, opciones, carrito, dirección y simulación OK.');
  await browser.close();
})().catch((error) => { console.error(error); process.exitCode = 1; });
