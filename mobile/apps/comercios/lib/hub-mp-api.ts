/** Contrato de Connect del comercio. Ninguna credencial MP llega al teléfono. */
import { ApiError, apiBaseUrl, apiRequest } from '@velzia/api-client';

export type MPConnection = Readonly<{
  status: 'connected' | 'disconnected' | 'reconnect_required';
  connected: boolean;
  ready_for_sandbox_payments: boolean;
  environment: 'sandbox';
  expires_at: string | null;
}>;
export type MPAuthorization = Readonly<{ browser_url: string; expires_at: string }>;
const ROOT = '/api/v1/marketplace/merchant/mp';
const invalid = () => new ApiError('No pudimos verificar la respuesta de Mercado Pago.', 502, 'MP_RESPONSE_INVALID');
const record = (value: unknown): Record<string, unknown> => {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw invalid();
  return value as Record<string, unknown>;
};
const exactKeys = (value: Record<string, unknown>, keys: string[]) => {
  if (Object.keys(value).length !== keys.length || keys.some(key => !Object.hasOwn(value, key))) throw invalid();
};
const timestamp = (value: unknown): value is string => typeof value === 'string'
  && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/.test(value)
  && Number.isFinite(Date.parse(value));

export function connectionResponse(value: unknown): MPConnection {
  const data = record(value);
  exactKeys(data, ['status', 'connected', 'ready_for_sandbox_payments', 'environment', 'expires_at']);
  if (typeof data.status !== 'string' || !['connected', 'disconnected', 'reconnect_required'].includes(data.status)
    || typeof data.connected !== 'boolean' || typeof data.ready_for_sandbox_payments !== 'boolean'
    || data.environment !== 'sandbox' || (data.expires_at !== null && !timestamp(data.expires_at))
    || data.connected !== (data.status !== 'disconnected')
    || (data.ready_for_sandbox_payments && data.status !== 'connected')
    || (data.status === 'disconnected' && data.expires_at !== null)) throw invalid();
  return Object.freeze({ status: data.status as MPConnection['status'], connected: data.connected,
    ready_for_sandbox_payments: data.ready_for_sandbox_payments,
    environment: 'sandbox', expires_at: data.expires_at as string | null });
}

export function authorizationResponse(value: unknown): MPAuthorization {
  const data = record(value);
  exactKeys(data, ['browser_url', 'expires_at']);
  if (typeof data.browser_url !== 'string' || data.browser_url.length > 2048
    || /[^\x21-\x7e]/.test(data.browser_url) || !timestamp(data.expires_at)
    || Date.parse(data.expires_at) <= Date.now()) throw invalid();
  let url: URL, api: URL;
  try { url = new URL(data.browser_url); api = new URL(apiBaseUrl()); } catch { throw invalid(); }
  const loopback = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
  if (api.username || api.password || api.search || api.hash
    || url.origin !== api.origin || (url.protocol !== 'https:' && !(url.protocol === 'http:' && loopback))
    || url.username || url.password || url.hash || url.pathname !== ROOT + '/browser'
    || [...url.searchParams.keys()].join(',') !== 'ticket'
    || !/^[A-Za-z0-9_-]{43,128}$/.test(url.searchParams.get('ticket') ?? '')) throw invalid();
  return Object.freeze({ browser_url: url.href, expires_at: data.expires_at });
}

const request = (path: string, method: string, signal?: AbortSignal) =>
  apiRequest<unknown>(path, { method, signal, cache: 'no-store' });
export const hubMPApi = {
  status: async (signal?: AbortSignal) => connectionResponse(await request(ROOT, 'GET', signal)),
  authorize: async (signal?: AbortSignal) => authorizationResponse(await request(ROOT + '/authorizations', 'POST', signal)),
  disconnect: async (signal?: AbortSignal) => connectionResponse(await request(ROOT, 'DELETE', signal)),
  refresh: async (signal?: AbortSignal) => connectionResponse(await request(ROOT + '/refresh', 'POST', signal)),
};
