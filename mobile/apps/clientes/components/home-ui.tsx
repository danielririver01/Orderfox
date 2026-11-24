import type { MarketplaceOrder, MarketplaceStore } from '@velzia/api-client';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import type { ReactNode } from 'react';
import {
  Image, Pressable, ScrollView, StyleSheet, Text, TextInput, View, useWindowDimensions,
} from 'react-native';
import { bold, colors } from './discovery-ui';
import { storeInitials } from './store-badge';
import { ProductPhoto } from './product-photo';
import { CategoryIcon } from './category-icon';
import { heroBanner, homeCategories } from '../lib/home';
import type { HomeCategoryId } from '../lib/home';

const regular = 'Plus Jakarta Sans';

/* ── Buscador ───────────────────────────────────────────────────────────── */

export function HomeSearch() {
  const [query, setQuery] = useState('');
  const router = useRouter();

  function submit() {
    const value = query.trim();
    setQuery('');
    router.push(value ? { pathname: '/buscar', params: { q: value } } : '/buscar');
  }

  return <View style={styles.searchBox}>
    <Image accessible={false} source={require('../assets/search.png')} style={styles.searchIcon} />
    <TextInput
      accessibilityLabel="Buscar productos, platos o comercios"
      autoCapitalize="none"
      value={query}
      onChangeText={setQuery}
      onSubmitEditing={submit}
      placeholder="Buscar productos, platos o comercios"
      placeholderTextColor={colors.placeholder}
      returnKeyType="search"
      style={styles.searchInput}
    />
  </View>;
}

/* ── Banner principal ───────────────────────────────────────────────────── */

export function HeroBanner({ onPress }: { onPress: () => void }) {
  return <View style={styles.banner}>
    <Image accessible={false} source={{ uri: heroBanner.photo }} style={styles.bannerPhoto} resizeMode="cover" />
    <View style={styles.bannerScrim} accessible={false}>
      {Array.from({ length: 26 }, (_, index) => (
        <View key={index} style={{ flex: 1, backgroundColor: `rgba(26, 26, 24, ${fadeAlpha(index)})` }} />
      ))}
    </View>
    <View style={styles.bannerCopy}>
      <Text style={styles.bannerTitle}>{heroBanner.title}</Text>
      <Text style={styles.bannerBody}>{heroBanner.body}</Text>
      <Pressable accessibilityRole="button" accessibilityLabel={heroBanner.cta}
        onPress={onPress} style={styles.bannerAction}>
        <Text style={styles.bannerActionText}>{heroBanner.cta}</Text>
        <Text accessible={false} style={styles.bannerArrow}>→</Text>
      </Pressable>
    </View>
  </View>;
}

function fadeAlpha(index: number) {
  const progress = index / 25;
  return Math.max(0, 0.74 * (1 - progress / 0.72)).toFixed(3);
}

/* ── Categorías ─────────────────────────────────────────────────────────── */

export function CategoryRail({ selected, onSelect }: {
  selected: HomeCategoryId;
  onSelect: (id: HomeCategoryId) => void;
}) {
  return <ScrollView horizontal showsHorizontalScrollIndicator={false}
    accessibilityLabel="Categorías" contentContainerStyle={styles.categoryRow}>
    {homeCategories.map(category => {
      const active = category.id === selected;
      return <Pressable key={category.id} accessibilityRole="button" accessibilityState={{ selected: active }}
        accessibilityLabel={category.name} onPress={() => onSelect(category.id)} style={styles.categoryItem}>
        <View style={[styles.categoryRing, active && styles.categoryRingActive]}>
          <View style={[styles.todoTile, active && styles.todoTileActive]}>
            <CategoryIcon category={category.id} size={28} selected={active} />
          </View>
        </View>
        <Text numberOfLines={1} style={[styles.categoryLabel, active && styles.categoryLabelActive]}>
          {category.name}
        </Text>
      </Pressable>;
    })}
  </ScrollView>;
}

/* ── Encabezado de sección con enlace ───────────────────────────────────── */

export function SectionHeader({ title, action, onAction }: {
  title: string; action: string; onAction: () => void;
}) {
  return <View style={styles.sectionHeader}>
    <Text accessibilityRole="header" style={styles.sectionTitle}>{title}</Text>
    <Pressable accessibilityRole="button" accessibilityLabel={action} onPress={onAction} style={styles.linkPill}>
      <Text style={styles.linkText}>{action}</Text>
      <Text accessible={false} style={styles.linkChevron}>›</Text>
    </Pressable>
  </View>;
}

/* ── Vuelve a pedir ─────────────────────────────────────────────────────── */

