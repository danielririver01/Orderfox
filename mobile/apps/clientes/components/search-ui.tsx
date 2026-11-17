import type { MarketplaceCategory, MarketplaceFeaturedProduct, MarketplaceStore } from '@velzia/api-client';
import { useState } from 'react';
import type { ReactNode } from 'react';
import { Image, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import type { TextStyle } from 'react-native';
import { bold, colors } from './discovery-ui';
import { ProductPhoto } from './product-photo';
import { categoryPhotos } from '../lib/home';
import { money } from '../lib/cart';

const regular = 'Plus Jakarta Sans';

export type SearchProduct = {
  id: number;
  name: string;
  price: number;
  image_url: string | null;
  restaurant_id: number;
  restaurant_name: string;
};

const TINTS = ['#FFEFE3', '#EAF6EC', '#F2ECFA', '#EAF2FA', '#FDF4E4', '#FDEBEF'];

/* ── Iconos dibujados ───────────────────────────────────────────────────── */

export function ClockSmall({ color = colors.ink }: { color?: string }) {
  return <View accessible={false} style={[styles.clockSmall, { borderColor: color }]}>
    <View style={[styles.clockHour, { backgroundColor: color }]} />
    <View style={[styles.clockMinute, { backgroundColor: color }]} />
  </View>;
}

function StoreIcon({ color = colors.ink }: { color?: string }) {
  return <View accessible={false} style={styles.storeIcon}>
    <View style={[styles.storeAwning, { backgroundColor: color }]} />
    <View style={[styles.storeBody, { borderColor: color }]} />
  </View>;
}

function BagIcon({ color = colors.ink }: { color?: string }) {
  return <View accessible={false} style={styles.bagIcon}>
    <View style={[styles.bagHandle, { borderColor: color }]} />
    <View style={[styles.bagBody, { borderColor: color }]} />
  </View>;
}

/* ── Buscador ───────────────────────────────────────────────────────────── */

export function SearchField({ value, onChange, onSubmit, onClear, inputRef }: {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onClear: () => void;
  inputRef?: React.Ref<React.ComponentRef<typeof TextInput>>;
}) {
  const [focused, setFocused] = useState(false);
  return <View style={[styles.field, focused && styles.fieldFocused]}>
    <Image accessible={false} source={require('../assets/search.png')} style={styles.fieldIcon} />
    <TextInput
      ref={inputRef}
      accessibilityLabel="Buscar comercios, productos y más"
      autoCapitalize="none"
      value={value}
      onChangeText={onChange}
      onSubmitEditing={onSubmit}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      placeholder="Busca comercios, productos y más"
      placeholderTextColor="#8A8A8E"
      returnKeyType="search"
      style={[styles.fieldInput, webInputReset]}
    />
    {value ? <Pressable accessibilityRole="button" accessibilityLabel="Limpiar búsqueda"
      onPress={onClear} style={styles.clear}>
      <Text accessible={false} style={styles.clearGlyph}>×</Text>
    </Pressable> : null}
  </View>;
}

/* ── Búsquedas recientes ────────────────────────────────────────────────── */

export function RecentSearches({ terms, expanded, onPick, onToggle }: {
  terms: string[];
  expanded: boolean;
  onPick: (term: string) => void;
  onToggle: () => void;
}) {
  if (terms.length === 0) return null;
  return <View style={styles.block}>
    <View style={styles.blockHeader}>
      <ClockSmall />
      <Text accessibilityRole="header" style={styles.blockTitle}>Búsquedas recientes</Text>
      {terms.length > 4 && <Pressable accessibilityRole="button" onPress={onToggle} style={styles.linkPill}>
        <Text style={styles.linkText}>{expanded ? 'Ver menos' : 'Ver todo'}</Text>
        <Text accessible={false} style={styles.linkChevron}>›</Text>
      </Pressable>}
    </View>
    <ScrollView horizontal showsHorizontalScrollIndicator={false}
      contentContainerStyle={styles.chips}>
      {terms.map(term => <Pressable key={term} accessibilityRole="button" accessibilityLabel={`Buscar ${term}`}
        onPress={() => onPick(term)} style={styles.chip}>
        <ClockSmall color={colors.ink} />
        <Text numberOfLines={1} style={styles.chipText}>{term}</Text>
      </Pressable>)}
    </ScrollView>
  </View>;
}

/* ── Categorías ─────────────────────────────────────────────────────────── */

const primaryCategorySlugs = ['restaurantes', 'restaurante', 'supermercados', 'supermercado'];

export function SearchEmptyResults({ onEdit }: { onEdit: () => void }) {
  return <View style={styles.emptyResults}>
    <Image accessible={false} source={require('../assets/search-empty.png')}
      resizeMode="contain" style={styles.emptyArt} />
    <View style={styles.emptyCopy} accessibilityLiveRegion="polite">
      <Text accessibilityRole="header" style={styles.emptyTitle}>No encontramos coincidencias</Text>
      <Text style={styles.emptyDetail}>Prueba con otro producto o comercio.</Text>
    </View>
    <Pressable accessibilityRole="button" accessibilityLabel="Editar búsqueda" onPress={onEdit}
      style={styles.emptyAction}>
      <Text style={styles.emptyActionText}>Editar búsqueda</Text>
    </Pressable>
  </View>;
}

export function CategoryTiles({ categories, onPick, onMore }: {
  categories: MarketplaceCategory[];
  onPick: (name: string) => void;
  onMore: () => void;
}) {
  // Fila de categorías comerciales habilitadas en la fase actual; las categorías
  // de cocina no se mezclan con la taxonomía comercial. Si aún no existen, se
  // conserva el catálogo real como respaldo para no dejar la fila vacía.
  const commercial = categories.filter(category => primaryCategorySlugs.includes(category.slug));
  const ordered = commercial.length > 0 ? commercial : categories;
  return <View style={styles.block}>
    <Text accessibilityRole="header" style={styles.categoryTitle}>Explorar por categoría</Text>
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.categoryRow}>
      {ordered.map((category, index) => {
        const photo = categoryPhotos[category.slug];
        return <Pressable key={category.id} accessibilityRole="button" accessibilityLabel={category.name}
          onPress={() => onPick(category.name)} style={styles.categoryItem}>
          <View style={[styles.categoryTile, { backgroundColor: TINTS[index % TINTS.length] }]}>
            {photo
              ? <Image accessible={false} source={photo} style={styles.categoryPhoto} />
              : <Text accessible={false} style={styles.categoryInitial}>{category.name.trim().slice(0, 1).toUpperCase()}</Text>}
          </View>
          <Text numberOfLines={2} style={styles.categoryName}>{category.name}</Text>
        </Pressable>;
      })}
      <Pressable accessibilityRole="button" accessibilityLabel="Más categorías" onPress={onMore}
        style={styles.categoryItem}>
        <View style={[styles.categoryTile, styles.moreTile]}>
          <Image accessible={false} source={require('../assets/categories.png')} style={styles.moreIcon} />
        </View>
        <Text style={styles.categoryName}>Más{'\n'}categorías</Text>
      </Pressable>
    </ScrollView>
  </View>;
}

