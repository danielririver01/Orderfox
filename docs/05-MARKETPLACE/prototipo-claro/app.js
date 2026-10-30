/* Maqueta independiente: todos los comercios, precios y acciones son ficticios.
   No conecta servicios, no autentica, no guarda datos y no procesa pagos. */
'use strict';


const state = { page: 'home', category: 'Todos', subcategory: 'Todos', storeBack: 'home', query: '', order: 'relevancia', store: null, cart: [], modal: null, quantity: 1, location: 'Centro, Riosucio', choice: '', extra: false, cartBack: 'home', recentSearches: [], categoryScores: {} };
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
  return `<form class="search-form" id="search-form" role="search">${icon('search')}<input name="q" value="${escapeText(state.query)}" aria-label="Buscar tiendas o productos" placeholder="Busca productos o comercios" autocomplete="off"><button type="submit" aria-label="Buscar">${icon('arrow_forward')}</button></form>`;
}
function rankedCategories() {
  return categories.map((item, index) => ({ item, index }))
    .sort((a, b) => (state.categoryScores[b.item.name] || 0) - (state.categoryScores[a.item.name] || 0) || a.index - b.index)
    .map(({ item }) => item);
}
const categoryIcons = { Comida: 'restaurant', Mercado: 'shopping_basket', Farmacia: 'local_pharmacy', Tiendas: 'storefront', Panadería: 'bakery_dining', Bebidas: 'local_drink', Mascotas: 'pets' };
function categoryBar(items = rankedCategories().slice(0, 4)) {
  return `<div class="market-categories" aria-label="Categorías">${items.map((item) => `<button class="market-category" data-action="category" data-category="${escapeText(item.name)}"><span class="tile-art">${icon(categoryIcons[item.name] || 'category')}</span><span>${escapeText(item.name)}</span></button>`).join('')}</div>`;
}
function recordSearch(query) {
  const clean = query.trim();
  if (!clean) return;
  state.recentSearches = [clean, ...state.recentSearches.filter((term) => normalize(term) !== normalize(clean))].slice(0, 5);
  const matches = new Set([...filteredShops().map((shop) => shop.category), ...matchingProducts(clean).map(({shop}) => shop.category)]);
  for (const name of matches) state.categoryScores[name] = (state.categoryScores[name] || 0) + 1;
}

