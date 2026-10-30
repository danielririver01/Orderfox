// Requiere playwright-core y un Chromium; VELZIA_URL apunta al servidor local.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const url = process.env.VELZIA_URL || 'http://127.0.0.1:4176/';
(async () => {
  for (const width of [320, 390, 1440]) {
    const browser = await chromium.launch({
      executablePath: process.env.CHROMIUM_PATH,
      args: ['--no-sandbox', '--single-process', '--no-zygote', '--disable-dev-shm-usage']
    });
    try {
      const page = await browser.newPage({ viewport: { width, height: 844 } });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(url, { waitUntil: 'networkidle' });
      await page.evaluate(() => document.fonts.ready);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      const scrollTop = page.locator('#scroll-top');
      assert.equal(await scrollTop.isVisible(), false, 'Flecha oculta al inicio');
      const addressButton = page.locator('[data-open="direcciones"]');
      await addressButton.click();
      assert.match(await page.locator('#dialog-content').innerText(), /Direcciones ficticias/);
      assert.equal(await page.getByRole('button', { name: /^Casa/ }).getAttribute('aria-pressed'), 'true');
      await page.getByRole('button', { name: /^Trabajo/ }).click();
      assert.match(await page.locator('#selected-address').innerText(), /Trabajo/);
      assert.match(await addressButton.getAttribute('aria-label'), /Carrera 7 # 8-15/);
      await addressButton.click();
      assert.equal(await page.getByRole('button', { name: /^Trabajo/ }).getAttribute('aria-pressed'), 'true');
      await page.getByRole('button', { name: 'Agregar una dirección' }).click();
      assert.match(await page.getByRole('status').innerText(), /aún no están implementadas/);
      await page.getByRole('button', { name: 'Usar mi ubicación actual' }).click();
      assert.match(await page.getByRole('status').innerText(), /aún no están implementadas/);
      await page.getByRole('button', { name: /^Casa/ }).click();
      assert.match(await page.locator('#selected-address').innerText(), /Casa/);
      const categories = await page.locator('.category-grid > button').all();
      assert.equal(categories.length, 5);
      const boxes = await Promise.all(categories.map(button => button.boundingBox()));
      assert.ok(boxes.every(box => Math.abs(box.y - boxes[0].y) < 1), 'Cinco categorías en la misma fila');
      assert.ok(boxes.every((box, i) => !i || boxes[i - 1].x + boxes[i - 1].width <= box.x), 'Categorías sin solapamiento');
      const headerButtons = await page.locator('header [data-open]').all();
      const headerBoxes = await Promise.all(headerButtons.map(button => button.boundingBox()));
      assert.ok(headerBoxes.every((box, i) => !i || headerBoxes[i - 1].x + headerBoxes[i - 1].width <= box.x), 'Controles de cabecera sin solapamiento');
      const hots = page.locator('header [data-open="hots"]');
      assert.equal(await hots.locator('.material-symbols-outlined').innerText(), 'diamond');
      const nav = page.locator('nav');
      assert.deepEqual(await nav.locator(':scope > div > * > span:last-child').allTextContents(), ['Inicio', 'Buscar', 'Explorar', 'Pedidos', 'Perfil']);
      const navBoxes = await Promise.all((await nav.locator(':scope > div > *').all()).map(item => item.boundingBox()));
      assert.ok(navBoxes.every((box, i) => !i || navBoxes[i - 1].x + navBoxes[i - 1].width <= box.x + 0.1), 'Pestañas sin solaparse');
      await hots.click();
      assert.equal(await page.locator('#dialog-title').innerText(), 'HOTS');
      assert.match(await page.locator('#dialog-content').innerText(), /cupones de descuento para comprar/i);
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await nav.getByRole('button', { name: 'Perfil', exact: true }).click();
      assert.equal(await page.locator('#dialog-title').innerText(), 'Perfil');
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await page.getByRole('button', { name: 'Carrito', exact: true }).click();
      assert.equal(await page.locator('dialog').isVisible(), true);
      assert.match(await page.locator('#dialog-content').innerText(), /carrito de ejemplo está vacío/i);
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await nav.getByRole('button', { name: 'Buscar', exact: true }).click();
      await page.getByRole('searchbox').fill('ramen');
      assert.equal(await page.locator('#dialog-content li').count(), 1);
      await page.getByRole('searchbox').fill('no existe');
      assert.match(await page.locator('#dialog-content').innerText(), /Sin resultados/);
      await page.getByRole('button', { name: 'Cerrar' }).click();
      await page.getByRole('button', { name: 'Ver más' }).click();
      assert.equal(await page.locator('#dialog-content li').count(), 8);
      await page.keyboard.press('Escape');
      assert.equal(await page.locator('dialog').isVisible(), false);
      const layout = await page.evaluate(() => {
        const banner = document.querySelector('h2.text-headline-sm').closest('.relative.overflow-hidden');
        return { button: banner.querySelector('button').getBoundingClientRect().bottom,
          dots: banner.querySelector('.absolute.bottom-2\\.5').getBoundingClientRect().top };
      });
      assert.ok(layout.button <= layout.dots, 'Indicadores no solapan el botón de la promoción');
      for (let i = 0; i < 3; i++) {
        const before = await page.locator('#popular-feed > div').count();
        await page.locator('#feed-sentinel').evaluate(el => el.scrollIntoView());
        await page.waitForFunction(n => document.querySelector('#popular-feed').children.length > n, before);
      }
      assert.ok(await page.locator('#popular-feed > div').count() >= 21, 'Al bajar se agregan varias tandas');
      assert.equal(await page.locator('#feed-more').isVisible(), false);
      await scrollTop.waitFor({ state: 'visible' });
      const arrowBox = await scrollTop.boundingBox();
      const navBox = await nav.boundingBox();
      assert.ok(arrowBox.y + arrowBox.height <= navBox.y, 'La flecha no tapa la navegación');
      assert.ok(arrowBox.width >= 44 && arrowBox.height >= 44, 'Área táctil de la flecha');
      await page.emulateMedia({ reducedMotion: 'reduce' });
      await scrollTop.click();
      await page.waitForFunction(() => window.scrollY === 0);
      await scrollTop.waitFor({ state: 'hidden' });
      assert.equal(await page.evaluate(() => document.activeElement.tagName), 'MAIN');
      await page.emulateMedia({ reducedMotion: 'no-preference' });
      await page.evaluate(() => window.scrollTo(0, 900));
      await scrollTop.waitFor({ state: 'visible' });
      await scrollTop.click();
      await page.waitForFunction(() => window.scrollY === 0);
      await scrollTop.waitFor({ state: 'hidden' });
      assert.deepEqual(errors, []);
      console.log(`${width}px: HOTS, perfil, carrito, búsqueda, scroll continuo y volver arriba OK`);
    } finally { await browser.close(); }
  }
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH,
    args: ['--no-sandbox', '--single-process', '--no-zygote', '--disable-dev-shm-usage']
  });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    await page.addInitScript(() => { delete window.IntersectionObserver; });
    await page.goto(url, { waitUntil: 'networkidle' });
    const more = page.getByRole('button', { name: 'Ver más comercios' });
    assert.equal(await more.isVisible(), true);
    const before = await page.locator('#popular-feed > div').count();
    await more.click();
    assert.equal(await page.locator('#popular-feed > div').count(), before + 6);
    await more.click();
    assert.equal(await page.locator('#popular-feed > div').count(), before + 12);
    console.log('Carga manual alternativa OK');
  } finally { await browser.close(); }
  const ioBrowser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH,
    args: ['--no-sandbox', '--single-process', '--no-zygote', '--disable-dev-shm-usage'] });
  try {
    const page = await ioBrowser.newPage({ viewport: { width: 390, height: 844 } });
    await page.addInitScript(() => {
      window.IntersectionObserver = class {
        constructor(callback) { this.callback = callback; this.observed = 0; this.unobserved = 0; window.mockFeedObserver = this; }
        observe() { this.observed++; }
        unobserve() { this.unobserved++; }
      };
    });
    await page.goto(url, { waitUntil: 'networkidle' });
    const before = await page.locator('#popular-feed > div').count();
    await page.evaluate(() => window.mockFeedObserver.callback([{ isIntersecting: true }]));
    assert.equal(await page.locator('#popular-feed > div').count(), before + 6);
    assert.equal(await page.evaluate(() => window.mockFeedObserver.unobserved), 1);
    assert.equal(await page.evaluate(() => window.mockFeedObserver.observed), 2);
    console.log('Observador rearmado tras carga rápida OK');
  } finally { await ioBrowser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
