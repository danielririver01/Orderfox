/* No lee .env: verifica compatibilidad del cargador y aislamiento de exportaciones. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { parseEnv } = require('node:util');
const source = fs.readFileSync(path.resolve('mobile/apps/clientes/app.config.js'), 'utf8');
function load(env) {
  let reads = 0;
  const context = { module: { exports: {} }, __dirname: path.resolve('mobile/apps/clientes'), process: { env },
    require(name) {
      if (name === 'node:fs') return { readFileSync() { reads++; return 'EXPO_PUBLIC_API_URL=http://synthetic.invalid\nEXPO_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_synthetic\nSECRET_SERVER_VALUE=must-not-copy'; } };
      if (name === 'node:path') return path;
      if (name === 'node:util') return { parseEnv };
      throw new Error('Importación inesperada: ' + name);
    } };
  vm.runInNewContext(source, context);
  const base = { name: 'GO test', plugins: ['expo-router'], android: { package: 'co.velzia.clientes' } };
  const result = JSON.parse(JSON.stringify(context.module.exports({ config: base })));
  assert.equal(result.android.package, base.android.package);
  assert.equal(result.name, base.name);
  assert.equal(result.plugins[0], 'expo-router');
  assert.equal(env.SECRET_SERVER_VALUE, undefined);
  return { result, reads };
}
const local = {};
assert.equal(load(local).reads, 1);
assert.equal(local.EXPO_PUBLIC_API_URL, 'http://synthetic.invalid');
assert.equal(local.EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY, 'pk_test_synthetic');
assert.equal(load({ EXPO_NO_DOTENV: '1' }).reads, 0);
const configured = load({ EXPO_NO_DOTENV: '1', EXPO_PUBLIC_GOOGLE_MAPS_ANDROID_API_KEY: 'synthetic-mobile-key' });
assert.equal(configured.reads, 0);
assert.deepEqual(configured.result.plugins[1], ['react-native-maps', { androidGoogleMapsApiKey: 'synthetic-mobile-key' }]);
assert.equal(load({ EXPO_PUBLIC_API_URL: 'http://synthetic.invalid', EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY: 'pk_test_synthetic' }).reads, 0);
console.log('PASS: public loader preserved, .env disabled for QA/export, map plugin conditional, config preserved');
