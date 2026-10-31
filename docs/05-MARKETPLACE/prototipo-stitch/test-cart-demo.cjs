const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = fs.readFileSync(__dirname + '/cart-demo.js', 'utf8');
let value = null;
const storage = { getItem: () => value, setItem: (_key, item) => { value = item; } };
const scope = { window: {}, sessionStorage: storage };
vm.runInNewContext(code, scope);
const cart = scope.window.VelziaMockCart;
assert.equal(cart.total(), 0);
value = JSON.stringify(['shoyu', 'gyoza']); // carrito previo a la personalización
assert.equal(cart.total(), 19400);
assert.equal(cart.add('tonkotsu'), true);
assert.equal(cart.total(), 33600);
const options = { size: 'grande', extras: ['egg', 'oil', 'bamboo'], spice: 'medio', notes: 'Sin cebollino' };
assert.equal(cart.ramenPrice(options), 18300);
assert.equal(cart.addRamen(options, 2), true);
assert.equal(cart.total(), 70200);
assert.equal(cart.getIds().length, 5);
assert.equal(cart.items().length, 4); // el Shoyu antiguo y el personalizado no se mezclan
const stored = value;
assert.equal(cart.addRamen({ ...options, extras: ['egg', 'oil', 'bamboo', 'chashu'] }, 1), false);
assert.equal(cart.addRamen({ ...options, size: 'inventado' }, 1), false);
assert.equal(cart.addRamen(options, 0), false);
assert.equal(cart.addRamen(options, 100), false);
assert.equal(value, stored);
cart.clear();
assert.equal(cart.total(), 0);
console.log('Carrito simulado: compatibilidad, opciones y totales OK');