function productCard(shop, item) {
  return `<button class="discover-product" data-action="discover-product" data-id="${item.id}" data-store="${shop.id}" aria-label="Ver ${item.name} de ${shop.name}"><img src="${item.img}" alt=""><span class="discover-product-copy"><strong>${item.name}</strong><small>${shop.name} · ${shop.category}</small><b>${money(item.price)}</b></span><span class="product-arrow">${icon('add')}</span></button>`;
}
const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('es');
function matchingProducts(query = '', category = 'Todos', subcategory = 'Todos') {
  const q = normalize(query.trim());
  return shops.filter((shop) => category === 'Todos' || shop.category === category).flatMap((shop) => shop.menu.filter((item) => (subcategory === 'Todos' || item.type === subcategory) && (!q || normalize(`${item.name} ${item.description} ${item.type}`).includes(q))).map((item) => ({ shop, item })));
}
function shopCard(shop) {
  const closed = shop.id === 'patio';
  return `<button class="shop-card" data-action="store" data-id="${shop.id}" aria-label="Ver ${escapeText(shop.name)}"><div class="shop-image"><img src="${shop.img}" alt=""><span class="shop-pill">${shop.category}</span></div><div class="shop-details"><div><div class="shop-title">${shop.name}</div><div class="shop-subtitle">${shop.kind}</div></div>${shop.rating ? `<div class="shop-rating">★ ${shop.rating}</div>` : '<div class="shop-rating">Nuevo</div>'}</div><div class="shop-meta"><span class="availability ${closed ? 'closed' : ''}">${closed ? 'Cerrado' : 'Abierto'}</span><span>·</span><span>${icon('schedule')} ${shop.time}</span><span>·</span><span>Domicilio ${money(shop.fee)}</span></div></button>`;
}
function filteredShops() {
  const q = normalize(state.query.trim());
  let result = shops.filter((shop) => (state.category === 'Todos' || shop.category === state.category) && (state.subcategory === 'Todos' || shop.menu.some((item) => item.type === state.subcategory)) && (!q || normalize(`${shop.name} ${shop.kind} ${shop.category} ${shop.menu.map((item) => `${item.name} ${item.description}`).join(' ')}`).includes(q)));
  if (state.order === 'delivery') result = [...result].sort((a, b) => a.fee - b.fee);
  if (state.order === 'time') result = [...result].sort((a, b) => a.minutes - b.minutes);
  return result;
}
function sortChips() {
  return `<div class="filters"><button class="chip ${state.order === 'relevancia' ? 'selected' : ''}" data-action="sort" data-order="relevancia">Para explorar</button><button class="chip ${state.order === 'delivery' ? 'selected' : ''}" data-action="sort" data-order="delivery">Menor domicilio</button><button class="chip ${state.order === 'time' ? 'selected' : ''}" data-action="sort" data-order="time">Más rápidos</button></div>`;
}
function featuredShopCard(shop) {
  const closed = shop.id === 'patio';
  const rating = shop.rating ? `★ ${shop.rating} <small>(${shop.reviews})</small>` : 'Nuevo';
  return `<button class="shop-card featured-card" data-action="store" data-id="${shop.id}" aria-label="Ver ${escapeText(shop.name)}"><div class="shop-image"><img src="${shop.img}" alt=""><span class="featured-rating">${rating}</span></div><div class="featured-copy"><div class="featured-title"><strong>${shop.name}</strong><span>${shop.category}</span></div><div class="featured-kind">${shop.kind}</div><div class="shop-meta"><span class="availability ${closed ? 'closed' : ''}">${closed ? 'Cerrado' : 'Abierto'}</span><span>·</span><span>${icon('schedule')} ${shop.time}</span><span>·</span><span>Domicilio ${money(shop.fee)}</span></div></div></button>`;
}
function marketplaceHeader() {
  return `<div class="phone-header"><h1 class="visually-hidden">Inicio</h1><div class="location-row"><div class="location-copy"><span class="delivery-label">ENTREGAR EN · EJEMPLO</span><button class="location-button" data-action="location">${icon('location_on')} <span>${escapeText(state.location)}</span> ${icon('keyboard_arrow_down')}</button></div><div class="header-actions"><button class="more-categories" data-action="more" aria-label="Ver todas las categorías">${icon('menu')}<span>Ver más</span></button><button class="header-search" data-action="nav" data-page="search" aria-label="Buscar productos o comercios">${icon('search')}</button></div></div></div>`;
}
function home() {
  const results = filteredShops();
  return `<div class="phone-scroll">${marketplaceHeader()}<div class="phone-content"><div class="category-home">${categoryBar()}</div>${heroCarousel()}<section class="featured-stores" aria-label="Comercios para explorar"><div class="home-section-head"><div><h2>Comercios para explorar</h2><p>Una selección de ejemplo</p></div><button data-action="all-shops">Ver todos ${icon('chevron_right')}</button></div><div class="featured-track" tabindex="0" aria-label="Desliza para ver comercios">${results.slice(0, 5).map(featuredShopCard).join('')}</div></section>${promotionalCards()}<section class="home-shops" id="home-shops"><div class="home-section-head"><div><h2>Explora comercios</h2><p>Comercios y tiempos de ejemplo</p></div></div><div class="shop-list">${results.map(shopCard).join('')}</div></section><p class="mock-note">Esta es una maqueta: eventos, categorías, comercios, precios y tiempos son ficticios.</p></div></div>${globalCart()}${navigation('home')}`;
}

