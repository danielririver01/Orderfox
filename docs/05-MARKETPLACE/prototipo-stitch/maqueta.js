/* Interacciones de ejemplo, sin datos ni pedidos reales. */
(() => {
  const dialog = document.querySelector('#demo-dialog');
  const title = document.querySelector('#dialog-title');
  const content = document.querySelector('#dialog-content');
  const shops = ['Ramen House', 'Green Market Bio', 'Farmacia Central', 'La Artisan Pizzeria', 'Bowl & Greens Co.', 'Gelatería di Roma'];
  const addresses = [
    { name: 'Casa', street: 'Calle 10 # 5-20' },
    { name: 'Trabajo', street: 'Carrera 7 # 8-15' }
  ];
  let selectedAddress = 0;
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
    } else if (kind === 'hots' || kind === 'perfil') {
      title.textContent = kind === 'hots' ? 'HOTS' : 'Perfil';
      const message = document.createElement('p');
      message.className = 'demo-help';
      message.textContent = kind === 'hots'
        ? 'Aquí podrás encontrar cupones de descuento para comprar y aprovechar ofertas.'
        : 'Aquí estarán los datos y ajustes de tu perfil.';
      content.append(message);
      dialog.showModal();
    } else if (kind === 'carrito') {
      title.textContent = 'Carrito';
      const message = document.createElement('p');
      message.className = 'demo-help';
      message.textContent = 'Tu carrito de ejemplo está vacío. En esta maqueta aún no se pueden agregar productos ni hacer pedidos.';
      content.append(message);
      dialog.showModal();
    } else if (kind === 'direcciones') {
      title.textContent = 'Dirección de entrega';
      const help = document.createElement('p');
      help.className = 'demo-help';
      help.textContent = 'Direcciones ficticias para probar la maqueta.';
      const options = document.createElement('div');
      options.className = 'address-options';
      addresses.forEach((address, index) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'address-option';
        button.setAttribute('aria-pressed', String(index === selectedAddress));
        const label = document.createElement('strong');
        label.textContent = address.name;
        const detail = document.createElement('span');
        detail.textContent = `${address.street} · Riosucio (ejemplo)`;
        button.append(label, detail);
        button.addEventListener('click', () => {
          selectedAddress = index;
          document.querySelector('#selected-address .address-text').textContent = `${address.name} • ${address.street}`;
          document.querySelector('[data-open="direcciones"]').setAttribute('aria-label', `Cambiar dirección de entrega: ${address.name}, ${address.street}, ejemplo`);
          dialog.close();
        });
        options.append(button);
      });
      const status = document.createElement('p');
      status.className = 'demo-help';
      status.setAttribute('role', 'status');
      for (const [label, message] of [
        ['Agregar una dirección', 'La captura manual y la confirmación en el mapa aún no están implementadas.'],
        ['Usar mi ubicación actual', 'La ubicación actual y la confirmación de entrega aún no están implementadas.']
      ]) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'address-action';
        button.textContent = label;
        button.addEventListener('click', () => { status.textContent = message; });
        options.append(button);
      }
      content.append(help, options, status);
      dialog.showModal();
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
