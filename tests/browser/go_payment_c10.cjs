/* C10 GO: captura real de Expo web con identidad y API sintéticas, sin backend. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const base = 'http://127.0.0.1:8087';
const api = 'http://127.0.0.1:5999';
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-payment-c10');
fs.mkdirSync(out, { recursive: true });

const attempt = 'a'.repeat(32);
const expires = new Date(Date.now() + 3_600_000).toISOString();
const order = {
  id: 1, order_number: 'ORD-1042', store_id: 2, store_name: 'Demo Burger',
  status: 'pending', total: 40700, created_at: new Date().toISOString(),
  items: [{ name: 'Demo Burger', quantity: 1, image_url: null }],
};
const statuses = {
  ready: { status: 'ready', environment: 'sandbox', attempt_id: attempt, expires_at: expires },
  pending: { status: 'processing', environment: 'sandbox', attempt_id: attempt, expires_at: expires },
  confirmed: { status: 'payment_recorded', environment: 'sandbox', payment_status: 'approved' },
  failure: { status: 'failed', environment: 'sandbox', attempt_id: attempt, expires_at: expires },
  uncertain: { status: 'blocked', environment: 'sandbox', attempt_id: attempt, expires_at: expires, reason_code: 'PREFERENCE_REVIEW_REQUIRED' },
};
const titles = {
  ready: 'Paga tu pedido.', pending: 'Tu pago está en revisión.', confirmed: 'Pago confirmado.',
  failure: 'El pago no se completó.', uncertain: 'No pudimos confirmar tu pago.',
  unavailable: 'Este pedido ya no está disponible.', error: 'No pudimos cargar el pago.',
  loading: 'Preparando tu pago…', opening: 'Abriendo Mercado Pago…',
};
const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
  'Access-Control-Allow-Headers': 'Authorization,Content-Type,Idempotency-Key,Accept',
};
const json = (route, data, status = 200) => route.fulfill({
  status, headers: { ...cors, 'Content-Type': 'application/json' }, body: JSON.stringify(data),
});
const envelope = (route, data, status = 200) => json(route, { success: status < 400, ...(status < 400 ? { data } : { error_code: 'SYNTHETIC' }) }, status);

async function main() {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
  });
  const failures = [];
  let heldPost = null;

  async function open(mode) {
    const context = await browser.newContext({
      viewport: { width: 390, height: 844 }, locale: 'es-CO', reducedMotion: 'reduce', hasTouch: true,
    });
    const page = await context.newPage();
    page.setDefaultTimeout(30000);
    page.on('pageerror', error => failures.push(`${mode}: ${error.message}`));
    await page.route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.hostname === '127.0.0.1' && url.port === '8087') return route.continue();
      if (url.hostname !== '127.0.0.1' || url.port !== '5999') return route.abort();
      const method = route.request().method();
      if (method === 'OPTIONS') return route.fulfill({ status: 204, headers: cors });
      const p = url.pathname;
      if (p === '/api/auth/mobile-sync') return envelope(route, { access_token: 'synthetic-go', refresh_token: 'synthetic-refresh' });
      if (p.endsWith('/app-version')) return envelope(route, {
        app: 'clientes', min_version: '1.0.0', latest_version: '1.0.0', installed_version: '1.0.0',
        update_required: false, update_available: false, store_url: null,
      });
      if (p === '/api/v1/marketplace/orders') return envelope(route, { orders: [], next_cursor: null });
      if (p === '/api/v1/marketplace/orders/1') return envelope(route, order);
      if (p === '/api/v1/marketplace/orders/1/payment-preference') {
        if (method === 'POST') {
          if (mode === 'opening') { heldPost = route; return; }
          return envelope(route, statuses.ready);
        }
        if (mode === 'loading') { await new Promise(resolve => setTimeout(resolve, 4000)); return envelope(route, statuses.ready); }
        if (mode === 'unavailable') return envelope(route, null, 404);
        if (mode === 'error') return envelope(route, null, 503);
        return envelope(route, statuses[mode] ?? statuses.ready);
      }
      return envelope(route, null, 404);
    });
    return { page, context };
  }

  try {
    for (const mode of ['ready', 'pending', 'confirmed', 'failure', 'uncertain', 'unavailable', 'error', 'loading']) {
      const { page, context } = await open(mode);
      await page.goto(`${base}/pago/1`, { waitUntil: 'domcontentloaded', timeout: 120000 });
      await page.getByRole('heading', { name: titles[mode], exact: true }).waitFor();
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(out, `c10-${mode}.png`) });
      await context.close();
    }

    const { page, context } = await open('opening');
    await page.goto(`${base}/pago/1`, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.getByRole('heading', { name: titles.ready, exact: true }).waitFor();
    await page.getByRole('button', { name: 'Pagar con Mercado Pago' }).click();
    await page.getByRole('heading', { name: titles.opening, exact: true }).waitFor();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(out, 'c10-opening.png') });
    if (heldPost) await heldPost.abort();
    await context.close();

    if (failures.length) {
      console.error(failures.join('\n'));
      process.exitCode = 1;
      return;
    }
    console.log(`C10 capturado en ${out}: 9 estados, sin errores de página.`);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