/* ── Pestañas de resultados ─────────────────────────────────────────────── */

export function ResultsTabs({ tab, storeCount, productCount, onSelect }: {
  tab: 'stores' | 'products';
  storeCount: number;
  productCount: number;
  onSelect: (tab: 'stores' | 'products') => void;
}) {
  return <View style={styles.tabs}>
    <Pressable accessibilityRole="tab" accessibilityState={{ selected: tab === 'stores' }}
      accessibilityLabel={`Comercios, ${storeCount}`} onPress={() => onSelect('stores')}
      style={[styles.tab, tab === 'stores' && styles.tabActive]}>
      <StoreIcon color={tab === 'stores' ? colors.accent : colors.ink} />
      <Text style={[styles.tabLabel, tab === 'stores' && styles.tabLabelActive]}>Comercios ({storeCount})</Text>
    </Pressable>
    <Pressable accessibilityRole="tab" accessibilityState={{ selected: tab === 'products' }}
      accessibilityLabel={`Productos, ${productCount}`} onPress={() => onSelect('products')}
      style={[styles.tab, tab === 'products' && styles.tabActive]}>
      <BagIcon color={tab === 'products' ? colors.accent : colors.ink} />
      <Text style={[styles.tabLabel, tab === 'products' && styles.tabLabelActive]}>Productos ({productCount})</Text>
    </Pressable>
  </View>;
}

