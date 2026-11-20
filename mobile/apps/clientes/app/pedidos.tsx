import { SectionState } from '../components/section-state';
import { ApiError, marketplaceOrdersApi } from '@velzia/api-client';
import type { MarketplaceOrder } from '@velzia/api-client';
import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { CustomerGate } from '../components/customer-session';
import { bold, BottomNavigation, colors } from '../components/discovery-ui';
import { HomeHeader } from '../components/home-header';
import { SectionHeader } from '../components/home-ui';
import {
  ActiveOrderCard, EmptyOrders, HistoryRow, MoreOrders, OrdersTabs,
} from '../components/orders-ui';

/**
 * Pedidos de Velzia GO — diseño aprobado el 12 de noviembre de 2026.
 * Pestañas En curso / Historial, pedido activo con progreso real, historial con
 * «Volver a pedir» y estado sin pedidos con el copy oficial corregido.
 */
export default function OrdersScreen() {
  return <CustomerGate title="Pedidos"><Orders /></CustomerGate>;
}

function Orders() {
  const router = useRouter();
  const [orders, setOrders] = useState<MarketplaceOrder[]>([]);
  const [cursor, setCursor] = useState<number | null>(null);
  const [state, setState] = useState<'loading' | 'ready' | 'login' | 'error'>('loading');
  const [retry, setRetry] = useState(0);
  const [pageError, setPageError] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [tab, setTab] = useState<'current' | 'history'>('current');

  useFocusEffect(useCallback(() => {
    let active = true;
    setState('loading');
    setPageError(false);
    marketplaceOrdersApi.list().then(
      page => {
        if (!active) return;
        setOrders(page.orders);
        setCursor(page.next_cursor);
        setState('ready');
      },
      error => {
        if (!active) return;
        setState(error instanceof ApiError && error.status === 401 ? 'login' : 'error');
      },
    );
    return () => { active = false; };
  }, [retry]));

  async function loadMore() {
    if (cursor === null || loadingMore) return;
    setLoadingMore(true);
    setPageError(false);
    try {
      const page = await marketplaceOrdersApi.list(cursor);
      setOrders(current => [...current, ...page.orders]);
      setCursor(page.next_cursor);
    } catch {
      setPageError(true);
    } finally {
      setLoadingMore(false);
    }
  }

  const activeOrders = orders.filter(order => isActiveOrder(order.status));
  const historyOrders = orders.filter(order => !isActiveOrder(order.status));
  const empty = orders.length === 0;

  return <SafeAreaView edges={['left', 'right']} style={styles.screen}>
    <StatusBar barStyle="dark-content" />
    <SafeAreaView edges={['top']}><HomeHeader /></SafeAreaView>

    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.scroll}>
      <View style={styles.column}>
        <View style={styles.heading}>
          <Text accessibilityRole="header" style={styles.title}>Pedidos</Text>
          <Text style={styles.subtitle}>Consulta el estado de tus pedidos y tu historial.</Text>
        </View>

        <OrdersTabs tab={tab} activeCount={activeOrders.length} onSelect={setTab} />

        {state === 'loading' && <SectionState title="Cargando pedidos…" busy />}
        {state === 'login' && <SectionState title="Tu sesión necesita verificarse" action="Ir a Perfil"
          onAction={() => router.push('/perfil')} />}
        {state === 'error' && <SectionState title="No pudimos cargar tus pedidos" detail="Revisa tu conexión e inténtalo de nuevo."
          action="Reintentar" onAction={() => setRetry(value => value + 1)} />}
        {state === 'ready' && empty && cursor === null && <EmptyOrders onExplore={() => router.push('/explorar')} />}
        {state !== 'login' && (!empty || (state === 'ready' && cursor !== null)) && <>
            {tab === 'current' ? (
              activeOrders.length === 0
                ? <SectionState title={cursor === null ? 'No tienes pedidos en curso' : 'No hay pedidos en curso en esta página'} />
                : activeOrders.map(order => <ActiveOrderCard key={order.id} order={order} />)
            ) : (
              historyOrders.length === 0
                ? <SectionState title={cursor === null ? 'Aún no tienes pedidos en el historial' : 'Aún quedan pedidos por consultar'}
                    action={activeOrders.length ? 'Ver pedidos en curso' : undefined} onAction={() => setTab('current')} />
                : historyOrders.map(order => <HistoryRow key={order.id} order={order}
                  onReorder={() => router.push(`/tienda/${order.store_id}`)} />)
            )}

            {tab === 'current' && historyOrders.length > 0 && <>
              <SectionHeader title="Historial reciente" action="Ver todo"
                onAction={() => setTab('history')} />
              {historyOrders.slice(0, 2).map(order => <HistoryRow key={order.id} order={order}
                onReorder={() => router.push(`/tienda/${order.store_id}`)} />)}
            </>}

            {state === 'ready' && cursor !== null && (tab === 'history' || activeOrders.length === 0) &&
              (pageError ? <SectionState title="No pudimos cargar más pedidos" action="Reintentar" onAction={loadMore} />
                : <MoreOrders loading={loadingMore} onPress={loadMore} />)}
          </>}
      </View>
    </ScrollView>

    <BottomNavigation current="pedidos" accentActive />
  </SafeAreaView>;
}

function isActiveOrder(status: string) {
  return status === 'pending' || status === 'confirmed';
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  scroll: { paddingTop: 8, paddingBottom: 28 },
  column: {
    width: '100%', maxWidth: 460, alignSelf: 'center',
    paddingHorizontal: 16, gap: 16,
  },
  heading: { gap: 4 },
  title: { color: colors.ink, fontFamily: bold, fontSize: 30, lineHeight: 36 },
  subtitle: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 14, lineHeight: 20 },
});
