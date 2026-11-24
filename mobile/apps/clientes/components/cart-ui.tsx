import type { MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { bold, colors } from './discovery-ui';
import { MopedIcon } from './moped-icon';
import { ProductPhoto } from './product-photo';
import { lineUnitPrice, money } from '../lib/cart';

const regular = 'Plus Jakarta Sans';

export type CartLine = {
  key: string;
  product: MarketplaceProduct;
  quantity: number;
  modifierIds: number[];
};

/* ── Iconos dibujados ───────────────────────────────────────────────────── */

function ShopIcon({ color = colors.link }: { color?: string }) {
  return <View accessible={false} style={styles.shopIcon}>
    <View style={[styles.shopAwning, { backgroundColor: color }]} />
    <View style={[styles.shopBody, { borderColor: color }]} />
  </View>;
}

function TagIcon() {
  return <View accessible={false} style={styles.tag}>
    <View style={styles.tagHole} />
  </View>;
}

function CardIcon() {
  return <View accessible={false} style={styles.cardIcon}>
    <View style={styles.cardStripe} />
  </View>;
}

function ClockIcon() {
  return <View accessible={false} style={styles.clock}>
    <View style={styles.clockHour} />
    <View style={styles.clockMinute} />
  </View>;
}

/* ── Bloque comercio + productos ────────────────────────────────────────── */

export function CartCard({ store, types, eta, lines, onOpenStore, onAddMore, onChangeQuantity, locked }: {
  store: MarketplaceStore;
  types: string;
  eta: string;
  lines: CartLine[];
  onOpenStore: () => void;
  onAddMore: () => void;
  onChangeQuantity: (key: string, step: number) => void;
  locked: boolean;
}) {
  return <View style={styles.card}>
    <View style={styles.storeRow}>
      <View style={styles.storePhoto}>
        <Text accessible={false} style={styles.storeInitials}>{store.name.trim().slice(0, 2).toUpperCase()}</Text>
        <ProductPhoto photo={store.cover_image} style={styles.storeCover} fallback={false} />
      </View>
      <View style={styles.storeCopy}>
        <Text numberOfLines={1} style={styles.storeName}>{store.name}</Text>
        <Text numberOfLines={1} style={styles.storeTypes}>{types || 'Comercio'}</Text>
        <View style={styles.storeMeta}>
          {store.rating != null
            ? <>
              <Text accessible={false} style={styles.star}>★</Text>
              <Text style={styles.rating}>{store.rating.toLocaleString('es-CO', {
                minimumFractionDigits: 1, maximumFractionDigits: 1,
              })}</Text>
              <Text style={styles.reviews}>({store.review_count})</Text>
            </>
            : <Text style={styles.newBadge}>Nuevo</Text>}
          {!!eta && <>
          <Text accessible={false} style={styles.metaDot}>·</Text>
          <ClockIcon />
          <Text numberOfLines={1} style={styles.eta}>{eta}</Text>
          </>}
        </View>
      </View>
      <Pressable accessibilityRole="button" accessibilityLabel={`Ver tienda ${store.name}`}
        onPress={onOpenStore} style={styles.storeAction}>
        <ShopIcon />
        <Text style={styles.storeActionText}>Ver tienda</Text>
      </Pressable>
    </View>

    {lines.map((line, index) => {
      const unit = lineUnitPrice(line.product, line.modifierIds);
      return <View key={line.key} style={[styles.line, index === 0 && styles.lineFirst]}>
        <View style={styles.linePhoto}>
          <Text accessible={false} style={styles.lineInitials}>{line.product.name.trim().slice(0, 1).toUpperCase()}</Text>
          <ProductPhoto photo={line.product.image_url} style={styles.lineCover} fallback={false} />
        </View>
        <View style={styles.lineCopy}>
          <Text numberOfLines={2} style={styles.lineName}>{line.product.name}</Text>
          {line.product.description ? <Text numberOfLines={2} style={styles.lineDescription}>{line.product.description}</Text> : null}
          <Text style={styles.linePrice}>{money(unit)}</Text>
        </View>
        <View style={styles.lineRight}>
          {/* Menú contextual visual aprobado, sin acciones implementadas. */}
          <Text accessible={false} style={styles.dots}>⋮</Text>
          <View style={styles.stepper}>
            <Pressable accessibilityRole="button" accessibilityLabel={`Quitar uno de ${line.product.name}`}
              disabled={locked} hitSlop={6} onPress={() => onChangeQuantity(line.key, -1)} style={styles.stepButton}>
              <Text style={styles.stepMinus}>−</Text>
            </Pressable>
            <Text accessibilityLabel={`${line.quantity} unidades`} style={styles.quantity}>{line.quantity}</Text>
            <Pressable accessibilityRole="button" accessibilityLabel={`Agregar uno de ${line.product.name}`}
              disabled={locked || line.quantity >= 99} hitSlop={6} onPress={() => onChangeQuantity(line.key, 1)} style={styles.stepButton}>
              <Text style={styles.stepPlus}>+</Text>
            </Pressable>
          </View>
        </View>
      </View>;
    })}

    <Pressable accessibilityRole="button" accessibilityLabel="Agregar más productos" onPress={onAddMore}
      style={styles.addMore}>
      <View style={styles.addMorePlus}><Text accessible={false} style={styles.addMorePlusText}>+</Text></View>
      <Text style={styles.addMoreText}>Agregar más productos</Text>
      <Text accessible={false} style={styles.addMoreChevron}>›</Text>
    </Pressable>
  </View>;
}

/* ── Filas informativas ─────────────────────────────────────────────────── */

export function CouponCard({ onApply }: { onApply: () => void }) {
  return <View style={styles.infoCard}>
    <TagIcon />
    <View style={styles.infoCopy}>
      <Text style={styles.infoTitle}>¿Tienes un cupón?</Text>
      <Text style={styles.infoText}>Aplica un descuento a tu pedido.</Text>
    </View>
    <Pressable accessibilityRole="button" accessibilityLabel="Aplicar cupón" onPress={onApply}
      style={styles.applyButton}>
      <Text style={styles.applyText}>Aplicar</Text>
    </Pressable>
  </View>;
}

export function AddressCard({ address, onPress }: { address: string; onPress: () => void }) {
  return <Pressable accessibilityRole="button" accessibilityLabel="Dirección de entrega"
    accessibilityValue={{ text: address }} onPress={onPress} style={styles.infoCard}>
    <Image accessible={false} source={require('../assets/location.png')} style={styles.pin} />
    <View style={styles.infoCopy}>
      <Text style={styles.infoTitle}>Dirección de entrega</Text>
      <Text numberOfLines={2} style={styles.infoText}>{address}</Text>
    </View>
    <Text accessible={false} style={styles.chevron}>›</Text>
  </Pressable>;
}

export function FreeDeliveryCard({ threshold }: { threshold: number }) {
  return <View style={styles.freeCard}>
    <MopedIcon color={colors.success} size={22} />
    <View style={styles.infoCopy}>
      <Text style={styles.freeTitle}>¡Domicilio gratis!</Text>
      <Text style={styles.infoText}>Tu pedido supera los {money(threshold)}.</Text>
    </View>
    <View style={styles.freeChip}>
      <Text accessible={false} style={styles.freeCheck}>✓</Text>
      <Text style={styles.freeChipText}>Envío gratis</Text>
    </View>
  </View>;
}

/* ── Resumen ────────────────────────────────────────────────────────────── */

export function OrderSummaryCard({ subtotal, productCount, quotedFee, freeDelivery, total, hasQuote, quoteLabel }: {
  subtotal: number;
  productCount: number;
  quotedFee: number | null;
  freeDelivery: boolean;
  total: number | null;
  quoteLabel?: string;
  hasQuote: boolean;
}) {
  return <View style={styles.summary}>
    <Text accessibilityRole="header" style={styles.summaryTitle}>Resumen del pedido</Text>
    <View style={styles.summaryRow}>
      <Text style={styles.summaryLabel}>Subtotal ({productCount} {productCount === 1 ? 'producto' : 'productos'})</Text>
      <Text style={styles.summaryValue}>{money(subtotal)}</Text>
    </View>
    <View style={styles.summaryRow}>
      <Text style={styles.summaryLabel}>Domicilio</Text>
      {!hasQuote ? <Text style={styles.summaryMuted}>{quoteLabel ?? "Pendiente de cotizar"}</Text>
        : freeDelivery ? <View style={styles.deliveryValues}>
          {quotedFee != null && quotedFee > 0
            ? <Text style={styles.strikethrough}>{money(quotedFee)}</Text> : null}
          <Text style={styles.freeValue}>Gratis</Text>
        </View>
        : <Text style={styles.summaryValue}>{money(quotedFee ?? 0)}</Text>}
    </View>
    <View style={styles.divider} />
    <View style={styles.summaryRow}>
      <Text style={styles.totalLabel}>Total a pagar</Text>
      <Text style={styles.totalValue}>{total == null ? "Pendiente" : money(total)}</Text>
    </View>
  </View>;
}

export function PaymentCard({ onPress }: { onPress: () => void }) {
  return <Pressable accessibilityRole="button" accessibilityLabel="Método de pago" onPress={onPress}
    style={styles.infoCard}>
    <CardIcon />
    <View style={styles.infoCopy}>
      <Text style={styles.infoTitle}>Método de pago</Text>
      <Text style={styles.infoText}>Selecciona cómo quieres pagar.</Text>
    </View>
    <Text accessible={false} style={styles.chevron}>›</Text>
  </Pressable>;
}

export function CartCta({ busy, disabled, onPress }: {
  busy: boolean;
  disabled: boolean;
  onPress: () => void;
}) {
  return <Pressable accessibilityRole="button" accessibilityLabel="Continuar con el pedido"
    accessibilityState={{ disabled }} disabled={disabled} onPress={onPress}
    style={[styles.cta, disabled && styles.ctaDisabled]}>
    <Text style={styles.ctaText}>{busy ? 'Confirmando pedido…' : 'Continuar con el pedido'}</Text>
    <Text accessible={false} style={styles.ctaChevron}>›</Text>
  </Pressable>;
}

export function CartNotice({ children }: { children: string }) {
  return <Text accessibilityLiveRegion="polite" style={styles.notice}>{children}</Text>;
}

const styles = StyleSheet.create({
  shopIcon: { width: 15, height: 15 },
  shopAwning: { position: 'absolute', top: 2, left: 0, width: 15, height: 4.5, borderRadius: 2 },
  shopBody: { position: 'absolute', top: 7.5, left: 2, width: 11, height: 5.5, borderWidth: 1.3 },
  tag: {
    width: 22, height: 22, borderRadius: 5, borderWidth: 1.8, borderColor: colors.link,
    transform: [{ rotate: '-45deg' }],
  },
  tagHole: {
    position: 'absolute', right: 4, top: 2, width: 4, height: 4, borderRadius: 2,
    backgroundColor: colors.link,
  },
  cardIcon: { width: 24, height: 18, borderRadius: 4, borderWidth: 1.8, borderColor: colors.link, justifyContent: 'center' },
  cardStripe: { height: 3, backgroundColor: colors.link },
  clock: { width: 13, height: 13, borderRadius: 7, borderWidth: 1.3, borderColor: colors.muted, alignItems: 'center', justifyContent: 'center' },
  clockHour: { position: 'absolute', width: 1.2, height: 3, backgroundColor: colors.muted, top: 1.6 },
  clockMinute: { position: 'absolute', width: 2.8, height: 1.2, backgroundColor: colors.muted, left: 5.5, top: 5.5 },
  card: {
    backgroundColor: colors.surface, borderRadius: 18, padding: 10,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 10, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  storeRow: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingBottom: 8 },
  storePhoto: {
    width: 74, height: 74, borderRadius: 14, backgroundColor: colors.neutral,
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  storeInitials: { position: 'absolute', color: colors.muted, fontFamily: bold, fontSize: 22 },
  storeCover: { width: '100%', height: '100%', borderRadius: 14 },
  storeCopy: { flex: 1, gap: 2 },
  storeName: { color: colors.ink, fontFamily: bold, fontSize: 17 },
  storeTypes: { color: colors.muted, fontFamily: regular, fontSize: 12.5 },
  storeMeta: { marginTop: 3, flexDirection: 'row', alignItems: 'center', gap: 4 },
  star: { color: colors.rating, fontSize: 13 },
  rating: { color: colors.ink, fontFamily: bold, fontSize: 12.5 },
  reviews: { color: colors.muted, fontFamily: regular, fontSize: 12 },
  newBadge: {
    paddingHorizontal: 8, paddingVertical: 2, borderRadius: 9, backgroundColor: colors.neutral,
    color: colors.link, fontFamily: bold, fontSize: 11,
  },
  metaDot: { color: colors.muted, fontSize: 12, marginHorizontal: 2 },
  eta: { color: colors.muted, fontFamily: regular, fontSize: 12 },
  storeAction: {
    height: 34, paddingHorizontal: 11, borderRadius: 17, backgroundColor: colors.neutral,
    flexDirection: 'row', alignItems: 'center', gap: 4,
  },
  storeActionText: { color: colors.link, fontFamily: bold, fontSize: 12 },
  line: {
    flexDirection: 'row', alignItems: 'flex-start', gap: 10, paddingVertical: 7,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border,
  },
  lineFirst: { borderTopWidth: 0 },
  linePhoto: {
    width: 56, height: 56, borderRadius: 12, backgroundColor: colors.neutral,
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  lineInitials: { position: 'absolute', color: colors.muted, fontFamily: bold, fontSize: 18 },
  lineCover: { width: '100%', height: '100%', borderRadius: 12 },
  lineCopy: { flex: 1, gap: 1 },
  lineName: { color: colors.ink, fontFamily: bold, fontSize: 14.5 },
  lineDescription: { color: colors.muted, fontFamily: regular, fontSize: 11, lineHeight: 14 },
  linePrice: { marginTop: 2, color: colors.ink, fontFamily: bold, fontSize: 14 },
  lineRight: { alignItems: 'flex-end', gap: 8 },
  dots: { color: colors.placeholder, fontSize: 18, lineHeight: 18 },
  stepper: {
    flexDirection: 'row', alignItems: 'center', height: 34, borderRadius: 17,
    borderWidth: 1, borderColor: colors.border, overflow: 'hidden',
  },
  stepButton: { width: 34, height: 32, alignItems: 'center', justifyContent: 'center' },
  stepMinus: { color: colors.muted, fontSize: 17, lineHeight: 20 },
  stepPlus: { color: colors.link, fontSize: 17, lineHeight: 20 },
  quantity: { minWidth: 22, textAlign: 'center', color: colors.ink, fontFamily: bold, fontSize: 14 },
  addMore: {
    marginTop: 6, height: 44, borderRadius: 12, backgroundColor: colors.neutral,
    flexDirection: 'row', alignItems: 'center', paddingHorizontal: 12, gap: 8,
  },
  addMorePlus: { width: 22, height: 22, borderRadius: 11, backgroundColor: colors.action, alignItems: 'center', justifyContent: 'center' },
  addMorePlusText: { color: colors.surface, fontSize: 16, lineHeight: 18, fontFamily: bold },
  addMoreText: { flex: 1, color: colors.link, fontFamily: bold, fontSize: 14.5 },
  addMoreChevron: { color: colors.link, fontSize: 20, marginTop: -2 },
  infoCard: {
    flexDirection: 'row', alignItems: 'center', gap: 12, padding: 12,
    backgroundColor: colors.surface, borderRadius: 16,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 8, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  infoCopy: { flex: 1, gap: 2 },
  infoTitle: { color: colors.ink, fontFamily: bold, fontSize: 15.5 },
  infoText: { color: colors.muted, fontFamily: regular, fontSize: 12.5, lineHeight: 17 },
  applyButton: { height: 34, paddingHorizontal: 14, borderRadius: 17, backgroundColor: colors.neutral, alignItems: 'center', justifyContent: 'center' },
  applyText: { color: colors.link, fontFamily: bold, fontSize: 12.5 },
  pin: { width: 22, height: 22, tintColor: colors.link },
  chevron: { color: colors.link, fontSize: 20, marginTop: -2 },
  freeCard: {
    flexDirection: 'row', alignItems: 'center', gap: 12, padding: 14,
    backgroundColor: colors.successSurface, borderRadius: 16,
  },
  freeTitle: { color: colors.success, fontFamily: bold, fontSize: 15 },
  freeChip: {
    height: 26, paddingHorizontal: 8, borderRadius: 13, backgroundColor: colors.successBadge,
    flexDirection: 'row', alignItems: 'center', gap: 3,
  },
  freeCheck: { color: colors.success, fontSize: 10, fontFamily: bold },
  freeChipText: { color: colors.success, fontFamily: bold, fontSize: 11 },
  summary: {
    backgroundColor: colors.surface, borderRadius: 16, padding: 14, gap: 7,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 8, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  summaryTitle: { color: colors.ink, fontFamily: bold, fontSize: 17, marginBottom: 2 },
  summaryRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  summaryLabel: { flex: 1, color: colors.ink, fontFamily: regular, fontSize: 13.5 },
  summaryValue: { color: colors.ink, fontFamily: regular, fontSize: 13.5 },
  summaryMuted: { color: colors.muted, fontFamily: regular, fontSize: 12.5 },
  deliveryValues: { flexDirection: 'row', alignItems: 'baseline', gap: 8 },
  strikethrough: { color: colors.muted, fontFamily: regular, fontSize: 12.5, textDecorationLine: 'line-through' },
  freeValue: { color: colors.success, fontFamily: bold, fontSize: 13.5 },
  divider: { height: StyleSheet.hairlineWidth, backgroundColor: colors.border, marginVertical: 4 },
  totalLabel: { flex: 1, color: colors.ink, fontFamily: bold, fontSize: 16 },
  totalValue: { color: colors.ink, fontFamily: bold, fontSize: 20 },
  cta: {
    height: 54, borderRadius: 27, backgroundColor: colors.action,
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8,
    shadowColor: colors.shadow, shadowOpacity: 0.25, shadowRadius: 12, shadowOffset: { width: 0, height: 6 },
    elevation: 3,
  },
  ctaDisabled: { opacity: 0.55 },
  ctaText: { color: colors.surface, fontFamily: bold, fontSize: 18 },
  ctaChevron: { color: colors.surface, fontSize: 22, marginTop: -2 },
  notice: { color: colors.muted, fontFamily: regular, fontSize: 12.5, lineHeight: 17 },
});
