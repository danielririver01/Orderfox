/* Solo datos de muestra para esta propuesta. No indican comercios o cobertura reales. */
'use strict';
for (const shop of shops) {
  shop.img = '../prototipo/' + shop.img;
  for (const item of shop.menu) item.img = '../prototipo/' + item.img;
}
for (const category of categories) category.img = '../prototipo/' + category.img;
const tileNames = { Comida: 'comida', Mercado: 'mercado', Farmacia: 'farmacia', Tiendas: 'tiendas' };
for (const category of categories) category.tile = `assets/${tileNames[category.name]}.jpg`;
categories.push(
  { name: 'Panadería', subtitle: 'Pan y productos de horno', img: '../prototipo/assets/tienda.jpg', tile: 'assets/panaderia.jpg', filters: ['Todos', 'Panadería'] },
  { name: 'Bebidas', subtitle: 'Bebidas para compartir', img: '../prototipo/assets/tienda.jpg', tile: 'assets/bebidas.jpg', filters: ['Todos', 'Bebidas'] },
  { name: 'Mascotas', subtitle: 'Para tus compañeros', img: '../prototipo/assets/tienda.jpg', tile: 'assets/mascotas.jpg', filters: ['Todos', 'Mascotas'] },
);
shops.push(
  { id: 'horno', name: 'El Horno de la Plaza', kind: 'Panadería', category: 'Panadería', img: '../prototipo/assets/tienda.jpg', rating: null, reviews: null, time: '25–35 min', minutes: 25, fee: 5300, description: 'Pan de ejemplo para compartir.', badge: 'Nuevo', menu: [
    { id: 'pan-casa', name: 'Pan de la casa', type: 'Panadería', description: 'Una selección de pan de ejemplo.', price: 8500, img: 'assets/panaderia.jpg' },
  ]},
  { id: 'bebidas', name: 'La Estación de Bebidas', kind: 'Bebidas', category: 'Bebidas', img: '../prototipo/assets/tienda.jpg', rating: null, reviews: null, time: '25–35 min', minutes: 25, fee: 5300, description: 'Bebidas de ejemplo para la maqueta.', badge: 'Nuevo', menu: [
    { id: 'jugo', name: 'Jugo de naranja', type: 'Bebidas', description: 'Botella de jugo de ejemplo.', price: 6500, img: 'assets/bebidas.jpg' },
  ]},
  { id: 'huellas', name: 'Huellas del Pueblo', kind: 'Mascotas', category: 'Mascotas', img: '../prototipo/assets/tienda.jpg', rating: null, reviews: null, time: '30–40 min', minutes: 30, fee: 5800, description: 'Productos de ejemplo para mascotas.', badge: 'Nuevo', menu: [
    { id: 'mascota-comida', name: 'Alimento para mascotas', type: 'Mascotas', description: 'Bolsa de alimento de ejemplo.', price: 22000, img: 'assets/mascotas.jpg' },
  ]},
);
// Orden visual fijo para mostrar variedad en esta maqueta, no una regla de ranking.
const demoOrder = ['mesa', 'plaza', 'brasa', 'botica', 'esquina', 'horno', 'bebidas', 'huellas', 'patio'];
shops.sort((a, b) => demoOrder.indexOf(a.id) - demoOrder.indexOf(b.id));
