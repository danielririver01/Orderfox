import { ClerkProvider, useAuth, useUser } from '@clerk/expo';
import { tokenCache } from '@clerk/expo/token-cache';
import { apiBaseUrl, configureApiAccessToken } from '@velzia/api-client';
import { exchangeClerkSession } from '@velzia/auth';
import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Platform, Pressable, Text, TextInput, View } from 'react-native';
import { CustomerSignIn } from './customer-sign-in';
import { OrderScreen, orderStyles } from './order-ui';

type Session = {
  status: 'unavailable' | 'loading' | 'signedOut' | 'profile' | 'error' | 'ready';
  id?: string;
  account?: {
    firstName: string;
    lastName: string;
    email?: string;
    updateName: (firstName: string, lastName: string) => Promise<void>;
  };
  retry?: (profile?: { name: string; phone: string }) => void;
  signOut?: () => Promise<void>;
};

const SessionContext = createContext<Session>({ status: 'unavailable' });
export const useCustomerSession = () => useContext(SessionContext);
const publishableKey = process.env.EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY;

export function CustomerSessionProvider({ children }: { children: ReactNode }) {
  if (!publishableKey || publishableKey.includes('replace-with-')) return children;
  return <ClerkProvider publishableKey={publishableKey} tokenCache={Platform.OS === 'web' ? undefined : tokenCache}>
    <CustomerIdentity>{children}</CustomerIdentity>
  </ClerkProvider>;
}

function CustomerIdentity({ children }: { children: ReactNode }) {
  const { isLoaded, sessionId, getToken, signOut } = useAuth();
  const { user } = useUser();
  const [connected, setConnected] = useState<Session | null>(null);
  const session: Session = !isLoaded ? { status: 'loading' }
    : !sessionId ? { status: 'signedOut' }
    : connected?.id === sessionId ? connected : { status: 'loading' };
  return <SessionContext.Provider value={{
    ...session,
    account: user && sessionId ? {
      firstName: user.firstName ?? '',
      lastName: user.lastName ?? '',
      email: user.primaryEmailAddress?.emailAddress,
      async updateName(firstName, lastName) { await user.update({ firstName, lastName }); },
    } : undefined,
  }}>
    {isLoaded && sessionId ? <SessionBridge key={sessionId} id={sessionId} getToken={getToken}
      signOut={signOut} onChange={setConnected} /> : null}
    {children}
  </SessionContext.Provider>;
}

function SessionBridge({ id, getToken, signOut, onChange }: {
  id: string;
  getToken: () => Promise<string | null>;
  signOut: () => Promise<void>;
  onChange: (session: Session) => void;
}) {
  const [status, setStatus] = useState<Session['status']>('loading');
  const [attempt, setAttempt] = useState<{ name?: string; phone?: string }>({});
  const currentGetToken = useRef(getToken);
  const currentSignOut = useRef(signOut);
  const cached = useRef<{ token: string; renewAt: number } | null>(null);
  useLayoutEffect(() => {
    currentGetToken.current = getToken;
    currentSignOut.current = signOut;
  }, [getToken, signOut]);

  useLayoutEffect(() => {
    let active = true;
    let exchange: Promise<string> | null = null;
    function accessToken() {
      if (cached.current && Date.now() < cached.current.renewAt) return Promise.resolve(cached.current.token);
      exchange ??= (async () => {
        const clerkToken = await currentGetToken.current();
        if (!clerkToken || !active) throw new Error('Session expired');
        const tokens = await exchangeClerkSession(apiBaseUrl(), clerkToken, { actor: 'customer', ...attempt });
        if (!active) throw new Error('Session expired');
        cached.current = { token: tokens.access_token, renewAt: Date.now() + 10 * 60 * 1000 };
        return tokens.access_token;
      })().finally(() => { exchange = null; });
      return exchange;
    }

    accessToken().then(
      () => {
        if (!active) return;
        configureApiAccessToken(async path =>
          active && /^\/api\/v1\/marketplace\/(orders|cart)(?:[/?]|$)/.test(path) ? accessToken() : null);
        setStatus('ready');
      },
      error => {
        if (!active) return;
        setStatus(error instanceof Error && error.message === 'MISSING_REGISTRATION_DATA' ? 'profile' : 'error');
      },
    );
    return () => {
      active = false;
      configureApiAccessToken(null);
    };
  }, [attempt]);

  useEffect(() => {
    onChange({
      status, id, signOut: () => currentSignOut.current(),
      retry(profile) {
        setStatus('loading');
        setAttempt(profile ?? {});
      },
    });
  }, [status, id, onChange]);
  return null;
}

