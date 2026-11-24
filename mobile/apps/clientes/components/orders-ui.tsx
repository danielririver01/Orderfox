import type { MarketplaceOrder } from '@velzia/api-client';
import { Fragment } from 'react';
import type { ReactNode } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { bold, colors } from './discovery-ui';
import { MopedIcon } from './moped-icon';
import { ProductPhoto } from './product-photo';
import { money } from '../lib/cart';

const regular = 'Plus Jakarta Sans';

export const ACTIVE_STATUSES = ['pending', 'confirmed'] as const;

const STATUS_LABELS: Record<string, string> = {
  pending: 'Pendiente',
  confirmed: 'Confirmado',
  delivered: 'Entregado',
  cancelled: 'Cancelado',
  expired: 'Expirado',
};

/** Pasos aprobados; «Preparando» y «En camino» aún no los produce el backend. */
const STEPS = ['Confirmado', 'Preparando', 'En camino', 'Entregado'] as const;

function reachedStep(status: string) {
  if (status === 'delivered') return STEPS.length;
  if (status === 'confirmed') return 1;
  if (status === 'pending') return 0;
  return -1;
}

export function statusLabel(status: string) {
  return STATUS_LABELS[status] ?? status;
}

export function formatOrderDate(iso: string | null) {
  if (!iso) return '';
  return new Date(iso).toLocaleString('es-CO', {
    day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit',
  }).replace(' de ', ' ');
}

/* ── Iconos dibujados (sin dependencias nuevas) ─────────────────────────── */

function ClockIcon({ color = colors.ink }: { color?: string }) {
  return <View accessible={false} style={[styles.clock, { borderColor: color }]}>
    <View style={[styles.clockHour, { backgroundColor: color }]} />
    <View style={[styles.clockMinute, { backgroundColor: color }]} />
  </View>;
}

/* ── Pestañas ───────────────────────────────────────────────────────────── */

export function OrdersTabs({ tab, activeCount, onSelect }: {
  tab: 'current' | 'history';
  activeCount: number;
  onSelect: (tab: 'current' | 'history') => void;
}) {
  return <View style={styles.tabs}>
    <Pressable accessibilityRole="tab" accessibilityState={{ selected: tab === 'current' }}
      accessibilityLabel={`En curso, ${activeCount} pedidos`}
      onPress={() => onSelect('current')} style={[styles.tab, tab === 'current' && styles.tabActive]}>
      <MopedIcon color={tab === 'current' ? colors.accentText : colors.ink} size={18} />
      <Text style={[styles.tabLabel, tab === 'current' && styles.tabLabelActive]}>
        En curso ({activeCount})
      </Text>
    </Pressable>
    <Pressable accessibilityRole="tab" accessibilityState={{ selected: tab === 'history' }}
      accessibilityLabel="Historial" onPress={() => onSelect('history')}
      style={[styles.tab, tab === 'history' && styles.tabActive]}>
      <ClockIcon color={tab === 'history' ? colors.accentText : colors.ink} />
      <Text style={[styles.tabLabel, tab === 'history' && styles.tabLabelActive]}>Historial</Text>
    </Pressable>
  </View>;
}

/* ── Pedido activo ──────────────────────────────────────────────────────── */

export function ActiveOrderCard({ order }: { order: MarketplaceOrder }) {
  const thumb = order.items.find(item => item.image_url)?.image_url;
  const initials = order.store_name.trim().slice(0, 2).toUpperCase();
  const reached = reachedStep(order.status);
  return <View style={styles.activeCard}>
    <View style={styles.activeTop}>
      <View style={styles.activePhoto}>
        <Text accessible={false} style={styles.activeInitials}>{initials}</Text>
        <ProductPhoto photo={thumb} style={styles.activeCover} fallback={false} />
      </View>
      <View style={styles.activeCopy}>
        <Text numberOfLines={1} style={styles.activeStore}>{order.store_name}</Text>
        <Text style={styles.activeNumber}>Pedido #{order.order_number}</Text>
      </View>
      <View style={[styles.chip, styles.chipAccent]}>
        <MopedIcon color={colors.accent} size={18} />
        <Text style={[styles.chipText, styles.chipTextAccent]}>{statusLabel(order.status)}</Text>
      </View>
    </View>

    {reached >= 0 && <View style={styles.steps}>
      {STEPS.map((label, index) => {
        const completed = index < reached;
        // Solo «Pendiente» tiene paso activo: el backend aún no produce
        // «Preparando» ni «En camino», así que no se marcan como actuales.
        const active = order.status === 'pending' && index === 0;
        return <Fragment key={label}>
          {index > 0 && <View style={[styles.connector, completed && styles.connectorDone]} />}
          <View style={styles.step}>
            <View style={[styles.stepDot,
              completed && styles.stepDotDone,
              active && styles.stepDotActive]}>
              {completed
                ? <Text accessible={false} style={styles.stepCheck}>✓</Text>
                : active ? <View style={styles.stepCenter} /> : null}
            </View>
            <Text style={[styles.stepLabel, active && styles.stepLabelActive]}>{label}</Text>
          </View>
        </Fragment>;
      })}
    </View>}
  </View>;
}

