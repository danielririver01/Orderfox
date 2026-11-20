import { ProfileAvatar } from '../components/profile-avatar';
import { marketplaceApi } from '@velzia/api-client';
import type { MarketplaceProduct, MarketplaceStore } from '@velzia/api-client';
import { Link, useRouter } from 'expo-router';
import { useCallback, useMemo, useState } from 'react';
import { AccessibilityInfo, Image, Modal, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useCustomerSession } from '../components/customer-session';
import { bold, colors, DiscoveryScreen, ListingSection } from '../components/discovery-ui';
import { ProductPhoto } from '../components/product-photo';
import { money, useCart } from '../lib/cart';
import { useDeliveryAddress } from '../lib/delivery-address';
import { discovery } from '../lib/discovery';
import { useListings } from '../lib/useListings';

const regular = 'Plus Jakarta Sans';
const types = [
  { id: 'restaurants', name: 'Restaurantes', photo: require('../assets/explore-restaurants.png'),
    slugs: ['restaurante', 'restaurantes', 'comida', 'hamburguesas', 'pizza', 'saludable', 'mexicana', 'colombiana'] },
  { id: 'groceries', name: 'Supermercados', photo: require('../assets/explore-groceries.png'),
    slugs: ['supermercado', 'supermercados'] },
] as const;

type BusinessType = (typeof types)[number]['id'];
type ExploreStore = { store: MarketplaceStore; type: BusinessType };
type ExploreProduct = ExploreStore & { product: MarketplaceProduct };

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
  const [selected, setSelected] = useState<BusinessType>();
  const { width } = useWindowDimensions();
  const featuredWidth = Math.round((Math.min(width, 420) - 32) * 0.76);
  const categories = useListings(discovery.categories);
  const stores = useListings(discovery.stores);
  const visible = useMemo(() => {
    if (!Array.isArray(stores.rows) || !Array.isArray(categories.rows)) return [];
    const storeRows = stores.rows;
    const categoryRows = categories.rows;
    const groups = types.filter(type => !selected || type.id === selected).map(type => {
      const ids = categoryRows.filter(category => type.slugs.some(slug => slug === category.slug))
        .map(category => category.id);
      return storeRows.filter(store => store.category_ids?.some(id => ids.includes(id)))
        .map(store => ({ store, type: type.id }));
    });
    return [...new Map(alternate(groups).map(entry => [entry.store.id, entry])).values()];
  }, [categories.rows, stores.rows, selected]);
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

  return <DiscoveryScreen current="explorar" categories={categories.rows} placeholder="Buscar productos o comercios"
    header={<ExploreHeader />}>
    <View style={styles.categories}>
      <Text accessibilityRole="header" style={styles.pageTitle}>Explorar</Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.categoryRow}>
        <CategoryCircle name="Todo" selected={!selected} onPress={() => setSelected(undefined)} />
        {types.map(type => <CategoryCircle key={type.id} name={type.name} photo={type.photo}
          selected={type.id === selected} onPress={() => setSelected(type.id)} />)}
      </ScrollView>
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
      <Image accessible={false} source={require('../assets/explore-velzia-v.png')} style={styles.mark} />
      <View style={styles.separator} />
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

function CategoryCircle({ name, photo, selected, onPress }: {
  name: string; photo?: number; selected: boolean; onPress: () => void;
}) {
  return <Pressable accessibilityRole="button" accessibilityState={{ selected }} onPress={onPress}
    style={styles.categoryItem}>
    <View style={[styles.categoryRing, selected && styles.selectedRing]}>
      {photo ? <Image accessible={false} source={photo} style={styles.categoryPhoto} />
        : <View style={styles.allCircle}><Image accessible={false} source={require('../assets/categories.png')} style={styles.categoryIcon} /></View>}
    </View>
    <Text numberOfLines={2} style={[styles.circleLabel, selected && styles.selectedLabel]}>{name}</Text>
  </Pressable>;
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

  return <View style={[styles.productCard, width ? { width } : styles.gridCard]}>
    <Link href={href} asChild>
      <Pressable accessibilityRole="link" accessibilityLabel={`${product.name}, ${store.name}, ${money(product.price)}`}>
        <ProductPhoto photo={product.image_url} style={width ? styles.heroPhoto : styles.gridPhoto} />
        <View style={[styles.productCopy, !!width && canAdd && styles.productCopyWithAction]}>
          <View style={styles.productNames}>
            <Text numberOfLines={2} style={styles.productName}>{product.name}</Text>
            {!!width && <Text numberOfLines={1} style={styles.storeName}>{store.name}</Text>}
          </View>
          <Text style={styles.price}>{money(product.price)}</Text>
        </View>
      </Pressable>
    </Link>
    {!!width && canAdd && <Pressable accessibilityRole="button"
      accessibilityLabel={requiresChoice ? `Ver opciones para ${product.name}` : `Agregar ${product.name}`}
      onPress={addProduct} style={styles.add}>
      <Text accessible={false} style={styles.addIcon}>+</Text>
    </Pressable>}
  </View>;
}