export function RecentOrderCard({ order, onPress }: { order: MarketplaceOrder; onPress: () => void }) {
  const item = order.items[0];
  const initials = order.store_name.trim().slice(0, 2).toUpperCase();
  return <View style={styles.reorderCard}>
    <View accessible={false} style={styles.reorderPhoto}>
      <Text style={styles.reorderInitials}>{initials}</Text>
    </View>
    <View style={styles.reorderCopy}>
      <Text numberOfLines={1} style={styles.reorderTitle}>{item?.name ?? order.store_name}</Text>
      <Text numberOfLines={1} style={styles.reorderStore}>{order.store_name}</Text>
    </View>
    <Pressable accessibilityRole="button" accessibilityLabel={`Pedir de nuevo en ${order.store_name}`}
      onPress={onPress} style={styles.reorderAction}>
      <Text style={styles.reorderActionText}>Pedir de nuevo</Text>
    </Pressable>
  </View>;
}

/* ── Comercios para descubrir: tarjeta compacta con logotipo circular ───── */

/** Logotipo circular propio; círculo neutro con iniciales si aún no existe. */
function StoreLogo({ store }: { store: MarketplaceStore }) {
  return <View accessible={false} style={styles.storeLogo}>
    <Text numberOfLines={1} style={styles.storeInitials}>{storeInitials(store.name)}</Text>
    <ProductPhoto photo={store.logo_url} fallback={false} style={styles.storeLogoImage} />
  </View>;
}

export function StoreRail({ stores }: {
  stores: MarketplaceStore[];
}) {
  const { width } = useWindowDimensions();
  const cardWidth = Math.floor((Math.min(width, 460) - 32 - 20) / 3);
  return <ScrollView horizontal showsHorizontalScrollIndicator={false}
    accessibilityLabel="Comercios destacados" contentContainerStyle={styles.storeRow}>
    {stores.map(store => {
      const status = store.is_open_now ? 'Abierto ahora' : 'Cerrado';
      return <StoreCard key={store.id} store={store} status={status} width={cardWidth} />;
    })}
  </ScrollView>;
}

function StoreCard({ store, status, width }: {
  store: MarketplaceStore; status: string; width: number;
}) {
  const router = useRouter();
  return <Pressable accessibilityRole="link" accessibilityLabel={`${store.name}, ${status}`}
    onPress={() => router.push(`/tienda/${store.id}`)}
    style={({ pressed }) => [styles.storeCard, { width }, pressed && styles.storeCardPressed]}>
    <StoreLogo store={store} />
    <Text numberOfLines={2} style={styles.storeName}>{store.name}</Text>
    <View style={styles.storeMetaRow}>
      <View accessible={false} style={[styles.storeDot, store.is_open_now && styles.storeDotOpen]} />
      <Text numberOfLines={1} style={styles.storeStatus}>{status}</Text>
    </View>
    {/* Corazón: elemento visual aprobado. Sin favoritos hasta definir esa funcionalidad. */}
    <Text accessible={false} style={styles.heart}>♡</Text>
  </Pressable>;
}

/* ── Avisos ─────────────────────────────────────────────────────────────── */

export function Notice({ children }: { children: ReactNode }) {
  return <Text accessibilityLiveRegion="polite" style={styles.notice}>{children}</Text>;
}

export function RetryAction({ onPress, label = 'Reintentar' }: { onPress: () => void; label?: string }) {
  return <Pressable accessibilityRole="button" onPress={onPress} style={styles.retry}>
    <Text style={styles.retryText}>{label}</Text>
  </Pressable>;
}

