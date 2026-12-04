'use strict';
// Maqueta sin red, persistencia, firma ni activación real.
const $ = (selector) => document.querySelector(selector);
const screens = [...document.querySelectorAll('[data-screen]')];
const files = new Set();
const actions = ['Activar marketplace', 'Continuar', 'Revisar acuerdo', 'Enviar solicitud de muestra', 'Volver al inicio'];
const hints = ['Ya tienes tu cuenta de comercio.', 'Paso 1 · Los datos de tu negocio', 'Paso 2 · Tu información es privada', 'Paso 3 · Aceptación electrónica', 'Estado de ejemplo · No activa un comercio'];
let step = 0;
let state = 'normal';
let codeSent = false;
function notice(text, error = false) {
  $('#notice').textContent = text;
  $('#notice').hidden = !text;
  $('#notice').dataset.tone = error ? 'error' : 'normal';
}
function ready() {
  const blocked = ['loading', 'offline', 'error'].includes(state) || (step === 3 && state === 'contract');
  $('#next').disabled = blocked || (step === 3 && (!$('#consent').checked || !codeSent));
  $('#send-code').disabled = blocked || !$('#consent').checked;
}
function show(index) {
  step = Math.max(0, Math.min(4, index));
  screens.forEach((screen, i) => { screen.hidden = i !== step; });
  document.querySelectorAll('[data-jump]').forEach((button, i) => {
    if (i === step) button.setAttribute('aria-current', 'step');
    else button.removeAttribute('aria-current');
  });
  $('#back').disabled = step === 0;
  $('#next').textContent = actions[step];
  $('#action-hint').textContent = hints[step];
  $('#viewport').scrollTop = 0;
  notice('');
  applyState();
  screens[step].querySelector('h2').focus({ preventScroll: true });
}
function applyState() {
  const messages = {
    loading: 'Consultando tu solicitud… Las acciones están pausadas.',
    empty: 'Todavía no tienes una solicitud. Puedes empezar el registro.',
    error: 'No pudimos consultar tu solicitud. Conservamos lo escrito; vuelve a intentar desde el selector de revisión.',
    offline: 'Estás sin conexión. No se enviará ningún cambio.',
    contract: 'El acuerdo definitivo todavía no está publicado. No puedes aceptarlo ni enviar la solicitud.',
  };
  notice(messages[state] || '', state === 'error');
  const observed = state === 'observed';
  const approved = state === 'approved';
  const empty = state === 'empty';
  $('#status-icon').textContent = approved ? 'verified' : observed ? 'info' : empty ? 'storefront' : 'schedule';
  $('#status-title').innerHTML = approved ? 'Tu solicitud<br>fue aprobada.' : observed ? 'Un detalle<br>por corregir.' : empty ? 'Tu vitrina<br>empieza aquí.' : 'Ya estamos<br>revisando lo tuyo.';
  $('#status-description').textContent = approved ? 'La revisión de muestra está completa. La conexión de pagos y las condiciones para vender se revisan en su propio flujo.' : observed ? 'El equipo dejó una observación. Corrígela para volver a enviar tus documentos.' : empty ? 'Completa tus datos para solicitar la activación del marketplace.' : 'Recibimos tu solicitud. Nuestro equipo revisará los documentos antes de activar tu comercio.';
  $('#review-icon').textContent = approved ? 'check' : observed ? 'info' : 'schedule';
  $('#review-title').textContent = approved ? 'Revisión aprobada · muestra' : observed ? 'Requiere corrección' : 'Revisión del equipo';
  $('#review-description').textContent = approved ? 'No representa una aprobación real' : observed ? 'Ejemplo: el documento no es legible' : 'Pendiente · sin plazo prometido';
  $('.status-box').hidden = empty;
  $('#receipt').hidden = empty;
  $('#activation-note').textContent = approved ? 'No se activa ninguna venta desde esta maqueta.' : 'Tu comercio todavía no es visible en marketplace. El menú QR existente continúa igual.';
  if (step === 4) $('#next').textContent = observed ? 'Corregir documentos de muestra' : empty ? 'Empezar registro' : 'Volver al inicio';
  ready();
}
document.querySelectorAll('[data-jump]').forEach((button) => button.addEventListener('click', () => show(Number(button.dataset.jump))));
$('.brand').addEventListener('click', (event) => { event.preventDefault(); show(0); });
$('#back').addEventListener('click', () => show(step - 1));
$('#state').addEventListener('change', (event) => { state = event.target.value; applyState(); });
$('#pin').addEventListener('click', () => { $('#coordinates').hidden = !$('#coordinates').hidden; });
$('#business-form').addEventListener('submit', (event) => event.preventDefault());
function markFile(kind, name) {
  files.add(kind);
  const label = document.querySelector(`[data-file="${kind}"]`);
  label.textContent = name;
  label.closest('.document').dataset.ready = 'true';
  label.closest('.document').querySelector('.icon:last-of-type').textContent = 'check';
}
document.querySelectorAll('[data-document]').forEach((input) => input.addEventListener('change', () => {
  const file = input.files[0];
  const kind = input.dataset.document;
  if (!file) return;
  const types = kind === 'selfie' ? ['image/jpeg', 'image/png'] : ['application/pdf', 'image/jpeg', 'image/png'];
  if (!types.includes(file.type) || file.size === 0 || file.size > 3 * 1024 * 1024) {
    input.value = '';
    notice('Usa un archivo válido de hasta 3 MB. La selfie debe ser JPG o PNG.', true);
    return;
  }
  markFile(kind, file.name + ' · solo en esta maqueta');
  notice('Archivo seleccionado localmente. No se envía ni se guarda.');
}));
$('#fill').addEventListener('click', () => {
  ['identity', 'rut', 'bank_account', 'selfie'].forEach((kind) => markFile(kind, 'Documento de muestra · sin archivo real'));
  notice('Se cargaron cuatro referencias ficticias para recorrer el prototipo.');
});
$('#consent').addEventListener('change', ready);
$('#send-code').addEventListener('click', () => {
  codeSent = true;
  $('#otp-area').hidden = false;
  notice('Simulación: usa el código 000000. No se ha enviado ningún mensaje.');
  ready();
  $('#otp').focus();
});
$('#next').addEventListener('click', () => {
  if (step === 1) {
    if (!$('#business-form').reportValidity()) return;
    if (!document.querySelector('[name=category]:checked')) return notice('Selecciona al menos una categoría de muestra.', true);
  }
  if (step === 2) {
    if (!$('#legal-name').reportValidity() || !$('#document-id').reportValidity()) return;
    if (files.size !== 4) return notice('Selecciona los cuatro documentos o usa las referencias de muestra del panel de revisión.', true);
  }
  if (step === 3 && $('#otp').value !== '000000') return notice('El código de muestra es 000000. No hay validación ni envío real.', true);
  if (step === 4) {
    const target = state === 'observed' ? 2 : state === 'empty' ? 1 : 0;
    state = 'normal'; $('#state').value = 'normal'; show(target); return;
  }
  show(step + 1);
});
$('#receipt').addEventListener('click', () => $('#receipt-dialog').showModal());
$('#close-receipt').addEventListener('click', () => $('#receipt-dialog').close());
show(0);
