/* Carruseles visuales ficticios; no hay campañas ni cupones reales. */
'use strict';

const heroExamples = [
  { title: 'Día de la Madre', subtitle: 'Ideas para celebrar', badge: 'EVENTO DE EJEMPLO', image: 'assets/evento-madre.jpg', style: 'rose', category: 'Tiendas', button: 'Ver tiendas' },
  { title: '10 % de ejemplo', subtitle: 'Cupón no redimible', badge: 'CUPÓN DE EJEMPLO', image: '../prototipo/assets/frutas.jpg', style: 'cream', button: 'Ver cupón' },
  { title: 'Para tu antojo', subtitle: 'Descubre opciones de comida', badge: 'CAMPAÑA DE EJEMPLO', image: '../prototipo/assets/burger.jpg', style: 'dark', category: 'Comida', button: 'Ver comida' },
  { title: 'Para tus mascotas', subtitle: 'Encuentra lo que necesitan', badge: 'CAMPAÑA DE EJEMPLO', image: 'assets/mascotas.jpg', style: 'sage', category: 'Mascotas', button: 'Ver mascotas' },
];
const productExamples = [
  ['mesa', 'almuerzo'],
  ['plaza', 'canasta'],
  ['botica', 'jabon'],
  ['huellas', 'mascota-comida'],
];

function heroCarousel() {
  return `<section class="hero-carousel" aria-label="Campañas de ejemplo" aria-roledescription="carrusel"><div class="hero-track" tabindex="0" aria-label="Desliza para ver las campañas">${heroExamples.map((slide, index) => `<article class="hero-slide hero-${slide.style}" aria-label="Campaña ${index + 1} de ${heroExamples.length}"><img src="${slide.image}" alt=""><div class="hero-copy"><span>${slide.badge}</span><h2>${slide.title}</h2><p>${slide.subtitle}</p><button ${slide.category ? `data-action="category" data-category="${slide.category}"` : 'data-action="coupon"'}>${slide.button} ${icon('arrow_forward')}</button></div></article>`).join('')}</div><div class="hero-dots" aria-label="Elegir campaña">${heroExamples.map((slide, index) => `<button type="button" class="hero-dot ${index === 0 ? 'active' : ''}" aria-label="Ver campaña ${index + 1}: ${slide.title}" aria-pressed="${index === 0}" data-slide="${index}"></button>`).join('')}</div></section>`;
}

function promotionalCards() {
  const cards = productExamples.map(([shopId, productId]) => {
    const shop = shops.find((entry) => entry.id === shopId);
    const item = shop?.menu.find((entry) => entry.id === productId);
    if (!item) return '';
    return `<button class="promo-card" data-action="discover-product" data-store="${shop.id}" data-id="${item.id}" aria-label="Ver ${item.name} de ${shop.name}"><span class="promo-image"><img src="${item.img}" alt=""><span class="promo-open" aria-hidden="true">${icon('arrow_outward')}</span></span><span class="promo-copy"><strong>${item.name}</strong><span>${shop.name}</span><b>${money(item.price)}</b></span></button>`;
  }).join('');
  return `<section class="promotions" aria-label="Promociones de ejemplo"><div class="promotions-heading"><div><h2>Promociones</h2><p>Productos y precios de ejemplo</p></div><span aria-hidden="true">Desliza ${icon('arrow_forward')}</span></div><div class="promo-track" tabindex="0" aria-label="Desliza para explorar productos">${cards}</div></section>`;
}

function bindHeroCarousel(root) {
  const track = root.querySelector('.hero-track');
  if (!track) return;
  const slides = [...track.querySelectorAll('.hero-slide')];
  const dots = [...root.querySelectorAll('.hero-dot')];
  const update = () => {
    const index = Math.max(0, Math.min(slides.length - 1, Math.round(track.scrollLeft / track.clientWidth)));
    dots.forEach((dot, i) => { dot.classList.toggle('active', i === index); dot.setAttribute('aria-pressed', String(i === index)); });
  };
  track.addEventListener('scroll', update, { passive: true });
  dots.forEach((dot, index) => dot.addEventListener('click', () => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    track.scrollTo({ left: index * track.clientWidth, behavior: reduced ? 'instant' : 'smooth' });
  }));
}
