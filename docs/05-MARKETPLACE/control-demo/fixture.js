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
