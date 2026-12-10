/** Estado de M09 sin UI: abrir el navegador no demuestra conexión ni pago. */
import { ApiError } from '@velzia/api-client';
import { hubMPApi } from './hub-mp-api';
import type { MPConnection } from './hub-mp-api';

export type HubMPState = Readonly<{
  phase: 'idle' | 'loading' | 'launching' | 'waiting' | 'ready' | 'refreshing' | 'disconnecting' | 'error' | 'disposed';
  connection: MPConnection | null;
  uncertain: boolean;
  message: string | null;
}>;
type Options = { api?: typeof hubMPApi; openBrowser: (url: string) => Promise<unknown> };

export function createHubMPFlow({ api = hubMPApi, openBrowser }: Options) {
  let state: HubMPState = Object.freeze({ phase: 'idle', connection: null, uncertain: false, message: null });
  let disposed = false, busy = false;
  let inFlight: Promise<void> | null = null;
  let abort: AbortController | null = null;
  let pendingResume: { promise: Promise<void>; resolve: () => void } | null = null;
  const listeners = new Set<(state: HubMPState) => void>();
  const snapshot = () => state;
  const publish = (next: HubMPState) => {
    state = Object.freeze(next);
    for (const listener of listeners) {
      try { listener(state); } catch { /* Un observador no altera el resultado de una operación. */ }
    }
  };
  const ready = (connection: MPConnection) => {
    if (!disposed) publish({ phase: 'ready', connection, uncertain: false, message: null });
  };
  function run(phase: 'loading' | 'launching' | 'refreshing' | 'disconnecting', action: (signal: AbortSignal) => Promise<void>): Promise<void> {
    if (disposed) return Promise.resolve();
    if (busy) return inFlight ?? Promise.resolve();
    busy = true;
    const previousUncertainty = state.uncertain;
    abort = new AbortController();
    const signal = abort.signal;
    publish({ phase, connection: null, uncertain: previousUncertainty, message: null });
    inFlight = (async () => {
      try { await action(signal); }
      catch (error) {
        if (!disposed) {
          const auth = error instanceof ApiError && (error.status === 401 || error.status === 403);
          publish({ phase: 'error', connection: null,
            uncertain: !auth && (phase !== 'loading' || previousUncertainty),
            message: auth ? 'Vuelve a iniciar sesión con la cuenta del comercio.'
              : 'No pudimos confirmar el estado. Consulta de nuevo antes de continuar.' });
        }
      } finally {
        busy = false; abort = null; inFlight = null;
        const pending = pendingResume; pendingResume = null;
        if (pending) {
          if (disposed) pending.resolve();
          else void load().then(pending.resolve);
        }
      }
    })();
    return inFlight;
  }
  const load = () => run('loading', async signal => ready(await api.status(signal)));
  const resume = () => {
    if (disposed || !busy) return load();
    if (!pendingResume) {
      let resolve!: () => void;
      const promise = new Promise<void>(done => { resolve = done; });
      pendingResume = { promise, resolve };
    }
    return pendingResume.promise;
  };
  return {
    snapshot,
    subscribe(listener: (state: HubMPState) => void) {
      if (disposed) return () => {};
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    load,
    resume, // AppState puede llegar antes de que termine la apertura: no perder ese GET.
    connect: () => run('launching', async signal => {
      const launch = await api.authorize(signal);
      if (disposed) return;
      // El adaptador de navegador no devuelve credenciales ni decide el resultado.
      await openBrowser(launch.browser_url);
      if (!disposed) publish({ phase: 'waiting', connection: null, uncertain: false, message: null });
    }),
    refresh: () => run('refreshing', async signal => ready(await api.refresh(signal))),
    disconnect: (confirmed: boolean) => confirmed
      ? run('disconnecting', async signal => ready(await api.disconnect(signal))) : Promise.resolve(),
    dispose() {
      disposed = true; abort?.abort();
      pendingResume?.resolve(); pendingResume = null;
      publish({ phase: 'disposed', connection: null, uncertain: false, message: null });
      listeners.clear();
    },
  };
}