export function CustomerGate({ title, back, children }: { title: string; back?: boolean; children: ReactNode }) {
  const session = useContext(SessionContext);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [signOutError, setSignOutError] = useState(false);

  async function leave() {
    try {
      await session.signOut?.();
      setName('');
      setPhone('');
      setSignOutError(false);
    } catch {
      setSignOutError(true);
    }
  }

  if (session.status === 'ready') {
    return <CustomerActions key={session.id} leave={leave} failed={signOutError}>{children}</CustomerActions>;
  }

  return <OrderScreen title={title} back={back}>
    {session.status === 'unavailable' && <Text style={orderStyles.notice}>El inicio de sesión no está disponible en esta versión.</Text>}
    {session.status === 'loading' && <Text style={orderStyles.notice}>Cargando tu sesión…</Text>}
    {session.status === 'signedOut' && <CustomerSignIn />}
    {session.status === 'profile' && <View style={orderStyles.card}>
      <Text style={orderStyles.cardTitle}>Completa tus datos</Text>
      <TextInput style={orderStyles.body} placeholder="Nombre" accessibilityLabel="Nombre" autoComplete="name" maxLength={120} value={name} onChangeText={setName} />
      <TextInput style={orderStyles.body} placeholder="Teléfono" accessibilityLabel="Teléfono" autoComplete="tel" keyboardType="phone-pad" maxLength={30} value={phone} onChangeText={setPhone} />
      <Pressable accessibilityRole="button" disabled={!name.trim() || !phone.trim()} style={orderStyles.action}
        onPress={() => session.retry?.({ name: name.trim(), phone: phone.trim() })}>
        <Text style={orderStyles.actionText}>Continuar</Text>
      </Pressable>
    </View>}
    {session.status === 'error' && <>
      <Text style={orderStyles.notice}>No pudimos conectar con tu cuenta de Velzia GO.</Text>
      <Pressable accessibilityRole="button" style={orderStyles.secondaryAction} onPress={() => session.retry?.()}>
        <Text style={orderStyles.secondaryText}>Reintentar</Text>
      </Pressable>
    </>}
    {session.signOut && <SignOutAction leave={leave} failed={signOutError} />}
  </OrderScreen>;
}

const ActionsContext = createContext<{ leave: () => void; failed: boolean } | null>(null);

function CustomerActions({ children, leave, failed }: { children: ReactNode; leave: () => void; failed: boolean }) {
  return <ActionsContext.Provider value={{ leave, failed }}>{children}</ActionsContext.Provider>;
}

function SignOutAction({ leave, failed }: { leave: () => void; failed: boolean }) {
  return <>
    <Pressable accessibilityRole="button" style={orderStyles.secondaryAction} onPress={leave}>
      <Text style={orderStyles.secondaryText}>Cerrar sesión</Text>
    </Pressable>
    {failed && <Text accessibilityLiveRegion="polite" style={orderStyles.notice}>No pudimos cerrar la sesión. Intenta de nuevo.</Text>}
  </>;
}

export function CustomerSignOut() {
  const actions = useContext(ActionsContext);
  return actions ? <SignOutAction {...actions} /> : null;
}
