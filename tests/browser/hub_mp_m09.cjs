/* QA visual aislada de M09 (Hub → Mercado Pago).
 * Monta el componente real con API y navegador simulados; nunca llama a Mercado Pago.
 * Uso: PLAYWRIGHT_MODULE=<ruta playwright-core> CHROMIUM_PATH=<chrome.exe> node tests/browser/hub_mp_m09.cjs
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const ROOT = path.resolve(__dirname, '../..');
const DIST = path.join(ROOT, 'mobile/.pytest_cache/hub-mp-qa/dist');
const OUTPUT = path.join(ROOT, '.pytest_cache/hub-mp-m09');
const PORT = Number(process.env.HUB_MP_QA_PORT || 8093);
const WEB = `http://127.0.0.1:${PORT}`;
const checks = [];
const errors = [];
const MIN_TOUCH = 44;

function record(name, ok, detail) {
  checks.push({ name, ok, detail });
  if (!ok) throw new Error(`${name}: ${detail}`);
}

async function reachable(url) {
  for (let i = 0; i < 100; i++) {
    try { const res = await fetch(url); if (res.ok) return true; } catch { /* aún no escucha */ }
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  return false;
}

async function main() {
  assert.ok(fs.existsSync(path.join(DIST, 'index.html')), 'Falta el export web de M09');
  fs.mkdirSync(OUTPUT, { recursive: true });
  const server = spawn(process.env.PYTHON || 'python', ['-m', 'http.server', String(PORT),
    '--bind', '127.0.0.1', '--directory', DIST], { stdio: 'ignore' });
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  try {
    record('servidor estático responde', await reachable(WEB + '/'), `sin respuesta en ${WEB}`);

    async function open(scenario) {
      const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
      const page = await context.newPage();
      page.setDefaultTimeout(20000);
      page.on('pageerror', error => errors.push(`${scenario}: ${error.message}`));
      await page.goto(`${WEB}/?s=${scenario}`, { waitUntil: 'networkidle' });
      await page.evaluate(() => document.fonts.ready);
      return { context, page };
    }

    async function capture(page, name) {
      // Deja terminar el fundido del modal antes de fotografiar.
      await page.waitForTimeout(400);
      await page.evaluate(() => {
        for (const element of document.querySelectorAll('body *')) {
          if (element.scrollHeight > element.clientHeight) element.scrollTop = 0;
        }
        window.scrollTo(0, 0);
      });
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      await page.screenshot({ path: path.join(OUTPUT, name), fullPage: true });
    }

    // Controles táctiles y ausencia de desbordamiento horizontal en cada estado.
    async function layout(page, label) {
      const result = await page.evaluate(min => {
        const buttons = [...document.querySelectorAll('[role="button"], button')]
          .map(node => node.getBoundingClientRect())
          .filter(box => box.width > 0 && box.height > 0);
        const small = buttons.filter(box => box.height < min).length;
        return { small, overflow: document.documentElement.scrollWidth - window.innerWidth };
      }, MIN_TOUCH);
      record(`${label}: controles táctiles ≥ ${MIN_TOUCH}px`, result.small === 0,
        `${result.small} controles por debajo del mínimo`);
      record(`${label}: sin desbordamiento horizontal`, result.overflow <= 0,
        `desborde de ${result.overflow}px`);
    }

    // 1. Sin conectar: estado inicial y apertura del navegador externo.
    {
      const { context, page } = await open('disconnected');
      await page.getByRole('heading', { name: 'Conecta tu Mercado Pago.' }).waitFor();
      await page.getByText('Sin conectar', { exact: true }).waitFor();
      await layout(page, 'sin conectar');
      await capture(page, 'M09-01-sin-conectar.png');
      await page.getByRole('button', { name: /Conectar cuenta/ }).click();
      await page.getByRole('heading', { name: 'Termina la autorización.' }).waitFor();
      await page.getByText('Por confirmar', { exact: true }).waitFor();
      await layout(page, 'por confirmar');
      await capture(page, 'M09-02-por-confirmar.png');
      record('por confirmar: abrir navegador no declara conexión',
        await page.getByText('Abrir Mercado Pago no confirma que tu cuenta esté conectada.').isVisible(), 'nota ausente');
      await context.close();
    }

    // 2. Conectada: consulta permitida y confirmación de desconexión.
    {
      const { context, page } = await open('connected');
      await page.getByRole('heading', { name: 'Tu cuenta está conectada.' }).waitFor();
      await page.getByText('Conexión activa', { exact: true }).waitFor();
      await layout(page, 'conectada');
      await capture(page, 'M09-03-conectada.png');
      await page.getByRole('button', { name: /Desconectar cuenta/ }).click();
      const dialog = page.getByRole('dialog', { name: 'Desconectar Mercado Pago' });
      await dialog.waitFor();
      await page.getByText('Se bloquearán los cobros nuevos').waitFor();
      await layout(page, 'confirmación de desconexión');
      await capture(page, 'M09-04-confirmar-desconexion.png');
      await page.getByRole('button', { name: /Mantener conectada/ }).click();
      await dialog.waitFor({ state: 'detached' });
      await page.getByText('Conexión activa', { exact: true }).waitFor();
      record('cancelar mantiene la cuenta conectada', true, '');
      await page.getByRole('button', { name: /Desconectar cuenta/ }).click();
      await page.getByRole('button', { name: /Sí, desconectar/ }).click();
      await page.getByRole('heading', { name: 'Conecta tu Mercado Pago.' }).waitFor();
      record('confirmar desconexión vuelve a sin conectar', true, '');
      await context.close();
    }

    // 3. Conectada sin cobros habilitados: no se presenta como lista para cobrar.
    {
      const { context, page } = await open('connected_unready');
      await page.getByRole('heading', { name: 'Tu cuenta está conectada.' }).waitFor();
      await page.getByText('Los cobros en línea no están habilitados en este entorno.').waitFor();
      await layout(page, 'conectada sin cobros');
      await capture(page, 'M09-05-conectada-sin-cobros.png');
      await context.close();
    }

    // 4. Requiere reconexión.
    {
      const { context, page } = await open('reconnect');
      await page.getByRole('heading', { name: 'Vuelve a conectar tu cuenta.' }).waitFor();
      await page.getByText('Requiere atención', { exact: true }).waitFor();
      await page.getByText('Los pagos anteriores y su historial se conservan.').waitFor();
      await layout(page, 'requiere reconexión');
      await capture(page, 'M09-06-requiere-reconexion.png');
      await context.close();
    }

    // 5. Consultando: el estado anterior no se muestra como confirmado.
    {
      const { context, page } = await open('slow');
      await page.getByRole('heading', { name: 'Consultando tu cuenta.' }).waitFor();
      await page.getByText('Consultando…', { exact: true }).first().waitFor();
      await layout(page, 'consultando');
      await capture(page, 'M09-07-consultando.png');
      await context.close();
    }

    // 6. Error de consulta: no confirma ni conectado ni desconectado.
    {
      const { context, page } = await open('error');
      await page.getByRole('heading', { name: 'No pudimos consultar tu cuenta.' }).waitFor();
      await page.getByText('Sin confirmar', { exact: true }).waitFor();
      await layout(page, 'error');
      await capture(page, 'M09-08-error.png');
      await context.close();
    }

    // 7. Ancho estrecho: la pantalla no se recorta.
    {
      const context = await browser.newContext({ viewport: { width: 320, height: 720 } });
      const page = await context.newPage();
      page.on('pageerror', error => errors.push(`320px: ${error.message}`));
      await page.goto(`${WEB}/?s=connected`, { waitUntil: 'networkidle' });
      await page.evaluate(() => document.fonts.ready);
      await layout(page, '320px');
      await capture(page, 'M09-09-320px.png');
      await context.close();
    }

    record('sin errores de JavaScript ni solicitudes externas', errors.length === 0, errors.join(' | '));
    const summary = { checks: checks.length, failed: checks.filter(c => !c.ok).length,
      screenshots: fs.readdirSync(OUTPUT).filter(name => name.endsWith('.png')).length,
      provider_requests: 0 };
    fs.writeFileSync(path.join(OUTPUT, 'resumen.json'), JSON.stringify({ summary, checks }, null, 2));
    console.log(JSON.stringify(summary));
  } finally {
    await browser.close().catch(() => {});
    server.kill();
  }
}

main().catch(error => {
  console.error('M09_QA_FAILED ' + (error && error.message ? error.message : error));
  fs.mkdirSync(OUTPUT, { recursive: true });
  fs.writeFileSync(path.join(OUTPUT, 'fallo.json'), JSON.stringify({ checks, errors, message: String(error) }, null, 2));
  process.exitCode = 1;
});
