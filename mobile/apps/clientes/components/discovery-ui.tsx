import { Link, usePathname, useRouter } from 'expo-router';
import type { Href } from 'expo-router';
import type { MarketplaceCategory, MarketplaceStore } from '@velzia/api-client';
import { useFonts } from 'expo-font';
import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { Image, Pressable, StatusBar, StyleSheet, Text, TextInput, View } from 'react-native';
import { ProductViewport } from './product-viewport';
import { SafeAreaView } from 'react-native-safe-area-context';
import { discovery } from '../lib/discovery';
import { useCart } from '../lib/cart';
import { colors } from '../lib/colors';
import { CategoryIcon } from './category-icon';
import type { Listings } from '../lib/useListings';

type SearchResults = Awaited<ReturnType<typeof discovery.search>>;
type SearchRequest = { query: string };

export { colors } from '../lib/colors';

const icons = {
  categories: require('../assets/categories.png'),
  explore: require('../assets/explore.png'),
  home: require('../assets/home.png'),
  location: require('../assets/location.png'),
  search: require('../assets/search.png'),
  store: require('../assets/store.png'),
};

const destinations = [
  { id: 'inicio', href: '/', label: 'Inicio', icon: 'home' },
  { id: 'explorar', href: '/explorar', label: 'Explorar', icon: 'explore' },
  { id: 'pedidos', href: '/pedidos', label: 'Pedidos', icon: 'orders' },
  { id: 'buscar', href: '/buscar', label: 'Buscar', icon: 'search' },
  { id: 'carrito', href: '/carrito', label: 'Carrito', icon: 'cart' },
] as const;

function Icon({ name, muted = false, accent = false }: {
  name: keyof typeof icons | 'orders' | 'cart'; muted?: boolean; accent?: boolean;
}) {
  if (name === 'orders') return <Text accessible={false}
    style={[styles.receiptIcon, muted && styles.mutedReceipt, accent && styles.accentReceipt]}>▤</Text>;
  if (name === 'cart') return <View accessible={false} style={styles.cartIcon}>
    <View style={[styles.cartHandle, accent && styles.accentBorder]} />
    <View style={[styles.cartBasket, accent && styles.accentBorder]} />
    <View style={styles.cartWheels}>
      <View style={[styles.cartWheel, accent && styles.accentFill]} />
      <View style={[styles.cartWheel, accent && styles.accentFill]} />
    </View>
  </View>;
  return <Image accessible={false} source={icons[name]}
    style={[styles.icon, muted && styles.mutedIcon, accent && styles.accentIcon]} />;
}

function Notice({ children }: { children: ReactNode }) {
  return <Text accessibilityLiveRegion="polite" style={styles.notice}>{children}</Text>;
}

export function ListingSection<T>({
  title, rows, empty, children, onRetry,
}: {
  title: string;
  rows: Listings<T>;
  empty: string;
  children: (items: T[]) => ReactNode;
  onRetry?: () => void;
}) {
  return (
    <View style={styles.section}>
      <Text accessibilityRole="header" style={styles.sectionTitle}>{title}</Text>
      {rows === 'loading' ? <Notice>Cargando…</Notice>
        : rows === 'error' ? (
          <>
            <Notice>No pudimos cargar esta sección.</Notice>
            {onRetry ? (
              <Pressable accessibilityRole="button" onPress={onRetry} style={styles.retryAction}>
                <Text style={styles.retryText}>Reintentar</Text>
              </Pressable>
            ) : null}
          </>
        )
        : rows.length === 0 ? <Notice>{empty}</Notice>
        : children(rows)}
    </View>
  );
}

export function StoreCards({ stores }: { stores: MarketplaceStore[] }) {
  return stores.map(store => (
    <Link key={store.id} href={`/tienda/${store.id}` as Href} asChild><Pressable accessibilityRole="link" style={styles.storeCard}>
      <Icon name="store" />
      <View style={styles.storeCopy}>
        <Text style={styles.itemTitle}>{store.name}</Text>
        {store.address ? <Text style={styles.metadata}>{store.address}</Text> : null}
      </View>
    </Pressable></Link>
  ));
}

