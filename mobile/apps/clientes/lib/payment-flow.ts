/**
 * Flujo de pago de GO sin UI: el retorno del navegador no confirma nada.
 *
 * Reglas duras:
 * - Abrir Mercado Pago no paga: solo el estado del servidor decide.
 * - `uncertain` y `blocked` nunca reintentan solos.
 * - Una clave de idempotencia se reutiliza mientras el intento siga vivo.
 */
import { ApiError } from '@velzia/api-client';
import type { MarketplacePaymentPreference } from '@velzia/api-client';
import { paymentApi } from './payment-api';
import type { PaymentApi } from './payment-api';

export type PaymentPhase =
  | 'loading'
  | 'ready'
  | 'opening'
  | 'pending'
  | 'confirmed'
  | 'failure'
  | 'uncertain'
  | 'unavailable'
  | 'error';

export type PaymentState = Readonly<{
  phase: PaymentPhase;
  preference: MarketplacePaymentPreference | null;
  /** El checkout llegó a abrirse; impide volver a mostrar «Pagar». */
  opened: boolean;
  message: string | null;
  checking: boolean;
}>;

export const initialPaymentState: PaymentState = Object.freeze({
  phase: 'loading', preference: null, opened: false, message: null, checking: false,
});

/** Traduce el estado del servidor a la pantalla, sin inventar cobros. */
export function phaseFor(preference: MarketplacePaymentPreference, opened: boolean): PaymentPhase {
  switch (preference.status) {
    case 'payment_recorded': return 'confirmed';
    case 'ready': return opened ? 'pending' : 'ready';
    case 'processing': return 'pending';
    case 'uncertain':
    case 'blocked': return 'uncertain';
    case 'failed': return 'failure';
    case 'expired':
    case 'not_started': return 'ready';
    default: return 'unavailable';
  }
}

type Options = {
  orderId: number;
  api?: PaymentApi;
  openBrowser: (url: string) => Promise<unknown>;
  newKey: () => string;
};

const statusOf = (error: unknown) => (error instanceof ApiError ? error.status : 0);
const authMessage = 'Vuelve a iniciar sesión para continuar.';