function searchPage() {
  const results = filteredShops();
  const products = state.query ? matchingProducts(state.query) : [];
  const found = Boolean(results.length || products.length);
  const recent = state.recentSearches.length ? `<div class="recent-searches"><div class="search-section-head"><h2>Búsquedas recientes</h2><button class="text-button" data-action="clear-history">Borrar historial</button></div><p class="search-privacy">Solo durante esta visita; al borrarlo se reinician las sugerencias.</p>${state.recentSearches.map((term) => `<button class="recent-search" data-action="suggestion" data-query="${escapeText(term)}">${icon('history')}<span>${escapeText(term)}</span>${icon('north_west')}</button>`).join('')}</div>` : '<p class="search-hint">Tus búsquedas de esta visita aparecerán aquí.</p>';
  const content = state.query ? `<div class="result-heading"><div><span class="market-eyebrow">BÚSQUEDA DE EJEMPLO</span><h2>Resultados para “${escapeText(state.query)}”</h2></div><button class="text-button" data-action="reset">Limpiar</button></div>${products.length ? `<h3 class="market-subhead">Productos</h3><div class="product-list">${products.map(({shop,item}) => productCard(shop,item)).join('')}</div>` : ''}${results.length ? `<h3 class="market-subhead">Comercios</h3><div class="shop-list">${results.map(shopCard).join('')}</div>` : ''}${!found ? '<div class="empty-results">No encontramos resultados de ejemplo.<br>Intenta otra palabra o explora una categoría.</div>' : ''}` : `${recent}<div class="suggested-categories"><h2>Para explorar</h2><div class="suggestion-chips">${rankedCategories().slice(0, 4).map((item) => `<button class="chip" data-action="category" data-category="${escapeText(item.name)}">${escapeText(item.name)}</button>`).join('')}</div></div>`;
  return `${header('Buscar')}<div class="phone-scroll"><div class="phone-content search-page">${searchForm()}${content}</div></div>${globalCart()}${navigation('search')}`;
}

