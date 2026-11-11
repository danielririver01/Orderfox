import { ApiError, marketplaceOrdersApi } from '@velzia/api-client';
import type { MarketplaceOrder } from '@velzia/api-client';
import { Link, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { colors } from '../components/discovery-ui';
import { OrderScreen, orderStyles } from '../components/order-ui';
import { CustomerGate, CustomerSignOut } from '../components/customer-session';

const statusLabels: Record<string, string> = {
  pending: 'Pendiente', confirmed: 'Confirmado', preparing: 'En preparación',
  ready: 'Listo', delivered: 'Entregado', cancelled: 'Cancelado',
};

const styles = StyleSheet.create({
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', gap: 8 },
  store: { flex: 1 },
  badge: { color: colors.accent, fontSize: 12 },
});

function OrderCard({ order }: { order: MarketplaceOrder }) {
  const itemSummary = order.items.map(item => `${item.quantity} × ${item.name}`).join(' · ');
  const date = order.created_at ? new Date(order.created_at).toLocaleDateString('es-CO') : null;

  return <View style={orderStyles.card}>
    <View style={styles.cardHeader}>
      <Text style={[orderStyles.cardTitle, styles.store]}>{order.store_name}</Text>
      <Text style={[orderStyles.cardTitle, styles.badge]}>{statusLabels[order.status] ?? order.status}</Text>
    </View>
    <Text style={orderStyles.muted}>Pedido #{order.order_number}{date ? ` · ${date}` : ''}</Text>
    {itemSummary ? <Text style={orderStyles.body} numberOfLines={2}>{itemSummary}</Text> : null}
    {['delivered', 'cancelled'].includes(order.status) ? <Link href={`/ayuda/${order.id}`} asChild>
      <Pressable accessibilityRole="link" accessibilityLabel={`Ayuda y soporte para el pedido ${order.order_number}`} style={orderStyles.secondaryAction}>
        <Text style={orderStyles.secondaryText}>Ayuda y soporte</Text>
      </Pressable>
    </Link> : null}
  </View>;
}

export default function OrdersScreen() {
  return <CustomerGate title="Mis pedidos"><Orders /></CustomerGate>;
}

function Orders() {
  const [orders, setOrders] = useState<MarketplaceOrder[]>([]);
  const [cursor, setCursor] = useState<number | null>(null);
  const [state, setState] = useState<'loading' | 'ready' | 'login' | 'error'>('loading');
  const [loadingMore, setLoadingMore] = useState(false);

  useFocusEffect(useCallback(() => {
    let active = true;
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
  }, []));

  async function loadMore() {
    if (cursor === null || loadingMore) return;
    setLoadingMore(true);
    try {
      const page = await marketplaceOrdersApi.list(cursor);
      setOrders(current => [...current, ...page.orders]);
      setCursor(page.next_cursor);
    } catch {
      setState('error');
    } finally {
      setLoadingMore(false);
    }
  }

  return <OrderScreen title="Mis pedidos">
    <CustomerSignOut />
    <Text style={orderStyles.subtitle}>Tus pedidos de Velzia GO.</Text>
    {state === 'loading' ? <Text style={orderStyles.notice}>Cargando pedidos…</Text> : null}
    {state === 'login' ? <Text style={orderStyles.notice}>Inicia sesión para ver tus pedidos.</Text> : null}
    {state === 'error' ? <Text style={orderStyles.notice}>No pudimos cargar tus pedidos. Revisa tu conexión e inténtalo de nuevo.</Text> : null}
    {state === 'ready' && orders.length === 0 ? <Text style={orderStyles.notice}>Aún no tienes pedidos en Velzia GO.</Text> : null}
    {orders.map(order => <OrderCard key={order.id} order={order} />)}
    {cursor !== null ? <Pressable accessibilityRole="button" disabled={loadingMore} onPress={loadMore} style={orderStyles.secondaryAction}>
      <Text style={orderStyles.secondaryText}>{loadingMore ? 'Cargando…' : 'Ver más pedidos'}</Text>
    </Pressable> : null}
  </OrderScreen>;
}
