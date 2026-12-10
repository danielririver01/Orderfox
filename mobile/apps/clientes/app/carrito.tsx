import { EmptyState } from '../components/empty-state';
import { SectionState } from '../components/section-state';
import { marketplaceCartApi } from '@velzia/api-client';
import type { MarketplaceCartQuote } from '@velzia/api-client';
import { useRouter } from 'expo-router';
import type { Href } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { AddressSheet } from '../components/address-sheet';
import {
  AddressCard, CartCard, CartCta, CartNotice, CouponCard, FreeDeliveryCard,
  OrderSummaryCard, PaymentCard,
} from '../components/cart-ui';
import { CustomerGate } from '../components/customer-session';
import { bold, BottomNavigation, colors } from '../components/discovery-ui';
import { HomeHeader } from '../components/home-header';
import { checkoutRejected, lineUnitPrice, useCart } from '../lib/cart';
import { useDeliveryAddress } from '../lib/delivery-address';
import { discovery } from '../lib/discovery';
import { useListings } from '../lib/useListings';
import { useCustomerSession } from '../components/customer-session';

type QuoteState = 'idle' | 'loading' | 'ready' | 'error';

// La API acepta la cotización durante 10 minutos. Renovarla antes del límite.
const quoteRefreshMs = 9 * 60 * 1000;

/**
 * Carrito de Velzia GO — diseño aprobado el 12 de noviembre de 2026.
 * Resumen cotizado con datos reales; sin cupones ni pago todavía.
 */
export default function CartScreen() {
  return <CustomerGate title="Carrito"><CartContent /></CustomerGate>;
}

