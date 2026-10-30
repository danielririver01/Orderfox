/* Recorrido ficticio para revisar la pantalla de comercio de Stitch. */
(() => {
  const cart = window.VelziaMockCart;
  const badge = document.querySelector('#cartBadge');
  const summary = document.querySelector('#cart-summary');
  const total = document.querySelector('#cartTotal');
  const dialog = document.querySelector('#cart-dialog');
  const content = document.querySelector('#cart-content');
  const favorite = document.querySelector('#favBtn');
  const categories = [...document.querySelectorAll('#category-nav button')];
  const cards = [...document.querySelectorAll('[data-product-card]')];
  const count = document.querySelector('#menu-count');
  const heading = document.querySelector('#menu-list h3');
  const popularHeading = heading.innerHTML;
  const empty = document.createElement('p');
  empty.id = 'menu-empty';
  empty.textContent = 'Esta categoría aún no tiene productos de ejemplo.';
  empty.hidden = true;
  document.querySelector('#menu-list').append(empty);
  function updateCart() {
    const count = cart.getIds().length;
    badge.textContent = String(count);
    total.textContent = cart.format(cart.total());
    summary.hidden = count === 0;
  }
  favorite.addEventListener('click', () => {
    const selected = favorite.getAttribute('aria-pressed') !== 'true';
    favorite.setAttribute('aria-pressed', String(selected));
    const icon = document.querySelector('#favIcon');
    icon.textContent = selected ? 'favorite' : 'favorite_border';
    icon.style.fontVariationSettings = selected ? "'FILL' 1" : "'FILL' 0";
  });
  const categoryNames = ['popular', 'ramen', 'sushi', 'bebidas', 'postres'];
  categories.forEach((button, index) => {
    button.setAttribute('aria-pressed', String(index === 0));
    button.addEventListener('click', () => {
      const category = categoryNames[index];
      if (index === 0) heading.innerHTML = popularHeading;
      else heading.textContent = button.textContent.trim();
      categories.forEach((item, i) => {
        const selected = i === index;
        item.setAttribute('aria-pressed', String(selected));
        item.classList.toggle('bg-primary', selected);
        item.classList.toggle('text-on-primary', selected);
        item.classList.toggle('bg-surface-container', !selected);
        item.classList.toggle('text-secondary', !selected);
      });
      let visible = 0;
      cards.forEach(card => {
        card.hidden = category !== 'popular' && card.dataset.productCard !== category;
        if (!card.hidden) visible++;
      });
      count.textContent = `${visible} ${visible === 1 ? 'opción' : 'opciones'}`;
      empty.hidden = visible > 0;
    });
  });
  document.querySelectorAll('[data-add-id]').forEach(button => button.addEventListener('click', () => {
    if (button.dataset.addId === 'shoyu') {
      window.location.href = '../producto/';
      return;
    }
    cart.add(button.dataset.addId);
    updateCart();
  }));
  document.querySelector('[data-cart-open]').addEventListener('click', () => {
    cart.render(content, updateCart);
    dialog.showModal();
  });
  dialog.querySelector('[data-cart-close]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    if (summary.hidden) document.querySelector('a[aria-label="Volver al inicio"]').focus({ preventScroll: true });
  });
  window.addEventListener('pageshow', updateCart);
  updateCart();
})();
