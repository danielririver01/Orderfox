// Solo Metro de QA. Nunca importar desde mobile/apps ni desde builds de producto.
import { createContext, useContext, useState } from 'react';
const Context = createContext<any>(null);
export function ClerkProvider({ children }: any) {
  const [signedOut, setSignedOut] = useState(!!(globalThis as any).__HUB_QA__?.signedOut);
  return <Context.Provider value={{ isLoaded: true, sessionId: signedOut ? null : 'synthetic-hub',
    getToken: async () => (globalThis as any).__HUB_QA__?.newStore ? 'new-synthetic-hub' : 'existing-synthetic-hub',
    signOut: async () => setSignedOut(true) }}>{children}</Context.Provider>;
}
export const useAuth = () => useContext(Context);
export const tokenCache = {};
export const useSignIn = () => ({ signIn: { reset() {} }, fetchStatus: 'idle' });
export const useSignUp = () => ({ signUp: { reset() {} }, fetchStatus: 'idle' });
