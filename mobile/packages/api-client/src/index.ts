export type ApiEnvelope<T> = { success: true; data: T } | { success: false; error?: string; message?: string; error_code?: string };

export type MarketplaceCategory = { id: number; name: string; slug: string };
export type MarketplaceStore = {
  id: number;
  name: string;
  slug: string | null;
  address: string | null;
  cover_image?: string | null;
  /** Logotipo propio del comercio (opcional; cuando no existe se usan iniciales). */
  logo_url?: string | null;
  category_ids?: number[];
  zone_id: number | null;
  marketplace_status: string;
  is_open_now: boolean;
  rating: number | null;
  review_count: number;
  is_new: boolean;
  badge: 'Nuevo' | null;
};

export type MarketplaceProduct = {
  id: number;
  name: string;
  description?: string | null;
  price: number;
  is_available: boolean;
  image_url?: string | null;
  modifiers?: { id: number; name: string; price: number }[];
};

export type MarketplaceFeaturedProduct = {
  id: number;
  name: string;
  price: number;
  image_url: string | null;
  restaurant_id: number;
  restaurant_name: string;
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number, readonly code?: string) {
    super(message);
    this.name = 'ApiError';
  }
}

export function apiBaseUrl(): string {
  const base = process.env.EXPO_PUBLIC_API_URL?.trim().replace(/\/+$/, '');
  if (!base) throw new Error('Configura EXPO_PUBLIC_API_URL para apuntar al backend.');
  return base;
}

let accessTokenProvider: ((path: string) => Promise<string | null>) | null = null;

export function configureApiAccessToken(provider: ((path: string) => Promise<string | null>) | null): void {
  accessTokenProvider = provider;
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('Accept', 'application/json');
  const token = await accessTokenProvider?.(path);
  if (token && !headers.has('Authorization')) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(`${apiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`, {
    ...init,
    headers,
  });
  const body = await response.json().catch(() => null) as ApiEnvelope<T> | null;
  if (!response.ok || !body?.success) {
    const message = body && !body.success ? body.message ?? body.error ?? `Error HTTP ${response.status}` : `Error HTTP ${response.status}`;
    throw new ApiError(message, response.status, body?.success === false ? body.error_code : undefined);
  }
  return body.data;
}

export const marketplaceApi = {
  store: (id: number, signal?: AbortSignal) =>
    apiRequest<{ store: MarketplaceStore; products: MarketplaceProduct[] }>(
      `/api/v1/marketplace/stores/${id}`, { signal },
    ),
  categories: () => apiRequest<MarketplaceCategory[]>('/api/v1/marketplace/categories'),
  stores: (params: { categoryId?: number; zoneId?: number; query?: string } = {}) => {
    const search = new URLSearchParams();
    if (params.categoryId !== undefined) search.set('category_id', String(params.categoryId));
    if (params.zoneId !== undefined) search.set('zone_id', String(params.zoneId));
    if (params.query) search.set('q', params.query);
    const suffix = search.size ? `?${search.toString()}` : '';
    return apiRequest<MarketplaceStore[]>(`/api/v1/marketplace/stores${suffix}`);
  },
  featuredProducts: (limit = 12) =>
    apiRequest<MarketplaceFeaturedProduct[]>(`/api/v1/marketplace/products/featured?limit=${limit}`),
};

export type MarketplaceSupportRequest = {
  id: number;
  order_id: number;
  reason: string;
  description: string;
  status: string;
  created_at: string;
};

export type MarketplaceOrder = {
  id: number;
  order_number: string;
  store_id: number;
  store_name: string;
  status: string;
  total: number;
  created_at: string | null;
  items: { name: string; quantity: number; image_url: string | null }[];
};

export const marketplaceOrdersApi = {
  list: (beforeId?: number) => {
    const query = beforeId === undefined ? '' : `?before_id=${beforeId}`;
    return apiRequest<{ orders: MarketplaceOrder[]; next_cursor: number | null }>(
      `/api/v1/marketplace/orders${query}`,
    );
  },
  get: (orderId: number, signal?: AbortSignal) =>
    apiRequest<MarketplaceOrder>(`/api/v1/marketplace/orders/${orderId}`, { signal }),
};

export const marketplaceSupportApi = {
  list: (orderId: number) =>
    apiRequest<MarketplaceSupportRequest[]>(`/api/v1/marketplace/orders/${orderId}/support-requests`),
  create: (orderId: number, idempotencyKey: string, payload: { reason: string; description: string }) =>
    apiRequest<MarketplaceSupportRequest>(`/api/v1/marketplace/orders/${orderId}/support-requests`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': idempotencyKey },
      body: JSON.stringify(payload),
    }),
};

