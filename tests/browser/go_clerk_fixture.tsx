// Identidad sintética para Metro de QA. Nunca importar desde la aplicación.
const getToken = async () => 'synthetic-visual-test-only';
const user = { firstName: 'Cuenta', lastName: 'sintética', primaryEmailAddress: { emailAddress: 'qa@example.test' }, update: async () => undefined };
export const ClerkProvider = ({ children }: any) => children;
export const useAuth = () => ({ isLoaded: true, sessionId: (globalThis as any).__GO_QA__?.signedOut ? null : 'synthetic-go', getToken, signOut: async () => undefined });
export const useUser = () => ({ user });
export const tokenCache = {};
export const useSignIn = () => ({ signIn: {}, fetchStatus: 'idle' });
export const useSignUp = () => ({ signUp: {}, fetchStatus: 'idle' });
