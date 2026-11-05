'use strict';
const input = document.querySelector('#search-input');
const form = document.querySelector('#search-form');
const clearButton = document.querySelector('#clear-search');
const resetButton = document.querySelector('#reset-search');
const cards = [...document.querySelectorAll('.result-card')];
const filters = [...document.querySelectorAll('.filter')];
const count = document.querySelector('#results-count');
const title = document.querySelector('#results-title');
const empty = document.querySelector('#empty-state');
const toast = document.querySelector('#toast');
let activeFilter = 'todos';
let toastTimer;

function normalize(value) {
  return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
}
function render() {
  const query = normalize(input.value);
  let visible = 0;
  for (const card of cards) {
    const matchesQuery = !query || normalize(card.dataset.search).includes(query);
    const matchesType = activeFilter === 'todos' || card.dataset.type === activeFilter;
    card.hidden = !(matchesQuery && matchesType);
    if (!card.hidden) visible += 1;
  }
  clearButton.hidden = input.value.length === 0;
  title.textContent = query ? 'Resultados' : 'Para descubrir';
  count.textContent = `${visible} ${visible === 1 ? 'resultado' : 'resultados'} de ejemplo`;
  empty.hidden = visible !== 0;
}
function selectFilter(value) {
  activeFilter = value;
  filters.forEach(button => {
    const active = button.dataset.filter === value;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', String(active));
  });
  render();
}
form.addEventListener('submit', event => { event.preventDefault(); input.blur(); });
input.addEventListener('input', render);
clearButton.addEventListener('click', () => { input.value = ''; render(); input.focus(); });
resetButton.addEventListener('click', () => { input.value = ''; selectFilter('todos'); input.focus(); });
filters.forEach(button => button.addEventListener('click', () => selectFilter(button.dataset.filter)));
document.querySelectorAll('.suggestion-chip').forEach(button => button.addEventListener('click', () => {
  input.value = button.dataset.query;
  selectFilter('todos');
}));
document.querySelectorAll('.unavailable').forEach(button => button.addEventListener('click', () => {
  toast.textContent = `${button.dataset.label}: pantalla pendiente de diseño`;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 2400);
}));
render();
