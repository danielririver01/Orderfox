const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const captures = path.join(__dirname, 'capturas');
  fs.mkdirSync(captures, { recursive: true });
  const errors = [];
  let checks = 0;
  try {
    for (const width of [320, 390, 768, 1440, 1920]) {
      const page = await browser.newPage({ viewport: { width, height: 1100 }, reducedMotion: 'reduce' });
      page.on('pageerror', error => errors.push(error.message));
      page.on('request', request => { if (/^https?:/.test(request.url())) errors.push(request.url()); });
      await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
      await page.evaluate(() => document.fonts.ready);
      const dimensions = await page.evaluate(() => ({ width: innerWidth, scroll: document.documentElement.scrollWidth,
        outside: [...document.querySelectorAll('body *')].filter(el => el.getBoundingClientRect().right > innerWidth + 1)
          .slice(0, 16).map(el => [el.tagName, el.className, el.getBoundingClientRect().right]) }));
      assert(dimensions.scroll <= width + 1, `Overflow ${JSON.stringify(dimensions)}`);
      assert(await page.locator('.hero img').evaluate(img => img.complete && img.naturalWidth > 0));
      checks += 2;
      if (width === 1920) {
        await page.screenshot({ path: path.join(captures, 'familia-grafito-lima.png'), fullPage: true });
        await page.locator('.hub').screenshot({ path: path.join(captures, 'hub-bienvenida.png') });
        await page.locator('.rider').screenshot({ path: path.join(captures, 'rider-oferta.png') });
        await page.locator('.control-window').screenshot({ path: path.join(captures, 'control-solicitudes.png') });
      }
      await page.locator('#hub-start').click();
      assert(await page.locator('#hub-documents').isVisible());
      if (width === 1920) await page.locator('.hub').screenshot({ path: path.join(captures, 'hub-documentos.png') });
      await page.locator('#hub-back').click();
      assert(await page.locator('#hub-welcome').isVisible());
      checks += 2;
      await page.locator('#accept-offer').click();
      assert.match(await page.locator('#rider-result').textContent(), /Simulación: oferta aceptada/);
      await page.locator('#decline-offer').click();
      assert.match(await page.locator('#rider-result').textContent(), /sin penalización/);
      checks += 2;
      await page.locator('#search').fill('CAFÉ');
      assert.equal(await page.locator('[data-name]:visible').count(), 1);
      await page.locator('#search').fill('<script>');
      assert(await page.locator('#no-results').isVisible());
      await page.locator('#search').fill('');
      checks += 2;
      // La tabla es desplazable dentro del área de trabajo en móvil.
      await page.locator('[data-review]').first().click();
      assert(await page.locator('#review-detail').isVisible());
      assert.equal(await page.locator('.review-checks input:checked').count(), 0);
      await page.locator('#preview-decision').click();
      assert.match(await page.locator('#decision').textContent(), /Añade un motivo/);
      await page.locator('#reason').fill('Revisión ficticia para evaluar el tema.');
      await page.locator('#preview-decision').click();
      assert.match(await page.locator('#decision').textContent(), /observado/);
      for (const input of await page.locator('.review-checks input').all()) await input.check();
      await page.locator('#preview-decision').click();
      assert.match(await page.locator('#decision').textContent(), /aprobación/);
      if (width === 1920) await page.locator('.control-window').screenshot({ path: path.join(captures, 'control-revision.png') });
      await page.locator('#close-review').click();
      assert(await page.locator('#queue').isVisible());
      checks += 6;
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `Final overflow ${width}`);
      checks++;
      if (width === 320) await page.screenshot({ path: path.join(captures, 'responsive-320.png'), fullPage: true });
      await page.close();
    }
    assert.deepEqual(errors, []);
    console.log(`${checks} comprobaciones; 5 anchos; sin errores JS ni solicitudes HTTP externas.`);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
