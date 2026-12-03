import { marketplaceCartApi } from '@velzia/api-client';
import type { MarketplaceAddressInput, MarketplaceDeliveryAddress } from '@velzia/api-client';
import { createContext, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { useCustomerSession } from '../components/customer-session';

type AddressList = MarketplaceDeliveryAddress[] | 'loading' | 'error';
const DeliveryAddressContext = createContext<{
  rows: AddressList;
  selected?: MarketplaceDeliveryAddress;
  select: (addressId: number | null) => void;
  retry: () => void;
  save: (input: MarketplaceAddressInput, addressId?: number) => Promise<void>;
}>({ rows: [], select: () => undefined, retry: () => undefined, save: async () => undefined });

export function DeliveryAddressProvider({ children }: { children: ReactNode }) {
  const session = useCustomerSession();
  const customerId = session.status === 'ready' ? session.id : undefined;
  const [result, setResult] = useState<{ customerId: string; attempt: number; rows: AddressList }>();
  const [choice, setChoice] = useState<{ customerId: string; addressId: number | null }>();
  const [attempt, setAttempt] = useState(0);
  const current = useRef({ customerId, attempt });
  current.current = { customerId, attempt };
  const loading = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!customerId) {
      setResult(undefined);
      setChoice(undefined);
      return;
    }
    const controller = new AbortController();
    loading.current = controller;
    marketplaceCartApi.addresses(controller.signal).then(
      rows => { if (!controller.signal.aborted) setResult({ customerId, attempt, rows }); },
      () => { if (!controller.signal.aborted) setResult({ customerId, attempt, rows: 'error' }); },
    );
    return () => controller.abort();
  }, [customerId, attempt]);

  const rows = !customerId ? [] : result?.customerId === customerId && result.attempt === attempt
    ? result.rows : 'loading';
  const selectedId = choice?.customerId === customerId ? choice?.addressId : undefined;
  const selected = Array.isArray(rows) ? rows.find(item => selectedId === undefined
    ? item.is_default : item.id === selectedId) : undefined;

  return <DeliveryAddressContext.Provider value={{
    rows, selected,
    select: addressId => { if (customerId) setChoice({ customerId, addressId }); },
    retry: () => setAttempt(value => value + 1),
    save: async (input, addressId) => {
      if (!customerId) throw new Error('Inicia sesión para guardar tu dirección.');
      const saved = await marketplaceCartApi.saveAddress(input, addressId);
      if (current.current.customerId !== customerId) throw new Error('La sesión cambió.');
      loading.current?.abort(); // Una lectura anterior no puede sobrescribir el guardado.
      const activeAttempt = current.current.attempt;
      setResult(previous => ({ customerId, attempt: activeAttempt,
        rows: [...(previous?.customerId === customerId && Array.isArray(previous.rows)
          ? previous.rows.filter(row => row.id !== saved.id) : []), saved],
      }));
      setChoice({ customerId, addressId: saved.id });
    },
  }}>{children}</DeliveryAddressContext.Provider>;
}

export const useDeliveryAddress = () => useContext(DeliveryAddressContext);
