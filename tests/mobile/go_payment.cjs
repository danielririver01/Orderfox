/* C10 GO: contrato de pago, validación de respuestas y flujo sin red real. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const ts = require('../../mobile/node_modules/typescript');
const root = path.resolve(__dirname, '../..');

function load(relative, dependencies) {
  const filename = path.join(root, relative);
  const result = ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const loaded = new Module(filename, module);
  loaded.filename = filename;
  loaded.require = name => {
    assert(Object.hasOwn(dependencies, name), `Unexpected dependency ${name}`);
    return dependencies[name];
  };
  loaded._compile(result.outputText, filename);
  return loaded.exports;
}

process.env.EXPO_PUBLIC_API_URL = 'https://api.example.test';
const base = load('mobile/packages/api-client/src/index.ts', {});
const paymentApiModule = load('mobile/apps/clientes/lib/payment-api.ts', { '@velzia/api-client': base });
const flowModule = load('mobile/apps/clientes/lib/payment-flow.ts', {
  '@velzia/api-client': base, './payment-api': paymentApiModule,
});
const { ApiError } = base;
const { paymentApi, paymentResponse, checkoutUrl } = paymentApiModule;
const { createPaymentFlow, phaseFor } = flowModule;

const attempt = 'a'.repeat(32);
const expires = new Date(Date.now() + 3_600_000).toISOString();
const prefId = '2584907869-abc_DEF';
const checkout = `https://sandbox.mercadopago.com.co/checkout/v1/redirect?pref_id=${prefId}`;
const ready = () => ({
  status: 'ready', environment: 'sandbox', attempt_id: attempt, expires_at: expires,
  checkout_url: checkout, preference_id: prefId,
});
const processing = () => ({ status: 'processing', environment: 'sandbox', attempt_id: attempt, expires_at: expires });
const statusOnly = () => ({ status: 'payment_recorded', environment: 'sandbox', payment_status: 'approved' });
const deferred = () => { let resolve, reject; const promise = new Promise((res, rej) => { resolve = res; reject = rej; }); return { promise, resolve, reject }; };
const key = 'K'.repeat(20);

const originalFetch = global.fetch;
const calls = [];
let answer = ready();
global.fetch = async (url, options) => {
  calls.push({ url: String(url), options });
  return new Response(JSON.stringify({ success: true, data: answer }), {
    status: 200, headers: { 'Content-Type': 'application/json' },
  });
};

(async () => {
  base.configureApiAccessToken(async () => 'synthetic-go-jwt');

  /* Transporte real del api-client. */
  assert.deepEqual(await paymentApi.begin(7, key), paymentResponse(ready()));
  let call = calls.at(-1);
  assert(call.url.endsWith('/api/v1/marketplace/orders/7/payment-preference'));
  assert.equal(call.options.method, 'POST');
  assert.equal(call.options.cache, 'no-store');
  assert.equal(call.options.headers.get('Idempotency-Key'), key);
  assert.equal(call.options.headers.get('Content-Type'), 'application/json');
  assert.equal(call.options.headers.get('Authorization'), 'Bearer synthetic-go-jwt');
  assert.equal(call.options.body, '{}');

  answer = statusOnly();
  assert.deepEqual(await paymentApi.status(7), statusOnly());
  call = calls.at(-1);
  assert(call.url.endsWith('/api/v1/marketplace/orders/7/payment-preference'));
  assert.equal(call.options.method, undefined);
  assert.equal(call.options.body, undefined);

  /* Validación estricta antes de mostrar u abrir nada. */
  assert.equal(paymentResponse(ready()).checkout_url, checkout);
  assert(Object.isFrozen(paymentResponse(ready())));
  for (const broken of [
    { ...ready(), environment: 'production' },
    { ...ready(), status: 'approved' },
    { ...ready(), attempt_id: 'not-an-attempt' },
    { ...ready(), expires_at: 'mañana' },
    { ...ready(), access_token: 'private' },
    { ...ready(), preference_id: undefined },
    { ...ready(), preference_id: 'other-pref' },
    { ...ready(), checkout_url: checkout.replace('sandbox.mercadopago.com.co', 'evil.example.test') },
    { ...ready(), checkout_url: checkout.replace('https:', 'http:') },
    { ...ready(), checkout_url: checkout + '#fragment' },
    { ...ready(), checkout_url: 'https://user:pass@sandbox.mercadopago.com.co/checkout?pref_id=' + prefId },
    { status: 'ready', environment: 'sandbox' },
    { status: 'payment_recorded', environment: 'sandbox', payment_status: 'APPROVED' },
  ]) {
    assert.throws(() => paymentResponse(broken), /Mercado Pago/);
  }
  assert.equal(checkoutUrl(checkout, prefId), new URL(checkout).href);

  /* Traducción de estados. */
  assert.equal(phaseFor(ready(), false), 'ready');
  assert.equal(phaseFor(ready(), true), 'pending');
  assert.equal(phaseFor({ status: 'processing', environment: 'sandbox' }, false), 'pending');
  assert.equal(phaseFor({ status: 'uncertain', environment: 'sandbox' }, false), 'uncertain');
  assert.equal(phaseFor({ status: 'blocked', environment: 'sandbox' }, false), 'uncertain');
  assert.equal(phaseFor({ status: 'failed', environment: 'sandbox' }, false), 'failure');
  assert.equal(phaseFor({ status: 'expired', environment: 'sandbox' }, false), 'ready');
  assert.equal(phaseFor({ status: 'not_started', environment: 'sandbox' }, false), 'ready');
  assert.equal(phaseFor({ status: 'payment_recorded', environment: 'sandbox' }, false), 'confirmed');

  const make = (overrides = {}) => {
    const log = { begin: [], status: 0, opened: [] };
    const api = {
      begin: async (orderId, idempotencyKey) => {
        log.begin.push({ orderId, key: idempotencyKey });
        if (overrides.begin) return overrides.begin(log.begin.length, idempotencyKey);
        return ready();
      },
      status: async () => {
        log.status += 1;
        if (overrides.status) return overrides.status(log.status);
        return processing();
      },
    };
    const flow = createPaymentFlow({
      orderId: 7, api,
      openBrowser: async url => {
        log.opened.push(url);
        if (overrides.openBrowser) return overrides.openBrowser(url);
        return undefined;
      },
      newKey: overrides.newKey ?? (() => key),
    });
    return { flow, log };
  };

  /* Carga inicial: no crea preferencias; consulta y queda listo. */
  {
    const { flow, log } = make({ status: () => ready() });
    await flow.load();
    assert.equal(log.status, 1);
    assert.equal(log.begin.length, 0);
    assert.equal(flow.snapshot().phase, 'ready');
    assert.equal(flow.snapshot().opened, false);
  }

  /* Un toque abre una sola preferencia y, al volver, el servidor manda. */
  {
    const { flow, log } = make({ status: () => ready() });
    await flow.load();
    await Promise.all([flow.pay(), flow.pay()]);
    assert.equal(log.begin.length, 1);
    assert.equal(log.opened.length, 1);
    assert.equal(log.opened[0], checkout);
    assert.equal(log.status, 2); // carga inicial + retorno del navegador
    assert.equal(flow.snapshot().phase, 'pending');
    assert.equal(flow.snapshot().opened, true);
    await flow.pay();
    assert.equal(log.begin.length, 1);
  }

  /* Incierto y bloqueado jamás reintentan solos. */
  for (const status of ['uncertain', 'blocked']) {
    const { flow, log } = make({ status: () => ({ status, environment: 'sandbox', attempt_id: attempt, expires_at: expires }) });
    await flow.load();
    assert.equal(flow.snapshot().phase, 'uncertain');
    await flow.pay();
    await flow.retry();
    assert.equal(log.begin.length, 0);
    assert.equal(log.opened.length, 0);
  }

  /* Fallo declarado: el reintento usa una clave nueva. */
  {
    const keys = ['A'.repeat(20), 'B'.repeat(20)];
    let attemptNo = 0;
    const { flow, log } = make({
      status: () => ready(),
      newKey: () => keys[attemptNo++],
      begin: no => (no === 1
        ? { status: 'failed', environment: 'sandbox', attempt_id: attempt, expires_at: expires }
        : ready()),
    });
    await flow.load();
    // El flujo arranca en ready al consultar; se paga y falla.
    await flow.pay();
    assert.equal(flow.snapshot().phase, 'failure');
    assert.equal(log.begin.length, 1);
    await flow.retry();
    assert.equal(log.begin.length, 2);
    assert.notEqual(log.begin[0].key, log.begin[1].key);
    assert.equal(flow.snapshot().phase, 'pending');
  }

  /* Conflicto del servidor: incierto, sin reintento ciego. */
  {
    const { flow, log } = make({
      status: () => ready(),
      begin: () => { throw new ApiError('conflicto', 409, 'MP_PREFERENCE_CONFLICT'); },
    });
    await flow.load();
    await flow.pay();
    assert.equal(flow.snapshot().phase, 'uncertain');
    assert.equal(flow.snapshot().opened, true);
    assert.match(flow.snapshot().message ?? '', /intento de pago en curso/i);
    await flow.pay();
    await flow.retry();
    assert.equal(log.begin.length, 1);
    assert.equal(log.opened.length, 0);
  }

  /* Error de red al crear la preferencia: no se afirma que no hubo cobro. */
  {
    const { flow, log } = make({ status: () => ready(), begin: () => { throw new Error('sin red'); } });
    await flow.load();
    await flow.pay();
    assert.equal(flow.snapshot().phase, 'uncertain');
    await flow.retry();
    assert.equal(log.begin.length, 1);
  }

  /* Pedido ajeno o inexistente: no disponible, sin checkout. */
  {
    const { flow } = make({ status: () => { throw new ApiError('no', 404); } });
    await flow.load();
    assert.equal(flow.snapshot().phase, 'unavailable');
    assert.equal(flow.snapshot().preference, null);
  }

  /* Caída del servicio: error con reintento explícito que sí recupera. */
  {
    let reads = 0;
    const { flow } = make({
      status: () => {
        reads += 1;
        if (reads === 1) throw new ApiError('caído', 503);
        return ready();
      },
    });
    await flow.load();
    assert.equal(flow.snapshot().phase, 'error');
    await flow.load();
    assert.equal(flow.snapshot().phase, 'ready');
  }

  /* Consultar sin red conserva el estado y no inventa un fallo del cobro. */
  {
    let reads = 0;
    const { flow } = make({
      status: () => {
        reads += 1;
        if (reads === 1) return { status: 'uncertain', environment: 'sandbox', attempt_id: attempt, expires_at: expires };
        throw new ApiError('sin red', 503);
      },
    });
    await flow.load();
    await flow.consult();
    assert.equal(flow.snapshot().phase, 'uncertain');
    assert.match(flow.snapshot().message ?? '', /no pudimos consultar/i);
  }

  /* Si el navegador no abre, el mismo enlace queda reutilizable. */
  {
    let opens = 0;
    const { flow, log } = make({
      status: () => ready(),
      openBrowser: () => { opens += 1; throw new Error('no browser'); },
    });
    await flow.load();
    await flow.pay();
    assert.equal(opens, 1);
    assert.equal(flow.snapshot().phase, 'ready');
    assert.match(flow.snapshot().message ?? '', /no pudimos abrir/i);
    await flow.pay();
    assert.equal(log.begin.length, 2);
    assert.equal(log.begin[0].key, log.begin[1].key);
  }

  /* AppState durante la apertura: una sola consulta al volver. */
  {
    const browser = deferred();
    const { flow, log } = make({ status: () => ready(), openBrowser: () => browser.promise });
    await flow.load();
    const paying = flow.pay();
    await Promise.resolve();
    const first = flow.resume();
    const second = flow.resume();
    browser.resolve();
    await Promise.all([paying, first, second]);
    assert.equal(log.status, 2); // carga inicial + retorno del navegador
    assert.equal(flow.snapshot().phase, 'pending');
  }

  /* Descartar la pantalla impide abrir o consultar después. */
  {
    const browser = deferred();
    const { flow, log } = make({ status: () => ready(), openBrowser: () => browser.promise });
    await flow.load();
    const paying = flow.pay();
    await Promise.resolve();
    flow.dispose();
    browser.resolve();
    await paying;
    assert.equal(log.status, 1);
    assert.equal(log.opened.length, 1);
  }

  assert.equal(JSON.stringify(flowModule.initialPaymentState).includes('access_token'), false);
  console.log('GO C10: transporte, validación de checkout, single-flight, estados inciertos y reintento declarado aprobados.');
})().catch(error => { console.error(error); process.exitCode = 1; })
  .finally(() => { global.fetch = originalFetch; base.configureApiAccessToken(null); });
