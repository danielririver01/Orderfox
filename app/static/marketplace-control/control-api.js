const meta = document.querySelector('meta[name="control-api-token"]');
const token = meta?.content;
meta?.remove();
const ROOT = '/api/v1/marketplace';

export class ControlError extends Error {
  constructor(message, status = 0) { super(message); this.status = status; }
}

export async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(ROOT + path, { ...options, credentials: 'same-origin', cache: 'no-store',
      headers: { Accept: 'application/json', Authorization: `Bearer ${token}`, ...options.headers } });
  } catch {
    throw new ControlError('No se pudo consultar el servidor. Comprueba tu conexión.');
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload?.success) {
    const message = response.status === 401 ? 'Tu sesión ha vencido. Recarga Control para continuar.'
      : response.status === 403 ? 'Tu cuenta no tiene permiso para esta operación.'
        : payload?.message || payload?.error || 'El servidor no pudo completar la operación.';
    throw new ControlError(message, response.status);
  }
  return payload.data;
}

export async function loadDocument(id, kind) {
  let response;
  try {
    response = await fetch(`${ROOT}/operator/dossiers/${id}/documents/${kind}`, {
      headers: { Authorization: `Bearer ${token}` }, cache: 'no-store', credentials: 'same-origin',
    });
  } catch { throw new ControlError('No se pudo cargar el documento. Comprueba tu conexión.'); }
  if (!response.ok) throw new ControlError(response.status === 401
    ? 'Tu sesión ha vencido. Recarga Control.' : 'No se pudo abrir el documento privado.', response.status);
  const mime = response.headers.get('Content-Type')?.split(';')[0];
  if (!['application/pdf', 'image/jpeg', 'image/png'].includes(mime)) {
    throw new ControlError('El formato del documento no es compatible.');
  }
  return { url: URL.createObjectURL(await response.blob()), mime };
}
