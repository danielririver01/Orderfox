// Generado por scripts/testing/build_control_demo.py.
// Datos exclusivamente ficticios. Sin fetch, credenciales, almacenamiento ni API.
const demoStores = [
  { store_id: 101, name: 'Café del Parque · muestra', address: 'Dirección ficticia · Riosucio', lat: 5.422, lng: -75.702, category_ids: [1], business_hours: [{ weekday: 0, opens_at: '08:00', closes_at: '18:00' }] },
  { store_id: 102, name: 'Tienda La Esquina · muestra', address: 'Dirección ficticia · zona centro', lat: 5.422, lng: -75.702, category_ids: [2], business_hours: [{ weekday: 1, opens_at: '09:00', closes_at: '19:00' }] },
];
const demoRecords = demoStores.map((store, i) => ({
  id: i + 1, restaurant_id: store.store_id, status: 'pending', accepted_at: '2026-12-04T15:00:00Z',
  evidence: { legal_name: `Persona ficticia ${i + 1}`, document_id: 'MUESTRA-SIN-VALIDEZ', email: `muestra${i + 1}@example.test`,
    contract: { version: 'DEMO · sin validez comercial' }, documents: [{ kind: 'identity' }, { kind: 'selfie' }] },
}));
const demoCases = demoRecords.map((dossier, i) => ({
  id: i + 1, dossier_id: dossier.id, restaurant_id: dossier.restaurant_id, status: 'open',
  title: i ? 'Posible cuenta duplicada' : 'Datos no coinciden',
  finding: i ? 'El documento está vinculado a otra cuenta.' : 'El nombre del responsable no coincide con el documento.',
  to_resolve: i ? 'Aclarar si es el mismo responsable o una suplantación.' : 'Confirmar quién representa al comercio.',
  checks: { identity_matches: i ? 'passed' : 'attention', selfie_matches: 'passed', documents_valid: 'passed' },
  created_at: dossier.accepted_at, source: 'synthetic', source_reference: `resultado-ficticio-${i + 1}`,
  dossier, profile: demoStores[i],
}));
async function request(path, options = {}) {
  if (path === '/operator/exceptions') return demoCases.filter(row => row.status === 'open');
  if (path === '/categories') return [{ id: 1, name: 'Cafetería de muestra' }, { id: 2, name: 'Tienda de muestra' }];
  const match = /^\/operator\/exceptions\/(\d+)\/resolve$/.exec(path);
  if (match && options.method === 'POST') {
    const row = demoCases.find(item => item.id === Number(match[1]));
    const body = JSON.parse(options.body);
    if (!row || !body.reason?.trim()) throw new Error('Escribe el motivo de la simulación.');
    if (!['approve', 'reject'].includes(body.decision) || row.status !== 'open') throw new Error('Decisión no válida.');
    if (body.decision === 'approve' && (body.confirmations?.exception_resolved !== true || Object.entries(row.checks).some(
      ([key, value]) => value === 'attention' && body.confirmations?.[key] !== true))) throw new Error('Resuelve primero las alertas.');
    row.status = 'resolved'; row.decision = body.decision;
    return row;
  }
  throw new Error('Esta acción no está disponible en la demostración.');
}
async function loadDocument(id, kind) {
  if (!demoRecords.some(row => row.id === id) || !['identity', 'selfie'].includes(kind)) throw new Error('Muestra no disponible.');
  const title = kind === 'identity' ? 'DOCUMENTO FICTICIO' : 'SELFIE FICTICIA';
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500" viewBox="0 0 800 500"><rect width="800" height="500" fill="#f3f5f7"/><rect x="30" y="30" width="740" height="440" rx="24" fill="#15191e"/><rect x="70" y="75" width="100" height="12" rx="6" fill="#c4f45d"/><text x="70" y="160" fill="white" font-size="32" font-family="sans-serif">${title}</text><text x="70" y="225" fill="#c4f45d" font-size="22" font-family="sans-serif">Sin identidad ni documentos reales</text><text x="70" y="340" fill="white" font-size="18" font-family="sans-serif">Solo para explorar la interfaz de Velzia Control.</text><text x="70" y="390" fill="#a7b0ba" font-size="18" font-family="sans-serif">MUESTRA SIN VALIDEZ</text></svg>`;
  return { url: URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' })), mime: 'image/svg+xml' };
}


const $ = selector => document.querySelector(selector);
const kinds = { identity: 'Documento de identidad', rut: 'RUT', bank_account: 'Cuenta bancaria', selfie: 'Selfie' };
const checkLabels = { identity_matches: 'Identidad y datos', selfie_matches: 'Selfie e identidad', documents_valid: 'Documentos' };
let records = [], categories = [], selected = null, trigger = null;
let busy = false, uncertain = false, decision = null, objectUrl = null, documentGeneration = 0;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function message(text) { $('#message').textContent = text; }
function setState(title, detail) {
  $('#list-state').replaceChildren(node('h2', title), node('p', detail));
  $('#list-state').hidden = false; $('#cards').hidden = true;
}
function readableDate(value) {
  const date = new Date(value);
  return value && !Number.isNaN(date.getTime())
    ? new Intl.DateTimeFormat('es-CO', { dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC' }).format(date) + ' UTC' : 'Sin fecha';
}
function card(row) {
  const name = row.profile.name;
  const article = node('article', undefined, 'exception-card'); article.setAttribute('role', 'listitem');
  const open = node('button', undefined, 'case-open'); open.type = 'button';
  open.setAttribute('aria-label', `Ver detalles de ${name}`);
  const header = node('span', undefined, 'case-header'), identity = node('span', undefined, 'case-identity');
  identity.append(node('strong', name, 'case-name'), node('span', 'Comercio · ' + readableDate(row.created_at), 'case-date'));
  header.append(node('span', name.slice(0, 2).toUpperCase(), 'merchant-avatar'), identity, node('span', row.title, 'case-badge'));
  open.append(header, node('span', 'QUÉ ENCONTRÓ EL SISTEMA', 'case-label'), node('span', row.finding, 'case-copy'),
    node('span', 'QUÉ DEBES RESOLVER', 'case-label'), node('span', row.to_resolve, 'case-copy'), node('span', 'Ver detalles →', 'case-details'));
  open.addEventListener('click', () => openReview(row, open));
  const actions = node('div', undefined, 'case-actions');
  for (const [value, label] of [['reject', 'Rechazar'], ['approve', 'Aprobar']]) {
    const button = node('button', label, value === 'approve' ? 'primary' : 'reject'); button.type = 'button';
    button.setAttribute('aria-label', `${label} ${name}`);
    button.addEventListener('click', () => openReview(row, button, value)); actions.append(button);
  }
  article.append(open, actions); return article;
}
function renderList() {
  $('#count').textContent = records.length; $('#nav-count').textContent = records.length;
  const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const query = normalize($('#search').value.trim());
  const filtered = records.filter(row => normalize(`${row.profile.name} ${row.title} ${row.finding} ${row.id}`).includes(query));
  $('#cards').replaceChildren(...filtered.map(card));
  if (!filtered.length) {
    setState(records.length ? 'No hay coincidencias' : 'Sin excepciones por resolver.', records.length
      ? 'Busca otro comercio o hallazgo.' : 'Las solicitudes sin resultado siguen pendientes de verificación; no aparecen como excepciones humanas.');
  } else { $('#list-state').hidden = true; $('#cards').hidden = false; }
}
async function refresh() {
  if (busy) return;
  $('#refresh').disabled = true; $('#search').disabled = true;
  setState('Consultando excepciones…', 'Buscando únicamente casos que necesitan una decisión humana.');
  try {
    const [cases, categoryList] = await Promise.all([request('/operator/exceptions'), request('/categories')]);
    if (!Array.isArray(cases) || !Array.isArray(categoryList) || cases.some(row => !row.profile?.name || !row.dossier?.id
      || row.dossier.id !== row.dossier_id || !Array.isArray(row.profile.category_ids) || !Array.isArray(row.profile.business_hours)
      || !Array.isArray(row.dossier.evidence?.documents) || typeof row.finding !== 'string' || typeof row.to_resolve !== 'string'
      || Object.keys(checkLabels).some(key => !['passed', 'attention'].includes(row.checks?.[key])))) throw new Error('La respuesta del servidor no es válida.');
    records = cases; categories = categoryList; renderList();
  } catch (error) {
    records = []; categories = []; $('#cards').replaceChildren(); $('#count').textContent = '—'; $('#nav-count').textContent = '—';
    setState('No pudimos cargar las excepciones', error.message);
  } finally { $('#refresh').disabled = false; $('#search').disabled = false; }
}
function details(target, entries) {
  target.replaceChildren();
  for (const [label, value] of entries) { const row = node('div'); row.append(node('dt', label), node('dd', value || 'No disponible')); target.append(row); }
}
function closeDocument() {
  documentGeneration++; $('#document-viewer').hidden = true; $('#document-viewer').removeAttribute('src');
  $('#close-document').hidden = true; $('#pdf-notice').hidden = true; $('#download-document').hidden = true;
  $('#download-document').removeAttribute('href');
  if (objectUrl) URL.revokeObjectURL(objectUrl); objectUrl = null;
}
function showDocuments(row) {
  $('#documents').replaceChildren();
  for (const doc of row.dossier.evidence.documents || []) {
    if (!kinds[doc.kind]) continue;
    const button = node('button', kinds[doc.kind]); button.type = 'button';
    button.addEventListener('click', async () => {
      closeDocument(); const generation = documentGeneration;
      button.disabled = true; message('Cargando documento privado…');
      try {
        const { url, mime } = await loadDocument(row.dossier_id, doc.kind);
        if (generation !== documentGeneration) { URL.revokeObjectURL(url); return; }
        objectUrl = url;
        if (mime === 'application/pdf') $('#pdf-notice').hidden = false;
        else { $('#document-viewer').src = url; $('#document-viewer').hidden = false; }
        $('#download-document').href = url;
        $('#download-document').download = `expediente-${row.dossier_id}-${doc.kind}.${mime === 'application/pdf' ? 'pdf' : mime === 'image/png' ? 'png' : mime === 'image/svg+xml' ? 'svg' : 'jpg'}`;
        $('#download-document').hidden = false; $('#close-document').hidden = false;
        message('Documento privado disponible. Ciérralo al terminar.');
      } catch (error) { if (generation === documentGeneration) message(error.message); }
      finally { button.disabled = false; }
    });
    $('#documents').append(button);
  }
}
function completeProfile() {
  const p = selected?.profile;
  return !!(p?.address && Number.isFinite(p.lat) && Number.isFinite(p.lng) && p.category_ids?.length && p.business_hours?.length);
}
function confirmations() { return Object.fromEntries([...$('#confirmations').querySelectorAll('input')].map(input => [input.name, input.checked])); }
function outcome() {
  if (!selected) return;
  const ready = Object.values(confirmations()).every(Boolean) && completeProfile();
  $('#approve').disabled = busy || uncertain || !ready;
  $('#reject').disabled = busy || uncertain;
  $('#outcome').textContent = uncertain ? 'Resultado incierto: vuelve a la lista y consulta antes de decidir de nuevo.'
    : !completeProfile() ? 'El perfil está incompleto. No se puede aprobar.'
      : ready ? 'Las alertas están confirmadas. Puedes aprobar o rechazar con un motivo.' : 'Para aprobar, primero resuelve y confirma las alertas indicadas arriba.';
}
function showFindings(row) {
  $('#system-title').textContent = row.title; $('#system-finding').textContent = row.finding;
  $('#to-resolve').textContent = row.to_resolve;
  const source = { truora: 'Truora', appeal: 'Revisión solicitada por el comercio', synthetic: 'Verificador sintético · solo pruebas' }[row.source] || 'Resultado registrado';
  $('#verification-source').textContent = `${source} · ${row.source_reference} · ${readableDate(row.created_at)}`;
  $('#system-checks').replaceChildren(); $('#confirmations').replaceChildren();
  for (const [key, label] of Object.entries(checkLabels)) {
    const passed = row.checks[key] === 'passed';
    const item = node('li', undefined, passed ? 'check-passed' : 'check-attention');
    item.append(node('span', passed ? '✓' : '!'), node('span', `${label}: ${passed ? 'favorable' : 'necesita tu revisión'}`));
    $('#system-checks').append(item);
    if (!passed) addConfirmation(key, `He contrastado y resuelto: ${label.toLowerCase()}.`);
  }
  addConfirmation('exception_resolved', 'He revisado la evidencia y resuelto la excepción indicada.');
}
function addConfirmation(key, text) {
  const label = node('label', undefined, 'check'), input = node('input'); input.type = 'checkbox'; input.name = key;
  label.append(input, node('span', text)); $('#confirmations').append(label);
}
function openReview(row, button, intent = null) {
  selected = row; trigger = button; uncertain = false; decision = null; closeDocument(); $('#review-form').reset();
  $('#store-name').textContent = row.profile.name;
  const p = row.profile, evidence = row.dossier.evidence;
  details($('#profile'), [['Dirección', p.address], ['Pin (latitud, longitud)', p.lat === null || p.lng === null ? null : `${p.lat}, ${p.lng}`],
    ['Categorías', p.category_ids.map(id => categories.find(c => c.id === id)?.name || 'Sin información').join(', ')],
    ['Horarios', p.business_hours.map(h => `${['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'][h.weekday]} ${h.opens_at}–${h.closes_at}`).join(' · ')]]);
  details($('#evidence'), [['Nombre legal', evidence.legal_name], ['Identificación', evidence.document_id], ['Correo', evidence.email],
    ['Aceptación', readableDate(row.dossier.accepted_at)], ['Versión del acuerdo', evidence.contract?.version]]);
  showFindings(row); showDocuments(row); message(''); $('#list').hidden = true; $('#detail').hidden = false;
  outcome(); $('#review-intent').textContent = intent === 'approve' ? 'Revisa las alertas para aprobar este comercio.'
    : intent === 'reject' ? 'Explica el motivo para rechazar esta solicitud.' : 'Revisa el hallazgo y decide con la evidencia a la vista.';
  if (intent === 'reject') $('#reason').focus(); else if (intent === 'approve') $('#confirmations input').focus(); else $('#back').focus();
}
function leaveReview() {
  if (busy) return;
  closeDocument(); $('#detail').hidden = true; $('#list').hidden = false; selected = null; decision = null;
  message(''); if (trigger?.isConnected) trigger.focus();
}
$('#review-form').addEventListener('change', outcome);
$('#review-form').addEventListener('submit', event => {
  event.preventDefault(); outcome();
  const value = event.submitter?.dataset.decision;
  if (busy || uncertain || !['approve', 'reject'].includes(value) || (value === 'approve' && $('#approve').disabled)) return;
  if (!$('#reason').value.trim()) { $('#reason').setCustomValidity('Escribe el motivo de tu decisión.'); $('#reason').reportValidity(); return; }
  decision = value;
  $('#confirm-title').textContent = value === 'approve' ? '¿Aprobar este comercio?' : '¿Rechazar esta solicitud?';
  $('#confirm-description').textContent = value === 'approve' ? 'Simulación: el comercio quedaría aprobado. No se publicará ningún comercio real.'
    : 'La solicitud quedará rechazada con este motivo. El comercio no se publicará y podrá corregir y volver a enviar.';
  $('#confirm-reason').textContent = $('#reason').value.trim();
  $('#confirm').textContent = value === 'approve' ? 'Sí, aprobar comercio' : 'Sí, rechazar solicitud';
  $('#confirm').className = value === 'approve' ? 'primary' : 'reject'; $('#confirmation').showModal(); $('#cancel').focus();
});
$('#reason').addEventListener('input', () => $('#reason').setCustomValidity(''));
$('#confirm').addEventListener('click', async () => {
  if (!selected || busy || uncertain || !decision) return;
  const chosen = decision, body = { decision: chosen, reason: $('#reason').value.trim(), confirmations: confirmations() };
  busy = true; $('#confirmation').close(); $('#back').disabled = true; $('#reason').disabled = true;
  $('#confirmations').disabled = true; outcome();
  try {
    await request(`/operator/exceptions/${selected.id}/resolve`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    busy = false; leaveReview(); await refresh();
    message(chosen === 'approve' ? 'Simulación local completada. Comercio aprobado.' : 'Simulación local completada. Solicitud rechazada con motivo.');
    $('#refresh').focus();
  } catch (error) {
    uncertain = !error.status || error.status >= 500;
    message(uncertain ? 'No pudimos confirmar si se guardó la decisión. Vuelve a la lista y consulta su estado antes de repetirla.' : error.message);
  } finally { busy = false; $('#back').disabled = false; $('#reason').disabled = false; $('#confirmations').disabled = false; outcome(); }
});
$('#cancel').addEventListener('click', () => { decision = null; $('#confirmation').close(); });
$('#confirmation').addEventListener('cancel', () => { decision = null; });
$('#close-document').addEventListener('click', closeDocument);
$('#back').addEventListener('click', async () => { const reload = uncertain; leaveReview(); if (reload) await refresh(); });
$('#search').addEventListener('input', renderList);
$('#refresh').addEventListener('click', () => { message(''); void refresh(); });
window.addEventListener('pagehide', closeDocument);
void refresh();