const styles = StyleSheet.create({
  /* buscador */
  searchBox: {
    width: '100%', height: 48, flexDirection: 'row',
    alignItems: 'center', gap: 10, paddingHorizontal: 16, backgroundColor: colors.surface,
    borderWidth: 1, borderColor: colors.border, borderRadius: 24,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 8, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  searchIcon: { width: 20, height: 20, tintColor: colors.ink },
  searchInput: { flex: 1, paddingVertical: 8, color: colors.ink, fontFamily: regular, fontSize: 15 },
  /* banner */
  banner: { borderRadius: 16, overflow: 'hidden', aspectRatio: 2.62, backgroundColor: colors.promo },
  bannerPhoto: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, width: '100%', height: '100%' },
  bannerScrim: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, flexDirection: 'row' },
  bannerCopy: { flex: 1, paddingHorizontal: 18, paddingVertical: 14, justifyContent: 'center', alignItems: 'flex-start' },
  bannerTitle: { color: colors.surface, fontFamily: bold, fontSize: 24, lineHeight: 28 },
  bannerBody: { marginTop: 5, color: colors.surface, fontFamily: regular, fontSize: 12.5, lineHeight: 17 },
  bannerAction: {
    marginTop: 11, height: 36, paddingHorizontal: 15, borderRadius: 18, backgroundColor: colors.surface,
    flexDirection: 'row', alignItems: 'center', gap: 6,
  },
  bannerActionText: { color: colors.link, fontFamily: bold, fontSize: 13 },
  bannerArrow: { color: colors.link, fontFamily: bold, fontSize: 16, marginTop: -1 },
  /* categorías */
  categoryRow: { gap: 5, paddingVertical: 2 },
  categoryItem: { width: 78, alignItems: 'center', gap: 6 },
  categoryRing: { width: 58, height: 58, borderRadius: 29, padding: 2, borderWidth: 2, borderColor: 'transparent' },
  categoryRingActive: { borderColor: colors.accent },
  todoTile: { flex: 1, borderRadius: 24, backgroundColor: colors.neutral, alignItems: 'center', justifyContent: 'center' },
  todoTileActive: { backgroundColor: colors.selected },
  categoryLabel: { color: colors.ink, fontFamily: regular, fontSize: 10, textAlign: 'center' },
  categoryLabelActive: { fontFamily: bold },
  /* secciones */
  sectionHeader: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8,
  },
  sectionTitle: { flexShrink: 1, color: colors.ink, fontFamily: bold, fontSize: 21, lineHeight: 26 },
  linkPill: {
    height: 32, paddingHorizontal: 12, borderRadius: 16, backgroundColor: colors.neutral,
    flexDirection: 'row', alignItems: 'center', gap: 3,
  },
  linkText: { color: colors.ink, fontFamily: bold, fontSize: 12.5 },
  linkChevron: { color: colors.link, fontFamily: bold, fontSize: 16, marginTop: -2 },
  notice: { color: colors.muted, fontFamily: regular, fontSize: 13, lineHeight: 19 },
  retry: { minHeight: 44, alignSelf: 'flex-start', justifyContent: 'center' },
  retryText: { color: colors.link, fontFamily: bold, fontSize: 13 },
  /* vuelve a pedir */
  reorderCard: {
    flexDirection: 'row', alignItems: 'center', gap: 12, padding: 10,
    backgroundColor: colors.surface, borderRadius: 16,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 10, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  reorderPhoto: { width: 56, height: 56, borderRadius: 12, backgroundColor: colors.neutral, alignItems: 'center', justifyContent: 'center' },
  reorderInitials: { color: colors.muted, fontFamily: bold, fontSize: 17 },
  reorderCopy: { flex: 1, gap: 2 },
  reorderTitle: { color: colors.ink, fontFamily: bold, fontSize: 15 },
  reorderStore: { color: colors.muted, fontFamily: regular, fontSize: 12.5 },
  reorderAction: { height: 36, paddingHorizontal: 14, borderRadius: 18, backgroundColor: colors.neutral, alignItems: 'center', justifyContent: 'center' },
  reorderActionText: { color: colors.link, fontFamily: bold, fontSize: 12.5 },
  /* comercios para descubrir */
  storeRow: { gap: 10, paddingBottom: 4 },
  storeCard: {
    backgroundColor: colors.surface, borderRadius: 16, overflow: 'hidden',
    borderWidth: 1, borderColor: colors.border,
    paddingVertical: 12, paddingHorizontal: 10, alignItems: 'center', gap: 8,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 8, shadowOffset: { width: 0, height: 3 },
    elevation: 2,
  },
  storeCardPressed: { opacity: 0.92 },
  storeLogo: {
    width: 60, height: 60, borderRadius: 30, backgroundColor: colors.neutral,
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  storeLogoImage: {
    position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
    width: '100%', height: '100%', borderRadius: 30,
  },
  storeInitials: { color: colors.muted, fontFamily: bold, fontSize: 20, letterSpacing: 0.5 },
  storeName: { color: colors.ink, fontFamily: bold, fontSize: 12.5, lineHeight: 16, textAlign: 'center', minHeight: 32 },
  storeMetaRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 3, maxWidth: '100%' },
  storeDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: colors.muted },
  storeDotOpen: { backgroundColor: colors.success },
  storeStatus: { flexShrink: 1, color: colors.muted, fontFamily: regular, fontSize: 10.5 },
  heart: { position: 'absolute', top: 7, right: 9, color: colors.muted, fontSize: 15, lineHeight: 17 },
});
