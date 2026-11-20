import { marketplaceApi } from '@velzia/api-client';
import type { MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { Link, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { bold, colors } from '../../components/discovery-ui';
import { OrderScreen, orderStyles } from '../../components/order-ui';
import { ProductPhoto } from '../../components/product-photo';
import { lineUnitPrice, money, useCart } from '../../lib/cart';
type Menu = Awaited<ReturnType<typeof marketplaceApi.store>>;

export default function StoreScreen() {
  const { storeId } = useLocalSearchParams<{ storeId: string }>();
  const [menu, setMenu] = useState<Menu | null>(null);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const [confirmation, setConfirmation] = useState<{ name: string } | null>(null);
  const { cart } = useCart();
  const id = Number(storeId);
  useEffect(() => {
    if (!confirmation) return;
    const timer = setTimeout(() => setConfirmation(null), 4200);
    return () => clearTimeout(timer);
  }, [confirmation]);
  useEffect(() => {
    if (!Number.isSafeInteger(id) || id < 1) return;
    const controller = new AbortController();
    setMenu(null);
    setError(false);
    setConfirmation(null);
    marketplaceApi.store(id, controller.signal).then(value => {
      if (!controller.signal.aborted) setMenu(value);
    }, () => {
      if (!controller.signal.aborted) setError(true);
    });
    return () => controller.abort();
  }, [id, retry]);
  const footer = confirmation && cart?.store.id === id ? (
    <View style={styles.confirmation}>
      <Text accessible={false} style={styles.check}>✓</Text>
      <View style={styles.confirmationCopy} accessibilityLiveRegion="polite">
        <Text style={styles.confirmationTitle}>Agregado al carrito</Text>
        <Text numberOfLines={1} style={styles.confirmationProduct}>{confirmation.name}</Text>
      </View>
      <Link href="/carrito" asChild>
        <Pressable accessibilityRole="link" style={styles.confirmationLink}>
          <Text style={styles.confirmationTitle}>Ver carrito</Text>
        </Pressable>
      </Link>
    </View>
  ) : null;
  return <OrderScreen title={menu?.store.name ?? 'Tienda'} ordersSection={false} footer={footer}>
    {error || !Number.isSafeInteger(id) || id < 1 ? <>
      <Text style={orderStyles.notice}>No pudimos cargar esta tienda.</Text>
      <Pressable accessibilityRole="button" onPress={() => setRetry(value => value + 1)} style={orderStyles.secondaryAction}>
        <Text style={orderStyles.secondaryText}>Reintentar</Text>
      </Pressable>
    </> : menu ? <>
      {!menu.store.is_open_now && <Text style={orderStyles.notice}>La tienda está cerrada.</Text>}
      {menu.products.length === 0 && <Text style={orderStyles.notice}>Esta tienda aún no tiene productos.</Text>}
      {menu.products.map(product => <Product key={product.id} store={menu.store} product={product}
        onAdded={name => setConfirmation({ name })} />)}
    </> : <Text style={orderStyles.notice}>Cargando menú…</Text>}
  </OrderScreen>;
}

function Product({ store, product, onAdded }: {
  store: MarketplaceStore;
  product: MarketplaceProduct;
  onAdded: (name: string) => void;
}) {
  const { cart, pending, add } = useCart();
  const [selected, setSelected] = useState<number[]>([]);
  const [replace, setReplace] = useState(false);
  const modifiers = product.modifiers ?? [];
  const total = lineUnitPrice(product, selected);
  const available = product.is_available && store.is_open_now && !pending;
  function addProduct(overwrite = false) {
    if (!available) return;
    if (cart && cart.store.id !== store.id && !overwrite) {
      setReplace(true);
      return;
    }
    add(store, product, selected, overwrite);
    setReplace(false);
    onAdded(product.name);
  }
  return <View style={orderStyles.card}>
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
      <ProductPhoto photo={product.image_url} />
      <View style={{ flex: 1 }}><Text style={orderStyles.cardTitle}>{product.name}</Text>
        <Text style={orderStyles.muted}>{money(total)}</Text></View>
    </View>
    {available && modifiers.map(modifier => {
      const checked = selected.includes(modifier.id);
      return <Pressable key={modifier.id} accessibilityRole="checkbox" accessibilityState={{ checked }}
        style={orderStyles.secondaryAction} onPress={() => {
          setSelected(current => checked ? current.filter(id => id !== modifier.id) : [...current, modifier.id]);
        }}><Text style={orderStyles.secondaryText}>{checked ? '✓ ' : '+ '}{modifier.name} · {money(modifier.price)}</Text></Pressable>;
    })}
    {available && <Pressable accessibilityRole="button" style={orderStyles.action} onPress={() => addProduct()}>
      <Text style={orderStyles.actionText}>Agregar</Text>
    </Pressable>}
    {!product.is_available && <Text style={orderStyles.muted}>Agotado</Text>}
    {replace && available && <View style={{ gap: 8 }}>
      <Text style={orderStyles.body}>Tu carrito tiene productos de {cart?.store.name}. ¿Quieres vaciarlo para pedir aquí?</Text>
      <Pressable accessibilityRole="button" style={orderStyles.action} onPress={() => addProduct(true)}><Text style={orderStyles.actionText}>Vaciar y agregar</Text></Pressable>
      <Pressable accessibilityRole="button" style={orderStyles.secondaryAction} onPress={() => setReplace(false)}><Text style={orderStyles.secondaryText}>Conservar carrito</Text></Pressable>
    </View>}
  </View>;
}

const styles = StyleSheet.create({
  confirmation: {
    width: '100%', maxWidth: 388, alignSelf: 'center', flexDirection: 'row', alignItems: 'center',
    gap: 10, paddingHorizontal: 12, paddingVertical: 6, borderRadius: 14,
    backgroundColor: colors.ink, marginBottom: 8,
  },
  check: {
    width: 24, lineHeight: 24, borderRadius: 12, overflow: 'hidden', textAlign: 'center',
    backgroundColor: colors.surface, color: colors.ink, fontFamily: bold,
  },
  confirmationCopy: { flex: 1, minWidth: 0 },
  confirmationTitle: { color: colors.surface, fontFamily: bold, fontSize: 13 },
  confirmationProduct: { color: colors.border, fontSize: 12 },
  confirmationLink: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 4 },
});
