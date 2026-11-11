import { marketplaceApi } from '@velzia/api-client';
import type { MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { Link, useLocalSearchParams } from 'expo-router';
import type { Href } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { OrderScreen, orderStyles } from '../../components/order-ui';
import { ProductPhoto } from '../../components/product-photo';
import { lineUnitPrice, money, useCart } from '../../lib/cart';
type Menu = Awaited<ReturnType<typeof marketplaceApi.store>>;

export default function StoreScreen() {
  const { storeId } = useLocalSearchParams<{ storeId: string }>();
  const [menu, setMenu] = useState<Menu | null>(null);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const id = Number(storeId);
  useEffect(() => {
    if (!Number.isSafeInteger(id) || id < 1) return;
    const controller = new AbortController();
    setMenu(null);
    setError(false);
    marketplaceApi.store(id, controller.signal).then(value => {
      if (!controller.signal.aborted) setMenu(value);
    }, () => {
      if (!controller.signal.aborted) setError(true);
    });
    return () => controller.abort();
  }, [id, retry]);
  return <OrderScreen title={menu?.store.name ?? 'Tienda'} ordersSection={false}>
    <Link href={'/carrito' as Href} style={orderStyles.secondaryText}>Ver carrito</Link>
    {error || !Number.isSafeInteger(id) || id < 1 ? <>
      <Text style={orderStyles.notice}>No pudimos cargar esta tienda.</Text>
      <Pressable accessibilityRole="button" onPress={() => setRetry(value => value + 1)} style={orderStyles.secondaryAction}>
        <Text style={orderStyles.secondaryText}>Reintentar</Text>
      </Pressable>
    </> : menu ? <>
      {!menu.store.is_open_now && <Text style={orderStyles.notice}>La tienda está cerrada.</Text>}
      {menu.products.length === 0 && <Text style={orderStyles.notice}>Esta tienda aún no tiene productos.</Text>}
      {menu.products.map(product => <Product key={product.id} store={menu.store} product={product} />)}
    </> : <Text style={orderStyles.notice}>Cargando menú…</Text>}
  </OrderScreen>;
}

function Product({ store, product }: { store: MarketplaceStore; product: MarketplaceProduct }) {
  const { cart, pending, add } = useCart();
  const [selected, setSelected] = useState<number[]>([]);
  const [replace, setReplace] = useState(false);
  const [added, setAdded] = useState(false);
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
    setAdded(true);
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
          setAdded(false);
          setSelected(current => checked ? current.filter(id => id !== modifier.id) : [...current, modifier.id]);
        }}><Text style={orderStyles.secondaryText}>{checked ? '✓ ' : '+ '}{modifier.name} · {money(modifier.price)}</Text></Pressable>;
    })}
    {available && <Pressable accessibilityRole="button" style={orderStyles.action} onPress={() => addProduct()}>
      <Text style={orderStyles.actionText}>Agregar</Text>
    </Pressable>}
    {!product.is_available && <Text style={orderStyles.muted}>Agotado</Text>}
    {added && <Text accessibilityLiveRegion="polite" style={orderStyles.muted}>Agregado al carrito</Text>}
    {replace && available && <View style={{ gap: 8 }}>
      <Text style={orderStyles.body}>Tu carrito tiene productos de {cart?.store.name}. ¿Quieres vaciarlo para pedir aquí?</Text>
      <Pressable accessibilityRole="button" style={orderStyles.action} onPress={() => addProduct(true)}><Text style={orderStyles.actionText}>Vaciar y agregar</Text></Pressable>
      <Pressable accessibilityRole="button" style={orderStyles.secondaryAction} onPress={() => setReplace(false)}><Text style={orderStyles.secondaryText}>Conservar carrito</Text></Pressable>
    </View>}
  </View>;
}
