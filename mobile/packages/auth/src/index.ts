import * as SecureStore from 'expo-secure-store';

const ACCESS_TOKEN_KEY = 'velzia.api.access-token';
const REFRESH_TOKEN_KEY = 'velzia.api.refresh-token';

export type ApiTokens = { access_token: string; refresh_token: string };
export type MobileSyncProfile = {
  actor?: 'customer' | 'merchant' | 'user';
  name?: string;
  phone?: string;
  email?: string;
};

export async function storeApiTokens(tokens: ApiTokens): Promise<void> {
  await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, tokens.access_token);
  await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, tokens.refresh_token);
}

export async function readApiTokens(): Promise<ApiTokens | null> {
  const [access_token, refresh_token] = await Promise.all([
    SecureStore.getItemAsync(ACCESS_TOKEN_KEY),
    SecureStore.getItemAsync(REFRESH_TOKEN_KEY),
  ]);
  return access_token && refresh_token ? { access_token, refresh_token } : null;
}

export async function readAccessToken(): Promise<string | null> {
  return SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
}

export async function clearApiTokens(): Promise<void> {
  await Promise.all([
    SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY),
    SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY),
  ]);
}

/** Exchange a Clerk session token for the first-party JWT understood by Flask. */
export async function syncClerkSession(
  apiBaseUrl: string,
  clerkToken: string,
  profile: MobileSyncProfile = {},
): Promise<ApiTokens> {
  const tokens = await exchangeClerkSession(apiBaseUrl, clerkToken, profile);
  await storeApiTokens(tokens);
  return tokens;
}

export async function exchangeClerkSession(
  apiBaseUrl: string,
  clerkToken: string,
  profile: MobileSyncProfile = {},
): Promise<ApiTokens> {
  const response = await fetch(`${apiBaseUrl.replace(/\/+$/, '')}/api/auth/mobile-sync`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify({ clerk_token: clerkToken, ...profile }),
  });
  const payload = await response.json().catch(() => null) as {
    success?: boolean;
    error?: string;
    data?: ApiTokens;
  } | null;
  if (!response.ok || !payload?.success || !payload.data?.access_token || !payload.data.refresh_token) {
    throw new Error(payload?.error ?? `No se pudo sincronizar la sesión (HTTP ${response.status}).`);
  }
  return payload.data;
}