export function CategoryCards({ categories, onSelect, selectedId }: {
  categories: MarketplaceCategory[];
  onSelect?: (category: MarketplaceCategory) => void;
  selectedId?: number;
}) {
  return (
    <View style={styles.categoryGrid}>
      {categories.map(category => {
        const content = <>
          <View style={styles.categoryIcon}><CategoryIcon category={category.slug} size={22} /></View>
          <Text style={styles.categoryName}>{category.name}</Text>
        </>;
        if (!onSelect) return <View key={category.id} style={styles.categoryCard}>{content}</View>;

        const selected = category.id === selectedId;
        return (
          <Pressable
            key={category.id}
            accessibilityRole="button"
            accessibilityState={{ selected }}
            onPress={() => onSelect(category)}
            style={[styles.categoryCard, selected && styles.selectedCategory]}
          >
            {content}
          </Pressable>
        );
      })}
    </View>
  );
}

function searchText(value: string) {
  return value.toLocaleLowerCase('es-CO').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

export function DiscoveryScreen({ current, categories, placeholder, initialQuery = '', header, children }: {
  current: (typeof destinations)[number]['id'];
  categories: Listings<MarketplaceCategory>;
  placeholder: string;
  initialQuery?: string;
  header?: ReactNode;
  children?: ReactNode;
}) {
  const router = useRouter();
  const [query, setQuery] = useState(initialQuery);
  const [request, setRequest] = useState<SearchRequest | null>(initialQuery ? { query: initialQuery } : null);
  const [response, setResponse] = useState<{ request: SearchRequest; results: SearchResults | 'error' } | null>(null);
  useFonts({
    'Plus Jakarta Sans': require('../assets/PlusJakartaSans-Regular.ttf'),
    'Plus Jakarta Sans Bold': require('../assets/PlusJakartaSans-Bold.ttf'),
  });

  useEffect(() => {
    if (!request) return;
    const controller = new AbortController();
    discovery.search(request.query, controller.signal).then(
      results => { if (!controller.signal.aborted) setResponse({ request, results }); },
      () => { if (!controller.signal.aborted) setResponse({ request, results: 'error' }); },
    );
    return () => controller.abort();
  }, [request]);

  function submitSearch() {
    const searchQuery = query.trim();
    if (!searchQuery) return;
    if (current !== 'buscar') {
      router.push({ pathname: '/buscar', params: { q: searchQuery } });
    } else if (searchQuery === initialQuery) {
      setRequest({ query: searchQuery });
    } else {
      router.replace({ pathname: '/buscar', params: { q: searchQuery } });
    }
  }

  function changeQuery(value: string) {
    setQuery(value);
    if (!value.trim() && initialQuery) router.replace('/buscar');
  }

  const results = response && response.request === request ? response.results : 'loading';
  const normalizedQuery = request && searchText(request.query);
  const categoryMatches = normalizedQuery && Array.isArray(categories)
    ? categories.filter(category => searchText(category.name).includes(normalizedQuery))
    : [];

  return (
    <SafeAreaView edges={['left', 'right']} style={styles.screen}>
      <StatusBar barStyle="dark-content" />
      <SafeAreaView edges={['top']} style={header ? undefined : styles.topBar}>
        {header ?? <View style={[styles.column, styles.location]}>
          <Icon name="location" muted />
          <Text style={styles.itemTitle}>Sin dirección seleccionada</Text>
        </View>}
      </SafeAreaView>

      <ProductViewport keyboardShouldPersistTaps="handled" contentContainerStyle={[styles.column, styles.feed, !!header && styles.exploreFeed]}>
        <View style={[styles.searchBox, !!header && styles.exploreSearch]}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Buscar"
            onPress={submitSearch}
            disabled={!query.trim()}
            style={styles.searchAction}
          >
            <Icon name="search" muted />
          </Pressable>
          <TextInput
            accessibilityLabel="Buscar categorías, productos o tiendas"
            autoCapitalize="none"
            value={query}
            onChangeText={changeQuery}
            onSubmitEditing={submitSearch}
            placeholder={placeholder}
            placeholderTextColor={colors.muted}
            returnKeyType="search"
            style={styles.searchInput}
          />
          {query ? (
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Limpiar búsqueda"
              onPress={() => changeQuery('')}
              style={styles.searchAction}
            >
              <Text style={styles.clearIcon}>×</Text>
            </Pressable>
          ) : null}
        </View>

        {request ? (
          <View style={styles.section}>
            <Text accessibilityRole="header" style={styles.sectionTitle}>Resultados de búsqueda</Text>
            {results === 'loading' ? <Notice>Buscando…</Notice>
              : results === 'error' ? (
                <>
                  {categoryMatches.length > 0 ? <CategoryCards categories={categoryMatches} /> : null}
                  <Notice>No pudimos buscar productos o tiendas. Intenta de nuevo.</Notice>
                </>
              )
              : <SearchMatches data={results} categories={categoryMatches} />}
          </View>
        ) : current === 'buscar' ? <Notice>Escribe lo que quieres buscar.</Notice> : children}
      </ProductViewport>

      <BottomNavigation current={current} />
    </SafeAreaView>
  );
}

export function BottomNavigation({ current, accentActive = false }: {
  current?: (typeof destinations)[number]['id'];
  /**
   * Inicio aprobado (12 nov 2026): la sección activa se marca en naranja,
   * sin el punto inferior. Otras pantallas conservan el tratamiento previo.
   */
  accentActive?: boolean;
}) {
  const pathname = usePathname();
  const { cart } = useCart();
  const quantity = cart?.lines.reduce((sum, line) => sum + line.quantity, 0) ?? 0;
  const active = pathname === '/carrito' ? 'carrito' : current;
  return <SafeAreaView edges={['bottom']} style={styles.bottomBar}>
    <View style={[styles.column, styles.navigation]}>
      {destinations.map(({ id, href, label, icon }) => active === id ? (
        <NavigationLabel key={id} label={label} icon={icon} quantity={id === 'carrito' ? quantity : 0}
          current accent={accentActive} />
      ) : (
        <Link key={id} href={href as Href} dismissTo={id === 'inicio'} asChild>
          <Pressable accessibilityRole="link" accessibilityLabel={id === 'carrito' && quantity ? `Carrito, ${quantity} en total` : label} style={styles.navigationItem}>
            <NavigationLabel label={label} icon={icon} quantity={id === 'carrito' ? quantity : 0} />
          </Pressable>
        </Link>
      ))}
    </View>
  </SafeAreaView>;
}

const cop = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', maximumFractionDigits: 0,
});

