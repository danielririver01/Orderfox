/** Une el pedido real con el flujo de pago C10. */
import { ApiError, marketplaceOrdersApi } from '@velzia/api-client';
import type { MarketplaceOrder } from '@velzia/api-client';
import { randomUUID } from 'expo-crypto';
import * as WebBrowser from 'expo-web-browser';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState } from 'react-native';
import { createPaymentFlow, initialPaymentState } from './payment-flow';
import type { PaymentFlow, PaymentState } from './payment-flow';
import { paymentApi } from './payment-api';
import type { PaymentApi } from './payment-api';

export type OrderLoadState = 'loading' | 'ready' | 'unavailable' | 'error';

type Options = {
  api?: PaymentApi;
  openBrowser?: (url: string) => Promise<unknown>;
};

export function usePayment(orderId: number, options: Options = {}) {
  const [payment, setPayment] = useState<PaymentState>(initialPaymentState);
  const [order, setOrder] = useState<MarketplaceOrder | null>(null);
  const [orderState, setOrderState] = useState<OrderLoadState>('loading');
  const [orderAttempt, setOrderAttempt] = useState(0);
  const flow = useRef<PaymentFlow | null>(null);
  const { api, openBrowser } = options;

  useEffect(() => {
    if (!Number.isInteger(orderId) || orderId <= 0) {
      setOrder(null);
      setOrderState('unavailable');
      return;
    }
    const controller = new AbortController();
    let active = true;
    setOrderState('loading');
    marketplaceOrdersApi.get(orderId, controller.signal).then(
      value => { if (active) { setOrder(value); setOrderState('ready'); } },
      error => {
        if (!active || controller.signal.aborted) return;
        const code = error instanceof ApiError ? error.status : 0;
        setOrder(null);
        setOrderState(code === 400 || code === 403 || code === 404 ? 'unavailable' : 'error');
      },
    );
    return () => { active = false; controller.abort(); };
  }, [orderId, orderAttempt]);

  useEffect(() => {
    if (!Number.isInteger(orderId) || orderId <= 0) return;
    const instance = createPaymentFlow({
      orderId,
      api: api ?? paymentApi,
      openBrowser: openBrowser ?? (url => WebBrowser.openBrowserAsync(url, { showTitle: false })),
      newKey: () => randomUUID(),
    });
    flow.current = instance;
    const unsubscribe = instance.subscribe(setPayment);
    void instance.load();
    const subscription = AppState.addEventListener('change', next => {
      if (next === 'active') void instance.resume();
    });
    return () => {
      subscription.remove();
      unsubscribe();
      instance.dispose();
      flow.current = null;
    };
    // El flujo se reemplaza solo al cambiar de pedido.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orderId]);

  const pay = useCallback(() => flow.current?.pay() ?? Promise.resolve(), []);
  const retry = useCallback(() => flow.current?.retry() ?? Promise.resolve(), []);
  const consult = useCallback(() => flow.current?.consult() ?? Promise.resolve(), []);
  const reload = useCallback(() => {
    setOrderAttempt(value => value + 1);
    return flow.current?.load() ?? Promise.resolve();
  }, []);

  return { payment, order, orderState, pay, retry, consult, reload };
}