const styles = StyleSheet.create({
  header: { width: '100%', maxWidth: 420, alignSelf: 'center', paddingHorizontal: 16,
    flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 49 },
  mark: { width: 26, height: 23, resizeMode: 'contain' },
  separator: { width: StyleSheet.hairlineWidth, height: 24, backgroundColor: colors.border },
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
  categoryRow: { gap: 7, paddingVertical: 1 },
  categoryItem: { width: 105, alignItems: 'center', gap: 4 },
  categoryRing: { width: 68, height: 68, borderRadius: 34, borderWidth: 2, borderColor: 'transparent', padding: 2 },
  selectedRing: { borderColor: colors.accent },
  categoryPhoto: { width: '100%', height: '100%', borderRadius: 32 },
  allCircle: { flex: 1, borderRadius: 32, backgroundColor: '#FFF2E4', alignItems: 'center', justifyContent: 'center' },
  categoryIcon: { width: 26, height: 26, tintColor: colors.ink },
  circleLabel: { color: colors.ink, fontFamily: regular, fontSize: 12, textAlign: 'center' },
  selectedLabel: { fontFamily: bold },
  featuredRow: { gap: 10, paddingBottom: 3 },
  storeRow: { gap: 8 },
  storeItem: { width: 81, alignItems: 'center', gap: 5 },
  storeCircle: { width: 80, height: 80, borderRadius: 40, overflow: 'hidden',
    alignItems: 'center', justifyContent: 'center', backgroundColor: '#FFF0E9' },
  storePhoto: { position: 'absolute', top: 0, left: 0, width: 80, height: 80, borderRadius: 40 },
  initials: { color: colors.ink, fontFamily: bold, fontSize: 19 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: 12 },
  productCard: { backgroundColor: colors.surface, borderRadius: 14, overflow: 'hidden', elevation: 2 },
  gridCard: { width: '48.5%' },
  heroPhoto: { width: '100%', height: undefined, aspectRatio: 2.36, borderRadius: 0 },
  gridPhoto: { width: '100%', height: undefined, aspectRatio: 2.25, borderRadius: 0 },
  productCopy: { minHeight: 32, paddingHorizontal: 9, paddingVertical: 6,
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 5 },
  productCopyWithAction: { paddingRight: 44, minHeight: 44 },
  productNames: { flex: 1 },
  productName: { color: colors.ink, fontFamily: bold, fontSize: 12 },
  storeName: { color: colors.muted, fontFamily: regular, fontSize: 11 },
  price: { color: colors.ink, fontFamily: bold, fontSize: 12 },
  add: { position: 'absolute', bottom: 0, right: 1, width: 44, height: 44,
    alignItems: 'center', justifyContent: 'center' },
  addIcon: { width: 24, height: 24, lineHeight: 24, borderRadius: 12, overflow: 'hidden',
    textAlign: 'center', backgroundColor: colors.accent, color: colors.surface, fontSize: 19 },
  modalBackdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: '#0006' },
  addressSheet: { padding: 20, gap: 12, backgroundColor: colors.surface, borderTopLeftRadius: 20, borderTopRightRadius: 20 },
  addressList: { maxHeight: 260 },
  addressOption: { minHeight: 44, justifyContent: 'center', borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border, paddingVertical: 8 },
});
