import { marketplaceApi } from '@velzia/api-client';
import type { MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { OrderScreen, orderStyles } from '../../components/order-ui';
import { ProductPhoto } from '../../components/product-photo';
import { StoreCartBar } from '../../components/store-cart-bar';
import { ProductCustomization } from '../../components/product-customization';
import { lineUnitPrice, money, useCart } from '../../lib/cart';
type Menu = Awaited<ReturnType<typeof marketplaceApi.store>>;

export default function StoreScreen() {
  const { storeId } = useLocalSearchParams<{ storeId: string }>();
  const [menu, setMenu] = useState<Menu | null>(null);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const [customizing, setCustomizing] = useState<MarketplaceProduct | null>(null);
  const id = Number(storeId);
  useEffect(() => {
    if (!Number.isSafeInteger(id) || id < 1) return;
    const controller = new AbortController();
    setMenu(null);
    setError(false);
    setCustomizing(null);
    marketplaceApi.store(id, controller.signal).then(value => {
      if (!controller.signal.aborted) setMenu(value);
    }, () => {
      if (!controller.signal.aborted) setError(true);
    });
    return () => controller.abort();
  }, [id, retry]);
  return <OrderScreen title={menu?.store.name ?? 'Tienda'} ordersSection={false} footer={<StoreCartBar storeId={id} />}>
    {error || !Number.isSafeInteger(id) || id < 1 ? <>
      <Text style={orderStyles.notice}>No pudimos cargar esta tienda.</Text>
      <Pressable accessibilityRole="button" onPress={() => setRetry(value => value + 1)} style={orderStyles.secondaryAction}>
        <Text style={orderStyles.secondaryText}>Reintentar</Text>
      </Pressable>
    </> : menu ? <>
      {!menu.store.is_open_now && <Text style={orderStyles.notice}>La tienda está cerrada.</Text>}
      {menu.products.length === 0 && <Text style={orderStyles.notice}>Esta tienda aún no tiene productos.</Text>}
      {menu.products.map(product => <Product key={product.id} store={menu.store} product={product} onCustomize={() => setCustomizing(product)} />)}
      {customizing && menu.store.id === id && <ProductCustomization key={customizing.id} product={customizing} store={menu.store} onClose={() => setCustomizing(null)} />}
    </> : <Text style={orderStyles.notice}>Cargando menú…</Text>}
  </OrderScreen>;
}

function Product({ store, product, onCustomize }: {
  store: MarketplaceStore;
  product: MarketplaceProduct;
  onCustomize: () => void;
}) {
  const { cart, pending, add } = useCart();
  const [replace, setReplace] = useState(false);
  const modifiers = product.modifiers ?? [];
  const total = lineUnitPrice(product, []);
  const available = product.is_available && store.is_open_now && !pending;
  function addProduct(overwrite = false) {
    if (!available) return;
    if (cart && cart.store.id !== store.id && !overwrite) {
      setReplace(true);
      return;
    }
    add(store, product, [], overwrite);
    setReplace(false);
  }
  return <View style={orderStyles.card}>
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
      <ProductPhoto photo={product.image_url} />
      <View style={{ flex: 1 }}><Text style={orderStyles.cardTitle}>{product.name}</Text>
        <Text style={orderStyles.muted}>{money(total)}</Text></View>
    </View>
    {available && <Pressable accessibilityRole="button" style={orderStyles.action} onPress={() => modifiers.length ? onCustomize() : addProduct()}>
      <Text style={orderStyles.actionText}>{modifiers.length ? 'Personalizar' : 'Agregar'}</Text>
    </Pressable>}
    {!product.is_available && <Text style={orderStyles.muted}>Agotado</Text>}
    {replace && available && <View style={{ gap: 8 }}>
      <Text style={orderStyles.body}>Tu carrito tiene productos de {cart?.store.name}. ¿Quieres vaciarlo para pedir aquí?</Text>
      <Pressable accessibilityRole="button" style={orderStyles.action} onPress={() => addProduct(true)}><Text style={orderStyles.actionText}>Vaciar y agregar</Text></Pressable>
      <Pressable accessibilityRole="button" style={orderStyles.secondaryAction} onPress={() => setReplace(false)}><Text style={orderStyles.secondaryText}>Conservar carrito</Text></Pressable>
    </View>}
  </View>;
}
