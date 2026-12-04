'use strict';
const select = (selector) => document.querySelector(selector);
select('#hub-start').addEventListener('click', () => {
  select('#hub-welcome').hidden = true;
  select('#hub-documents').hidden = false;
  select('#hub-back').focus();
});
select('#hub-back').addEventListener('click', () => {
  select('#hub-documents').hidden = true;
  select('#hub-welcome').hidden = false;
  select('#hub-start').focus();
});
for (const [selector, text] of [
  ['#accept-offer', 'Simulación: oferta aceptada. No se ha asignado ninguna entrega real.'],
  ['#decline-offer', 'Simulación: oferta rechazada sin penalización. No hay una operación real.'],
]) {
  select(selector).addEventListener('click', () => {
    select('#rider-result').hidden = false;
    select('#rider-result').textContent = text;
  });
}
select('#search').addEventListener('input', (event) => {
  const query = event.target.value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  let visible = 0;
  document.querySelectorAll('[data-name]').forEach((row) => {
    row.hidden = !row.dataset.name.includes(query);
    if (!row.hidden) visible++;
  });
  select('#no-results').hidden = visible > 0;
});
let reviewTrigger;
document.querySelectorAll('[data-review]').forEach((button) => {
  button.addEventListener('click', () => {
    reviewTrigger = button;
    select('#review-name').textContent = button.dataset.review;
    select('#queue').hidden = true;
    select('.queue-toolbar').hidden = true;
    select('#review-detail').hidden = false;
    select('#decision').textContent = '';
    select('#reason').value = '';
    document.querySelectorAll('.review-checks input').forEach((input) => { input.checked = false; });
    select('#close-review').focus();
  });
});
select('#close-review').addEventListener('click', () => {
  select('#review-detail').hidden = true;
  select('#queue').hidden = false;
  select('.queue-toolbar').hidden = false;
  reviewTrigger?.focus();
});
select('#preview-decision').addEventListener('click', () => {
  const favorable = [...document.querySelectorAll('.review-checks input')].every((input) => input.checked);
  select('#decision').textContent = !select('#reason').value.trim()
    ? 'Añade un motivo antes de revisar el resultado.'
    : favorable
      ? 'Resultado propuesto: aprobación. Es una muestra visual; no se activa ningún comercio.'
      : 'Resultado propuesto: observado para corregir. Es una muestra visual; no se guarda ninguna decisión.';
});
