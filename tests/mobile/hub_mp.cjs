/* Connect Hub: transporte real del api-client y navegador simulado, sin red. */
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
const apiModule = load('mobile/apps/comercios/lib/hub-mp-api.ts', { '@velzia/api-client': base });
const { hubMPApi } = apiModule;
const { createHubMPFlow } = load('mobile/apps/comercios/lib/hub-mp-flow.ts', { './hub-mp-api': apiModule, '@velzia/api-client': base });
const disconnected = () => ({ status: 'disconnected', connected: false, ready_for_sandbox_payments: false, environment: 'sandbox', expires_at: null });
const connected = () => ({ status: 'connected', connected: true, ready_for_sandbox_payments: true, environment: 'sandbox', expires_at: new Date(Date.now() + 3_600_000).toISOString() });
const launch = () => ({ browser_url: 'https://api.example.test/api/v1/marketplace/merchant/mp/browser?ticket=' + 'a'.repeat(43), expires_at: new Date(Date.now() + 600_000).toISOString() });
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return { promise, resolve }; };
const originalFetch = global.fetch;
const calls = [];
let responseData = disconnected();
global.fetch = async (url, options) => {
  calls.push({ url, options });
  return new Response(JSON.stringify({ success: true, data: responseData }), { status: 200, headers: { 'Content-Type': 'application/json' } });
};

(async () => {
  base.configureApiAccessToken(async () => 'synthetic-hub-jwt');
  assert.deepEqual(await hubMPApi.status(), disconnected());
  assert.equal(calls.at(-1).options.headers.get('Authorization'), 'Bearer synthetic-hub-jwt');
  assert.equal(calls.at(-1).options.cache, 'no-store');
  responseData = launch();
  assert.deepEqual(await hubMPApi.authorize(), responseData);
  assert.equal(calls.at(-1).options.method, 'POST');
  assert.equal(calls.at(-1).options.body, undefined);
  responseData = disconnected();
  await hubMPApi.disconnect();
  assert.equal(calls.at(-1).options.method, 'DELETE');
  responseData = connected();
  await hubMPApi.refresh();
  assert(calls.at(-1).url.endsWith('/merchant/mp/refresh'));
  assert.equal(calls.at(-1).options.method, 'POST');

  for (const changes of [{ environment: 'production' }, { status: 'unknown' }, { connected: 'true' }, { status: 'disconnected' }, { ready_for_sandbox_payments: 'true' }, { expires_at: 'not-a-date' }, { access_token: 'synthetic-private-value' }]) {
    responseData = { ...connected(), ...changes };
    await assert.rejects(hubMPApi.status(), /respuesta de Mercado Pago/i);
  }
  for (const url of [
    'https://evil.example.test/api/v1/marketplace/merchant/mp/browser?ticket=' + 'a'.repeat(43),
    'https://api.example.test@evil.example.test/api/v1/marketplace/merchant/mp/browser?ticket=' + 'a'.repeat(43),
    'https://api.example.test/api/v1/marketplace/merchant/mp/callback?code=synthetic',
    'https://api.example.test/api/v1/marketplace/merchant/mp/browser?ticket=' + 'a'.repeat(43) + '&code=synthetic',
    'https://api.example.test/api/v1/marketplace/merchant/mp/browser?ticket=' + 'a'.repeat(43) + '#fragment',
    'http://api.example.test/api/v1/marketplace/merchant/mp/browser?ticket=' + 'a'.repeat(43),
    'https://api.example.test/api/v1/marketplace/merchant/mp/browser?ticket=short',
  ]) {
    responseData = { ...launch(), browser_url: url };
    await assert.rejects(hubMPApi.authorize(), /respuesta de Mercado Pago/i);
  }

  const pending = deferred(); let launches = 0, starts = 0, statusReads = 0;
  const flow = createHubMPFlow({
    api: { authorize: async () => { starts++; return pending.promise; }, status: async () => { statusReads++; return connected(); }, disconnect: async () => disconnected(), refresh: async () => connected() },
    openBrowser: async () => { launches++; return { type: 'success', url: 'velzia://?connected=true&code=not-trusted' }; },
  });
  const first = flow.connect(), duplicate = flow.connect();
  assert.equal(starts, 1);
  pending.resolve(launch());
  await Promise.all([first, duplicate]);
  assert.equal(launches, 1);
  assert.equal(flow.snapshot().phase, 'waiting');
  assert.equal(flow.snapshot().connection, null);
  assert.equal(statusReads, 0);
  await flow.resume();
  assert.equal(statusReads, 1);
  assert.equal(flow.snapshot().connection.status, 'connected');
  assert(!JSON.stringify(flow.snapshot()).includes('ticket='));
  assert(!JSON.stringify(flow.snapshot()).includes('code='));

  let disconnects = 0;
  const actionFlow = createHubMPFlow({ api: { status: async () => connected(), authorize: async () => launch(), refresh: async () => connected(), disconnect: async () => { disconnects++; return disconnected(); } }, openBrowser: async () => {} });
  await actionFlow.disconnect(false);
  assert.equal(disconnects, 0);
  await actionFlow.disconnect(true);
  assert.equal(disconnects, 1);
  assert.equal(actionFlow.snapshot().connection.status, 'disconnected');

  const late = deferred(); let lateBrowser = 0;
  const oldSession = createHubMPFlow({ api: { authorize: () => late.promise, status: async () => connected(), refresh: async () => connected(), disconnect: async () => disconnected() }, openBrowser: async () => { lateBrowser++; } });
  const oldRequest = oldSession.connect();
  oldSession.dispose();
  late.resolve(launch()); await oldRequest;
  assert.equal(lateBrowser, 0);
  assert.equal(oldSession.snapshot().phase, 'disposed');

  let errorStarts = 0;
  const uncertain = createHubMPFlow({ api: { authorize: async () => { errorStarts++; return launch(); }, status: async () => disconnected(), refresh: async () => connected(), disconnect: async () => disconnected() }, openBrowser: async () => { throw new Error('private://?ticket=sensitive&access_token=private'); } });
  await uncertain.connect();
  assert.equal(uncertain.snapshot().phase, 'error');
  assert.equal(uncertain.snapshot().uncertain, true);
  assert(!JSON.stringify(uncertain.snapshot()).includes('private'));
  await uncertain.resume();
  assert.equal(errorStarts, 1);
  assert.equal(uncertain.snapshot().connection.status, 'disconnected');

  const browserClosing = deferred(); let queuedReads = 0;
  const returning = createHubMPFlow({ api: { authorize: async () => launch(), status: async () => { queuedReads++; return connected(); }, refresh: async () => connected(), disconnect: async () => disconnected() }, openBrowser: () => browserClosing.promise });
  const opening = returning.connect();
  await Promise.resolve();
  const resumeOne = returning.resume(), resumeTwo = returning.resume();
  browserClosing.resolve();
  await Promise.all([opening, resumeOne, resumeTwo]);
  assert.equal(queuedReads, 1);
  assert.equal(returning.snapshot().connection.status, 'connected');
  console.log('Hub MP: transporte JWT, validacion de respuestas/enlaces, single-flight, retorno y descarte de sesion aprobados.');
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => { global.fetch = originalFetch; base.configureApiAccessToken(null); });
