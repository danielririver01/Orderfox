/* Prueba Android real: abrir previamente GO en Inicio en el emulador existente.
 * Requiere Expo Go + Metro QA + go_address_server aislado, sin credenciales reales. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const out = path.resolve(process.env.GO_VISUAL_ARTIFACTS || '.pytest_cache/go-addresses-20261203');
fs.mkdirSync(out, { recursive: true });
const api = 'http://127.0.0.1:5999';
const python = path.resolve('.venv/Scripts/python.exe');
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const adb = (...args) => execFileSync('adb', ['-e', ...args], { encoding: 'utf8', timeout: 20000 });
const state = async () => {
  const response = await fetch(api + '/__test__/state');
  assert(response.ok, 'Estado de QA HTTP ' + response.status);
  return response.json();
};
const parse = "import xml.etree.ElementTree as E,json,sys; print(json.dumps([n.attrib for n in E.parse(sys.argv[1]).iter('node')],ensure_ascii=True))";
function tree() {
  const result = adb('shell', 'uiautomator', 'dump', '/sdcard/velzia-go-native-qa.xml');
  assert(result.includes('dumped'), 'Android no devolvió una jerarquía nueva');
  const file = path.join(out, 'native-ui.xml');
  adb('pull', '/sdcard/velzia-go-native-qa.xml', file);
  return JSON.parse(execFileSync(python, ['-c', parse, file], { encoding: 'utf8' }));
}
async function until(check) {
  let last;
  for (let i = 0; i < 18; i++) {
    try { const result = await check(); if (result) return result; } catch (error) { last = error; }
    await pause(500);
  }
  throw last || new Error('No llegó el estado nativo esperado');
}
function bounds(node) { return node.bounds.match(/\d+/g).map(Number); }
async function find(label, prefix = false) {
  return until(() => tree().find(n => prefix ? n['content-desc']?.startsWith(label) : n['content-desc'] === label));
}
async function click(label, prefix = false) {
  const box = bounds(await find(label, prefix));
  assert(box[2] > box[0] && box[3] > box[1], 'Control no visible: ' + label);
  // Expo Go superpone su botón Tools sobre la mitad derecha del carrusel.
  const y = label.startsWith('Ver tienda:') ? box[1] + Math.min(120, (box[3] - box[1]) / 2) : (box[1] + box[3]) / 2;
  adb('shell', 'input', 'tap', String(Math.round((box[0] + box[2]) / 2)), String(Math.round(y)));
}
function capture(name) {
  adb('shell', 'screencap', '-p', '/sdcard/velzia-go-native-qa.png');
  adb('pull', '/sdcard/velzia-go-native-qa.png', path.join(out, name));
}

async function main() {
  assert.equal((await state()).testing, true);
  const sync = await (await fetch(api + '/api/auth/mobile-sync', { method: 'POST',
    headers: { 'Content-Type': 'application/json' }, body: '{}' })).json();
  const headers = { Authorization: 'Bearer ' + sync.data.access_token, 'Content-Type': 'application/json' };
  const previous = (await state()).addresses.find(row => row.label === 'NativeQA');
  const response = await fetch(api + '/api/v1/marketplace/cart/addresses' + (previous ? '/' + previous.id : ''), {
    method: previous ? 'PATCH' : 'POST', headers, body: JSON.stringify({
      label: 'NativeQA', address: 'Direccion nativa de prueba', lat: 6.259, lng: -75.57,
    }),
  });
  assert(response.ok, await response.text());
  await click('Elegir dirección de entrega', true);
  await click('NativeQA,', true);
  await click('Ver tienda: Comercio sintético');
  await click('Agregar');
  await click('Ver carrito,', true);
  const before = await until(async () => {
    const value = await state();
    const address = value.addresses.find(row => row.label === 'NativeQA');
    return value.quotes.at(-1)?.delivery.address_id === address.id && value;
  });
  capture('12-native-cart-before-pin-change.png');
  await click('Dirección de entrega,', true);
  await click('Editar NativeQA');
  const map = bounds(await until(() => tree().find(n => n['resource-id'] === 'delivery-pin-map')));
  assert(await find('Google Map'));
  await find('Punto de entrega');
  const x = map[0] + 140, y = map[1] + 140;
  adb('shell', 'input', 'tap', String(x), String(y));
  await pause(1000);
  capture('13-native-pin-adjusted.png');
  await click('Usar esta dirección');
  const target = before.addresses.find(row => row.label === 'NativeQA');
  const after = await until(async () => {
    const value = await state();
    const address = value.addresses.find(row => row.id === target.id);
    return address.location !== target.location && value.quotes.length > before.quotes.length && value;
  });
  assert.equal(after.quotes.at(-1).delivery.address_id, target.id);
  assert.equal(after.orders, before.orders);
  const saved = after.addresses.find(row => row.id === target.id);
  assert.equal(saved.address, target.address);
  await until(() => {
    const nodes = tree();
    return nodes.some(n => n.text === 'Total a pagar')
      && !nodes.some(n => /Pendiente|Calculando domicilio/.test(n.text ?? ''))
      && nodes.some(n => n['content-desc'] === 'Continuar con el pedido' && n.enabled === 'true');
  });
  capture('14-native-cart-requoted.png');
  const result = { passed: 5, checks: ['native merchant discovery and add to existing cart',
    'real Google Map and explicit tap selection', 'adjusted pin persisted under the same address ID',
    'existing cart re-quoted after changing pin', 'no orders created; address text preserved'],
    before: target, after: saved, quotes_before: before.quotes.length, quotes_after: after.quotes.length };
  fs.writeFileSync(path.join(out, 'native-contracts.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