/* ── Resultados ─────────────────────────────────────────────────────────── */

export function StoreResultCard({ store, types, onPress }: {
  store: MarketplaceStore;
  types: string;
  onPress: () => void;
}) {
  const initials = store.name.trim().slice(0, 2).toUpperCase();
  const open = store.is_open_now;
  return <Pressable accessibilityRole="link" onPress={onPress}
    accessibilityLabel={`${store.name}, ${open ? 'abierto ahora' : 'cerrado'}`} style={styles.storeCard}>
    <View style={styles.storePhotoBox}>
      <Text accessible={false} style={styles.storeInitials}>{initials}</Text>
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
      </View>
    </View>
    <View style={styles.storeRight}>
      {/* Corazón: elemento visual aprobado, sin favoritos implementados. */}
      <Text accessible={false} style={styles.heart}>♡</Text>
      <View style={[styles.stateChip, open ? styles.stateOpen : styles.stateClosed]}>
        <View style={[styles.stateDot, open ? styles.dotOpen : styles.dotClosed]} />
        <Text style={[styles.stateText, open ? styles.stateTextOpen : styles.stateTextClosed]}>
          {open ? 'Abierto ahora' : 'Cerrado'}
        </Text>
      </View>
    </View>
  </Pressable>;
}

export function ProductResultCard({ product, onPress }: { product: SearchProduct; onPress: () => void }) {
  return <Pressable accessibilityRole="link" accessibilityLabel={`${product.name}, ${money(product.price)}`}
    onPress={onPress} style={styles.productCard}>
    <View style={styles.productPhoto}>
      <Text accessible={false} style={styles.productInitials}>{product.name.trim().slice(0, 1).toUpperCase()}</Text>
      <ProductPhoto photo={product.image_url} style={styles.productCover} fallback={false} />
    </View>
    <View style={styles.productCopy}>
      <Text numberOfLines={1} style={styles.productName}>{product.name}</Text>
      <Text numberOfLines={1} style={styles.productStore}>{product.restaurant_name}</Text>
      <Text style={styles.productPrice}>{money(product.price)}</Text>
    </View>
  </Pressable>;
}

/* ── Productos destacados ───────────────────────────────────────────────── */

export function FeaturedRail({ products, onOpen }: {
  products: MarketplaceFeaturedProduct[];
  onOpen: (product: MarketplaceFeaturedProduct) => void;
}) {
  return <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.featuredRow}>
    {products.map(product => <Pressable key={product.id} accessibilityRole="link"
      accessibilityLabel={`${product.name}, ${money(product.price)}`} onPress={() => onOpen(product)}
      style={styles.featuredCard}>
      <View style={styles.featuredPhoto}>
        <Text accessible={false} style={styles.productInitials}>{product.name.trim().slice(0, 1).toUpperCase()}</Text>
        <ProductPhoto photo={product.image_url} style={styles.featuredCover} fallback={false} />
        <Text accessible={false} style={styles.featuredHeart}>♡</Text>
      </View>
      <Text numberOfLines={1} style={styles.featuredName}>{product.name}</Text>
      <Text style={styles.featuredPrice}>{money(product.price)}</Text>
    </Pressable>)}
  </ScrollView>;
}

export function SearchNotice({ children }: { children: ReactNode }) {
  return <Text accessibilityLiveRegion="polite" style={styles.notice}>{children}</Text>;
}

// El navegador dibuja un contorno de foco propio que rompe el borde naranja.
const webInputReset = Platform.OS === 'web'
  ? ({ outlineStyle: 'none' } as unknown as TextStyle)
  : undefined;

