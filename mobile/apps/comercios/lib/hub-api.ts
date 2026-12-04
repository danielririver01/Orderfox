import { ApiError, apiBaseUrl, apiRequest } from '@velzia/api-client';
import type { ApiTokens } from '@velzia/auth';

export type Hours = { weekday: number; opens_at: string; closes_at: string };
export type MerchantProfile = {
  store_id: number; name: string; email: string; address: string | null;
  lat: number | null; lng: number | null; category_ids: number[]; business_hours: Hours[];
  published: boolean; status: string | null; reason: string | null;
};
export type Agreement = { text: string; version: string; sha256: string };
export type Dossier = {
  id: number; restaurant_id: number; status: 'draft' | 'pending' | 'approved' | 'observed';
  reason: string | null; accepted_at: string | null; reviewed_at: string | null;
  evidence: { legal_name: string; document_id: string; email: string; contract: Agreement };
};
export const documentKinds = ['identity', 'selfie'] as const;
export type DocumentKind = typeof documentKinds[number];
export type SelectedDocument = { uri: string; name: string; mimeType: string; size: number; file: Blob };
export type Documents = Partial<Record<DocumentKind, SelectedDocument>>;
const ROOT = '/api/v1/marketplace/merchant';
const json = (body: unknown) => ({ headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

export const hubApi = {
  profile: () => apiRequest<MerchantProfile>(ROOT + '/profile'),
  dossiers: () => apiRequest<Dossier[]>(ROOT + '/dossiers'),
  contract: () => apiRequest<Agreement>(ROOT + '/contract'),
  saveProfile: (body: Pick<MerchantProfile, 'address' | 'lat' | 'lng' | 'category_ids' | 'business_hours'>) =>
    apiRequest(ROOT + '/onboarding', { method: 'PUT', ...json(body) }),
  discard: (id: number) => apiRequest(ROOT + `/dossiers/${id}`, { method: 'DELETE' }),
  accept: (id: number, hash: string) => apiRequest<Dossier>(ROOT + `/dossiers/${id}/accept`, {
    method: 'POST', ...json({ accepted: true, acceptance_method: 'authenticated_session', contract_hash: hash }),
  }),
  create: (body: FormData) => apiRequest<Dossier>(ROOT + '/dossiers', { method: 'POST', body }),
};

export async function syncMerchant(clerkToken: string) {
  const response = await fetch(apiBaseUrl() + '/api/auth/mobile-sync', {
    method: 'POST', ...json({ clerk_token: clerkToken, actor: 'merchant' }),
  });
  const body = await response.json();
  if (!response.ok || !body?.success) throw new ApiError(body?.error || 'No pudimos conectar tu cuenta', response.status);
  const data = body.data as ApiTokens & { actor: string; user?: { restaurant_id: number | null } };
  if (data.actor !== 'user' || !data.user?.restaurant_id) throw new ApiError('Completa los datos de tu comercio', 404);
  return data;
}

export async function registerMerchant(clerkToken: string, store_name: string, phone: string) {
  return apiRequest<{ store_id: number }>(ROOT + '/register', {
    method: 'POST', ...json({ clerk_token: clerkToken, store_name, phone }),
  });
}

export async function receiptBytes(id: number, getToken: () => Promise<string>) {
  const response = await fetch(apiBaseUrl() + ROOT + `/dossiers/${id}/receipt`, {
    headers: { Authorization: `Bearer ${await getToken()}` }, cache: 'no-store',
  });
  if (!response.ok) throw new ApiError(response.status === 401 ? 'Inicia sesión de nuevo para descargar tu constancia' : 'No pudimos descargar tu constancia', response.status);
  if (!response.headers.get('Content-Type')?.startsWith('application/pdf')) throw new Error('La constancia recibida no es un PDF');
  return new Uint8Array(await response.arrayBuffer());
}
