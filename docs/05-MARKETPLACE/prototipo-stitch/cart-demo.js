/* Carrito ficticio, solo por sesión; nunca procesa pedidos ni pagos. */
(() => {
  const catalog = {
    shoyu: { name: 'Shoyu Ramen', price: 12500 },
    tonkotsu: { name: 'Tonkotsu Black Garlic', price: 14200 },
    miso: { name: 'Miso Spicy Ramen', price: 13800 },
    gyoza: { name: 'Gyoza de Cerdo', price: 6900 }
  };
  const sizes = { regular: { label: 'Regular', price: 0 }, grande: { label: 'Grande', price: 2500 } };
  const extras = {
    egg: { label: 'Huevo Ajitsuke adicional', price: 1500 },
    oil: { label: 'Aceite picante de sésamo y chile', price: 800 },
    chashu: { label: 'Chashu de cerdo extra', price: 2200 },
    bamboo: { label: 'Brotes tiernos de bambú', price: 1000 }
  };
  const spices = { sin: 'Sin picante', suave: 'Suave', medio: 'Medio', extremo: 'Extremo' };
  const key = 'velzia-demo-cart-v1';
  let memory = [];
  const format = amount => '$' + amount.toLocaleString('es-CO');
  function normalizeOptions(value) {
    if (!value || !Object.hasOwn(sizes, value.size) || !Object.hasOwn(spices, value.spice) || !Array.isArray(value.extras)) return null;
    const selected = [...new Set(value.extras)];
    if (selected.length > 3 || selected.some(id => !Object.hasOwn(extras, id))) return null;
    selected.sort((a, b) => Object.keys(extras).indexOf(a) - Object.keys(extras).indexOf(b));
    const notes = typeof value.notes === 'string' ? value.notes.trim().slice(0, 500) : '';
    return { size: value.size, extras: selected, spice: value.spice, notes };
  }
  function entryFrom(value) {
    if (typeof value === 'string' && Object.hasOwn(catalog, value)) return { id: value, options: null };
    if (value && typeof value.id === 'string' && Object.hasOwn(catalog, value.id) && value.options === null) return { id: value.id, options: null };
    if (!value || value.id !== 'shoyu') return null;
    const options = normalizeOptions(value.options);
    return options ? { id: 'shoyu', options } : null;
  }
  function getEntries() {
    try {
      const raw = sessionStorage.getItem(key);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.map(entryFrom).filter(Boolean) : [];
    } catch { return memory.map(entryFrom).filter(Boolean); }
  }
  function save(entries) {
    memory = entries.slice();
    try { sessionStorage.setItem(key, JSON.stringify(entries)); return true; } catch { return false; }
  }
  function getIds() { return getEntries().map(entry => entry.id); }
  function priceOf(entry) {
    if (!entry.options) return catalog[entry.id].price;
    const { size, extras: chosen } = entry.options;
    return catalog.shoyu.price + sizes[size].price + chosen.reduce((sum, id) => sum + extras[id].price, 0);
  }
  function ramenPrice(options) {
    const normalized = normalizeOptions(options);
    return normalized ? priceOf({ id: 'shoyu', options: normalized }) : null;
  }
  function items() {
    const counts = new Map();
    getEntries().forEach(entry => {
      const key = JSON.stringify(entry);
      if (!counts.has(key)) counts.set(key, { ...entry, ...catalog[entry.id], unitPrice: priceOf(entry), quantity: 0 });
      counts.get(key).quantity++;
    });
    return [...counts.values()];
  }
  function total() { return getEntries().reduce((sum, entry) => sum + priceOf(entry), 0); }
  function add(id) {
    if (!Object.hasOwn(catalog, id)) return false;
    const entries = getEntries();
    entries.push(id);
    return save(entries);
  }
  function addRamen(options, quantity) {
    const normalized = normalizeOptions(options);
    if (!normalized || !Number.isInteger(quantity) || quantity < 1 || quantity > 99) return false;
    const entries = getEntries();
    for (let i = 0; i < quantity; i++) entries.push({ id: 'shoyu', options: normalized });
    return save(entries);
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
      row.textContent = `${item.quantity} × ${item.name} · ${format(item.quantity * item.unitPrice)}`;
      if (item.options) {
        const details = document.createElement('span');
        details.className = 'demo-item-details';
        const chosen = item.options.extras.map(id => extras[id].label);
        details.textContent = [sizes[item.options.size].label, spices[item.options.spice], ...chosen,
          item.options.notes ? `Notas: ${item.options.notes}` : ''].filter(Boolean).join(' · ');
        row.append(details);
      }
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
  window.VelziaMockCart = { getIds, items, total, add, addRamen, ramenPrice, clear, render, format };
})();
