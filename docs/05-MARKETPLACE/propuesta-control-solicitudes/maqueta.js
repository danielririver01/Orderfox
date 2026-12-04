'use strict';
// Datos íntegramente sintéticos. Sin red, almacenamiento ni decisiones reales.
const $ = (selector) => document.querySelector(selector);
const checkNames = ['identity_matches', 'selfie_matches', 'documents_valid', 'bank_account_matches'];
const initial = [
  { id: 'MUESTRA-001', name: 'Café La Esquina', category: 'Cafetería', initials: 'CE' },
  { id: 'MUESTRA-002', name: 'Pan de Pueblo', category: 'Panadería', initials: 'PP' },
  { id: 'MUESTRA-003', name: 'Mercado del Barrio', category: 'Supermercado', initials: 'MB' },
];
let cases = [];
let selected = null;
let scenario = 'normal';
let decisions = 0;
const blocked = () => ['loading', 'offline', 'forbidden', 'uncertain', 'error'].includes(scenario);
const values = () => checkNames.map((name) => $('#' + name).value);
const result = () => values().every((value) => value === 'yes') ? 'approved' : 'observed';
function message(text, error = false) {
  $('#feedback').textContent = text;
  $('#feedback').hidden = !text;
  $('#feedback').dataset.error = String(error);
}
function showQueue() {
  selected = null;
  $('#detail').hidden = true;
  $('#detail-crumb').hidden = true;
  $('#queue').hidden = false;
  renderQueue();
  $('#queue-title').focus({ preventScroll: true });
}
function renderQueue() {
  const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const pending = cases.filter((row) => row.status === 'pending');
  const rows = pending.filter((row) => normalize(row.name).includes(normalize($('#search').value)));
  $('#pending-count').textContent = pending.length;
  $('#nav-count').textContent = pending.length;
  $('#rows').replaceChildren();
  for (const row of rows) {
    const tr = document.createElement('tr');
    // Solo estructura constante; los valores se asignan con textContent.
    tr.innerHTML = '<td><div class="store-cell"><span class="store-avatar"></span><div><strong></strong><small></small></div></div></td><td class="reference"></td><td>4 referencias<small>Archivos ficticios</small></td><td><span class="status pending">Pendiente</span></td><td><button class="open-case">Revisar<span class="icon" aria-hidden="true">arrow_forward</span></button></td>';
    tr.querySelector('.store-avatar').textContent = row.initials;
    tr.querySelector('strong').textContent = row.name;
    tr.querySelector('small').textContent = row.category + ' · muestra';
    tr.querySelector('.reference').textContent = row.id;
    const button = tr.querySelector('button');
    button.setAttribute('aria-label', 'Revisar ' + row.name);
    button.addEventListener('click', () => openCase(row.id));
    $('#rows').append(tr);
  }
  $('#list-count').textContent = rows.length + ' solicitudes de muestra en esta lista';
  const states = {
    loading: ['hourglass_empty', 'Consultando solicitudes…', 'Espera el resultado antes de tomar una decisión.'],
    empty: ['inbox', 'Todo al día.', 'No hay solicitudes pendientes de revisión en esta muestra.'],
    error: ['error_outline', 'No pudimos cargar la lista.', 'Vuelve a consultar. No se ha guardado ninguna decisión.'],
    offline: ['wifi_off', 'Estás sin conexión.', 'La revisión requiere conexión para confirmar el estado del expediente.'],
    forbidden: ['lock', 'Necesitas acceso de operador.', 'No se muestran expedientes ni documentos.'],
  };
  const state = states[scenario] || (rows.length === 0 ? ['inbox', 'No hay coincidencias.', 'Prueba otro nombre o restablece la muestra.'] : null);
  $('#table-wrap').hidden = Boolean(state);
  $('#queue-state').hidden = !state;
  $('#search').disabled = Boolean(states[scenario]);
  if (state) {
    $('#queue-state-icon').textContent = state[0];
    $('#queue-state-title').textContent = state[1];
    $('#queue-state-text').textContent = state[2];
  }
  $('#retry').hidden = scenario === 'forbidden' || scenario === 'loading';
}
function updateDecision() {
  const complete = values().every(Boolean);
  const proposed = result();
  $('#save').disabled = blocked() || !complete || !$('#reason').value.trim() || Boolean(selected?.review);
  $('#outcome strong').textContent = !complete ? 'Completa la revisión' : proposed === 'approved' ? 'Resultado propuesto: aprobada' : 'Resultado propuesto: observada';
  $('#outcome small').textContent = !complete ? 'Sin decisión automática' : proposed === 'approved' ? 'Sujeto a validación del servidor' : 'El comercio debe corregir y reenviar';
  $('#reason').disabled = blocked();
  checkNames.forEach((name) => { $('#' + name).disabled = blocked(); });
}
function showDocument(kind) {
  const names = { identity: ['badge', 'Documento de identidad'], rut: ['description', 'RUT'], bank_account: ['account_balance', 'Cuenta bancaria'], selfie: ['photo_camera', 'Selfie de verificación'] };
  $('#document-icon').textContent = names[kind][0];
  $('#document-title').textContent = names[kind][1];
  $('#document-reference').textContent = 'Referencia de muestra · ' + kind;
  document.querySelectorAll('[data-document]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.document === kind)));
}
function openCase(id) {
  if (blocked()) return;
  selected = cases.find((row) => row.id === id);
  $('#queue').hidden = true;
  $('#detail').hidden = false;
  $('#detail-crumb').hidden = false;
  $('#case-id').textContent = 'EXPEDIENTE ' + selected.id;
  $('#detail-title').textContent = selected.name;
  $('#case-meta').textContent = selected.category + ' · Riosucio · Datos ficticios';
  $('#case-status').textContent = 'Pendiente';
  $('#case-status').className = 'status pending';
  $('#review-form').hidden = false;
  $('#saved-review').hidden = true;
  $('#review-form').reset();
  $('#profile-status').textContent = scenario === 'incomplete' ? 'Faltan ubicación y horario · muestra' : 'Dirección, pin, categoría y horario de muestra';
  message(scenario === 'incomplete' ? 'Perfil de muestra incompleto: no se podrá aprobar hasta corregir sus datos.' : '');
  showDocument('identity');
  updateDecision();
  $('#detail-title').focus({ preventScroll: true });
}
function reset() {
  cases = initial.map((row) => ({ ...row, status: 'pending' }));
  decisions = 0;
  scenario = 'normal';
  $('#scenario').value = 'normal';
  $('#search').value = '';
  message('');
  showQueue();
}
$('#scenario').addEventListener('change', (event) => {
  scenario = event.target.value;
  message(scenario === 'uncertain' ? 'No sabemos si el servidor guardó la decisión. Consulta el estado antes de volver a enviarla. La maqueta no ha guardado ningún cambio.' : '');
  if (scenario === 'forbidden' || scenario === 'empty') showQueue();
  else if (selected) {
    $('#profile-status').textContent = scenario === 'incomplete' ? 'Faltan ubicación y horario · muestra' : 'Dirección, pin, categoría y horario de muestra';
    if (scenario === 'offline') message('Sin conexión. No puedes guardar una decisión.', true);
    if (scenario === 'loading') message('Consultando el estado del expediente…');
    if (scenario === 'error') message('No pudimos consultar el expediente. Conservamos tu revisión local.', true);
    updateDecision();
  } else renderQueue();
});
$('#retry').addEventListener('click', () => { scenario = 'normal'; $('#scenario').value = 'normal'; message(''); renderQueue(); });
$('#search').addEventListener('input', renderQueue);
$('#reset').addEventListener('click', reset);
$('#back').addEventListener('click', showQueue);
$('#nav-queue').addEventListener('click', () => { message(''); showQueue(); });
$('.brand').addEventListener('click', (event) => { event.preventDefault(); message(''); showQueue(); });
$('#done').addEventListener('click', showQueue);
document.querySelectorAll('[data-document]').forEach((button) => button.addEventListener('click', () => showDocument(button.dataset.document)));
$('#review-form').addEventListener('input', updateDecision);
$('#review-form').addEventListener('change', updateDecision);
$('#review-form').addEventListener('submit', (event) => {
  event.preventDefault();
  if ($('#save').disabled || !$('#review-form').reportValidity()) return;
  if (scenario === 'incomplete' && result() === 'approved') return message('Completa dirección, ubicación, categorías y horarios antes de activar. No se guardó ningún cambio.', true);
  $('#confirm-text').textContent = (result() === 'approved' ? 'Aprobada' : 'Observada') + ' · ' + selected.name + '\n\nMotivo: ' + $('#reason').value.trim() + '\n\nSolo cambia datos de esta muestra. No activa comercios.';
  $('#confirmation').showModal();
});
$('#cancel').addEventListener('click', () => $('#confirmation').close());
$('#confirm').addEventListener('click', () => {
  if (blocked() || !selected || selected.review) { $('#confirmation').close(); return; }
  selected.status = result();
  selected.review = { reason: $('#reason').value.trim(), date: new Date().toISOString() };
  decisions++;
  $('#nav-count').textContent = cases.filter((row) => row.status === 'pending').length;
  $('#confirmation').close();
  $('#review-form').hidden = true;
  $('#saved-review').hidden = false;
  $('#case-status').textContent = selected.status === 'approved' ? 'Aprobada · muestra' : 'Observada · muestra';
  $('#case-status').className = 'status ' + selected.status;
  $('#saved-decision').textContent = $('#case-status').textContent;
  $('#saved-reason').textContent = selected.review.reason;
  $('#saved-at').textContent = selected.review.date + ' · hora de simulación';
  message('Revisión guardada únicamente en la maqueta. No se envió ninguna notificación.');
});
reset();
