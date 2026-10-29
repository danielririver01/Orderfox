/* Maqueta independiente: todos los comercios, precios y acciones son ficticios.
   No conecta servicios, no autentica, no guarda datos y no procesa pagos. */
'use strict';

const shops = [
  { id: 'mesa', name: 'La Mesa del Parque', kind: 'Comida casera', category: 'Comida', img: 'assets/mesa-riosucio.jpg', rating: '4.8', reviews: '48', time: '25–35 min', minutes: 25, fee: 5300, description: 'Sabores de casa, hechos con cariño.', badge: 'Comida casera', menu: [
    { id: 'almuerzo', name: 'Almuerzo de la casa', description: 'Pollo a la plancha, arroz, arepa, aguacate y ensalada.', price: 18500, img: 'assets/mesa-riosucio.jpg', choice: { title: 'Elige tu acompañante', values: ['Arroz blanco', 'Ensalada adicional'] }, extra: { name: 'Aguacate extra', price: 2500 } },
    { id: 'bowl', name: 'Bowl de pollo y maduro', description: 'Pollo asado, arroz, maduro y ensalada fresca.', price: 21000, img: 'assets/bowl.jpg' },
  ]},
  { id: 'brasa', name: 'La Esquina Burger', kind: 'Hamburguesas', category: 'Hamburguesas', img: 'assets/burger.jpg', rating: null, reviews: null, time: '30–40 min', minutes: 30, fee: 6100, description: 'Hamburguesas artesanales para disfrutar.', badge: 'Nuevo', menu: [
    { id: 'burger', name: 'Hamburguesa de la casa', description: 'Carne a la parrilla, queso, vegetales y papas.', price: 24500, img: 'assets/burger.jpg', choice: { title: 'Elige tu acompañante', values: ['Papas a la francesa', 'Ensalada fresca'] }, extra: { name: 'Queso extra', price: 2000 } },
  ]},
  { id: 'patio', name: 'El Patio', kind: 'Comida casera', category: 'Comida', img: 'assets/bowl.jpg', rating: '4.7', reviews: '32', time: '30–45 min', minutes: 30, fee: 5300, description: 'Una buena pausa, con sabor de casa.', badge: 'Comida casera', menu: [
    { id: 'patio-bowl', name: 'Plato del patio', description: 'Pollo, arroz, maduro, aguacate y ensalada.', price: 19500, img: 'assets/bowl.jpg' },
  ]},
];
const categories = [
  { name: 'Todos', icon: 'apps' },
  { name: 'Comida', img: 'assets/bowl.jpg' },
  { name: 'Hamburguesas', img: 'assets/burger.jpg' },
  { name: 'Tiendas', icon: 'storefront' },
];
const state = { page: 'home', category: 'Todos', query: '', order: 'relevancia', store: null, cart: [], modal: null, quantity: 1, location: 'Centro, Riosucio', choice: '', extra: false, cartBack: 'home' };
const app = document.querySelector('#app');
const overlay = document.querySelector('#overlay-root');
const icon = (name) => `<span class="icon" aria-hidden="true">${name}</span>`;
const money = (amount) => '$' + new Intl.NumberFormat('es-CO').format(amount);
const escapeText = (value) => String(value).replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
const storeById = (id) => shops.find((shop) => shop.id === id);
const selectedStore = () => storeById(state.store);
const cartCount = () => state.cart.reduce((sum, item) => sum + item.quantity, 0);
const subtotal = () => state.cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
const cartStore = () => state.cart.length ? storeById(state.cart[0].storeId) : null;
const productUnitPrice = (product) => product.price + (state.extra && product.extra ? product.extra.price : 0);
const header = (title, back = 'home') => `<header class="view-header"><button class="icon-btn" data-action="go" data-page="${back}" aria-label="Volver">${icon('arrow_back')}</button><span class="view-title">${title}</span><span></span></header>`;

