/**
 * Contrato de pago de Velzia GO (C10).
 *
 * El teléfono nunca crea ni interpreta un cobro: solo solicita la preferencia,
 * abre el checkout y consulta el estado. Toda respuesta se valida antes de
 * mostrar un total, habilitar un botón o abrir un enlace.
 */
import { ApiError, marketplacePaymentApi } from '@velzia/api-client';
import type {
  MarketplacePaymentPreference,
  MarketplacePaymentStatus,
} from '@velzia/api-client';

const STATUSES: readonly MarketplacePaymentStatus[] = [
  'not_started', 'processing', 'ready', 'uncertain',
  'failed', 'blocked', 'expired', 'payment_recorded',
];
/** Mismos hosts que el backend acepta para `init_point` (usuarios de prueba). */
const CHECKOUT_HOSTS = new Set([
  'www.mercadopago.com.co', 'sandbox.mercadopago.com', 'sandbox.mercadopago.com.co',
]);
const FIELDS = new Set([
  'status', 'environment', 'attempt_id', 'expires_at',
  'checkout_url', 'preference_id', 'payment_status', 'reason_code',
]);
const ATTEMPT = /^[a-f0-9]{32}$/;
const PREFERENCE = /^[A-Za-z0-9_-]{1,100}$/;
const REASON = /^[A-Z0-9_]{1,64}$/;
const PAYMENT_STATUS = /^[a-z_]{1,32}$/;
const TIMESTAMP = /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/;

const invalid = () => new ApiError(
  'No pudimos verificar la respuesta de Mercado Pago.', 502, 'PAYMENT_RESPONSE_INVALID',
);
const record = (value: unknown): Record<string, unknown> => {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw invalid();
  return value as Record<string, unknown>;
};
const timestamp = (value: unknown): value is string =>
  typeof value === 'string' && TIMESTAMP.test(value) && Number.isFinite(Date.parse(value));

/**
 * Solo acepta el checkout del proveedor (Colombia o sandbox), con el `pref_id` de la
 * preferencia creada. Un enlace a otro host jamás se abre desde GO.
 */
export function checkoutUrl(value: unknown, preferenceId: unknown): string {
  if (
    typeof value !== 'string' || value.length > 2048 || /[^\x21-\x7e]/.test(value)
    || typeof preferenceId !== 'string' || !PREFERENCE.test(preferenceId)
  ) throw invalid();
  let url: URL;
  try { url = new URL(value); } catch { throw invalid(); }
  if (
    url.protocol !== 'https:'
    || !CHECKOUT_HOSTS.has(url.hostname)
    || (url.port !== '' && url.port !== '443')
    || url.username || url.password || url.hash
    || url.searchParams.getAll('pref_id').length !== 1
    || url.searchParams.get('pref_id') !== preferenceId
  ) throw invalid();
  return url.href;
}

/** Convierte una respuesta cruda en una preferencia cerrada y tipada. */
export function paymentResponse(value: unknown): MarketplacePaymentPreference {
  const data = record(value);
  if (Object.keys(data).some(key => !FIELDS.has(key))) throw invalid();
  if (
    data.environment !== 'sandbox'
    || typeof data.status !== 'string'
    || !STATUSES.includes(data.status as MarketplacePaymentStatus)
  ) throw invalid();
  if (data.attempt_id !== undefined
    && (typeof data.attempt_id !== 'string' || !ATTEMPT.test(data.attempt_id))) throw invalid();
  if (data.expires_at !== undefined && !timestamp(data.expires_at)) throw invalid();
  const withAttempt = data.status !== 'not_started' && data.status !== 'payment_recorded';
  if (withAttempt !== (data.attempt_id !== undefined) || withAttempt !== (data.expires_at !== undefined)) {
    throw invalid();
  }
  if (data.reason_code !== undefined
    && (typeof data.reason_code !== 'string' || !REASON.test(data.reason_code))) throw invalid();
  if (data.payment_status !== undefined
    && (typeof data.payment_status !== 'string' || !PAYMENT_STATUS.test(data.payment_status))) throw invalid();
  if ((data.checkout_url === undefined) !== (data.preference_id === undefined)) throw invalid();

  const checkout = data.checkout_url === undefined
    ? undefined : checkoutUrl(data.checkout_url, data.preference_id);
  const result: MarketplacePaymentPreference = {
    status: data.status as MarketplacePaymentStatus,
    environment: 'sandbox',
    ...(data.attempt_id !== undefined ? { attempt_id: data.attempt_id as string } : {}),
    ...(data.expires_at !== undefined ? { expires_at: data.expires_at as string } : {}),
    ...(checkout !== undefined ? { checkout_url: checkout } : {}),
    ...(data.preference_id !== undefined ? { preference_id: data.preference_id as string } : {}),
    ...(data.payment_status !== undefined ? { payment_status: data.payment_status as string } : {}),
    ...(data.reason_code !== undefined ? { reason_code: data.reason_code as string } : {}),
  };
  return Object.freeze(result);
}

export type PaymentApi = {
  begin: (orderId: number, idempotencyKey: string, signal?: AbortSignal) =>
    Promise<MarketplacePaymentPreference>;
  status: (orderId: number, signal?: AbortSignal) => Promise<MarketplacePaymentPreference>;
};

export const paymentApi: PaymentApi = {
  begin: async (orderId, idempotencyKey, signal) =>
    paymentResponse(await marketplacePaymentApi.begin(orderId, idempotencyKey, signal)),
  status: async (orderId, signal) =>
    paymentResponse(await marketplacePaymentApi.status(orderId, signal)),
};
