/* Catálogo ficticio: se repite solo para probar el desplazamiento de la maqueta. */
(() => {
  const feed = document.querySelector('#popular-feed');
  const sentinel = document.querySelector('#feed-sentinel');
  const more = document.querySelector('#feed-more');
  const status = document.querySelector('#feed-status');
  if (!feed || !sentinel || !more || !status) return;

  const template = feed.firstElementChild.cloneNode(true);
  const originalPhotos = [...document.querySelectorAll('main img')].map(img => img.getAttribute('src'));
  const shops = [
    ['Mercado La Nube', 'Frutas • Despensa • Productos frescos', 2],
    ['Botica Olivo', 'Farmacia • Cuidado personal', 3],
    ['Pizza del Molino', 'Pizza artesanal • Platos para compartir', 4],
    ['Tienda Brisa', 'Mercado • Productos del hogar', 2],
    ['La Mesa Verde', 'Bowls • Comidas frescas', 5],
    ['Helados Luna', 'Helados • Postres', 6],
    ['Farmacia Alameda', 'Salud • Bienestar', 3],
    ['Mercado del Roble', 'Frutas • Verduras • Despensa', 2],
    ['Cocina Río', 'Comida asiática • Ramen', 1],
    ['Sabores de Casa', 'Pizzas • Comidas para compartir', 4],
    ['Verde y Grano', 'Comidas frescas • Bowls', 5],
    ['Dulce Nube', 'Postres • Helados', 6]
  ];
  let next = 0;

  function appendBatch() {
    const fragment = document.createDocumentFragment();
    for (let i = 0; i < 6; i++) {
      const [name, description, photo] = shops[next % shops.length];
      next += 1;
      const card = template.cloneNode(true);
      const image = card.querySelector('img');
      image.src = originalPhotos[photo];
      image.alt = '';
      image.loading = 'lazy';
      image.removeAttribute('data-alt');
      image.parentElement.querySelector('span')?.remove(); // No copiar el descuento de otra tarjeta.
      card.querySelector('h4').textContent = name;
      card.querySelector('p').textContent = description;
      fragment.append(card);
    }
    feed.append(fragment);
    status.textContent = 'Se cargaron más comercios.';
  }

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        observer.unobserve(sentinel);
        appendBatch();
        observer.observe(sentinel);
      }
    }, { rootMargin: '400px 0px' });
    observer.observe(sentinel);
  } else {
    more.hidden = false;
    more.addEventListener('click', appendBatch);
  }
})();
