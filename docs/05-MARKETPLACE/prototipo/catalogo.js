/* Catálogo ficticio exclusivamente para explorar el diseño del marketplace. */
'use strict';
const categories = [
  { name: 'Comida', subtitle: 'Restaurantes y antojos', img: 'assets/burger.jpg', icon: 'restaurant', filters: ['Todos', 'Comida casera', 'Hamburguesas'] },
  { name: 'Mercado', subtitle: 'Frutas y despensa', img: 'assets/mercado.jpg', icon: 'shopping_basket', filters: ['Todos', 'Frutas y verduras', 'Despensa'] },
  { name: 'Farmacia', subtitle: 'Cuidado personal', img: 'assets/farmacia.jpg', icon: 'health_and_safety', filters: ['Todos', 'Cuidado personal'] },
  { name: 'Tiendas', subtitle: 'Lo cotidiano, cerca', img: 'assets/tienda.jpg', icon: 'storefront', filters: ['Todos', 'Café y bebidas', 'Despensa'] },
];
const shops = [
  { id: 'mesa', name: 'La Mesa del Parque', kind: 'Comida casera', category: 'Comida', img: 'assets/mesa-riosucio.jpg', rating: '4.8', reviews: '48', time: '25–35 min', minutes: 25, fee: 5300, description: 'Sabores de casa, hechos con cariño.', badge: 'Comida casera', menu: [
    { id: 'almuerzo', name: 'Almuerzo de la casa', type: 'Comida casera', description: 'Pollo a la plancha, arroz, arepa, aguacate y ensalada.', price: 18500, img: 'assets/mesa-riosucio.jpg', choice: { title: 'Elige tu acompañante', values: ['Arroz blanco', 'Ensalada adicional'] }, extra: { name: 'Aguacate extra', price: 2500 } },
    { id: 'bowl', name: 'Bowl de pollo y maduro', type: 'Comida casera', description: 'Pollo asado, arroz, maduro y ensalada fresca.', price: 21000, img: 'assets/bowl.jpg' },
  ]},
  { id: 'brasa', name: 'La Esquina Burger', kind: 'Hamburguesas', category: 'Comida', img: 'assets/burger.jpg', rating: null, reviews: null, time: '30–40 min', minutes: 30, fee: 6100, description: 'Hamburguesas artesanales para disfrutar.', badge: 'Nuevo', menu: [
    { id: 'burger', name: 'Hamburguesa de la casa', type: 'Hamburguesas', description: 'Carne a la parrilla, queso, vegetales y papas.', price: 24500, img: 'assets/burger.jpg', choice: { title: 'Elige tu acompañante', values: ['Papas a la francesa', 'Ensalada fresca'] }, extra: { name: 'Queso extra', price: 2000 } },
  ]},
  { id: 'patio', name: 'El Patio', kind: 'Comida casera', category: 'Comida', img: 'assets/bowl.jpg', rating: '4.7', reviews: '32', time: '30–45 min', minutes: 30, fee: 5300, description: 'Una buena pausa, con sabor de casa.', badge: 'Comida casera', menu: [
    { id: 'patio-bowl', name: 'Plato del patio', type: 'Comida casera', description: 'Pollo, arroz, maduro, aguacate y ensalada.', price: 19500, img: 'assets/bowl.jpg' },
  ]},
  { id: 'plaza', name: 'Mercado de la Plaza', kind: 'Frutas y despensa', category: 'Mercado', img: 'assets/mercado.jpg', rating: '4.9', reviews: '24', time: '35–45 min', minutes: 35, fee: 5500, description: 'Lo esencial para tu cocina en un solo lugar.', badge: 'Mercado', menu: [
    { id: 'canasta', name: 'Canasta de frutas y verduras', type: 'Frutas y verduras', description: 'Una selección de frutas y verduras de ejemplo.', price: 18000, img: 'assets/frutas.jpg' },
    { id: 'cafe-plaza', name: 'Café molido · 250 g', type: 'Despensa', description: 'Café molido para preparar en casa.', price: 16000, img: 'assets/cafe.jpg' },
  ]},
  { id: 'botica', name: 'Farmacia del Centro', kind: 'Cuidado personal', category: 'Farmacia', img: 'assets/farmacia.jpg', rating: null, reviews: null, time: '20–30 min', minutes: 20, fee: 5000, description: 'Productos cotidianos para tu cuidado personal.', badge: 'Nuevo', menu: [
    { id: 'jabon', name: 'Jabón de manos', type: 'Cuidado personal', description: 'Jabón de manos de ejemplo · 300 ml.', price: 12000, img: 'assets/cuidado.jpg' },
    { id: 'cuidado', name: 'Kit de cuidado diario', type: 'Cuidado personal', description: 'Artículos de cuidado personal de ejemplo.', price: 19500, img: 'assets/cuidado.jpg' },
  ]},
  { id: 'esquina', name: 'La Tienda de la Esquina', kind: 'Tienda de barrio', category: 'Tiendas', img: 'assets/tienda.jpg', rating: '4.6', reviews: '19', time: '20–35 min', minutes: 20, fee: 4800, description: 'Productos cotidianos de tu tienda de barrio.', badge: 'Tienda local', menu: [
    { id: 'cafe-esquina', name: 'Café de la casa · 250 g', type: 'Café y bebidas', description: 'Café de ejemplo para compartir.', price: 14500, img: 'assets/cafe.jpg' },
    { id: 'despensa-esquina', name: 'Canasta para la casa', type: 'Despensa', description: 'Una selección de productos cotidianos de ejemplo.', price: 20000, img: 'assets/frutas.jpg' },
  ]},
];
