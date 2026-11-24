import { ProfileAvatar } from '../components/profile-avatar';
import { marketplaceApi } from '@velzia/api-client';
import type { MarketplaceCategory, MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { Link, useRouter } from 'expo-router';
import { useCallback, useMemo, useState } from 'react';
import { AccessibilityInfo, Image, Modal, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useCustomerSession } from '../components/customer-session';
import { bold, colors, DiscoveryScreen, ListingSection } from '../components/discovery-ui';
import { ProductPhoto } from '../components/product-photo';
import { ProductPhotoFrame } from '../components/product-photo-frame';
import { CategorySection } from '../components/category-sections';
import { ExploreShowcase } from '../components/explore-showcase';
import { splitCategories } from '../lib/category-groups';
import { money, useCart } from '../lib/cart';
import { useDeliveryAddress } from '../lib/delivery-address';
import { discovery } from '../lib/discovery';
import { useListings } from '../lib/useListings';
import { exploreScenario } from '../lib/explore-scenario';

const regular = 'Plus Jakarta Sans';
// Órdenes de presentación de los productos: primero restaurantes, después
// supermercados. Las categorías seleccionables salen del catálogo real.
const types = [
  { id: 'restaurants',
    slugs: ['restaurante', 'restaurantes', 'comida', 'hamburguesas', 'pizza', 'saludable', 'mexicana', 'colombiana'] },
  { id: 'groceries',
    slugs: ['supermercado', 'supermercados'] },
] as const;

type BusinessType = (typeof types)[number]['id'];
type ExploreStore = { store: MarketplaceStore; type: BusinessType };
type ExploreProduct = ExploreStore & { product: MarketplaceProduct };

function businessType(store: MarketplaceStore, categories: MarketplaceCategory[]): BusinessType {
  const match = types.find(type => {
    const ids = categories.filter(category => type.slugs.some(slug => slug === category.slug))
      .map(category => category.id);
    return store.category_ids?.some(id => ids.includes(id));
  });
  return match?.id ?? 'restaurants';
}

async function loadProducts(stores: ExploreStore[]): Promise<ExploreProduct[]> {
  const results = await Promise.allSettled(stores.slice(0, 10).map(async ({ store, type }) => ({
    ...await marketplaceApi.store(store.id), type,
  })));
  const menus = results.flatMap(result => result.status === 'fulfilled' ? [result.value] : []);
  if (results.length > 0 && menus.length === 0) throw new Error('No pudimos cargar los productos.');
  const groups = menus.map(({ store, type, products }) => products
    .filter(product => product.is_available)
    .slice(0, 6)
    .map(product => ({ product, store, type })));
  return alternate(groups);
}

function alternate<T>(groups: T[][]) {
  const length = Math.max(0, ...groups.map(group => group.length));
  return Array.from({ length }, (_, index) => groups.flatMap(group => group.slice(index, index + 1))).flat();
}

export default function ExploreScreen() {
  const [selectedCategoryId, setSelectedCategoryId] = useState<number>();
  const { width } = useWindowDimensions();
  const featuredWidth = Math.round((Math.min(width, 420) - 32) * 0.76);
  const categories = useListings(discovery.categories);
  const stores = useListings(discovery.stores);
  const grouped = useMemo(() => splitCategories(Array.isArray(categories.rows) ? categories.rows : []),
    [categories.rows]);
  const visible = useMemo(() => {
    if (!Array.isArray(stores.rows) || !Array.isArray(categories.rows)) return [];
    const categoryRows = categories.rows;
    const matches = stores.rows.filter(store => !selectedCategoryId
      || store.category_ids?.includes(selectedCategoryId));
    const groups = types.map(type => matches
      .filter(store => businessType(store, categoryRows) === type.id)
      .map(store => ({ store, type: type.id })));
    return [...new Map(alternate(groups).map(entry => [entry.store.id, entry])).values()];
  }, [categories.rows, stores.rows, selectedCategoryId]);
  const loadItems = useCallback(() => loadProducts(visible), [visible]);
  const products = useListings(loadItems);
  const storeRows = Array.isArray(stores.rows) && Array.isArray(categories.rows) ? visible
    : stores.rows === 'error' || categories.rows === 'error' ? 'error' : 'loading';
  const rows = Array.isArray(storeRows) ? products.rows : storeRows;
  const groups = Array.isArray(rows) ? types.map(type => rows.filter(item => item.type === type.id)).filter(group => group.length) : [];
  const featuredGroups = groups.map(group => group.slice(0, group.length > 2 ? 2 : 1));
  const featured = Array.isArray(rows) ? alternate(featuredGroups) : rows;
  const more = alternate(groups.map((group, index) => group.slice(featuredGroups[index].length)));
  const retryStores = categories.rows === 'error' ? categories.retry : stores.retry;
  const showcase = useMemo(() => {
    if (!Array.isArray(rows)) return [];
    const seen = new Set<number>();
    const unique = rows.filter(item => {
      if (seen.has(item.product.id)) return false;
      seen.add(item.product.id);
      return true;
    });
    const withPhoto = unique.filter(item => !!item.product.image_url);
    const selection = withPhoto.length >= 3 ? withPhoto : unique;
    return selection.slice(0, 6).map(item => ({
      key: `${item.store.id}-${item.product.id}`,
      name: item.product.name,
      storeName: item.store.name,
      price: money(item.product.price),
      image: item.product.image_url,
      href: `/tienda/${item.store.id}` as const,
      steam: exploreScenario.hotProductIds.has(item.product.id),
    }));
  }, [rows]);

  return <DiscoveryScreen current="explorar" categories={categories.rows} placeholder="Buscar productos o comercios"
    header={<ExploreHeader />}>
    <View style={styles.categories}>
      <Text accessibilityRole="header" style={styles.pageTitle}>Explorar</Text>
      <ExploreShowcase items={showcase} />
      <View style={styles.categorySections}>
        <CategorySection title="Explora categorías" categories={grouped.commerce}
          selectedId={selectedCategoryId} onSelect={setSelectedCategoryId} />
        <CategorySection title="¿Qué se te antoja?" categories={grouped.cuisine}
          selectedId={selectedCategoryId} onSelect={setSelectedCategoryId} />
      </View>
    </View>
    <ExploreSection title="Ideas para pedir" rows={featured}
      empty="Por ahora no hay productos para mostrar." onRetry={storeRows === 'error' ? retryStores : products.retry}>
      {items => <ScrollView horizontal accessibilityLabel="Ideas para pedir" showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.featuredRow}>
        {items.map(item => <ProductCard key={`${item.store.id}-${item.product.id}`} item={item} width={featuredWidth} />)}
      </ScrollView>}
    </ExploreSection>
    <ExploreSection title="Comercios" rows={storeRows}
      empty="Por ahora no hay comercios para mostrar." onRetry={retryStores}>
      {items => <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.storeRow}>
        {items.map(({ store }) => <Link key={store.id} href={`/tienda/${store.id}`} asChild>
          <Pressable accessibilityRole="link" accessibilityLabel={store.name} style={styles.storeItem}>
            <View style={styles.storeCircle}>
              <Text accessible={false} style={styles.initials}>{store.name.trim().slice(0, 2).toUpperCase()}</Text>
              {store.cover_image && <ProductPhoto photo={store.cover_image} style={styles.storePhoto} fallback={false} />}
            </View>
            <Text numberOfLines={2} style={styles.circleLabel}>{store.name}</Text>
          </Pressable>
        </Link>)}
      </ScrollView>}
    </ExploreSection>
    {more.length > 0 && <View style={styles.section}>
      <Text accessibilityRole="header" style={styles.sectionTitle}>Más para explorar</Text>
      <View style={styles.grid}>
        {more.map(item => <ProductCard key={`${item.store.id}-${item.product.id}`} item={item} />)}
      </View>
    </View>}
  </DiscoveryScreen>;
}

