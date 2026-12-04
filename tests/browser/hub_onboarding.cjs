/* Pantallas reales + API Flask/SQLite aislada. Solo Clerk y correo son sintéticos. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const api = 'http://127.0.0.1:5100', web = 'http://localhost:8091';
const output = path.resolve('.pytest_cache/hub-onboarding');
const file = path.join(output, 'documento-sintetico.png');
const checks = [], errors = [];
const state = async () => (await fetch(api + '/__test__/state')).json();
const reset = async () => { assert((await fetch(api + '/api/__test__/reset', { method: 'POST' })).ok); };
async function until(test) {
  for (let i = 0; i < 80; i++) { const value = await test(); if (value) return value; await new Promise(resolve => setTimeout(resolve, 100)); }
  throw new Error('No llegó el estado esperado del servidor sintético');
}

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  async function open(options = {}) {
    const context = await browser.newContext({ viewport: { width: options.width || 390, height: 844 }, acceptDownloads: true });
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on('pageerror', error => errors.push(error.message));
    if (options.categoryEmpty) await page.route('**/api/v1/marketplace/categories', route => route.fulfill({
      json: { success: true, data: [] }, headers: { 'Access-Control-Allow-Origin': web },
    }));
    if (options.profileError) await page.route('**/merchant/profile', route => route.fulfill({
      status: 503, json: { success: false, message: 'Fallo sintético de consulta' }, headers: { 'Access-Control-Allow-Origin': web },
    }));
    await page.addInitScript(value => { window.__HUB_QA__ = value; }, options);
    await page.goto(web, { timeout: 180000, waitUntil: 'domcontentloaded' });
    await page.getByRole('button', { name: 'Activar marketplace', exact: true }).waitFor({ timeout: 180000 });
    await page.getByRole('button', { name: 'Activar marketplace', exact: true }).click();
    return { context, page };
  }
  async function capture(page, name) {
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => {
      for (const element of document.querySelectorAll('body *')) {
        if (element.scrollHeight > element.clientHeight) element.scrollTop = 0;
      }
      window.scrollTo(0, 0);
    });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    await page.getByText('velzia', { exact: true }).scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(output, name), fullPage: true });
  }
  async function business(page) {
    await page.getByLabel('Dirección del comercio', { exact: true }).waitFor();
    await page.getByRole('button', { name: 'Guardar y continuar', exact: true }).click();
    assert(await page.getByRole('alert').isVisible());
    await page.getByLabel('Dirección del comercio', { exact: true }).fill('Calle sintética 10 # 2-30');
    await page.getByLabel('Latitud del comercio', { exact: true }).fill('5.422');
    await page.getByLabel('Longitud del comercio', { exact: true }).fill('-75.702');
    await page.getByRole('checkbox', { name: 'Café', exact: true }).click();
    await page.getByRole('checkbox', { name: 'Lunes', exact: true }).click();
    await capture(page, 'M02-negocio.png');
    await page.getByRole('button', { name: 'Guardar y continuar', exact: true }).click();
    await page.getByLabel('Nombre legal', { exact: true }).waitFor();
    await until(async () => (await page.getByText('velzia', { exact: true }).boundingBox())?.y >= 0);
  }
  async function attach(page, label, value = file) {
    const [chooser] = await Promise.all([page.waitForEvent('filechooser'), page.getByRole('button', { name: label, exact: true }).click()]);
    await chooser.setFiles(value);
  }
  async function documents(page) {
    await page.getByLabel('Nombre legal', { exact: true }).fill('Persona de prueba Hub');
    await page.getByLabel('Identificación', { exact: true }).fill('QA-12345');
    assert.equal(await page.getByRole('button', { name: 'Adjuntar RUT', exact: true }).count(), 0);
    assert.equal(await page.getByRole('button', { name: /Adjuntar Cuenta bancaria/ }).count(), 0);
    await attach(page, 'Adjuntar Documento de identidad');
    await attach(page, 'Adjuntar Tu selfie');
    await until(() => page.getByRole('button', { name: 'Guardar documentos y leer acuerdo', exact: true }).isEnabled());
  }
  async function accept(page) {
    assert(await page.getByRole('button', { name: 'Aceptar acuerdo y enviar solicitud', exact: true }).isDisabled());
    assert.equal(await page.getByLabel('Código de aceptación', { exact: true }).count(), 0);
    await page.getByRole('checkbox', { name: 'He leído el acuerdo y acepto sus condiciones', exact: true }).click();
    await page.getByRole('button', { name: 'Aceptar acuerdo y enviar solicitud', exact: true }).click();
    await page.getByRole('heading', { name: 'Tu solicitud está recibida.', exact: true }).waitFor();
  }
  async function review(id, favorable) {
    const s = await state();
    const response = await fetch(`${api}/api/v1/marketplace/operator/dossiers/${id}/review`, {
      method: 'POST', headers: { Authorization: 'Bearer ' + s.operator_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ checks: { identity_matches: favorable, selfie_matches: true, documents_valid: true }, reason: favorable ? 'Excepción sintética resuelta favorablemente' : 'Documento sintético por corregir' }),
    });
    assert.equal(response.status, 200, await response.text());
  }
  try {
    assert.equal((await state()).testing, true);
    await reset();
    const { page, context } = await open();
    await business(page);
    checks.push('Perfil obligatorio con coordenadas/categoría/horario persistido sin activar comercio');
    await attach(page, 'Adjuntar Tu selfie', { name: 'invalid.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-QA-invalid-selfie') });
    await page.getByText('La selfie debe ser JPG o PNG', { exact: true }).waitFor();
    assert.equal((await state()).dossiers.length, 0);
    checks.push('Selfie PDF rechazada antes de enviar datos');
    await documents(page);
    await capture(page, 'M03-documentos.png');
    // El servidor guarda el multipart real y simula perder la respuesta después.
    assert((await fetch(api + '/api/__test__/lose-next-upload', { method: 'POST' })).ok);
    await page.getByRole('button', { name: 'Guardar documentos y leer acuerdo', exact: true }).click();
    await page.getByRole('heading', { name: /Tu acuerdo/ }).waitFor();
    assert.equal((await state()).dossiers.length, 1);
    assert.deepEqual((await state()).dossiers[0].documents.sort(), ['identity', 'selfie']);
    checks.push('Respuesta perdida al subir recupera borrador único sin RUT ni certificado bancario');
    await page.reload();
    await page.getByRole('button', { name: 'Activar marketplace', exact: true }).click();
    await page.getByText('ACUERDO SINTÉTICO DE PRUEBAS v1.0', { exact: false }).waitFor();
    await capture(page, 'M04-acuerdo.png');
    checks.push('Recarga reanuda borrador y texto exacto del acuerdo guardado');
    await accept(page);
    let data = await state();
    assert.equal(data.dossiers[0].accepted, true); assert.equal(data.stores[0].published, false);
    assert.equal(data.mail.length, 0);
    assert.equal(data.dossiers[0].snapshot.acceptance.method, 'authenticated_session');
    checks.push('Consentimiento explícito desde sesión autenticada sin segundo código ni correo; evidencia sellada sin publicar');
    await capture(page, 'M05-pendiente.png');
    const downloadEvent = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Descargar mi constancia', exact: true }).click();
    const download = await downloadEvent;
    assert.equal(fs.readFileSync(await download.path()).subarray(0, 5).toString(), '%PDF-');
    checks.push('Constancia PDF privada descargada desde el backend real de prueba');
    const firstSnapshot = JSON.stringify(data.dossiers[0].snapshot);
    await review(data.dossiers[0].id, false);
    await page.getByRole('button', { name: 'Consultar estado actualizado', exact: true }).click();
    await page.getByText('Documento sintético por corregir', { exact: true }).waitFor();
    await capture(page, 'M05-observado.png');
    await page.getByRole('button', { name: 'Corregir y reenviar', exact: true }).click();
    await page.getByLabel('Dirección del comercio', { exact: true }).fill('Dirección corregida sintética');
    await page.getByRole('button', { name: 'Guardar y continuar', exact: true }).click();
    await documents(page);
    await page.getByRole('button', { name: 'Guardar documentos y leer acuerdo', exact: true }).click();
    await page.getByRole('heading', { name: /Tu acuerdo/ }).waitFor();
    await accept(page);
    data = await state(); assert.equal(data.dossiers.length, 2);
    assert.equal(JSON.stringify(data.dossiers[0].snapshot), firstSnapshot);
    await review(data.dossiers[1].id, true);
    await page.getByRole('button', { name: 'Consultar estado actualizado', exact: true }).click();
    await page.getByRole('heading', { name: 'Tu comercio ya está activo.', exact: true }).waitFor();
    assert.equal((await state()).stores[0].published, true);
    checks.push('Excepción observada muestra motivo; corrección crea nuevo expediente sin borrar evidencia histórica');
    checks.push('Resolución de excepción autorizada publica y Hub consulta estado persistido');
    for (const width of [320, 390, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      await page.screenshot({ path: path.join(output, `M05-aprobado-${width}.png`), fullPage: true });
    }
    checks.push('Estado responsive sin desbordamiento en tres anchos');
    await context.close();
    await reset();
    const fresh = await open({ newStore: true });
    await fresh.page.getByLabel('Nombre del comercio', { exact: true }).fill('Nuevo comercio sin suscripción');
    await fresh.page.getByLabel('Teléfono del comercio', { exact: true }).fill('3001234567');
    await fresh.page.getByRole('button', { name: 'Crear mi comercio', exact: true }).click();
    await fresh.page.getByLabel('Dirección del comercio', { exact: true }).waitFor();
    assert.equal((await state()).stores.length, 2);
    await fresh.context.close();
    checks.push('Cuenta nueva crea comercio solo marketplace y entra al formulario sin contratar web');
    const signedOut = await open({ signedOut: true });
    await signedOut.page.getByLabel('Correo de tu cuenta', { exact: true }).waitFor();
    assert.equal(await signedOut.page.getByLabel('Dirección del comercio', { exact: true }).count(), 0);
    await signedOut.context.close();
    checks.push('Cuenta sin sesión no ve ni envía datos privados del comercio');
    await reset();
    const empty = await open({ categoryEmpty: true });
    await empty.page.getByText('No hay categorías disponibles para el registro.', { exact: true }).waitFor();
    assert(await empty.page.getByRole('button', { name: 'Guardar y continuar', exact: true }).isDisabled());
    await capture(empty.page, 'M02-categorias-vacias.png');
    await empty.context.close();
    checks.push('Categorías vacías se distinguen de carga y bloquean un perfil incompleto');
    const unavailable = await open({ profileError: true });
    await unavailable.page.getByRole('button', { name: 'Reintentar consulta', exact: true }).waitFor();
    assert.equal(await unavailable.page.getByRole('button', { name: 'Guardar y continuar', exact: true }).count(), 0);
    await capture(unavailable.page, 'error-consulta.png');
    await unavailable.context.close();
    checks.push('Consulta fallida no se presenta como solicitud vacía ni permite enviarla');
    await reset();
    assert((await fetch(api + '/api/__test__/contract', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ available: false }) })).ok);
    const noContract = await open();
    await business(noContract.page);
    await noContract.page.getByText('El contrato definitivo todavía no está publicado.', { exact: false }).waitFor();
    assert(await noContract.page.getByRole('button', { name: 'Guardar documentos y leer acuerdo', exact: true }).isDisabled());
    assert.equal((await state()).dossiers.length, 0);
    await capture(noContract.page, 'M03-sin-acuerdo.png');
    await noContract.context.close();
    checks.push('Contrato no publicado impide crear expediente y nunca muestra aceptación jurídica falsa');
    assert.deepEqual(errors, []);
    fs.writeFileSync(path.join(output, 'resultado.json'), JSON.stringify({ checks, errors }, null, 2));
    console.log(`${checks.length} grupos aprobados; Clerk/correo sintéticos, resto del flujo real aislado.`);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