export function createPaymentFlow({ orderId, api = paymentApi, openBrowser, newKey }: Options) {
  let state = initialPaymentState;
  let disposed = false;
  let busy = false;
  let inFlight: Promise<void> | null = null;
  let abort: AbortController | null = null;
  let pendingResume: { promise: Promise<void>; resolve: () => void } | null = null;
  let attemptKey: string | null = null;
  let opened = false;
  const listeners = new Set<(state: PaymentState) => void>();

  const snapshot = () => state;
  const publish = (next: PaymentState) => {
    state = Object.freeze(next);
    for (const listener of listeners) {
      try { listener(state); } catch { /* Un observador no altera el cobro. */ }
    }
  };
  const settle = (preference: MarketplacePaymentPreference, nextOpened: boolean) => {
    opened = nextOpened;
    if (preference.status === 'failed' || preference.status === 'expired' || preference.status === 'not_started') {
      attemptKey = null;
    }
    publish({
      phase: phaseFor(preference, opened),
      preference,
      opened,
      message: null,
      checking: false,
    });
  };

  function finish() {
    busy = false;
    abort = null;
    inFlight = null;
    const pending = pendingResume;
    pendingResume = null;
    if (!pending) return;
    if (disposed) { pending.resolve(); return; }
    // Si la acción ya consultó el estado, no se repite el GET.
    if (state.phase === 'opening' || state.phase === 'loading') void load().then(pending.resolve);
    else pending.resolve();
  }

  function claim(phase: PaymentPhase): AbortController | null {
    if (disposed || busy) return null;
    busy = true;
    abort = new AbortController();
    publish({ ...state, phase, message: null, checking: false });
    return abort;
  }

  function load(): Promise<void> {
    if (disposed) return Promise.resolve();
    if (busy) return inFlight ?? Promise.resolve();
    const controller = claim('loading');
    if (!controller) return Promise.resolve();
    const signal = controller.signal;
    inFlight = (async () => {
      try {
        const preference = await api.status(orderId, signal);
        if (!disposed) settle(preference, opened);
      } catch (error) {
        if (!disposed) {
          const code = statusOf(error);
          if (code === 400 || code === 403 || code === 404) {
            publish({ phase: 'unavailable', preference: null, opened: false, message: null, checking: false });
          } else if (code === 401) {
            publish({ phase: 'error', preference: null, opened: false, message: authMessage, checking: false });
          } else {
            publish({
              phase: 'error', preference: null, opened: false, checking: false,
              message: 'No pudimos consultar el pago. Inténtalo otra vez.',
            });
          }
        }
      } finally { finish(); }
    })();
    return inFlight;
  }

  /** Abre el checkout y, al volver, deja que el servidor diga la verdad. */
  function startPayment(): Promise<void> {
    if (disposed) return Promise.resolve();
    if (busy) return inFlight ?? Promise.resolve();
    busy = true;
    abort = new AbortController();
    const signal = abort.signal;
    const key = attemptKey ?? (attemptKey = newKey());
    publish({ ...state, phase: 'opening', message: null, checking: false });
    inFlight = (async () => {
      try {
        const preference = await api.begin(orderId, key, signal);
        if (disposed) return;
        if (phaseFor(preference, false) !== 'ready' || !preference.checkout_url) {
          settle(preference, false);
          return;
        }
        opened = true;
        publish({ phase: 'opening', preference, opened, message: null, checking: false });
        try {
          await openBrowser(preference.checkout_url);
        } catch {
          if (disposed) return;
          // No se abrió nada: el mismo enlace sigue disponible sin cobrar.
          opened = false;
          publish({
            phase: 'ready', preference, opened, checking: false,
            message: 'No pudimos abrir Mercado Pago. Inténtalo otra vez.',
          });
          return;
        }
        if (disposed) return;
        await consultAfterReturn(signal);
      } catch (error) {
        if (disposed) return;
        const code = statusOf(error);
        if (code === 401) {
          publish({ phase: 'error', preference: state.preference, opened: false, message: authMessage, checking: false });
        } else if (code === 400 || code === 403 || code === 404) {
          attemptKey = null;
          publish({ phase: 'unavailable', preference: null, opened: false, message: null, checking: false });
        } else if (code === 409) {
          publish({
            phase: 'uncertain', preference: null, opened: true, checking: false,
            message: 'Ya hay un intento de pago en curso. Consulta el estado.',
          });
        } else {
          publish({
            phase: 'uncertain', preference: state.preference, opened: true, checking: false,
            message: 'No pudimos confirmar si el pago se inició.',
          });
        }
      } finally { finish(); }
    })();
    return inFlight;
  }

  async function consultAfterReturn(signal: AbortSignal) {
    try {
      const preference = await api.status(orderId, signal);
      if (!disposed) settle(preference, true);
    } catch {
      if (!disposed) {
        publish({
          phase: 'uncertain', preference: state.preference, opened: true, checking: false,
          message: 'No pudimos confirmar tu pago todavía.',
        });
      }
    }
  }

  function pay(): Promise<void> {
    if (state.phase !== 'ready') return Promise.resolve();
    return startPayment();
  }

  /** Reintento explícito solo desde un fallo declarado por el servidor. */
  function retry(): Promise<void> {
    if (state.phase !== 'failure') return Promise.resolve();
    attemptKey = null;
    return startPayment();
  }

  function consult(): Promise<void> {
    if (disposed) return Promise.resolve();
    if (busy) return inFlight ?? Promise.resolve();
    if (state.phase !== 'pending' && state.phase !== 'uncertain') return Promise.resolve();
    busy = true;
    abort = new AbortController();
    const signal = abort.signal;
    publish({ ...state, message: null, checking: true });
    inFlight = (async () => {
      try {
        const preference = await api.status(orderId, signal);
        if (!disposed) settle(preference, opened);
      } catch (error) {
        if (!disposed) {
          const code = statusOf(error);
          if (code === 400 || code === 403 || code === 404) {
            publish({ phase: 'unavailable', preference: null, opened: false, message: null, checking: false });
          } else if (code === 401) {
            publish({ phase: 'error', preference: null, opened: false, message: authMessage, checking: false });
          } else {
            publish({
              ...state, checking: false,
              message: 'No pudimos consultar el estado. Inténtalo otra vez.',
            });
          }
        }
      } finally { finish(); }
    })();
    return inFlight;
  }

  /** AppState: al volver del navegador se consulta; no se reabre el checkout. */
  function resume(): Promise<void> {
    if (disposed) return Promise.resolve();
    if (!busy) return load();
    if (!pendingResume) {
      let resolve!: () => void;
      const promise = new Promise<void>(done => { resolve = done; });
      pendingResume = { promise, resolve };
    }
    return pendingResume.promise;
  }

  return {
    snapshot,
    subscribe(listener: (state: PaymentState) => void) {
      if (disposed) return () => {};
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    load,
    pay,
    retry,
    consult,
    resume,
    dispose() {
      disposed = true;
      abort?.abort();
      pendingResume?.resolve();
      pendingResume = null;
      listeners.clear();
    },
  };
}

export type PaymentFlow = ReturnType<typeof createPaymentFlow>;