function ExploreSection<T>({ title, rows, empty, onRetry, children }: Parameters<typeof ListingSection<T>>[0]) {
  if (!Array.isArray(rows) || rows.length === 0) {
    return <ListingSection title={title} rows={rows} empty={empty} onRetry={onRetry}>{children}</ListingSection>;
  }
  return <View style={styles.section}>
    <Text accessibilityRole="header" style={styles.sectionTitle}>{title}</Text>
    {children(rows)}
  </View>;
}

function ExploreHeader() {
  const [open, setOpen] = useState(false);
  const session = useCustomerSession();
  const { rows, selected, select, retry } = useDeliveryAddress();
  return <>
    <View style={styles.header}>
      <Pressable accessibilityRole="button" accessibilityLabel="Dirección de entrega"
        accessibilityValue={{ text: selected?.address ?? 'Elige tu dirección' }}
        onPress={() => setOpen(true)} style={styles.addressAction}>
        <Image accessible={false} source={require('../assets/location.png')} style={styles.pin} />
        <View style={styles.addressCopy}>
          <Text style={styles.addressTitle}>Dirección de entrega</Text>
          <Text numberOfLines={1} style={styles.addressText}>{selected?.address ?? 'Elige tu dirección'}</Text>
        </View>
        <Text accessible={false} style={styles.chevron}>›</Text>
      </Pressable>
      <ProfileAvatar />
    </View>
    <Modal visible={open} transparent animationType="none" onRequestClose={() => setOpen(false)}>
      <SafeAreaView style={styles.modalBackdrop}>
        <View style={styles.addressSheet} accessibilityViewIsModal>
          <Text accessibilityRole="header" style={styles.sectionTitle}>Dirección de entrega</Text>
          {rows === 'loading' && <Text style={styles.addressText}>Cargando tus direcciones…</Text>}
          {rows === 'error' && <Pressable accessibilityRole="button" onPress={retry} style={styles.addressOption}>
            <Text style={styles.addressTitle}>Reintentar cargar direcciones</Text>
          </Pressable>}
          {Array.isArray(rows) && (rows.length > 0
            ? <ScrollView style={styles.addressList}>
              {rows.map(item => <Pressable key={item.id} accessibilityRole="button"
                accessibilityState={{ selected: item.id === selected?.id }} style={styles.addressOption}
                onPress={() => { select(item.id); setOpen(false); }}>
                <Text style={styles.addressTitle}>{item.label}{item.id === selected?.id ? ' ✓' : ''}</Text>
                <Text style={styles.addressText}>{item.address}</Text>
              </Pressable>)}
            </ScrollView>
            : <Text style={styles.addressText}>{session.status === 'ready'
              ? 'Puedes indicar una dirección al hacer tu pedido.'
              : 'Inicia sesión para ver tus direcciones guardadas. También puedes indicar una al hacer tu pedido.'}</Text>)}
          <Pressable accessibilityRole="button" onPress={() => setOpen(false)} style={styles.addressOption}>
            <Text style={styles.addressTitle}>Cerrar</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    </Modal>
  </>;
}