export type MarketplaceCart = {
  store_id: number;
  items: { product_id: number; quantity: number; modifier_ids?: number[] }[];
  delivery: { address_id: number } | { lat: number; lng: number; address: string };
};

export type MarketplaceDeliveryAddress = {
  id: number;
  label: string;
  address: string;
  is_default: boolean;
  has_coordinates: boolean;
  lat?: number | null;
  lng?: number | null;
  instructions?: string | null;
};

export type MarketplaceAddressInput = {
  label: string;
  address: string;
  lat: number;
  lng: number;
  instructions?: string | null;
};

export type MarketplaceCartQuote = {
  store: { id: number; name: string; is_open: boolean };
  items: { product_id: number; name: string; unit_price: number; quantity: number;
    modifiers: { id: number; name: string; price: number }[]; subtotal: number }[];
  subtotal: number;
  delivery: { zone: 'promise' | 'extended'; distance_km: number; eta_min: number;
    quoted_delivery_fee: number; charged_delivery_fee: number; free_delivery: boolean;
    free_delivery_threshold: number };
  service_fee: number;
  total: number;
  currency: 'COP';
  quote_token: string;
};

export type MarketplaceCheckoutResult = {
  order: { id: number; order_number: string; status: string; created_at: string };
  totals: Omit<MarketplaceCartQuote, 'quote_token'>;
  created: boolean;
};

export const marketplaceCartApi = {
  addresses: (signal?: AbortSignal) =>
    apiRequest<MarketplaceDeliveryAddress[]>('/api/v1/marketplace/cart/addresses', { signal }),
  saveAddress: (payload: MarketplaceAddressInput, addressId?: number) =>
    apiRequest<MarketplaceDeliveryAddress>('/api/v1/marketplace/cart/addresses' + (addressId ? `/${addressId}` : ''), {
      method: addressId ? 'PATCH' : 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  quote: (payload: Omit<MarketplaceCart, 'delivery'> & { delivery: MarketplaceCart['delivery'] | { lat: number; lng: number } }) =>
    apiRequest<MarketplaceCartQuote>('/api/v1/marketplace/cart/quote', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  }),
};

export const marketplaceCheckoutApi = {
  create: (payload: MarketplaceCart & { quote_token: string; notes?: string }, idempotencyKey: string) =>
    apiRequest<MarketplaceCheckoutResult>('/api/v1/marketplace/orders', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': idempotencyKey },
      body: JSON.stringify(payload),
    }),
};

/** Estados que el servidor puede devolver para la preferencia de pago (C10). */
export type MarketplacePaymentStatus =
  | 'not_started'
  | 'processing'
  | 'ready'
  | 'uncertain'
  | 'failed'
  | 'blocked'
  | 'expired'
  | 'payment_recorded';

export type MarketplacePaymentPreference = {
  status: MarketplacePaymentStatus;
  environment: 'sandbox';
  attempt_id?: string;
  expires_at?: string;
  /** Solo lo entrega el POST; el GET de estado nunca lo revela. */
  checkout_url?: string;
  preference_id?: string;
  payment_status?: string;
  reason_code?: string;
};

export const marketplacePaymentApi = {
  begin: (orderId: number, idempotencyKey: string, signal?: AbortSignal) =>
    apiRequest<MarketplacePaymentPreference>(
      `/api/v1/marketplace/orders/${orderId}/payment-preference`,
      {
        method: 'POST', signal, cache: 'no-store',
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': idempotencyKey },
        body: '{}',
      },
    ),
  status: (orderId: number, signal?: AbortSignal) =>
    apiRequest<MarketplacePaymentPreference>(
      `/api/v1/marketplace/orders/${orderId}/payment-preference`,
      { signal, cache: 'no-store' },
    ),
};

/** Clave de app que el backend reconoce (VLZ-53 [1.6]). */
export type MobileAppKey = 'clientes' | 'comercios' | 'repartidores';

export type AppVersionStatus = {
  app: MobileAppKey;
  installed_version: string;
  min_version: string;
  latest_version: string;
  /** Bloquea el arranque: la app está por debajo de la mínima soportada. */
  update_required: boolean;
  /** Solo avisa: hay una versión más nueva publicada. */
  update_available: boolean;
  store_url: string | null;
};

export const marketplaceAppVersionApi = {
  /** Consulta pública (sin sesión): la app la hace al arrancar. */
  status: (app: MobileAppKey, version: string) =>
    apiRequest<AppVersionStatus>(
      `/api/v1/marketplace/app-version?app=${encodeURIComponent(app)}&version=${encodeURIComponent(version)}`,
    ),
};