function categoryPage() {
  const selected = categories.find((item) => item.name === state.category);
  if (!selected) { state.category = 'Todos'; state.subcategory = 'Todos'; state.page = 'home'; return home(); }
  const results = filteredShops();
  const products = matchingProducts('', state.category, state.subcategory);
  return `${header(selected.name, 'home')}<div class="phone-scroll"><div class="category-hero"><img src="${selected.img}" alt=""><div><span class="market-eyebrow">EXPLORA POR CATEGORÍA</span><h1>${selected.name}</h1><p>${selected.subtitle}</p></div></div><div class="phone-content category-content"><div class="category-heading"><h2>Encuentra lo que buscas</h2><p>Escoge un tipo de producto</p></div><div class="category-filters" aria-label="Filtrar por tipo de producto">${selected.filters.map((filter) => `<button class="chip ${state.subcategory === filter ? 'selected' : ''}" data-action="subcategory" data-filter="${filter}" aria-pressed="${state.subcategory === filter}">${filter}</button>`).join('')}</div><div class="category-heading"><span class="market-eyebrow">COMERCIOS DE EJEMPLO</span><h2>Comercios de ${selected.name.toLocaleLowerCase('es')}</h2><p>Elige una tienda para explorar su catálogo</p></div>${sortChips()}<div class="shop-list">${results.length ? results.map(shopCard).join('') : '<div class="empty-results">No hay comercios de ejemplo en este filtro.</div>'}</div><div class="category-heading"><span class="market-eyebrow">PRODUCTOS DE EJEMPLO</span><h2>Explora productos</h2><p>Selecciona uno para ver sus detalles y su comercio</p></div><div class="product-list">${products.length ? products.map(({shop,item}) => productCard(shop,item)).join('') : '<div class="empty-results">No hay productos de ejemplo en este filtro.</div>'}</div><p class="mock-note">Estos nombres, productos, precios y tiempos son ficticios.</p></div></div>${globalCart()}${navigation('home')}`;
}
function storePage() {
  const shop = selectedStore();
  if (!shop) { state.page = 'home'; return home(); }
  return `${header('Tienda', state.storeBack)}<div class="phone-scroll"><div class="store-cover"><img src="${shop.img}" alt=""></div><div class="store-content"><span class="hero-kicker">COMERCIO DE EJEMPLO</span><h1 class="store-title">${shop.name}</h1><div class="store-desc">${shop.description}</div><div class="store-data"><span class="availability ${shop.id === 'patio' ? 'closed' : ''}">${shop.id === 'patio' ? 'Cerrado · Ejemplo' : 'Abierto · Ejemplo'}</span><span>${icon('star')} ${shop.rating ? `${shop.rating} (${shop.reviews} reseñas)` : 'Nuevo'}</span><span>${icon('schedule')} ${shop.time}</span><span>${icon('delivery_dining')} ${money(shop.fee)}</span></div><div class="store-divider"></div><div class="section-head"><div><h2>${shop.category === 'Comida' ? 'Su menú' : 'Su catálogo'}</h2><p>${shop.category === 'Comida' ? 'Preparado para antojarte' : 'Productos de ejemplo'}</p></div></div>${shop.menu.map((item) => `<button class="menu-row" data-action="product" data-id="${item.id}" ${shop.id === 'patio' ? 'disabled' : ''}><div><h4>${item.name}</h4><p>${item.description}</p><strong>${money(item.price)}</strong></div><div class="menu-img-wrap"><img class="menu-img" src="${item.img}" alt=""><span class="menu-add" aria-hidden="true">+</span></div></button>`).join('')}${shop.id === 'patio' ? '<p class="mock-note">Este comercio de ejemplo está cerrado. Puedes volver y explorar otros.</p>' : ''}<p class="mock-note">Este catálogo y sus precios son de ejemplo.</p></div></div>${state.cart.length ? `<div class="cart-sticky"><button class="primary" data-action="go" data-page="cart"><span>${cartCount()}</span> Ver mi carrito <span>${money(subtotal())}</span></button></div>` : ''}`;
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
  return `${header(isOrders ? 'Mis pedidos' : 'Mi cuenta')}<div class="phone-scroll"><div class="empty-view"><div><div class="empty-icon">${icon(isOrders ? 'receipt_long' : 'person')}</div><h2>${isOrders ? 'Tus pedidos estarán aquí' : 'Tu cuenta'}</h2><p>${isOrders ? 'Esta vista es una muestra. Todavía no hay pedidos reales.' : 'Esta es una vista de ejemplo; no se ha iniciado sesión ni creado una cuenta.'}</p><button class="secondary" data-action="go" data-page="home">Volver al inicio</button></div></div></div>${globalCart()}${navigation(page)}`;
}
function renderModal() {
  if (!state.modal) { overlay.innerHTML = ''; return; }
  if (state.modal === 'coupon') {
    overlay.innerHTML = `<div class="dialog-backdrop" data-action="backdrop"><section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="dialog-handle"></div><div class="dialog-top"><h2 id="dialog-title">Cupón de ejemplo</h2><button class="close" data-action="close" aria-label="Cerrar">${icon('close')}</button></div><p>Este cupón es una muestra visual: no se puede redimir ni modifica los precios del carrito.</p><button class="primary" data-action="close">Entendido</button></section></div>`;
    return;
  }
  if (state.modal === 'closed') {
    overlay.innerHTML = `<div class="dialog-backdrop" data-action="backdrop"><section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="dialog-handle"></div><div class="dialog-top"><h2 id="dialog-title">Comercio cerrado</h2><button class="close" data-action="close" aria-label="Cerrar">${icon('close')}</button></div><p>Este comercio de ejemplo no recibe pedidos ahora. Puedes explorar otra tienda.</p><button class="primary" data-action="close">Entendido</button></section></div>`;
    return;
  }
  if (state.modal === 'more') {
    overlay.innerHTML = `<div class="dialog-backdrop category-backdrop" data-action="backdrop"><section class="dialog category-menu" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="dialog-top"><div><span class="market-eyebrow">CATÁLOGO DE EJEMPLO</span><h2 id="dialog-title">Todas las categorías</h2></div><button class="close" data-action="close" aria-label="Cerrar">${icon('close')}</button></div><div class="category-menu-list">${categories.map((item) => `<button data-action="category" data-category="${escapeText(item.name)}"><img src="${item.tile}" alt=""><span>${escapeText(item.name)}</span>${icon('arrow_forward')}</button>`).join('')}</div></section></div>`;
    return;
  }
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
  else if (state.page === 'search') app.innerHTML = searchPage();
  else if (state.page === 'category') app.innerHTML = categoryPage();
  else if (state.page === 'store') app.innerHTML = storePage();
  else if (state.page === 'cart') app.innerHTML = cartPage();
  else if (state.page === 'checkout') app.innerHTML = checkoutPage();
  else if (state.page === 'confirmation') app.innerHTML = confirmation();
  else app.innerHTML = emptyPage(state.page);
  renderModal();
  if (state.page === 'home') bindHeroCarousel(app);
}
function go(page) {
  if (page === 'home') { state.category = 'Todos'; state.subcategory = 'Todos'; state.query = ''; }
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
  const { action, page, id, category, order, filter } = button.dataset;
  if (action === 'backdrop' && event.target !== button) return;
  if (action === 'go') { if (page === 'cart') state.cartBack = state.page; go(page); }
  else if (action === 'open-cart') { state.cartBack = state.page; go('cart'); }
  else if (action === 'nav') {
    if (page === 'search') { state.category = 'Todos'; state.subcategory = 'Todos'; state.query = ''; go('search'); app.querySelector('input[name="q"]')?.focus(); }
    else { if (page === 'home') { state.category = 'Todos'; state.subcategory = 'Todos'; state.query = ''; } go(page); }
  } else if (action === 'location') { state.modal = 'location'; renderModal(); }
  else if (action === 'coupon') { state.modal = 'coupon'; renderModal(); }
  else if (action === 'more') { state.modal = 'more'; renderModal(); overlay.querySelector('.category-menu .close')?.focus(); }
  else if (action === 'all-shops') { app.querySelector('#home-shops')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
  else if (action === 'close' || action === 'backdrop') { const wasMenu = state.modal === 'more'; state.modal = null; renderModal(); if (wasMenu) app.querySelector('[data-action="more"]')?.focus(); }
  else if (action === 'reset') { state.query = ''; go('search'); app.querySelector('input[name="q"]')?.focus(); }
  else if (action === 'clear-history') { state.recentSearches = []; state.categoryScores = {}; render(); }
  else if (action === 'suggestion') { state.query = button.dataset.query; recordSearch(state.query); render(); }
  else if (action === 'category') { state.category = category; state.subcategory = 'Todos'; state.query = ''; state.order = 'relevancia'; go('category'); }
  else if (action === 'subcategory') { state.subcategory = filter; render(); }
  else if (action === 'sort') { state.order = order; render(); }
  else if (action === 'store') { state.storeBack = state.page; state.store = id; go('store'); }
  else if (action === 'discover-product') { if (button.dataset.store === 'patio') { state.modal = 'closed'; renderModal(); return; } state.storeBack = state.page; state.store = button.dataset.store; state.page = 'store'; state.quantity = 1; state.choice = ''; state.extra = false; state.modal = id; render(); }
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
  state.query = new FormData(event.target).get('q').toString().trim().slice(0, 100);
  state.category = 'Todos'; state.subcategory = 'Todos'; state.page = 'search'; recordSearch(state.query); render();
  app.querySelector('.result-heading')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
});
document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && state.modal) { const wasMenu = state.modal === 'more'; state.modal = null; renderModal(); if (wasMenu) app.querySelector('[data-action="more"]')?.focus(); } });
render();