function ProductCard({ item, width }: { item: ExploreProduct; width?: number }) {
  const { product, store } = item;
  const { cart, pending, add } = useCart();
  const router = useRouter();
  const href = `/tienda/${store.id}` as const;
  const line = cart?.lines.find(entry => entry.product.id === product.id && entry.modifierIds.length === 0);
  const canAdd = store.is_open_now && !pending && (line ? line.quantity < 99 : (cart?.lines.length ?? 0) < 50);
  const requiresChoice = !!product.modifiers?.length || (!!cart && cart.store.id !== store.id);

  function addProduct() {
    if (requiresChoice) {
      router.push(href);
      return;
    }
    add(store, product, []);
    AccessibilityInfo.announceForAccessibility(`${product.name} agregado al carrito`);
  }

  return <View style={width ? { width } : styles.gridCard}>
    <Link href={href} asChild>
      <Pressable accessibilityRole="link" accessibilityLabel={`${product.name}, ${store.name}, ${money(product.price)}`}>
        <ProductPhotoFrame photo={product.image_url} name={product.name} storeName={store.name} />
        <Text style={styles.price}>{money(product.price)}</Text>
        <Text numberOfLines={2} style={styles.productName}>{product.name}</Text>
        <Text numberOfLines={1} style={styles.storeName}>{store.name}</Text>
      </Pressable>
    </Link>
    {!!width && canAdd && <Pressable accessibilityRole="button" hitSlop={8}
      accessibilityLabel={requiresChoice ? `Ver opciones para ${product.name}` : `Agregar ${product.name}`}
      onPress={addProduct} style={[styles.add, { top: Math.round(width * 0.75) - 44 }]}>
      <Text accessible={false} style={styles.addIcon}>+</Text>
    </Pressable>}
  </View>;
}

