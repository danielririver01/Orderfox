/* Carrito ficticio, solo por sesión; nunca procesa pedidos ni pagos. */
(() => {
  const catalog = {
    shoyu: { name: 'Shoyu Ramen', price: 12500 },
    tonkotsu: { name: 'Tonkotsu Black Garlic', price: 14200 },
    miso: { name: 'Miso Spicy Ramen', price: 13800 },
    gyoza: { name: 'Gyoza de Cerdo', price: 6900 }
  };
  const key = 'velzia-demo-cart-v1';
  let memory = [];
  const format = amount => '$' + amount.toLocaleString('es-CO');
  function getIds() {
    try {
      const raw = sessionStorage.getItem(key);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.filter(id => Object.hasOwn(catalog, id)) : [];
    } catch { return memory.slice(); }
  }
  function save(ids) {
    memory = ids.slice();
    try { sessionStorage.setItem(key, JSON.stringify(ids)); } catch { /* modo privado */ }
  }
  function items() {
    const counts = new Map();
    getIds().forEach(id => counts.set(id, (counts.get(id) || 0) + 1));
    return [...counts].map(([id, quantity]) => ({ ...catalog[id], quantity }));
  }
  function total() { return getIds().reduce((sum, id) => sum + catalog[id].price, 0); }
  function add(id) {
    if (!Object.hasOwn(catalog, id)) return;
    const ids = getIds();
    ids.push(id);
    save(ids);
  }
  function clear() { save([]); }
  function render(container, onChange = () => {}) {
    container.replaceChildren();
    const current = items();
    const info = document.createElement('p');
    info.className = 'demo-help';
    if (!current.length) {
      info.textContent = 'Tu carrito de ejemplo está vacío. No se realizan pedidos ni pagos.';
      container.append(info);
      return;
    }
    const list = document.createElement('ul');
    list.className = 'demo-list';
    current.forEach(item => {
      const row = document.createElement('li');
      row.textContent = `${item.quantity} × ${item.name} · ${format(item.quantity * item.price)}`;
      list.append(row);
    });
    info.textContent = `Subtotal de productos: ${format(total())}. No incluye domicilio. No se realizan pedidos ni pagos.`;
    const clearButton = document.createElement('button');
    clearButton.type = 'button';
    clearButton.className = 'demo-cart-clear';
    clearButton.textContent = 'Vaciar carrito';
    clearButton.addEventListener('click', () => { clear(); render(container, onChange); onChange(); });
    container.append(list, info, clearButton);
  }
  window.VelziaMockCart = { getIds, items, total, add, clear, render, format };
})();
