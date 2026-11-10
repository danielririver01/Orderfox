export type ApiEnvelope<T> = { success: true; data: T } | { success: false; error: string };

export type MarketplaceCategory = { id: number; name: string; slug: string };
export type MarketplaceStore = {
  id: number;
  name: string;
  slug: string | null;
  address: string | null;
  zone_id: number | null;
  marketplace_status: string;
  is_open_now: boolean;
  rating: number | null;
  review_count: number;
  is_new: boolean;
  badge: 'Nuevo' | null;
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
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
    const message = body && 'error' in body ? body.error : `Error HTTP ${response.status}`;
    throw new ApiError(message, response.status);
  }
  return body.data;
}

export const marketplaceApi = {
  categories: () => apiRequest<MarketplaceCategory[]>('/api/v1/marketplace/categories'),
  stores: (params: { categoryId?: number; zoneId?: number; query?: string } = {}) => {
    const search = new URLSearchParams();
    if (params.categoryId !== undefined) search.set('category_id', String(params.categoryId));
    if (params.zoneId !== undefined) search.set('zone_id', String(params.zoneId));
    if (params.query) search.set('q', params.query);
    const suffix = search.size ? `?${search.toString()}` : '';
    return apiRequest<MarketplaceStore[]>(`/api/v1/marketplace/stores${suffix}`);
  },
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
  store_name: string;
  status: string;
  created_at: string | null;
  items: { name: string; quantity: number }[];
};

export const marketplaceOrdersApi = {
  list: (beforeId?: number) => {
    const query = beforeId === undefined ? '' : `?before_id=${beforeId}`;
    return apiRequest<{ orders: MarketplaceOrder[]; next_cursor: number | null }>(
      `/api/v1/marketplace/orders${query}`,
    );
  },
  get: (orderId: number) => apiRequest<MarketplaceOrder>(`/api/v1/marketplace/orders/${orderId}`),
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