function SearchMatches({ data, categories }: { data: SearchResults; categories: MarketplaceCategory[] }) {
  const segments = [
    { id: 'products', label: 'Productos', count: data.products.length },
    { id: 'stores', label: 'Tiendas', count: data.stores.length },
    ...(categories.length > 0 ? [{ id: 'categories', label: 'Categorías', count: categories.length }] : []),
  ];
  const firstWithMatches = segments.find(segment => segment.count > 0);
  const [selected, setSelected] = useState<string | null>(null);
  if (!firstWithMatches) return <Notice>No encontramos resultados.</Notice>;

  const active = segments.find(segment => segment.id === selected) ?? firstWithMatches;
  return (
    <>
      <View style={styles.segments}>
        {segments.map(({ id, label, count }) => (
          <Pressable
            key={id}
            accessibilityRole="button"
            accessibilityState={{ selected: id === active.id }}
            onPress={() => setSelected(id)}
            style={[styles.segment, id === active.id && styles.activeSegment]}
          >
            <Text style={[styles.segmentLabel, id === active.id && styles.activeSegmentLabel]}>
              {label} ({count})
            </Text>
          </Pressable>
        ))}
      </View>
      {active.count === 0 ? <Notice>No hay resultados en esta sección.</Notice>
        : active.id === 'categories' ? <CategoryCards categories={categories} />
        : active.id === 'stores' ? <StoreCards stores={data.stores} />
        : (
          <View style={styles.categoryGrid}>
            {data.products.map(product => (
              <Link key={product.id} href={`/tienda/${product.restaurant_id}` as Href} asChild><Pressable accessibilityRole="link" style={styles.productCard}>
                <Text style={styles.metadata}>{product.restaurant_name}</Text>
                <Text style={styles.itemTitle}>{product.name}</Text>
                <Text style={styles.itemTitle}>{cop.format(product.price)}</Text>
              </Pressable></Link>
            ))}
          </View>
        )}
    </>
  );
}

