import { marketplaceCartApi } from '@velzia/api-client';
import type { MarketplaceDeliveryAddress } from '@velzia/api-client';
import { createContext, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { useCustomerSession } from '../components/customer-session';

type AddressList = MarketplaceDeliveryAddress[] | 'loading' | 'error';
const DeliveryAddressContext = createContext<{
  rows: AddressList;
  selected?: MarketplaceDeliveryAddress;
  select: (addressId: number | null) => void;
  retry: () => void;
}>({ rows: [], select: () => undefined, retry: () => undefined });

export function DeliveryAddressProvider({ children }: { children: ReactNode }) {
  const session = useCustomerSession();
  const customerId = session.status === 'ready' ? session.id : undefined;
  const [result, setResult] = useState<{ customerId: string; attempt: number; rows: AddressList }>();
  const [choice, setChoice] = useState<{ customerId: string; addressId: number | null }>();
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!customerId) {
      setResult(undefined);
      setChoice(undefined);
      return;
    }
    const controller = new AbortController();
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
  }}>{children}</DeliveryAddressContext.Provider>;
}

export const useDeliveryAddress = () => useContext(DeliveryAddressContext);
