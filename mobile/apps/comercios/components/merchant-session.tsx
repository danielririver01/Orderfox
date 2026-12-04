import { ClerkProvider, useAuth } from '@clerk/expo';
import { tokenCache } from '@clerk/expo/token-cache';
import { ApiError, configureApiAccessToken } from '@velzia/api-client';
import { clearApiTokens, storeApiTokens } from '@velzia/auth';
import { createContext, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Platform, View } from 'react-native';
import { HubButton, HubField, HubNotice, HubTitle, s } from './hub-ui';
import { MerchantSignIn } from './merchant-sign-in';
import { registerMerchant, syncMerchant } from '../lib/hub-api';

type Session = { status: 'unavailable' | 'loading' | 'signedOut' | 'missingStore' | 'error' | 'ready';
  getToken: () => Promise<string>; retry?: () => void; register?: (name: string, phone: string) => Promise<void>;
  signOut?: () => Promise<void>; message?: string };
const missing = async (): Promise<string> => { throw new Error('Inicia sesión para continuar'); };
const Context = createContext<Session>({ status: 'unavailable', getToken: missing });
export const useMerchantSession = () => useContext(Context);
const key = process.env.EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY;

export function MerchantSessionProvider({ children }: { children: ReactNode }) {
  if (!key || key.includes('replace-with-')) return children;
  return <ClerkProvider publishableKey={key} tokenCache={Platform.OS === 'web' ? undefined : tokenCache}>
    <MerchantIdentity>{children}</MerchantIdentity>
  </ClerkProvider>;
}

function MerchantIdentity({ children }: { children: ReactNode }) {
  const { isLoaded, sessionId, getToken, signOut } = useAuth();
  if (!isLoaded || !sessionId) return <Context.Provider value={{ status: isLoaded ? 'signedOut' : 'loading', getToken: missing }}>{children}</Context.Provider>;
  return <SignedMerchant key={sessionId} getToken={getToken} signOut={signOut}>{children}</SignedMerchant>;
}

function SignedMerchant({ children, getToken, signOut }: { children: ReactNode; getToken: () => Promise<string | null>; signOut: () => Promise<void> }) {
  const [state, setState] = useState<Session>({ status: 'loading', getToken: missing });
  return <Context.Provider value={state}>
    <MerchantBridge getClerkToken={getToken} leave={signOut} setState={setState} />
    {children}
  </Context.Provider>;
}

function MerchantBridge({ getClerkToken, leave, setState }: {
  getClerkToken: () => Promise<string | null>; leave: () => Promise<void>; setState: (state: Session) => void;
}) {
  const [attempt, setAttempt] = useState(0);
  const current = useRef({ getClerkToken, leave }); current.current = { getClerkToken, leave };
  useEffect(() => {
    let active = true;
    let cached: { token: string; renewAt: number } | null = null;
    let exchange: Promise<string> | null = null;
    async function clerkToken() {
      const token = await current.current.getClerkToken();
      if (!token || !active) throw new Error('Tu sesión ha vencido');
      return token;
    }
    function accessToken(): Promise<string> {
      if (cached && Date.now() < cached.renewAt) return Promise.resolve(cached.token);
      exchange ??= (async () => {
        const data = await syncMerchant(await clerkToken());
        if (!active) throw new Error('Tu sesión ha cambiado');
        await storeApiTokens(data);
        cached = { token: data.access_token, renewAt: Date.now() + 10 * 60 * 1000 };
        return data.access_token;
      })().finally(() => { exchange = null; });
      return exchange;
    }
    const base = {
      getToken: accessToken, retry: () => setAttempt(value => value + 1),
      async signOut() { cached = null; await clearApiTokens(); await current.current.leave(); },
      async register(name: string, phone: string) {
        await registerMerchant(await clerkToken(), name, phone);
        if (active) setAttempt(value => value + 1);
      },
    };
    setState({ ...base, status: 'loading' });
    configureApiAccessToken(async path => active && path.startsWith('/api/v1/marketplace/merchant/')
      && !path.endsWith('/register') ? accessToken() : null);
    accessToken().then(() => { if (active) setState({ ...base, status: 'ready' }); }, error => {
      if (active) setState({ ...base, status: error instanceof ApiError && error.status === 404 ? 'missingStore' : 'error', message: error.message });
    });
    return () => { active = false; cached = null; configureApiAccessToken(null); };
  }, [attempt, setState]);
  return null;
}

export function MerchantGate({ children }: { children: ReactNode }) {
  const session = useMerchantSession();
  const [name, setName] = useState(''), [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  if (session.status === 'ready') return <>{children}</>;
  const run = async (action: () => Promise<void>) => {
    if (busy) return; setBusy(true); setError('');
    try { await action(); } catch (error) { setError(error instanceof Error ? error.message : 'No pudimos continuar'); }
    finally { setBusy(false); }
  };
  return <View style={s.content}>
    <HubTitle eyebrow="TU CUENTA DE COMERCIO" title="Empecemos por ti.">Accede con tu correo. No necesitas una suscripción web para entrar al marketplace.</HubTitle>
    {session.status === 'signedOut' && <MerchantSignIn />}
    {session.status === 'loading' && <HubNotice>Cargando tu sesión…</HubNotice>}
    {session.status === 'unavailable' && <HubNotice error>El inicio de sesión no está disponible en esta versión.</HubNotice>}
    {session.status === 'error' && <><HubNotice error>{session.message || 'No pudimos conectar tu cuenta'}</HubNotice><HubButton onPress={() => session.retry?.()}>Reintentar conexión</HubButton></>}
    {session.status === 'missingStore' && <>
      <HubNotice>Tu cuenta todavía no tiene un comercio en Hub. Crea tu vitrina sin contratar la web.</HubNotice>
      <HubField label="Nombre del comercio" value={name} onChangeText={setName} maxLength={100} />
      <HubField label="Teléfono del comercio" value={phone} onChangeText={setPhone} keyboardType="phone-pad" maxLength={20} />
      <HubButton busy={busy} disabled={name.trim().length < 2 || phone.trim().length < 7} onPress={() => void run(() => session.register!(name.trim(), phone.trim()))}>Crear mi comercio</HubButton>
    </>}
    {!!error && <HubNotice error>{error}</HubNotice>}
    {session.signOut && <HubButton secondary busy={busy} onPress={() => void run(session.signOut!)}>Usar otra cuenta</HubButton>}
  </View>;
}