/* ── Historial ──────────────────────────────────────────────────────────── */

export function HistoryRow({ order, onReorder }: {
  order: MarketplaceOrder; onReorder: () => void;
}) {
  const thumb = order.items.find(item => item.image_url)?.image_url;
  const initials = order.store_name.trim().slice(0, 2).toUpperCase();
  const delivered = order.status === 'delivered';
  return <View style={styles.historyCard}>
    <View style={styles.historyPhoto}>
      <Text accessible={false} style={styles.historyInitials}>{initials}</Text>
      <ProductPhoto photo={thumb} style={styles.historyCover} fallback={false} />
    </View>
    <View style={styles.historyCopy}>
      <Text numberOfLines={1} style={styles.historyStore}>{order.store_name}</Text>
      <Text numberOfLines={1} style={styles.historyMeta}>
        #{order.order_number} · {formatOrderDate(order.created_at)}
      </Text>
    </View>
    <View style={styles.historyRight}>
      <View style={[styles.chip, styles.chipSmall, delivered ? styles.chipGreen : styles.chipNeutral]}>
        {delivered ? <Text accessible={false} style={[styles.chipCheck, styles.chipTextGreen, styles.chipCheckSmall]}>✓</Text> : null}
        <Text style={[styles.chipText, styles.chipTextSmall,
          delivered ? styles.chipTextGreen : styles.chipTextNeutral]}>
          {statusLabel(order.status)}
        </Text>
      </View>
      <Text style={styles.historyTotal}>{money(order.total)}</Text>
    </View>
    <Pressable accessibilityRole="button" accessibilityLabel={`Volver a pedir en ${order.store_name}`}
      onPress={onReorder} style={styles.reorder}>
      <Text accessible={false} style={styles.reorderGlyph}>↻</Text>
      <Text style={styles.reorderText}>Volver a pedir</Text>
    </Pressable>
  </View>;
}

/* ── Estado sin pedidos ─────────────────────────────────────────────────── */

export function EmptyOrders({ onExplore }: { onExplore: () => void }) {
  return <View style={styles.empty}>
    <Image accessible={false} resizeMode="contain" source={require('../assets/orders-empty.png')}
      style={styles.illustration} />
    <Text accessibilityRole="header" style={styles.emptyTitle}>Aún no tienes pedidos</Text>
    <Text style={styles.emptyText}>Descubre comercios y productos cerca de ti.</Text>
    <Pressable accessibilityRole="button" accessibilityLabel="Explorar ahora"
      onPress={onExplore} style={styles.exploreAction}>
      <Image accessible={false} source={require('../assets/search.png')} style={styles.exploreIcon} />
      <Text style={styles.exploreText}>Explorar ahora</Text>
    </Pressable>
  </View>;
}

export function OrdersNotice({ children }: { children: ReactNode }) {
  return <Text accessibilityLiveRegion="polite" style={styles.notice}>{children}</Text>;
}

export function MoreOrders({ loading, onPress }: { loading: boolean; onPress: () => void }) {
  return <Pressable accessibilityRole="button" disabled={loading} onPress={onPress}
    style={styles.more}>
    <Text style={styles.moreText}>{loading ? 'Cargando…' : 'Ver más pedidos'}</Text>
  </Pressable>;
}

