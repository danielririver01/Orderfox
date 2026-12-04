const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const captures = path.join(__dirname, 'capturas');
fs.mkdirSync(captures, { recursive: true });
const checks = ['identity_matches', 'selfie_matches', 'documents_valid', 'bank_account_matches'];
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const errors = [];
  let groups = 0;
  try {
    for (const width of [320, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 1040 }, reducedMotion: 'reduce' });
      page.on('pageerror', (error) => errors.push(error.message));
      page.on('request', (request) => { if (/^https?:/.test(request.url())) errors.push(request.url()); });
      await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
      await page.evaluate(() => document.fonts.ready);
      assert.equal(await page.locator('#rows tr').count(), 3);
      const overflow = await page.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth,
        elements: [...document.querySelectorAll('body *')].filter((el) => el.getBoundingClientRect().right > innerWidth + 1).slice(0, 12).map((el) => [el.tagName, el.className, Math.round(el.getBoundingClientRect().right)]) }));
      assert.ok(overflow.width <= overflow.viewport, JSON.stringify(overflow));
      if (width === 1440) await page.screenshot({ path: path.join(captures, 'O03-solicitudes.png'), fullPage: true });
      await page.locator('#search').fill('cafe');
      assert.equal(await page.locator('#rows tr').count(), 1);
      await page.locator('#search').fill('<img src=x onerror=alert(1)>');
      assert.equal(await page.locator('#rows tr').count(), 0);
      assert.equal(await page.locator('#queue-state').isVisible(), true);
      await page.locator('#search').fill('');
      groups++;
      await page.getByRole('button', { name: 'Revisar Café La Esquina', exact: true }).click();
      assert.equal(await page.locator('#save').isDisabled(), true);
      for (const [kind, title] of [['identity', 'Documento de identidad'], ['rut', 'RUT'], ['bank_account', 'Cuenta bancaria'], ['selfie', 'Selfie de verificación']]) {
        await page.locator(`[data-document="${kind}"]`).click();
        assert.equal(await page.locator('#document-title').innerText(), title);
      }
      await page.locator('[data-document="identity"]').click();
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      if (width === 1440) await page.screenshot({ path: path.join(captures, 'O04-revision.png'), fullPage: true });
      for (const name of checks) await page.locator('#' + name).selectOption('yes');
      await page.locator('#reason').fill('   ');
      assert.equal(await page.locator('#save').isDisabled(), true);
      await page.locator('#reason').fill('Los documentos de muestra coinciden y se revisaron sus vigencias.');
      assert.equal(await page.locator('#save').isDisabled(), false);
      groups++;
      await page.locator('#scenario').selectOption('incomplete');
      await page.locator('#save').click();
      assert.match(await page.locator('#feedback').innerText(), /Completa dirección/);
      assert.equal(await page.locator('#confirmation').evaluate((dialog) => dialog.open), false);
      await page.locator('#scenario').selectOption('uncertain');
      assert.equal(await page.locator('#save').isDisabled(), true);
      assert.match(await page.locator('#feedback').innerText(), /Consulta el estado/);
      await page.locator('#scenario').selectOption('offline');
      assert.equal(await page.locator('#save').isDisabled(), true);
      await page.locator('#scenario').selectOption('normal');
      assert.equal(await page.locator('#save').isDisabled(), false);
      groups++;
      await page.locator('#save').click();
      assert.equal(await page.locator('#confirmation').evaluate((dialog) => dialog.open), true);
      await page.locator('#cancel').click();
      assert.equal(await page.locator('#review-form').isVisible(), true);
      await page.locator('#save').click();
      await page.locator('#confirm').click();
      assert.match(await page.locator('#saved-decision').innerText(), /Aprobada/);
      assert.match(await page.locator('#saved-reason').innerText(), /coinciden/);
      assert.match(await page.locator('#saved-at').innerText(), /Z · hora de simulación/);
      await page.locator('#done').click();
      assert.equal(await page.locator('#rows tr').count(), 2);
      assert.equal(await page.locator('#pending-count').innerText(), '2');
      groups++;
      await page.getByRole('button', { name: 'Revisar Pan de Pueblo', exact: true }).click();
      for (const name of checks) await page.locator('#' + name).selectOption(name === 'selfie_matches' ? 'no' : 'yes');
      await page.locator('#reason').fill('La selfie de muestra no permite verificar la identidad. Adjunta una imagen legible.');
      assert.match(await page.locator('#outcome strong').innerText(), /observada/);
      await page.locator('#save').click();
      await page.locator('#confirm').click();
      assert.match(await page.locator('#saved-decision').innerText(), /Observada/);
      assert.match(await page.locator('#saved-reason').innerText(), /Adjunta una imagen legible/);
      if (width === 1440) await page.screenshot({ path: path.join(captures, 'O04-observada.png'), fullPage: true });
      await page.locator('#done').click();
      assert.equal(await page.locator('#rows tr').count(), 1);
      groups++;
      await page.locator('#scenario').selectOption('forbidden');
      assert.equal(await page.locator('#table-wrap').isVisible(), false);
      assert.equal(await page.locator('#detail').isVisible(), false);
      assert.match(await page.locator('#queue-state-title').innerText(), /acceso de operador/);
      for (const state of ['loading', 'empty', 'error', 'offline']) {
        await page.locator('#scenario').selectOption(state);
        assert.equal(await page.locator('#table-wrap').isVisible(), false);
        assert.equal(await page.locator('#queue-state').isVisible(), true);
      }
      await page.locator('#retry').click();
      assert.equal(await page.locator('#rows tr').count(), 1);
      await page.locator('#reset').click();
      assert.equal(await page.locator('#rows tr').count(), 3);
      groups++;
      await page.close();
    }
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ groups, widths: [320, 768, 1440], errors, externalRequests: 0 }));
  } finally { await browser.close(); }
})().catch((error) => { console.error(error); process.exitCode = 1; });
