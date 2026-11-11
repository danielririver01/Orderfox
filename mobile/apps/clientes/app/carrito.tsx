import { marketplaceCartApi } from '@velzia/api-client';
import type { MarketplaceCart, MarketplaceCartQuote } from '@velzia/api-client';
import { useRouter } from 'expo-router';
import * as Location from 'expo-location';
import { useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { CustomerGate, useCustomerSession } from '../components/customer-session';
import { bold, colors } from '../components/discovery-ui';
import { OrderScreen, orderStyles } from '../components/order-ui';
import { ProductPhoto } from '../components/product-photo';
import { checkoutRejected, lineUnitPrice, money, selectedExtras, useCart } from '../lib/cart';

type Coordinates = { lat: number; lng: number };

export default function CartScreen() {
  const { cart, change, confirm, pending } = useCart();
  const session = useCustomerSession();
  const router = useRouter();
  const [signIn, setSignIn] = useState(false);
  const [address, setAddress] = useState('');
  const [coordinates, setCoordinates] = useState<Coordinates | null>(null);
  const [quote, setQuote] = useState<{ snapshot: string; data: MarketplaceCartQuote } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const busyRef = useRef(false);

  if (!cart) return <OrderScreen title="Tu carrito" ordersSection={false}><Text style={orderStyles.notice}>Tu carrito está vacío.</Text></OrderScreen>;
  if ((signIn || pending) && session.status !== 'ready') return <CustomerGate title="Tu carrito">{null}</CustomerGate>;

  const payload: MarketplaceCart | null = coordinates && address.trim() ? {
    store_id: cart.store.id,
    items: cart.lines.map(line => ({
      product_id: line.product.id, quantity: line.quantity, modifier_ids: line.modifierIds,
    })),
    delivery: { ...coordinates, address: address.trim() },
  } : null;
  const snapshot = JSON.stringify([session.id, payload]);
  const currentQuote = quote?.snapshot === snapshot ? quote.data : null;
  const locked = busy || pending;

  async function run(action: () => Promise<void>) {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Intenta de nuevo.');
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  function locate() {
    void run(async () => {
      setCoordinates(null);
      const permission = await Location.requestForegroundPermissionsAsync();
      if (!permission.granted) throw new Error('Permite el acceso a tu ubicación para cotizar el domicilio.');
      const result = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
      setCoordinates({ lat: result.coords.latitude, lng: result.coords.longitude });
    });
  }

  function submit() {
    if (session.status !== 'ready') {
      setSignIn(true);
      return;
    }
    void run(async () => {
      if (pending || (payload && currentQuote)) {
        if (!session.id) return;
        try {
          await confirm(session.id, payload && currentQuote ? { ...payload, quote_token: currentQuote.quote_token } : undefined);
        } catch (failure) {
          if (checkoutRejected(failure)) setQuote(null);
          throw failure;
        }
        router.dismissTo('/pedidos');
      } else if (payload) {
        const data = await marketplaceCartApi.quote(payload);
        setQuote({ snapshot, data });
      }
    });
  }

  const actionLabel = pending ? 'Reintentar confirmación'
    : currentQuote ? 'Confirmar pedido'
    : session.status === 'ready' ? 'Cotizar domicilio' : 'Iniciar sesión para continuar';
  const disabled = busy || (session.status === 'ready' && !payload && !pending);
  const subtotal = cart.lines.reduce((sum, line) =>
    sum + lineUnitPrice(line.product, line.modifierIds) * line.quantity, 0);

  return <OrderScreen title="Tu carrito" ordersSection={false}>
    <View style={orderStyles.card}>
      <Text style={orderStyles.subtitle}>{cart.store.name}</Text>
      {cart.lines.map((line, index) => {
        const extras = selectedExtras(line.product, line.modifierIds);
        const price = lineUnitPrice(line.product, line.modifierIds);
        return <View key={line.key} style={styles.line}>
          <ProductPhoto photo={line.product.image_url} />
          <View style={styles.product}>
            <Text style={orderStyles.cardTitle}>{line.product.name}</Text>
            {extras.length > 0 && <Text style={orderStyles.muted}>{extras.map(item => item.name).join(' · ')}</Text>}
            <Text style={orderStyles.muted}>{money(currentQuote?.items[index]?.subtotal ?? price * line.quantity)}</Text>
          </View>
          <View style={styles.stepper}>
            <Pressable accessibilityRole="button" accessibilityLabel={`Quitar uno de ${line.product.name}`}
              disabled={locked} style={styles.step} onPress={() => change(line.key, -1)}><Text>−</Text></Pressable>
            <Text style={orderStyles.body}>{line.quantity}</Text>
            <Pressable accessibilityRole="button" accessibilityLabel={`Agregar uno de ${line.product.name}`}
              disabled={locked || line.quantity >= 99} style={styles.step} onPress={() => change(line.key, 1)}><Text>+</Text></Pressable>
          </View>
        </View>;
      })}
      <View style={styles.deliveryModes}>
        <Text style={[orderStyles.secondaryText, styles.mode, styles.activeMode]}>Domicilio</Text>
        <Text accessibilityState={{ disabled: true }} style={[orderStyles.muted, styles.mode]}>Recoger en local · No disponible</Text>
      </View>
      {!pending && <>
        <TextInput accessibilityLabel="Dirección de entrega" placeholder="Dirección de entrega"
          value={address} onChangeText={value => { setAddress(value); setCoordinates(null); setQuote(null); }}
          maxLength={500} editable={!busy} style={[orderStyles.body, styles.address]} />
        <Pressable accessibilityRole="button" disabled={busy} style={orderStyles.secondaryAction} onPress={locate}>
          <Text style={orderStyles.secondaryText}>{coordinates ? 'Actualizar ubicación de entrega' : 'Usar mi ubicación para esta dirección'}</Text>
        </Pressable>
        {coordinates && <Text style={orderStyles.muted}>Ubicación lista</Text>}
      </>}
      {currentQuote && <View style={styles.amount}>
        <Text style={orderStyles.muted}>Domicilio</Text>
        <Text style={orderStyles.muted}>{currentQuote.delivery.free_delivery ? 'Gratis' : money(currentQuote.delivery.charged_delivery_fee)}</Text>
      </View>}
      <View style={styles.amount}>
        <Text style={orderStyles.cardTitle}>{currentQuote ? 'Total' : 'Subtotal de productos'}</Text>
        <Text style={styles.total}>{money(currentQuote?.total ?? subtotal)}</Text>
      </View>
      {pending && <Text style={orderStyles.muted}>Si la respuesta se interrumpió, puedes reintentar el mismo pedido.</Text>}
      {error ? <Text accessibilityRole="alert" style={orderStyles.notice}>{error}</Text> : null}
      <Pressable accessibilityRole="button" disabled={disabled} style={[orderStyles.action, disabled && styles.disabled]} onPress={submit}>
        <Text style={orderStyles.actionText}>{busy ? 'Un momento…' : actionLabel}</Text>
      </Pressable>
    </View>
  </OrderScreen>;
}

const styles = StyleSheet.create({
  line: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 10,
    borderBottomColor: colors.border, borderBottomWidth: StyleSheet.hairlineWidth },
  product: { flex: 1 },
  stepper: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  step: { width: 44, height: 44, borderRadius: 12, backgroundColor: colors.canvas,
    alignItems: 'center', justifyContent: 'center' },
  deliveryModes: { flexDirection: 'row', gap: 4, borderRadius: 14, backgroundColor: colors.canvas, padding: 4 },
  mode: { flex: 1, padding: 8, textAlign: 'center' },
  activeMode: { backgroundColor: colors.surface, borderRadius: 10 },
  address: { backgroundColor: colors.neutral, minHeight: 44, borderRadius: 10, paddingHorizontal: 12 },
  amount: { flexDirection: 'row', alignItems: 'baseline', justifyContent: 'space-between', gap: 8 },
  total: { color: colors.ink, fontFamily: bold, fontSize: 22 },
  disabled: { opacity: 0.5 },
});