const styles = StyleSheet.create({
  clock: { width: 16, height: 16, borderRadius: 8, borderWidth: 1.4, alignItems: 'center', justifyContent: 'center' },
  clockHour: { position: 'absolute', width: 1.4, height: 4, top: 2 },
  clockMinute: { position: 'absolute', width: 3.5, height: 1.4, left: 7, top: 7 },
  tabs: {
    flexDirection: 'row', padding: 3, borderRadius: 27, backgroundColor: colors.surface,
    borderWidth: 1, borderColor: colors.border,
  },
  tab: {
    flex: 1, minHeight: 46, borderRadius: 23, flexDirection: 'row',
    alignItems: 'center', justifyContent: 'center', gap: 7,
  },
  tabActive: { backgroundColor: colors.selected },
  tabLabel: { color: colors.ink, fontFamily: bold, fontSize: 14.5 },
  tabLabelActive: { color: colors.accentText },
  activeCard: {
    backgroundColor: colors.surface, borderRadius: 20, padding: 14, gap: 14,
    shadowColor: colors.shadow, shadowOpacity: 0.06, shadowRadius: 12, shadowOffset: { width: 0, height: 4 },
    elevation: 2,
  },
  activeTop: { flexDirection: 'row', alignItems: 'flex-start', gap: 12 },
  activePhoto: {
    width: 84, height: 84, borderRadius: 12, backgroundColor: colors.neutral,
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  activeInitials: { position: 'absolute', color: colors.muted, fontFamily: bold, fontSize: 24 },
  activeCover: { width: '100%', height: '100%', borderRadius: 12 },
  activeCopy: { flex: 1, gap: 3, paddingTop: 2 },
  activeStore: { color: colors.ink, fontFamily: bold, fontSize: 18 },
  activeNumber: { color: colors.muted, fontFamily: regular, fontSize: 12.5 },
  chip: { flexDirection: 'row', alignItems: 'center', gap: 4, height: 30, paddingHorizontal: 10, borderRadius: 15 },
  chipAccent: { backgroundColor: colors.selected },
  chipGreen: { backgroundColor: colors.successSurface },
  chipNeutral: { backgroundColor: colors.neutral },
  chipText: { fontFamily: bold, fontSize: 11.5 },
  chipTextAccent: { color: colors.accentText },
  chipTextGreen: { color: colors.success },
  chipTextNeutral: { color: colors.muted },
  chipCheck: { fontSize: 11 },
  steps: { flexDirection: 'row', alignItems: 'flex-start' },
  connector: { flex: 1, height: 2, marginTop: 11, backgroundColor: colors.border },
  connectorDone: { backgroundColor: colors.action },
  step: { width: 66, alignItems: 'center', gap: 6 },
  stepDot: {
    width: 24, height: 24, borderRadius: 12, borderWidth: 2, borderColor: colors.border,
    backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center',
  },
  stepDotDone: { backgroundColor: colors.action, borderColor: colors.action },
  stepDotActive: { borderColor: colors.accent },
  stepCenter: { width: 9, height: 9, borderRadius: 5, backgroundColor: colors.accent },
  stepCheck: { color: colors.surface, fontFamily: bold, fontSize: 12 },
  stepLabel: { color: colors.muted, fontFamily: regular, fontSize: 11, textAlign: 'center' },
  stepLabelActive: { color: colors.accentText, fontFamily: bold },
  historyCard: {
    flexDirection: 'row', alignItems: 'center', gap: 7, padding: 9,
    backgroundColor: colors.surface, borderRadius: 16,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 10, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  historyPhoto: {
    width: 52, height: 52, borderRadius: 10, backgroundColor: colors.neutral,
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  historyInitials: { position: 'absolute', color: colors.muted, fontFamily: bold, fontSize: 15 },
  historyCover: { width: '100%', height: '100%', borderRadius: 10 },
  historyCopy: { flex: 1, gap: 2 },
  historyStore: { color: colors.ink, fontFamily: bold, fontSize: 14 },
  historyMeta: { color: colors.muted, fontFamily: regular, fontSize: 10 },
  historyRight: { alignItems: 'flex-end', gap: 4 },
  historyTotal: { color: colors.ink, fontFamily: bold, fontSize: 14 },
  chipSmall: { height: 26, paddingHorizontal: 7, gap: 2 },
  chipTextSmall: { fontSize: 10.5 },
  chipCheckSmall: { fontSize: 9 },
  reorder: {
    height: 30, paddingHorizontal: 7, borderRadius: 15, borderWidth: 1, borderColor: colors.border,
    flexDirection: 'row', alignItems: 'center', gap: 2,
  },
  reorderGlyph: { color: colors.link, fontSize: 11, marginTop: -1 },
  reorderText: { color: colors.link, fontFamily: bold, fontSize: 10.5 },
  empty: {
    backgroundColor: colors.canvas, borderRadius: 24, paddingVertical: 24, paddingHorizontal: 20,
    alignItems: 'center', gap: 8,
  },
  illustration: { width: 168, height: 118, marginBottom: 4 },
  emptyTitle: { color: colors.ink, fontFamily: bold, fontSize: 20 },
  emptyText: { color: colors.muted, fontFamily: regular, fontSize: 14, lineHeight: 20, textAlign: 'center' },
  exploreAction: {
    marginTop: 6, height: 52, paddingHorizontal: 26, borderRadius: 26, backgroundColor: colors.action,
    flexDirection: 'row', alignItems: 'center', gap: 8,
  },
  exploreIcon: { width: 18, height: 18, tintColor: colors.surface },
  exploreText: { color: colors.surface, fontFamily: bold, fontSize: 15 },
  notice: { color: colors.muted, fontFamily: regular, fontSize: 13, lineHeight: 19 },
  more: { minHeight: 44, alignSelf: 'center', justifyContent: 'center', paddingHorizontal: 16 },
  moreText: { color: colors.link, fontFamily: bold, fontSize: 13 },
});
