const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = 'http://127.0.0.1:5099';
const output = path.resolve('.pytest_cache/control-exceptions');
const state = async () => (await fetch(base + '/__test__/state')).json();
(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1040 } });
  const page = await context.newPage(), errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.setDefaultTimeout(15000);
  try {
    assert.equal((await state()).testing, true);
    assert.equal((await state()).pending, 3);
    assert.equal((await state()).open_cases, 2);
    assert.equal((await page.goto(base + '/api/v1/marketplace/operator/control')).status(), 401);
    await page.goto(base + '/__test__/control-login');
    await page.locator('.exception-card').nth(1).waitFor();
    assert.equal(await page.locator('.exception-card').count(), 2);
    assert.equal(await page.getByText('Pendiente sin excepción · muestra', { exact: true }).count(), 0);
    assert.equal(await page.locator('meta[name="control-api-token"]').count(), 0);
    assert.equal(await page.evaluate(() => localStorage.length), 0);
    await page.evaluate(() => document.fonts.ready);
    for (const width of [320, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: 1040 });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      const card = page.locator('.exception-card').first();
      for (const name of ['Aprobar Café del Parque · muestra', 'Rechazar Café del Parque · muestra']) {
        const button = card.getByRole('button', { name, exact: true });
        assert(await button.isVisible());
        assert((await button.boundingBox()).height >= 44);
      }
      await page.screenshot({ path: path.join(output, `tarjetas-${width}.png`), fullPage: true });
    }
    await page.getByRole('searchbox').fill('CAFE');
    assert.equal(await page.locator('.exception-card').count(), 1);
    await page.getByRole('button', { name: 'Ver detalles de Café del Parque · muestra', exact: true }).click();
    assert(await page.locator('#detail').getByText('El nombre del responsable no coincide con el documento.', { exact: true }).isVisible());
    assert(await page.getByText('Selfie e identidad: favorable', { exact: true }).isVisible());
    assert.equal(await page.locator('#confirmations input').count(), 2);
    assert(await page.getByRole('button', { name: 'Aprobar comercio', exact: true }).isDisabled());
    await page.getByRole('button', { name: 'Documento de identidad', exact: true }).click();
    await page.locator('#document-viewer').waitFor({ state: 'visible' });
    assert((await page.locator('#document-viewer').getAttribute('src')).startsWith('blob:'));
    await page.getByRole('button', { name: 'Cerrar documento', exact: true }).click();
    assert.equal(await page.locator('#document-viewer').getAttribute('src'), null);
    assert.equal(await page.locator('#download-document').getAttribute('href'), null);
    await page.locator('#reason').fill(' ');
    await page.getByRole('button', { name: 'Rechazar solicitud', exact: true }).click();
    assert.equal(await page.locator('#confirmation').isVisible(), false);
    assert.equal((await state()).open_cases, 2);
    await page.locator('#reason').fill('No se acreditó la representación de la cuenta. Caso sintético.');
    await page.screenshot({ path: path.join(output, 'detalle.png'), fullPage: true });
    await page.getByRole('button', { name: 'Rechazar solicitud', exact: true }).click();
    assert(await page.getByRole('button', { name: 'Sí, rechazar solicitud', exact: true }).isVisible());
    await page.getByRole('button', { name: 'Seguir revisando', exact: true }).click();
    assert.equal((await state()).open_cases, 2);
    await page.getByRole('button', { name: 'Rechazar solicitud', exact: true }).click();
    await page.getByRole('button', { name: 'Sí, rechazar solicitud', exact: true }).click();
    await page.getByText('Decisión guardada. Solicitud rechazada con motivo.', { exact: true }).waitFor();
    assert.equal((await state()).open_cases, 1);
    assert.equal((await state()).cases[0].decision, 'reject');
    assert.deepEqual((await state()).published, []);
    await page.getByRole('searchbox').fill('');
    await page.getByRole('button', { name: 'Aprobar Tienda La Esquina · muestra', exact: true }).click();
    assert.equal(await page.locator('#confirmations input').count(), 1);
    assert(await page.locator('#approve').isDisabled());
    await page.locator('#confirmations input').check();
    await page.locator('#reason').fill('La segunda cuenta corresponde al mismo responsable. Caso sintético.');
    await page.getByRole('button', { name: 'Aprobar comercio', exact: true }).click();
    // La respuesta se pierde después de que el servidor confirma la transacción.
    assert((await fetch(base + '/api/__test__/lose-next-resolution', { method: 'POST' })).ok);
    await page.getByRole('button', { name: 'Sí, aprobar comercio', exact: true }).click();
    await page.getByText('No pudimos confirmar si se guardó la decisión. Vuelve a la lista y consulta su estado antes de repetirla.', { exact: true }).waitFor();
    assert(await page.locator('#approve').isDisabled()); assert(await page.locator('#reject').isDisabled());
    assert.equal((await state()).open_cases, 0);
    assert.deepEqual((await state()).published, ['Tienda La Esquina · muestra']);
    await page.getByRole('button', { name: '← Volver a excepciones', exact: true }).click();
    await page.getByText('Sin excepciones por resolver.', { exact: true }).waitFor();
    assert.equal((await state()).pending, 1); // Todavía hay una solicitud sin verificar; no es una excepción.
    await page.screenshot({ path: path.join(output, 'sin-excepciones.png'), fullPage: true });
    await page.route('**/operator/exceptions', route => route.fulfill({ status: 503, json: { success: false, message: 'Servicio de prueba no disponible' } }));
    await page.getByRole('button', { name: 'Volver a consultar', exact: true }).click();
    await page.getByText('No pudimos cargar las excepciones', { exact: true }).waitFor();
    assert.equal(await page.getByText('Sin excepciones por resolver.', { exact: true }).count(), 0);
    await page.screenshot({ path: path.join(output, 'error-consulta.png'), fullPage: true });
    await page.unroute('**/operator/exceptions');
    await page.route('**/operator/exceptions', route => route.fulfill({ status: 401, json: { success: false } }));
    await page.getByRole('button', { name: 'Volver a consultar', exact: true }).click();
    await page.getByText('Tu sesión ha vencido. Recarga Control para continuar.', { exact: true }).waitFor();
    assert.equal(await page.getByText('Sin excepciones por resolver.', { exact: true }).count(), 0);
    assert.deepEqual(errors, []);
    fs.writeFileSync(path.join(output, 'resultado.json'), JSON.stringify({ isolated_api: true, pending: 3, exceptions: 2,
      responsive: [320, 390, 768, 1024, 1440], rejection_persisted: true, uncertain_approval_reconciled: true,
      errors, real_provider: false }, null, 2));
    console.log('Control con API aislada: solo excepciones, tarjetas, documentos, rechazo, aprobación incierta sin reenvío, auditoría y responsive aprobados.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