const styles = StyleSheet.create({
  emptyResults: {
    alignItems: 'center', gap: 12, paddingVertical: 22, paddingHorizontal: 20,
    backgroundColor: colors.surface, borderRadius: 18,
    shadowColor: '#1F1A2E', shadowOpacity: 0.05, shadowRadius: 10,
    shadowOffset: { width: 0, height: 3 }, elevation: 1,
  },
  emptyArt: { width: 132, aspectRatio: 499 / 386 },
  emptyCopy: { alignItems: 'center', gap: 4 },
  emptyTitle: { fontFamily: bold, color: colors.ink, fontSize: 17.5, lineHeight: 23, textAlign: 'center' },
  emptyDetail: { fontFamily: regular, color: colors.muted, fontSize: 14.5, lineHeight: 20, textAlign: 'center' },
  emptyAction: {
    minHeight: 44, justifyContent: 'center', paddingHorizontal: 20, borderRadius: 22,
    backgroundColor: '#fff0e8',
  },
  emptyActionText: { fontFamily: bold, color: '#b3330a', fontSize: 14.5 },
  clockSmall: { width: 15, height: 15, borderRadius: 8, borderWidth: 1.4, alignItems: 'center', justifyContent: 'center' },
  clockHour: { position: 'absolute', width: 1.4, height: 3.5, top: 2 },
  clockMinute: { position: 'absolute', width: 3.2, height: 1.4, left: 6.5, top: 6.5 },
  storeIcon: { width: 18, height: 18 },
  storeAwning: { position: 'absolute', top: 3, left: 1, width: 16, height: 5, borderRadius: 2 },
  storeBody: { position: 'absolute', top: 9, left: 3, width: 12, height: 6, borderWidth: 1.4 },
  bagIcon: { width: 18, height: 18 },
  bagHandle: {
    position: 'absolute', top: 2, left: 5, width: 8, height: 6, borderWidth: 1.4,
    borderBottomWidth: 0, borderTopLeftRadius: 4, borderTopRightRadius: 4,
  },
  bagBody: { position: 'absolute', top: 6.5, left: 2, width: 14, height: 9.5, borderWidth: 1.4, borderRadius: 3 },
  field: {
    height: 54, flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 16,
    backgroundColor: colors.surface, borderRadius: 27, borderWidth: 1.5, borderColor: '#E7E7EC',
    shadowColor: '#1F1A2E', shadowOpacity: 0.05, shadowRadius: 8, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  fieldFocused: { borderColor: colors.accent },
  fieldIcon: { width: 20, height: 20, tintColor: colors.ink },
  fieldInput: { flex: 1, paddingVertical: 8, color: colors.ink, fontFamily: regular, fontSize: 15.5 },
  clear: { width: 24, height: 24, borderRadius: 12, backgroundColor: '#D9D9DE', alignItems: 'center', justifyContent: 'center' },
  clearGlyph: { color: colors.surface, fontSize: 15, lineHeight: 17, fontFamily: bold },
  block: { gap: 10 },
  blockHeader: { flexDirection: 'row', alignItems: 'center', gap: 7 },
  blockTitle: { flex: 1, color: colors.ink, fontFamily: bold, fontSize: 17 },
  linkPill: {
    height: 30, paddingHorizontal: 11, borderRadius: 15, backgroundColor: '#F3F3F5',
    flexDirection: 'row', alignItems: 'center', gap: 3,
  },
  linkText: { color: colors.ink, fontFamily: bold, fontSize: 12 },
  linkChevron: { color: colors.accent, fontFamily: bold, fontSize: 15, marginTop: -2 },
  chips: { gap: 8, paddingBottom: 2 },
  chip: {
    height: 38, paddingHorizontal: 11, borderRadius: 19, backgroundColor: colors.surface,
    flexDirection: 'row', alignItems: 'center', gap: 5,
    shadowColor: '#1F1A2E', shadowOpacity: 0.05, shadowRadius: 6, shadowOffset: { width: 0, height: 2 },
    elevation: 1,
  },
  chipText: { color: colors.ink, fontFamily: regular, fontSize: 12.5 },
  categoryTitle: { color: colors.ink, fontFamily: bold, fontSize: 19 },
  categoryRow: { gap: 10, paddingVertical: 2 },
  categoryItem: { width: 72, alignItems: 'center', gap: 6 },
  categoryTile: { width: 72, height: 72, borderRadius: 18, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  categoryPhoto: { width: '100%', height: '100%' },
  categoryInitial: { color: colors.ink, fontFamily: bold, fontSize: 24 },
  moreTile: { backgroundColor: '#F1F1F4' },
  moreIcon: { width: 26, height: 26, tintColor: colors.ink },
  categoryName: { color: colors.ink, fontFamily: regular, fontSize: 11, textAlign: 'center' },
  tabs: {
    flexDirection: 'row', padding: 3, borderRadius: 27, backgroundColor: colors.surface,
    borderWidth: 1, borderColor: '#ECECEF',
  },
  tab: {
    flex: 1, minHeight: 46, borderRadius: 23, flexDirection: 'row',
    alignItems: 'center', justifyContent: 'center', gap: 7,
  },
  tabActive: { backgroundColor: '#FCEDE5' },
  tabLabel: { color: colors.ink, fontFamily: bold, fontSize: 14 },
  tabLabelActive: { color: colors.accent },
  storeCard: {
    flexDirection: 'row', alignItems: 'center', gap: 10, padding: 10,
    backgroundColor: colors.surface, borderRadius: 16,
    shadowColor: '#1F1A2E', shadowOpacity: 0.05, shadowRadius: 10, shadowOffset: { width: 0, height: 3 },
    elevation: 1,
  },
  storePhotoBox: {
    width: 78, height: 78, borderRadius: 12, backgroundColor: '#FFF0E8',
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  storeInitials: { position: 'absolute', color: '#E8B79E', fontFamily: bold, fontSize: 20 },
  storeCover: { width: '100%', height: '100%', borderRadius: 12 },
  storeCopy: { flex: 1, gap: 2 },
  storeName: { color: colors.ink, fontFamily: bold, fontSize: 16 },
  storeTypes: { color: colors.muted, fontFamily: regular, fontSize: 12 },
  storeMeta: { marginTop: 3, flexDirection: 'row', alignItems: 'center', gap: 4 },
  star: { color: colors.accent, fontSize: 13 },
  rating: { color: colors.ink, fontFamily: bold, fontSize: 12.5 },
  reviews: { color: colors.muted, fontFamily: regular, fontSize: 12 },
  newBadge: {
    paddingHorizontal: 8, paddingVertical: 2, borderRadius: 9, backgroundColor: '#FFF4ED',
    color: colors.accent, fontFamily: bold, fontSize: 11,
  },
  storeRight: { alignItems: 'flex-end', justifyContent: 'space-between', alignSelf: 'stretch', paddingVertical: 2 },
  heart: { color: '#B9B9C0', fontSize: 20, lineHeight: 22 },
  stateChip: { flexDirection: 'row', alignItems: 'center', gap: 5, height: 24, paddingHorizontal: 9, borderRadius: 12 },
  stateOpen: { backgroundColor: '#E6F7EC' },
  stateClosed: { backgroundColor: '#FDE8E8' },
  stateDot: { width: 6, height: 6, borderRadius: 3 },
  dotOpen: { backgroundColor: '#1E8E3E' },
  dotClosed: { backgroundColor: '#C0392B' },
  stateText: { fontFamily: bold, fontSize: 10.5 },
  stateTextOpen: { color: '#1E8E3E' },
  stateTextClosed: { color: '#C0392B' },
  productCard: { width: '48.5%', backgroundColor: colors.surface, borderRadius: 14, overflow: 'hidden' },
  productPhoto: { width: '100%', aspectRatio: 1.5, backgroundColor: '#FFF0E8', alignItems: 'center', justifyContent: 'center' },
  productInitials: { position: 'absolute', color: '#E8B79E', fontFamily: bold, fontSize: 26 },
  productCover: { width: '100%', height: '100%' },
  productCopy: { padding: 9, gap: 2 },
  productName: { color: colors.ink, fontFamily: bold, fontSize: 12.5 },
  productStore: { color: colors.muted, fontFamily: regular, fontSize: 11 },
  productPrice: { color: colors.ink, fontFamily: bold, fontSize: 12.5 },
  featuredRow: { gap: 10, paddingBottom: 2 },
  featuredCard: { width: 140 },
  featuredPhoto: {
    width: 140, height: 108, borderRadius: 14, backgroundColor: '#FFF0E8',
    alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
  },
  featuredCover: { width: '100%', height: '100%' },
  featuredHeart: { position: 'absolute', top: 5, right: 8, color: colors.surface, fontSize: 19,
    textShadowColor: 'rgba(0,0,0,0.35)', textShadowRadius: 4 },
  featuredName: { marginTop: 6, color: colors.ink, fontFamily: bold, fontSize: 12.5 },
  featuredPrice: { color: colors.ink, fontFamily: regular, fontSize: 12 },
  notice: { color: colors.muted, fontFamily: regular, fontSize: 13, lineHeight: 19 },
});
