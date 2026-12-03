import { ApiError, marketplaceCheckoutApi } from '@velzia/api-client';
import type { MarketplaceCart, MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { randomUUID } from 'expo-crypto';
import { createContext, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Platform } from 'react-native';

type Line = { key: string; product: MarketplaceProduct; quantity: number; modifierIds: number[] };
type Cart = { store: MarketplaceStore; lines: Line[] };
type OrderInput = MarketplaceCart & { quote_token: string };
type Attempt = { key: string; sessionId: string; input: OrderInput };
type CartContextValue = {
  cart: Cart | null;
  pending: boolean;
  add: (store: MarketplaceStore, product: MarketplaceProduct, modifierIds: number[], replace?: boolean, quantity?: number) => void;
  change: (key: string, step: number) => void;
  confirm: (sessionId: string, input?: OrderInput) => ReturnType<typeof marketplaceCheckoutApi.create>;
};
const CartContext = createContext<CartContextValue | null>(null);
const CART_STORAGE_KEY = 'velzia-go-cart-v1';

function readWebCart(): Cart | null {
  if (Platform.OS !== 'web' || typeof window === 'undefined') return null;
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(CART_STORAGE_KEY) ?? 'null') as Cart | null;
    if (!saved?.store?.id || !Array.isArray(saved.lines) || !saved.lines.length) return null;
    return saved.lines.every(line => line?.product?.id && Array.isArray(line.modifierIds)
      && Number.isInteger(line.quantity) && line.quantity > 0 && line.quantity <= 99) ? saved : null;
  } catch {
    return null;
  }
}

export function selectedExtras(product: MarketplaceProduct, modifierIds: number[]) {
  return (product.modifiers ?? []).filter(item => modifierIds.includes(item.id));
}

export function lineUnitPrice(product: MarketplaceProduct, modifierIds: number[]) {
  return product.price + selectedExtras(product, modifierIds).reduce((sum, item) => sum + item.price, 0);
}

export function cartLineKey(productId: number, modifierIds: number[]) {
  return [productId, ...[...modifierIds].sort((a, b) => a - b)].join('-');
}

const cop = new Intl.NumberFormat('es-CO');
export const money = (amount: number) => '$' + cop.format(amount);

export function checkoutRejected(error: unknown) {
  return error instanceof ApiError && Boolean(error.code) && [400, 404, 409, 422].includes(error.status);
}

export function CartProvider({ children }: { children: ReactNode }) {
  const [cart, setCart] = useState<Cart | null>(readWebCart);
  const [pending, setPending] = useState(false);
  const attempt = useRef<Attempt | null>(null);
  const submitting = useRef(false);

  useEffect(() => {
    if (Platform.OS !== 'web') return;
    // Solo se conserva el catálogo del carrito durante la pestaña.
    try {
      if (cart) window.sessionStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
      else window.sessionStorage.removeItem(CART_STORAGE_KEY);
    } catch {
      // El carrito en memoria también funciona con el almacenamiento desactivado.
    }
  }, [cart]);

  function add(store: MarketplaceStore, product: MarketplaceProduct, modifierIds: number[], replace = false, quantity = 1) {
    if (attempt.current || !Number.isInteger(quantity) || quantity < 1 || quantity > 99) return;
    const selected = [...modifierIds].sort((a, b) => a - b);
    const key = cartLineKey(product.id, selected);
    setCart(current => {
      if (current && current.store.id !== store.id && !replace) return current;
      const lines = current?.store.id === store.id ? current.lines : [];
      const match = lines.find(line => line.key === key);
      if (match) return { store, lines: lines.map(line => line.key === key
        ? { ...line, quantity: Math.min(99, line.quantity + quantity) } : line) };
      if (lines.length >= 50) return current;
      return { store, lines: [...lines, { key, product, quantity, modifierIds: selected }] };
    });
  }

  function change(key: string, step: number) {
    if (attempt.current) return;
    setCart(current => {
      if (!current) return current;
      const lines = current.lines.map(line => line.key === key
        ? { ...line, quantity: Math.min(99, line.quantity + step) } : line)
        .filter(line => line.quantity > 0);
      return lines.length ? { ...current, lines } : null;
    });
  }

  async function confirm(sessionId: string, input?: OrderInput) {
    if (submitting.current) throw new Error('El pedido se está confirmando.');
    const order = attempt.current ?? (input && { key: randomUUID(), sessionId, input });
    if (!order) throw new Error('Cotiza el pedido antes de confirmarlo.');
    if (order.sessionId !== sessionId) throw new Error('Entra con la cuenta que inició este pedido para reintentarlo.');
    submitting.current = true;
    attempt.current = order;
    setPending(true);
    try {
      const result = await marketplaceCheckoutApi.create(order.input, order.key);
      attempt.current = null;
      setPending(false);
      setCart(null);
      return result;
    } catch (error) {
      if (checkoutRejected(error)) {
        attempt.current = null;
        setPending(false);
      }
      throw error;
    } finally {
      submitting.current = false;
    }
  }

  return <CartContext.Provider value={{ cart, pending, add, change, confirm }}>{children}</CartContext.Provider>;
}

export function useCart() {
  const cart = useContext(CartContext);
  if (!cart) throw new Error('Falta CartProvider');
  return cart;
}