function navigation(active) {
  const tabs = [['home', 'home', 'Inicio'], ['search', 'search', 'Buscar'], ['orders', 'receipt_long', 'Pedidos'], ['profile', 'person', 'Cuenta']];
  return `<nav class="bottom-nav" aria-label="Navegación principal">${tabs.map(([page, glyph, label]) => `<button class="nav-button ${active === page ? 'active' : ''}" data-action="nav" data-page="${page}" ${active === page ? 'aria-current="page"' : ''}>${icon(glyph)}<span>${label}</span></button>`).join('')}</nav>`;
}
function globalCart() {
  return state.cart.length ? `<div class="global-cart"><button data-action="open-cart"><span class="cart-badge">${cartCount()}</span><span>Ver carrito <small>${escapeText(cartStore().name)}</small></span><strong>${money(subtotal())}</strong>${icon('arrow_forward')}</button></div>` : '';
}
function searchForm() {
  return `<form class="search-form" id="search-form" role="search">${icon('search')}<input name="q" value="${escapeText(state.query)}" aria-label="Buscar tiendas o productos" placeholder="¿Qué se te antoja hoy?" autocomplete="off"><button type="submit" aria-label="Buscar">${icon('arrow_forward')}</button></form>`;
}
function categoryBar() {
  return `<div class="categories" aria-label="Categorías">${categories.map((item) => `<button class="category ${state.category === item.name ? 'active' : ''}" data-action="category" data-category="${item.name}" aria-pressed="${state.category === item.name}"><span class="category-image">${item.img ? `<img src="${item.img}" alt="">` : icon(item.icon)}</span><span>${item.name}</span></button>`).join('')}</div>`;
}
function shopCard(shop) {
  return `<button class="shop-card" data-action="store" data-id="${shop.id}" aria-label="Ver ${escapeText(shop.name)}"><div class="shop-image"><img src="${shop.img}" alt=""><span class="shop-overlay"></span><span class="shop-pill ${shop.badge === 'Nuevo' ? 'new' : ''}">${shop.badge}</span></div><div class="shop-details"><div><div class="shop-title">${shop.name}</div><div class="shop-subtitle">${shop.kind} · Riosucio</div></div><div class="shop-rating">${shop.rating ? `<span class="star">★</span> ${shop.rating} <span style="color:#978c7a;font-weight:500">(${shop.reviews})</span>` : '<span style="color:#d9c592">Nuevo</span>'}</div></div><div class="shop-meta"><span>${icon('schedule')} ${shop.time}</span><span>${icon('delivery_dining')} Domicilio ${money(shop.fee)}</span></div></button>`;
}
function filteredShops() {
  const q = state.query.trim().toLocaleLowerCase('es');
  let result = shops.filter((shop) => (state.category === 'Todos' || shop.category === state.category) && (!q || `${shop.name} ${shop.kind} ${shop.menu.map((item) => `${item.name} ${item.description}`).join(' ')}`.toLocaleLowerCase('es').includes(q)));
  if (state.order === 'delivery') result = [...result].sort((a, b) => a.fee - b.fee);
  if (state.order === 'time') result = [...result].sort((a, b) => a.minutes - b.minutes);
  return result;
}
function home() {
  const results = filteredShops();
  const filtered = state.category !== 'Todos' || state.query;
  return `<div class="phone-scroll"><div class="phone-header"><div class="top-row"><div><div class="delivery-label">ENTREGAR EN</div><button class="location-button" data-action="location">${icon('location_on')} ${escapeText(state.location)} <span class="icon chevron" aria-hidden="true">keyboard_arrow_down</span></button></div><button class="avatar" data-action="nav" data-page="profile" aria-label="Abrir cuenta de ejemplo"><img src="assets/velzia-mark.svg" alt=""></button></div><p class="greeting">Hola, <b>vecino</b></p><h1 class="home-title">¿Qué se te antoja?</h1>${searchForm()}</div><div class="phone-content"><div class="section-head"><div><h2>Explora por categoría</h2><p>Para todos los antojos</p></div><button class="text-button" data-action="reset">Ver todo</button></div>${categoryBar()}<div class="section-head"><div><h2>${filtered ? 'Tus resultados' : 'Descubre comercios'}</h2><p>${filtered ? 'Tiendas de ejemplo para explorar' : 'Conoce lo que hay cerca de ti'}</p></div></div><div class="filters"><button class="chip ${state.order === 'relevancia' ? 'selected' : ''}" data-action="sort" data-order="relevancia">Para explorar</button><button class="chip ${state.order === 'delivery' ? 'selected' : ''}" data-action="sort" data-order="delivery">Menor domicilio</button><button class="chip ${state.order === 'time' ? 'selected' : ''}" data-action="sort" data-order="time">Más rápidos</button></div><div class="shop-list">${results.length ? results.map(shopCard).join('') : '<div class="empty-results">No hay resultados de ejemplo para esa búsqueda.<br>Prueba otra categoría o palabra.</div>'}</div><p class="mock-note">Comercios, calificaciones, tiempos y precios ficticios para revisar el diseño.</p></div></div>${globalCart()}${navigation('home')}`;
}
function storePage() {
  const shop = selectedStore();
  if (!shop) { state.page = 'home'; return home(); }
  return `${header('Tienda')}<div class="phone-scroll"><div class="store-cover"><img src="${shop.img}" alt=""></div><div class="store-content"><span class="hero-kicker">COMERCIO DE EJEMPLO</span><h1 class="store-title">${shop.name}</h1><div class="store-desc">${shop.description}</div><div class="store-data"><span>${icon('star')} ${shop.rating ? `${shop.rating} (${shop.reviews} reseñas)` : 'Nuevo'}</span><span>${icon('schedule')} ${shop.time}</span><span>${icon('delivery_dining')} ${money(shop.fee)}</span></div><div class="store-divider"></div><div class="section-head"><div><h2>Su menú</h2><p>Preparado para antojarte</p></div></div>${shop.menu.map((item) => `<button class="menu-row" data-action="product" data-id="${item.id}"><div><h4>${item.name}</h4><p>${item.description}</p><strong>${money(item.price)}</strong></div><div class="menu-img-wrap"><img class="menu-img" src="${item.img}" alt=""><span class="menu-add" aria-hidden="true">+</span></div></button>`).join('')}<p class="mock-note">Este menú y sus precios son de ejemplo.</p></div></div>${state.cart.length ? `<div class="cart-sticky"><button class="primary" data-action="go" data-page="cart"><span>${cartCount()}</span> Ver mi carrito <span>${money(subtotal())}</span></button></div>` : ''}`;
}
function cartPage() {
  const shop = cartStore();
  if (!shop) return `${header('Mi carrito')}<div class="phone-scroll"><div class="empty-view"><div><div class="empty-icon">${icon('shopping_bag')}</div><h2>Tu carrito está vacío</h2><p>Explora los comercios de ejemplo y agrega algo que se te antoje.</p><button class="secondary" data-action="go" data-page="home">Explorar comercios</button></div></div></div>`;
  return `${header('Mi carrito', state.cartBack)}<div class="phone-scroll"><div class="store-content"><h1 class="cart-heading">Tu pedido</h1><p class="cart-sub">Una tienda por pedido, todo claro desde el principio.</p><div class="cart-shop"><img src="${shop.img}" alt=""><div><strong>${shop.name}</strong><small>Comercio de ejemplo</small></div></div>${state.cart.map((item) => `<div class="cart-line"><div><strong>${item.name}</strong><small>${item.details ? escapeText(item.details) + ' · ' : ''}${money(item.price)} c/u</small></div><div class="stepper"><button data-action="cart-minus" data-id="${item.key}" aria-label="Quitar una unidad de ${item.name}">−</button><span>${item.quantity}</span><button data-action="cart-plus" data-id="${item.key}" aria-label="Agregar una unidad de ${item.name}">+</button></div></div>`).join('')}<div class="summary"><div class="summary-row"><span>Productos</span><span>${money(subtotal())}</span></div><div class="summary-row"><span>Domicilio de ejemplo</span><span>${money(shop.fee)}</span></div><div class="summary-row total"><span>Total de ejemplo</span><span>${money(subtotal() + shop.fee)}</span></div></div><p class="mock-note">Esto es una maqueta. No se enviará ningún pedido ni se hará un cobro.</p></div></div><div class="cart-sticky"><button class="primary" data-action="go" data-page="checkout">Continuar al resumen ${icon('arrow_forward')}</button></div>`;
}
function checkoutPage() {
  const shop = cartStore();
  if (!shop) { state.page = 'cart'; return cartPage(); }
  return `${header('Resumen', 'cart')}<div class="phone-scroll"><div class="store-content"><h1 class="cart-heading">Antes de continuar</h1><p class="cart-sub">Revisa tu pedido de ejemplo. Aquí no se hará ningún pago.</p><div class="section-head"><div><h2>Entregar en</h2></div><button class="text-button" data-action="location">Cambiar</button></div><div class="location-card">${escapeText(state.location)}<small>Dirección ficticia para esta maqueta</small></div><div class="section-head"><div><h2>Tu pedido</h2><p>${shop.name}</p></div><button class="text-button" data-action="go" data-page="cart">Editar</button></div>${state.cart.map((item) => `<div class="summary-row"><span>${item.quantity} × ${item.name}${item.details ? `<small class="line-detail">${escapeText(item.details)}</small>` : ''}</span><span>${money(item.price * item.quantity)}</span></div>`).join('')}<div class="summary"><div class="summary-row"><span>Productos</span><span>${money(subtotal())}</span></div><div class="summary-row"><span>Domicilio de ejemplo</span><span>${money(shop.fee)}</span></div><div class="summary-row total"><span>Total de ejemplo</span><span>${money(subtotal() + shop.fee)}</span></div></div><p class="mock-note">La confirmación siguiente es solo una demostración visual. No hay pago, comercio ni entrega real.</p></div></div><div class="cart-sticky"><button class="primary" data-action="simulate">Simular confirmación</button></div>`;
}
function confirmation() {
  return `${header('Pedido de ejemplo')}<div class="phone-scroll"><div class="empty-view"><div><div class="empty-icon">${icon('check_circle')}</div><h2>¡Así se vería!</h2><p>Esta es una confirmación de ejemplo. No se envió ningún pedido ni se realizó un pago.</p><button class="primary" data-action="finish">Volver a explorar</button></div></div></div>`;
}
function emptyPage(page) {
  const isOrders = page === 'orders';
  return `${header(isOrders ? 'Mis pedidos' : 'Mi cuenta')}<div class="phone-scroll"><div class="empty-view"><div><div class="empty-icon">${icon(isOrders ? 'receipt_long' : 'person')}</div><h2>${isOrders ? 'Tus pedidos estarán aquí' : 'Tu espacio en Velzia'}</h2><p>${isOrders ? 'Esta vista es una muestra. Todavía no hay pedidos reales.' : 'Esta es una vista de ejemplo; no se ha iniciado sesión ni creado una cuenta.'}</p><button class="secondary" data-action="go" data-page="home">Volver al inicio</button></div></div></div>${globalCart()}${navigation(page)}`;
}
function renderModal() {
  if (!state.modal) { overlay.innerHTML = ''; return; }
  if (state.modal === 'location') {
    overlay.innerHTML = `<div class="dialog-backdrop" data-action="backdrop"><section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="dialog-handle"></div><div class="dialog-top"><div><span class="hero-kicker">SOLO PARA LA MAQUETA</span><h2 id="dialog-title">¿Dónde recibirías?</h2></div><button class="close" data-action="close" aria-label="Cerrar">${icon('close')}</button></div><p>Escribe una dirección ficticia. No usamos tu ubicación ni verificamos cobertura.</p><form id="location-form"><label class="address-label" for="demo-address">Dirección de ejemplo</label><input class="address-input" id="demo-address" name="address" value="${escapeText(state.location)}" maxlength="80" required><p>Los tiempos y domicilios siguen siendo ejemplos, no una cotización.</p><button class="primary" type="submit">Guardar dirección de ejemplo</button></form></section></div>`;
    return;
  }
  const shop = selectedStore();
  const item = shop && shop.menu.find((product) => product.id === state.modal);
  if (!item) { state.modal = null; overlay.innerHTML = ''; return; }
  const options = item.choice ? `<fieldset class="option-group"><legend>${item.choice.title} <span>Obligatorio</span></legend><p>Selecciona una opción</p>${item.choice.values.map((value) => `<label class="option-row"><span>${value}</span><input type="radio" name="choice" value="${value}" ${state.choice === value ? 'checked' : ''}></label>`).join('')}</fieldset>` : '';
  const extra = item.extra ? `<fieldset class="option-group"><legend>Un extra para ti <span>Opcional</span></legend><label class="option-row"><span>${item.extra.name} <small>+ ${money(item.extra.price)}</small></span><input type="checkbox" name="extra" ${state.extra ? 'checked' : ''}></label></fieldset>` : '';
  overlay.innerHTML = `<div class="dialog-backdrop" data-action="backdrop"><section class="dialog product-dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="dialog-handle"></div><div class="dialog-top"><div><span class="hero-kicker">DE ${shop.name.toUpperCase()}</span><h2 id="dialog-title">${item.name}</h2></div><button class="close" data-action="close" aria-label="Cerrar">${icon('close')}</button></div><p>${item.description}</p><strong class="product-base">${money(item.price)}</strong>${options}${extra}<div class="dialog-quantity"><strong>Cantidad</strong><div class="stepper"><button data-action="modal-minus" aria-label="Disminuir cantidad">−</button><span>${state.quantity}</span><button data-action="modal-plus" aria-label="Aumentar cantidad">+</button></div></div><button class="primary" data-action="add-product" data-id="${item.id}" ${item.choice && !state.choice ? 'disabled' : ''}>${item.choice && !state.choice ? 'Elige una opción para continuar' : `Agregar al carrito · ${money(productUnitPrice(item) * state.quantity)}`}</button></section></div>`;
}
function render() {
  if (state.page === 'home') app.innerHTML = home();
  else if (state.page === 'store') app.innerHTML = storePage();
  else if (state.page === 'cart') app.innerHTML = cartPage();
  else if (state.page === 'checkout') app.innerHTML = checkoutPage();
  else if (state.page === 'confirmation') app.innerHTML = confirmation();
  else app.innerHTML = emptyPage(state.page);
  renderModal();
}
function go(page) {
  if ((page === 'cart' || page === 'checkout') && cartStore()) state.store = cartStore().id;
  state.modal = null; state.page = page; render();
}
function changeQuantity(id, delta) {
  const item = state.cart.find((entry) => entry.key === id);
  if (!item) return;
  item.quantity += delta;
  if (item.quantity <= 0) state.cart = state.cart.filter((entry) => entry !== item);
  render();
}
document.addEventListener('click', (event) => {
  const button = event.target.closest('[data-action]');
  if (!button) return;
  const { action, page, id, category, order } = button.dataset;
  if (action === 'backdrop' && event.target !== button) return;
  if (action === 'go') { if (page === 'cart') state.cartBack = state.page; go(page); }
  else if (action === 'open-cart') { state.cartBack = state.page; go('cart'); }
  else if (action === 'nav') {
    if (page === 'search') { go('home'); app.querySelector('input[name="q"]')?.focus(); }
    else go(page);
  } else if (action === 'location') { state.modal = 'location'; renderModal(); }
  else if (action === 'close' || action === 'backdrop') { state.modal = null; renderModal(); }
  else if (action === 'reset') { state.category = 'Todos'; state.query = ''; state.order = 'relevancia'; render(); }
  else if (action === 'category') { state.category = category; state.query = ''; render(); }
  else if (action === 'sort') { state.order = order; render(); }
  else if (action === 'store') { state.store = id; go('store'); }
  else if (action === 'product') { state.quantity = 1; state.choice = ''; state.extra = false; state.modal = id; renderModal(); }
  else if (action === 'modal-minus') { state.quantity = Math.max(1, state.quantity - 1); renderModal(); }
  else if (action === 'modal-plus') { state.quantity = Math.min(20, state.quantity + 1); renderModal(); }
  else if (action === 'add-product') {
    const shop = selectedStore();
    const product = shop && shop.menu.find((item) => item.id === id);
    if (!product || (product.choice && !state.choice)) return;
    if (state.cart.length && state.cart[0].storeId !== shop.id) {
      if (!window.confirm('Tu carrito tiene productos de otra tienda. ¿Quieres vaciarlo y comenzar uno nuevo?')) return;
      state.cart = [];
    }
    const key = `${product.id}:${state.choice}:${state.extra ? 'extra' : 'base'}`;
    const details = [state.choice, state.extra && product.extra ? product.extra.name : ''].filter(Boolean).join(', ');
    const existing = state.cart.find((item) => item.key === key);
    if (existing) existing.quantity += state.quantity;
    else state.cart.push({ ...product, key, details, price: productUnitPrice(product), storeId: shop.id, quantity: state.quantity });
    state.modal = null; render();
  } else if (action === 'cart-minus') changeQuantity(id, -1);
  else if (action === 'cart-plus') changeQuantity(id, 1);
  else if (action === 'simulate') go('confirmation');
  else if (action === 'finish') { state.cart = []; state.store = null; go('home'); }
});
document.addEventListener('change', (event) => {
  if (event.target.name !== 'choice' && event.target.name !== 'extra') return;
  if (event.target.name === 'choice') state.choice = event.target.value;
  else state.extra = event.target.checked;
  const selector = event.target.name === 'choice' ? `input[name="choice"][value="${CSS.escape(event.target.value)}"]` : 'input[name="extra"]';
  renderModal(); overlay.querySelector(selector)?.focus();
});
document.addEventListener('submit', (event) => {
  if (event.target.id === 'location-form') {
    event.preventDefault();
    const address = new FormData(event.target).get('address').toString().trim().slice(0, 80);
    if (!address) { event.target.querySelector('input').focus(); return; }
    state.location = address; state.modal = null; render(); return;
  }
  if (event.target.id !== 'search-form') return;
  event.preventDefault();
  state.query = new FormData(event.target).get('q').toString().slice(0, 100);
  state.category = 'Todos'; state.page = 'home'; render();
  app.querySelector('.shop-list')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
});
document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && state.modal) { state.modal = null; renderModal(); } });
render();
