const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
(async () => {
  const target = path.resolve('docs/05-MARKETPLACE/control-demo');
  const captures = path.join(target, 'capturas'); fs.mkdirSync(captures, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1040 } });
  const errors = [], network = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (/^https?:/.test(request.url())) network.push(request.url()); });
  try {
    await page.goto(pathToFileURL(path.join(target, 'index.html')).href);
    await page.getByRole('button', { name: 'Ver detalles de Café del Parque · muestra', exact: true }).waitFor();
    await page.evaluate(() => document.fonts.ready);
    assert.equal(await page.locator('meta[name="control-api-token"]').count(), 0);
    assert.equal(await page.locator('.sidebar').evaluate(el => getComputedStyle(el).backgroundColor), 'rgb(21, 25, 30)');
    assert(await page.evaluate(() => [...document.fonts].every(font => font.status === 'loaded')));
    await page.screenshot({ path: path.join(captures, 'control-lista.png'), fullPage: true });
    await page.getByRole('searchbox').fill('CAFE');
    assert.equal(await page.locator('.exception-card').count(), 1);
    await page.getByRole('button', { name: 'Ver detalles de Café del Parque · muestra', exact: true }).click();
    assert.equal(await page.locator('#review-form input:checked').count(), 0);
    await page.getByRole('button', { name: 'Documento de identidad', exact: true }).click();
    await page.locator('#document-viewer').waitFor({ state: 'visible' });
    await page.getByRole('button', { name: 'Cerrar documento', exact: true }).click();
    await page.locator('#reason').fill('Observación ficticia para explorar la demo.');
    await page.screenshot({ path: path.join(captures, 'control-revision.png'), fullPage: true });
    assert(await page.getByRole('button', { name: 'Aprobar comercio', exact: true }).isDisabled());
    await page.getByRole('button', { name: 'Rechazar solicitud', exact: true }).click(); await page.locator('#confirm').click();
    await page.getByText('Simulación local completada. Solicitud rechazada con motivo.', { exact: true }).waitFor();
    await page.getByRole('searchbox').fill('');
    await page.getByRole('button', { name: 'Aprobar Tienda La Esquina · muestra', exact: true }).click();
    for (const checkbox of await page.locator('#review-form input[type=checkbox]').all()) await checkbox.check();
    await page.locator('#reason').fill('Resolución favorable ficticia.');
    await page.getByRole('button', { name: 'Aprobar comercio', exact: true }).click();
    assert(await page.getByText('Simulación: el comercio quedaría aprobado. No se publicará ningún comercio real.', { exact: true }).isVisible());
    await page.locator('#confirm').click(); await page.getByText('Sin excepciones por resolver.', { exact: true }).waitFor();
    await page.reload(); await page.locator('.exception-card').nth(1).waitFor();
    for (const width of [320, 390, 768, 1024]) {
      await page.setViewportSize({ width, height: 844 });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      await page.screenshot({ path: path.join(captures, `control-${width}.png`), fullPage: true });
      const card = page.locator('.exception-card').first();
      assert(await card.getByRole('button', { name: 'Aprobar Café del Parque · muestra', exact: true }).isVisible());
      assert(await card.getByRole('button', { name: 'Rechazar Café del Parque · muestra', exact: true }).isVisible());
    }
    assert.deepEqual(errors, []); assert.deepEqual(network, []);
    console.log('Demo file:// aprobada: CSS/fuentes, lista, búsqueda, documentos, decisiones locales, recarga y responsive; cero red.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