function NavigationLabel({ label, icon, quantity = 0, current = false, accent = false }: {
  label: string;
  icon: (typeof destinations)[number]['icon'];
  current?: boolean;
  quantity?: number;
  accent?: boolean;
}) {
  const exploreActive = icon === 'explore' && current && !accent;
  return (
    <View style={[styles.navigationLabel, current && styles.navigationItem]}>
      <View>
        {exploreActive
          ? <Image accessible={false} source={icons.categories} style={[styles.icon, styles.exploreActiveIcon]} />
          : <Icon name={icon} muted={!current} accent={current && accent} />}
        {quantity > 0 && <Text accessible={false} style={styles.cartBadge}>{quantity > 99 ? '99+' : quantity}</Text>}
      </View>
      <Text
        accessibilityLabel={current ? `${label}, pantalla actual` : undefined}
        style={[styles.navigationText, current && styles.currentLabel,
          current && accent && styles.accentLabel, exploreActive && styles.exploreActiveLabel]}
      >
        {label}
      </Text>
      {current && accent ? null : <View style={[styles.navigationDot, current && styles.currentDot]} />}
    </View>
  );
}

const regular = 'Plus Jakarta Sans';
export const bold = 'Plus Jakarta Sans Bold';
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  receiptIcon: { color: colors.ink, fontSize: 24, lineHeight: 24 },
  mutedReceipt: { color: colors.muted },
  column: { width: '100%', maxWidth: 420, alignSelf: 'center', paddingHorizontal: 16 },
  topBar: { backgroundColor: colors.surface, borderBottomColor: colors.border, borderBottomWidth: 1 },
  location: { flexDirection: 'row', alignItems: 'center', gap: 6, minHeight: 56, paddingVertical: 10 },
  feed: { paddingTop: 16, paddingBottom: 24, gap: 24 },
  exploreFeed: { paddingTop: 10, paddingBottom: 12, gap: 18 },
  exploreSearch: { borderRadius: 13 },
  searchBox: {
    minHeight: 48, flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surface,
    borderWidth: 1, borderColor: colors.border, borderRadius: 8,
  },
  searchAction: { width: 44, minHeight: 46, alignItems: 'center', justifyContent: 'center' },
  searchInput: { flex: 1, paddingVertical: 10, paddingRight: 8, color: colors.ink, fontFamily: regular, fontSize: 16 },
  clearIcon: { color: colors.muted, fontSize: 22 },
  segments: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  segment: {
    minHeight: 44, paddingHorizontal: 12, paddingVertical: 8, justifyContent: 'center',
    backgroundColor: colors.surface, borderRadius: 22,
  },
  activeSegment: { backgroundColor: colors.ink },
  segmentLabel: { color: colors.ink, fontFamily: bold, fontSize: 12 },
  activeSegmentLabel: { color: colors.surface },
  productCard: {
    flexBasis: '47%', maxWidth: '49%', flexGrow: 1, gap: 6, padding: 12,
    backgroundColor: colors.surface, borderRadius: 16,
  },
  section: { gap: 12 },
  sectionTitle: { color: colors.ink, fontFamily: bold, fontSize: 18, lineHeight: 24 },
  notice: {
    padding: 16, borderRadius: 16, backgroundColor: colors.surface,
    color: colors.muted, fontFamily: regular, fontSize: 14, lineHeight: 20,
  },
  retryAction: { minHeight: 44, alignSelf: 'flex-start', justifyContent: 'center', paddingHorizontal: 12 },
  retryText: { color: colors.ink, fontFamily: bold, fontSize: 13, textDecorationLine: 'underline' },
  categoryGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  categoryCard: {
    flexBasis: '30%', flexGrow: 1, maxWidth: '33%', padding: 8, gap: 6, alignItems: 'center',
    backgroundColor: colors.surface, borderRadius: 16, borderWidth: 1, borderColor: 'transparent',
  },
  selectedCategory: { borderColor: colors.ink },
  categoryIcon: {
    width: 40, height: 40, borderRadius: 20, alignItems: 'center', justifyContent: 'center',
    backgroundColor: colors.neutral,
  },
  categoryName: { color: colors.ink, fontFamily: bold, fontSize: 12, textAlign: 'center' },
  storeCard: {
    flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: colors.surface,
    borderRadius: 16, padding: 14,
  },
  storeCopy: { flex: 1, gap: 3 },
  itemTitle: { flexShrink: 1, color: colors.ink, fontFamily: bold, fontSize: 14 },
  metadata: { color: colors.muted, fontFamily: regular, fontSize: 13 },
  icon: { width: 20, height: 20, tintColor: colors.ink },
  mutedIcon: { tintColor: colors.muted },
  accentIcon: { tintColor: colors.accent },
  accentReceipt: { color: colors.accent },
  accentBorder: { borderColor: colors.accent },
  accentFill: { backgroundColor: colors.accent },
  accentLabel: { color: colors.accentText, fontFamily: bold },
  exploreActiveIcon: { tintColor: colors.accent },
  exploreActiveLabel: { color: colors.accentText },
  cartIcon: { width: 20, height: 20 },
  cartHandle: { position: 'absolute', top: 3, left: 1, width: 5, borderTopWidth: 1.5, borderColor: colors.ink },
  cartBasket: {
    position: 'absolute', left: 5, top: 5, width: 13, height: 8,
    borderWidth: 1.5, borderColor: colors.ink, borderBottomLeftRadius: 3, borderBottomRightRadius: 3,
    transform: [{ skewX: '-10deg' }],
  },
  cartWheels: { position: 'absolute', left: 6, top: 15, flexDirection: 'row', gap: 5 },
  cartWheel: { width: 3, height: 3, borderRadius: 2, backgroundColor: colors.ink },
  cartBadge: {
    position: 'absolute', top: -6, left: 15, minWidth: 16, paddingHorizontal: 3,
    borderRadius: 9, backgroundColor: colors.action, color: colors.surface, textAlign: 'center', fontSize: 10,
  },
  bottomBar: { backgroundColor: colors.surface, borderTopColor: colors.border, borderTopWidth: 1 },
  navigation: { flexDirection: 'row' },
  navigationItem: { flex: 1 },
  navigationLabel: { minHeight: 64, alignItems: 'center', justifyContent: 'center', gap: 2, paddingVertical: 8 },
  navigationText: { color: colors.muted, fontFamily: regular, fontSize: 12 },
  currentLabel: { color: colors.ink, fontFamily: bold },
  navigationDot: { width: 4, height: 4, borderRadius: 2 },
  currentDot: { backgroundColor: colors.accent },
});