function CartContent() {
  const router = useRouter();
  const session = useCustomerSession();
  const { cart, change, confirm, pending } = useCart();
  const { selected: savedAddress } = useDeliveryAddress();
  const categories = useListings(discovery.categories);
  const [quote, setQuote] = useState<{ key: string; data: MarketplaceCartQuote; refreshAt: number } | null>(null);
  const [quoteState, setQuoteState] = useState<QuoteState>('idle');
  const [quoteAttempt, retryQuote] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [sheetOpen, setSheetOpen] = useState(false);
  const [couponNotice, setCouponNotice] = useState('');
  const [paymentNotice, setPaymentNotice] = useState('');

  const quoteInput = useMemo(() => {
    if (!cart || !savedAddress?.has_coordinates) return null;
    return {
      store_id: cart.store.id,
      items: cart.lines.map(line => ({
        product_id: line.product.id, quantity: line.quantity, modifier_ids: line.modifierIds,
      })),
      delivery: { address_id: savedAddress.id },
    };
  }, [cart, savedAddress]);

  // El mismo address_id puede tener otro pin o texto después de editarse.
  const quoteKey = quoteInput ? JSON.stringify([quoteInput, savedAddress]) : '';

  useEffect(() => {
    if (!quoteInput) {
      setQuote(null);
      setQuoteState('idle');
      return;
    }
    let active = true;
    setQuoteState('loading');
    const refreshAt = Date.now() + quoteRefreshMs;
    marketplaceCartApi.quote(quoteInput).then(
      data => { if (active) { setQuote({ key: quoteKey, data, refreshAt }); setQuoteState('ready'); } },
      () => { if (active) { setQuote(null); setQuoteState('error'); } },
    );
    return () => { active = false; };
  }, [quoteKey, quoteAttempt]);

  useEffect(() => {
    if (!quote || quote.key !== quoteKey) return;
    const timer = setTimeout(() => {
      setQuote(null);
      retryQuote(value => value + 1);
    }, Math.max(0, quote.refreshAt - Date.now()));
    return () => clearTimeout(timer);
  }, [quote, quoteKey]);

  const currentQuote = quote?.key === quoteKey && quote.refreshAt > Date.now() ? quote.data : null;
  const categoryNames = useMemo(() => new Map<number, string>(
    Array.isArray(categories.rows)
      ? categories.rows.map(category => [category.id, category.name] as [number, string])
      : [],
  ), [categories.rows]);

  if (!cart) {
    return <SafeAreaView edges={['left', 'right']} style={styles.screen}>
      <StatusBar barStyle="dark-content" />
      <SafeAreaView edges={['top']}><HomeHeader /></SafeAreaView>
      <ScrollView contentContainerStyle={styles.emptyWrap}>
        <Text accessibilityRole="header" style={styles.title}>Carrito</Text>
        <View style={styles.emptyBody}>
          <EmptyState illustration={require('../assets/cart-empty.png')} title="Tu carrito está vacío"
            description="Descubre productos y comercios que te encantarán"
            action={{ label: 'Explorar comercios', onPress: () => router.push('/explorar') }} />
        </View>
      </ScrollView>
      <BottomNavigation current="carrito" accentActive />
    </SafeAreaView>;
  }

  const types = (cart.store.category_ids ?? [])
    .map(id => categoryNames.get(id))
    .filter(Boolean)
    .join(' · ');
  const productCount = cart.lines.reduce((sum, line) => sum + line.quantity, 0);
  const clientSubtotal = cart.lines.reduce((sum, line) =>
    sum + lineUnitPrice(line.product, line.modifierIds) * line.quantity, 0);
  const subtotal = currentQuote?.subtotal ?? clientSubtotal;
  const total = currentQuote?.total ?? null;
  const eta = currentQuote ? `≈ ${currentQuote.delivery.eta_min} min` : '';
  const locked = busy || pending || quoteState === 'loading';

  async function submit() {
    if (!cart || busy) return;
    if (!savedAddress) {
      setSheetOpen(true);
      return;
    }
    setBusy(true);
    setError('');
    try {
      let data = currentQuote;
      if (!data) {
        if (!quoteInput) throw new Error('La dirección necesita una ubicación para calcular el domicilio.');
        data = await marketplaceCartApi.quote(quoteInput);
        setQuote({ key: quoteKey, data, refreshAt: Date.now() + quoteRefreshMs });
      }
      if (!session.id) return;
      let orderId: number;
      try {
        const result = await confirm(session.id, { ...quoteInput!, quote_token: data.quote_token });
        orderId = result.order.id;
      } catch (failure) {
        if (checkoutRejected(failure)) {
          const refreshed = await marketplaceCartApi.quote(quoteInput!);
          setQuote({ key: quoteKey, data: refreshed, refreshAt: Date.now() + quoteRefreshMs });
        }
        throw failure;
      }
      // C10: el pedido ya existe; el pago se resuelve en su propia pantalla.
      router.replace(`/pago/${orderId}` as Href);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Intenta de nuevo.');
    } finally {
      setBusy(false);
    }
  }

  return <SafeAreaView edges={['left', 'right']} style={styles.screen}>
    <StatusBar barStyle="dark-content" />
    <SafeAreaView edges={['top']}><HomeHeader /></SafeAreaView>

    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.scroll}>
      <View style={styles.column}>
        <View style={styles.heading}>
          <Text accessibilityRole="header" style={styles.title}>Carrito</Text>
          <Text style={styles.subtitle}>Revisa tu pedido y finaliza la compra.</Text>
        </View>

        <CartCard store={cart.store} types={types} eta={eta} lines={cart.lines}
          locked={locked} onChangeQuantity={change}
          onOpenStore={() => router.push(`/tienda/${cart.store.id}`)}
          onAddMore={() => router.push(`/tienda/${cart.store.id}`)} />

        <CouponCard onApply={() => {
          setCouponNotice('Los cupones estarán disponibles próximamente.');
          setPaymentNotice('');
        }} />
        {couponNotice ? <CartNotice>{couponNotice}</CartNotice> : null}

        <AddressCard address={savedAddress?.address ?? 'Elige tu dirección de entrega'}
          onPress={() => setSheetOpen(true)} />

        {savedAddress && !savedAddress.has_coordinates && <SectionState
          title="Falta la ubicación de esta dirección" detail="Elige una dirección con ubicación para calcular el domicilio."
          action="Elegir dirección" onAction={() => setSheetOpen(true)} />}
        {quoteState === 'error' && <SectionState title="No pudimos calcular el domicilio"
          detail="Tus productos siguen en el carrito." action="Reintentar" onAction={() => retryQuote(value => value + 1)} />}

        {currentQuote?.delivery.free_delivery
          ? <FreeDeliveryCard threshold={currentQuote.delivery.free_delivery_threshold} /> : null}

        <OrderSummaryCard subtotal={subtotal} productCount={productCount} hasQuote={!!currentQuote}
          quoteLabel={quoteState === "loading" ? "Calculando domicilio…" : undefined}
          quotedFee={currentQuote?.delivery.quoted_delivery_fee ?? null}
          freeDelivery={!!currentQuote?.delivery.free_delivery} total={total} />

        <PaymentCard onPress={() => {
          setPaymentNotice('Elegirás el medio de pago en Mercado Pago al confirmar el pedido.');
          setCouponNotice('');
        }} />
        {paymentNotice ? <CartNotice>{paymentNotice}</CartNotice> : null}

        {error ? <CartNotice>{error}</CartNotice> : null}

        <CartCta busy={busy} disabled={locked || (!!savedAddress && !currentQuote)} onPress={submit} />
      </View>
    </ScrollView>

    <AddressSheet visible={sheetOpen} onClose={() => setSheetOpen(false)} />
    <BottomNavigation current="carrito" accentActive />
  </SafeAreaView>;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  scroll: { paddingTop: 8, paddingBottom: 28 },
  column: {
    width: '100%', maxWidth: 460, alignSelf: 'center',
    paddingHorizontal: 16, gap: 10,
  },
  heading: { gap: 3, marginBottom: 0 },
  title: { color: colors.ink, fontFamily: bold, fontSize: 30, lineHeight: 36 },
  subtitle: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 14, lineHeight: 20 },
  emptyWrap: { flexGrow: 1, width: '100%', maxWidth: 460, alignSelf: 'center', padding: 16, gap: 10 },
  emptyBody: { flexGrow: 1, justifyContent: 'center', paddingVertical: 24 },
});
