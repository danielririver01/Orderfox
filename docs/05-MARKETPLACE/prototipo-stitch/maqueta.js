/* Interacciones de ejemplo, sin datos ni pedidos reales. */
(() => {
  const dialog = document.querySelector('#demo-dialog');
  const title = document.querySelector('#dialog-title');
  const content = document.querySelector('#dialog-content');
  const shops = ['Ramen House', 'Green Market Bio', 'Farmacia Central', 'La Artisan Pizzeria', 'Bowl & Greens Co.', 'Gelatería di Roma'];
  const categories = ['Restaurantes', 'Súper', 'Tiendas', 'Farmacias', 'Mascotas', 'Panadería', 'Bebidas', 'Cuidado personal'];

  function list(items) {
    const ul = document.createElement('ul');
    ul.className = 'demo-list';
    for (const name of items) {
      const li = document.createElement('li');
      li.textContent = name;
      ul.append(li);
    }
    return ul;
  }
  function show(kind) {
    content.replaceChildren();
    if (kind === 'buscar') {
      title.textContent = 'Buscar';
      const input = document.createElement('input');
      input.type = 'search';
      input.className = 'demo-input';
      input.placeholder = 'Buscar comercios';
      input.setAttribute('aria-label', 'Buscar comercios de ejemplo');
      const help = document.createElement('p');
      help.className = 'demo-help';
      help.textContent = 'Resultados de ejemplo.';
      const results = document.createElement('div');
      function update() {
        const q = input.value.trim().toLocaleLowerCase('es');
        const matches = q ? shops.filter(shop => shop.toLocaleLowerCase('es').includes(q)) : [];
        results.replaceChildren(...(matches.length ? [list(matches)] : []));
        help.textContent = q && !matches.length ? 'Sin resultados de ejemplo.' : 'Resultados de ejemplo.';
      }
      input.addEventListener('input', update);
      content.append(input, help, results);
      dialog.showModal();
      input.focus();
    } else {
      title.textContent = 'Categorías';
      const help = document.createElement('p');
      help.className = 'demo-help';
      help.textContent = 'Categorías de ejemplo.';
      content.append(help, list(categories));
      dialog.showModal();
    }
  }
  document.querySelectorAll('[data-open]').forEach(button => button.addEventListener('click', () => show(button.dataset.open)));
  dialog.querySelector('[data-close]').addEventListener('click', () => dialog.close());
})();