const styles = StyleSheet.create({
  header: { width: '100%', maxWidth: 420, alignSelf: 'center', paddingHorizontal: 16,
    flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 49 },
  addressAction: { flex: 1, minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 8 },
  pin: { width: 18, height: 18, tintColor: colors.ink },
  addressCopy: { flex: 1 },
  addressTitle: { color: colors.ink, fontFamily: bold, fontSize: 13 },
  addressText: { color: colors.ink, fontFamily: regular, fontSize: 12 },
  chevron: { fontSize: 26, color: colors.ink },
  categories: { gap: 8 },
  pageTitle: { color: colors.ink, fontFamily: bold, fontSize: 29, lineHeight: 35 },
  section: { gap: 10 },
  sectionTitle: { color: colors.ink, fontFamily: bold, fontSize: 22, lineHeight: 27 },
  categorySections: { gap: 18, marginTop: 6 },
  circleLabel: { color: colors.ink, fontFamily: regular, fontSize: 12, textAlign: 'center' },
  featuredRow: { gap: 12, paddingBottom: 3 },
  storeRow: { gap: 8 },
  storeItem: { width: 81, alignItems: 'center', gap: 5 },
  storeCircle: { width: 80, height: 80, borderRadius: 40, overflow: 'hidden',
    alignItems: 'center', justifyContent: 'center', backgroundColor: colors.neutral },
  storePhoto: { position: 'absolute', top: 0, left: 0, width: 80, height: 80, borderRadius: 40 },
  initials: { color: colors.ink, fontFamily: bold, fontSize: 19 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: 20 },
  gridCard: { width: '48.5%' },
  price: { marginTop: 10, color: colors.ink, fontFamily: bold, fontSize: 17, letterSpacing: -0.2 },
  productName: { marginTop: 4, minHeight: 37, color: colors.ink, fontFamily: bold, fontSize: 14, lineHeight: 18.5 },
  storeName: { marginTop: 3, color: colors.muted, fontFamily: regular, fontSize: 12.5 },
  add: { position: 'absolute', right: 8, width: 36, height: 36, borderRadius: 18,
    alignItems: 'center', justifyContent: 'center', backgroundColor: colors.action,
    shadowColor: colors.shadow, shadowOpacity: 0.28, shadowRadius: 5, shadowOffset: { width: 0, height: 2 },
    elevation: 4 },
  addIcon: { color: colors.onAction, fontFamily: bold, fontSize: 22, lineHeight: 26 },
  modalBackdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.scrim },
  addressSheet: { padding: 20, gap: 12, backgroundColor: colors.surface, borderTopLeftRadius: 20, borderTopRightRadius: 20 },
  addressList: { maxHeight: 260 },
  addressOption: { minHeight: 44, justifyContent: 'center', borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border, paddingVertical: 8 },
});
