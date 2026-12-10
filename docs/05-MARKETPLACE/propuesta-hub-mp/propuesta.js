const template = document.getElementById('phone-template');
const selector = document.getElementById('preview-state');
const primary = document.getElementById('primary-phone');
const connected = document.getElementById('connected-phone');
const dialog = document.getElementById('disconnect-dialog');
const message = document.getElementById('preview-message');
let disconnectTarget = null;
const states = {
  disconnected: { title: 'Conecta tu Mercado Pago.', intro: 'Recibe los pagos directamente en la cuenta de tu comercio.', label: 'Sin conectar', icon: 'link', note: 'Conecta tu cuenta para habilitar los cobros en línea.', main: 'Conectar cuenta', secondary: 'Consultar estado', hint: 'Se abrirá Mercado Pago para autorizar el acceso.' },
  connected: { title: 'Tu cuenta está conectada.', intro: 'Consulta el estado de conexión de Mercado Pago de tu comercio.', label: 'Conexión activa', icon: 'check', note: 'La conexión permite iniciar cobros en este entorno de prueba.', main: 'Consultar estado', secondary: 'Desconectar cuenta', hint: 'Los pagos y sus estados se confirman desde el servidor.' },
  waiting: { title: 'Termina la autorización.', intro: 'Autoriza el acceso en Mercado Pago y vuelve a Hub para consultar.', label: 'Por confirmar', icon: 'open_in_new', note: 'Abrir Mercado Pago no confirma que tu cuenta esté conectada.', main: 'Consultar estado', secondary: 'Volver sin conectar', hint: 'No vuelvas a conectar solo porque tarda en responder.' },
  loading: { title: 'Consultando tu cuenta.', intro: 'Estamos comprobando el estado actualizado de la conexión.', label: 'Consultando…', icon: 'hourglass_empty', note: 'Espera la confirmación antes de realizar otra acción.', main: 'Consultando…', secondary: 'Consultar estado', hint: 'Un estado anterior no confirma la conexión actual.' },
  reconnect_required: { title: 'Vuelve a conectar tu cuenta.', intro: 'La conexión necesita una nueva autorización para iniciar cobros.', label: 'Requiere atención', icon: 'link_off', note: 'Los pagos anteriores y su historial se conservan.', main: 'Conectar de nuevo', secondary: 'Consultar estado', hint: 'Autoriza el acceso desde tu cuenta de Mercado Pago.' },
  error: { title: 'No pudimos consultar tu cuenta.', intro: 'Comprueba la conexión y vuelve a consultar el estado.', label: 'Sin confirmar', icon: 'info', note: 'No damos por conectada ni desconectada tu cuenta sin confirmación.', main: 'Reintentar consulta', secondary: 'Volver a mi comercio', hint: 'Consultar no repite la autorización ni inicia un cobro.', notice: 'Si una acción no respondió, consulta el estado antes de repetirla.' },
};
function render(phone, name) {
  const value = states[name]; phone.dataset.state = name;
  for (const [field, text] of Object.entries({ title: value.title, intro: value.intro, status: value.label, icon: value.icon, 'card-note': value.note, hint: value.hint })) phone.querySelector(`[data-field="${field}"]`).textContent = text;
  const button = phone.querySelector('[data-action="main"]');
  button.replaceChildren(document.createTextNode(value.main));
  const icon = document.createElement('i'); icon.className = 'icon'; icon.setAttribute('aria-hidden', 'true'); icon.textContent = name === 'disconnected' || name === 'reconnect_required' ? 'north_east' : 'refresh'; button.append(icon);
  const secondary = phone.querySelector('[data-action="secondary"]'); secondary.textContent = value.secondary;
  button.disabled = secondary.disabled = name === 'loading';
  const notice = phone.querySelector('[data-field="notice"]'); notice.hidden = !value.notice; notice.textContent = value.notice || '';
  if (phone === primary) selector.value = name;
}
for (const phone of [primary, connected]) {
  phone.append(template.content.cloneNode(true));
  phone.querySelector('.back').addEventListener('click', () => { message.textContent = 'Simulación: volvería al panel de tu comercio. No se modifica el alta.'; });
  phone.querySelector('[data-action="main"]').addEventListener('click', () => {
    const current = phone.dataset.state;
    render(phone, current === 'disconnected' || current === 'reconnect_required' ? 'waiting' : current === 'waiting' ? 'connected' : current === 'error' ? 'disconnected' : 'connected');
    message.textContent = 'Vista de muestra. No se ha enviado ninguna solicitud a Mercado Pago.';
  });
  phone.querySelector('[data-action="secondary"]').addEventListener('click', () => {
    if (phone.dataset.state === 'connected') { disconnectTarget = phone; dialog.showModal(); }
    else if (phone.dataset.state === 'waiting') render(phone, 'disconnected');
    else message.textContent = 'Simulación: aquí se consultaría el estado o se volvería al panel.';
  });
}
selector.addEventListener('change', () => render(primary, selector.value));
document.getElementById('cancel-disconnect').addEventListener('click', () => { dialog.close(); disconnectTarget = null; });
document.getElementById('confirm-disconnect').addEventListener('click', () => {
  if (disconnectTarget) render(disconnectTarget, 'disconnected');
  dialog.close(); disconnectTarget = null;
  message.textContent = 'Desconexión de muestra. No se ha desconectado ni cerrado nada en Mercado Pago.';
});
render(primary, 'disconnected'); render(connected, 'connected');
