/* Personalización ficticia de un producto de ejemplo. No se envían pedidos. */
(() => {
  const cart = window.VelziaMockCart;
  const minus = document.querySelector('#btnQtyMinus');
  const plus = document.querySelector('#btnQtyPlus');
  const counter = document.querySelector('#qtyCounter');
  const total = document.querySelector('#totalPriceDisplay');
  const addButton = document.querySelector('#btnAddToCart');
  const choices = [...document.querySelectorAll('input[name="ramen_extras"]')];
  const sizes = [...document.querySelectorAll('input[name="ramen_size"]')];
  const chips = [...document.querySelectorAll('.spice-chip')];
  const notes = document.querySelector('#kitchenNotes');
  const notice = document.createElement('p');
  notice.id = 'storage-notice';
  notice.setAttribute('role', 'alert');
  notice.hidden = true;
  document.querySelector('aside > div').before(notice);
  let quantity = 1;
  let spice = 'suave';
  function selection() {
    return { size: document.querySelector('input[name="ramen_size"]:checked')?.value,
      extras: choices.filter(item => item.checked).map(item => item.value), spice, notes: notes.value };
  }
  function update() {
    counter.textContent = String(quantity);
    minus.disabled = quantity === 1;
    plus.disabled = quantity === 99;
    const chosen = choices.filter(item => item.checked).length;
    choices.forEach(item => { item.disabled = !item.checked && chosen >= 3; });
    const price = cart.ramenPrice(selection());
    total.textContent = price === null ? '—' : cart.format(price * quantity);
    addButton.classList.toggle('compact-amount', total.textContent.length > 7);
  }
  minus.addEventListener('click', () => { if (quantity > 1) quantity--; update(); });
  plus.addEventListener('click', () => { if (quantity < 99) quantity++; update(); });
  sizes.forEach(input => input.addEventListener('change', update));
  choices.forEach(input => input.addEventListener('change', update));
  chips.forEach(chip => chip.addEventListener('click', () => {
    spice = chip.dataset.spice;
    chips.forEach(item => {
      const selected = item === chip;
      item.setAttribute('aria-pressed', String(selected));
      item.classList.toggle('bg-inverse-surface', selected);
      item.classList.toggle('text-inverse-on-surface', selected);
      item.classList.toggle('shadow-sm', selected);
      item.classList.toggle('bg-surface-container-low', !selected);
      item.classList.toggle('text-on-surface', !selected);
    });
    update();
  }));
  addButton.addEventListener('click', () => {
    if (!cart.addRamen(selection(), quantity)) {
      notice.textContent = 'No se pudo guardar esta selección de ejemplo en la sesión.';
      notice.hidden = false;
      return;
    }
    window.location.href = '../comercio/';
  });
  update();
})();
