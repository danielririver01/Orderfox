import { SectionState } from '../components/section-state';
import { marketplaceApi } from '@velzia/api-client';
import type { MarketplaceFeaturedProduct, MarketplaceStore } from '@velzia/api-client';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Platform, ScrollView, StatusBar, StyleSheet, Text, TextInput, View } from 'react-native';
import type { TextStyle } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { bold, BottomNavigation, colors } from '../components/discovery-ui';
import { HomeHeader } from '../components/home-header';
import { SectionHeader } from '../components/home-ui';
import { EditorialRail } from '../components/editorial-cards';
import { homeEditorialSelections } from '../lib/home-promotions';
import {
  CategoryTiles, FeaturedRail, ProductResultCard, RecentSearches, ResultsTabs, SearchEmptyResults, SearchField,
  StoreResultCard,
} from '../components/search-ui';
import { EMPTY_SEARCH_FILTERS, SearchFilterChips } from '../components/search-filters';
import type { SearchFilters } from '../components/search-filters';
import { discovery } from '../lib/discovery';
import { loadRecentSearches, rememberSearch } from '../lib/recent-searches';
import { useListings } from '../lib/useListings';

type SearchResults = Awaited<ReturnType<typeof discovery.search>>;
const loadFeatured = () => marketplaceApi.featuredProducts(12);
// Categorías paraguas: solo se usan como chip si no hay ninguna más específica.
const CONTAINER_SLUGS = ['restaurantes', 'restaurante', 'supermercados', 'supermercado'];

/**
 * Buscar de Velzia GO — diseño aprobado el 12 de noviembre de 2026.
 * Comercios y productos separados, categorías reales (multicategoría),
 * búsquedas recientes del dispositivo y productos destacados.
 */
export default function SearchScreen() {
  const { q } = useLocalSearchParams<{ q?: string }>();
  const initial = typeof q === 'string' ? q.trim() : '';
  const router = useRouter();
  const categories = useListings(discovery.categories);
  const featured = useListings(loadFeatured);
  const [query, setQuery] = useState(initial);
  const [term, setTerm] = useState(initial);
  const [recent, setRecent] = useState<string[]>([]);
  const [expanded, setExpanded] = useState(false);
  const [tab, setTab] = useState<'stores' | 'products'>('stores');
  const inputRef = useRef<React.ComponentRef<typeof TextInput>>(null);
  const [attempt, setAttempt] = useState(0);
  const [results, setResults] = useState<{ term: string; data: SearchResults } | { term: string; error: true } | null>(null);
  const [featuredExpanded, setFeaturedExpanded] = useState(false);
  const [filters, setFilters] = useState<SearchFilters>(EMPTY_SEARCH_FILTERS);

  useEffect(() => { loadRecentSearches().then(setRecent); }, []);

  useEffect(() => {
    const value = query.trim();
    const handle = setTimeout(() => {
      setTerm(value.length >= 2 ? value : '');
      setTab('stores');
    }, 350);
    return () => clearTimeout(handle);
  }, [query]);

  // Cada búsqueda nueva empieza sin filtros: evita arrastrar un filtro que ya no
  // corresponde al término y deja el estado vacío siempre explicable.
  useEffect(() => { setFilters(EMPTY_SEARCH_FILTERS); }, [term]);

  useEffect(() => {
    if (!term) {
      setResults(null);
      return;
    }
    const controller = new AbortController();
    setResults(null);
    discovery.search(term, controller.signal).then(
      data => { if (!controller.signal.aborted) setResults({ term, data }); },
      () => { if (!controller.signal.aborted) setResults({ term, error: true }); },
    );
    return () => controller.abort();
  }, [term, attempt]);

  async function run(value: string) {
    const clean = value.trim();
    if (!clean) return;
    setQuery(clean);
    setTerm(clean);
    const next = await rememberSearch(clean, recent);
    setRecent(next);
  }

  const categoryNames = useMemo(() => new Map<number, string>(
    Array.isArray(categories.rows)
      ? categories.rows.map(category => [category.id, category.name] as [number, string])
      : [],
  ), [categories.rows]);

  const storeTypes = (store: MarketplaceStore) => (store.category_ids ?? [])
    .map(id => categoryNames.get(id))
    .filter(Boolean)
    .join(' · ');

  const current = results?.term === term ? results : null;
  const searchFailed = !!current && 'error' in current;
  const data = current && 'data' in current ? current.data : null;
  const loading = !!term && !current;
  const discoveryUnavailable = !term && categories.rows === 'error' && featured.rows === 'error';
  const stores = data?.stores ?? [];
  const products = data?.products ?? [];
  const total = stores.length + products.length;

  const categoryMeta = useMemo(() => new Map<number, { name: string; slug: string }>(
    Array.isArray(categories.rows)
      ? categories.rows.map(category => [category.id, { name: category.name, slug: category.slug }] as [number, { name: string; slug: string }])
      : [],
  ), [categories.rows]);

  // Chips de categoría derivados de los resultados reales: solo aparecen las
  // categorías que ya tienen comercios en esta búsqueda.
  const presentCategories = useMemo(() => {
    const counts = new Map<number, number>();
    for (const store of stores) {
      for (const id of store.category_ids ?? []) {
        if (categoryMeta.has(id)) counts.set(id, (counts.get(id) ?? 0) + 1);
      }
    }
    const ordered = [...counts.entries()]
      .sort((a, b) => b[1] - a[1]
        || (categoryMeta.get(a[0])?.name ?? '').localeCompare(categoryMeta.get(b[0])?.name ?? ''))
      .map(([id]) => ({ id, name: categoryMeta.get(id)?.name ?? '', slug: categoryMeta.get(id)?.slug ?? '' }));
    const specific = ordered.filter(category => !CONTAINER_SLUGS.includes(category.slug));
    return (specific.length > 0 ? specific : ordered).slice(0, 6).map(({ id, name }) => ({ id, name }));
  }, [stores, categoryMeta]);

  const filteredStores = useMemo(() => stores.filter(store =>
    (!filters.openNow || store.is_open_now)
    && (filters.categories.length === 0
      || (store.category_ids ?? []).some(id => filters.categories.includes(id))),
  ), [stores, filters]);

  const filteredProducts = useMemo(() => filters.cheapest
    ? [...products].sort((a, b) => a.price - b.price || a.name.localeCompare(b.name))
    : products, [products, filters.cheapest]);

  const visibleTotal = filteredStores.length + filteredProducts.length;

  const clearFilters = () => setFilters(EMPTY_SEARCH_FILTERS);
  const toggleOpenNow = () => setFilters(current => ({ ...current, openNow: !current.openNow }));
  const toggleCheapest = () => setFilters(current => ({ ...current, cheapest: !current.cheapest }));
  const toggleCategory = (id: number) => setFilters(current => ({
    ...current,
    categories: current.categories.includes(id)
      ? current.categories.filter(categoryId => categoryId !== id)
      : [...current.categories, id],
  }));
  const openProduct = (product: MarketplaceFeaturedProduct) => router.push(`/tienda/${product.restaurant_id}`);

  // Sin consulta (o sin resultados) la pantalla sería demasiado corta: los
  // destacados usan la cuadrícula de producto ya existente y llenan el alto con
  // datos reales. Con resultados se conserva el carrusel de la referencia.
  const featuredItems = Array.isArray(featured.rows) ? featured.rows : [];
  const compactState = !term || total === 0;
  const shownFeatured = featuredExpanded || !compactState ? featuredItems : featuredItems.slice(0, 4);

  const featuredSection = featuredItems.length > 0
    ? <View style={styles.block}>
      <SectionHeader title="Productos destacados" action={featuredExpanded ? 'Ver menos' : 'Ver más'}
        onAction={() => setFeaturedExpanded(current => !current)} />
      {compactState || featuredExpanded
        ? <View style={styles.grid}>
          {shownFeatured.map(product => <ProductResultCard key={product.id} product={product}
            onPress={() => openProduct(product)} />)}
        </View>
        : <FeaturedRail products={featuredItems} onOpen={openProduct} />}
    </View>
    : null;

  return <SafeAreaView edges={['left', 'right']} style={styles.screen}>
    <StatusBar barStyle="dark-content" />
    <SafeAreaView edges={['top']}><HomeHeader /></SafeAreaView>

    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.scroll}>
      <View style={styles.column}>
        <View style={styles.heading}>
          <Text accessibilityRole="header" style={styles.title}>Buscar</Text>
          <Text style={styles.subtitle}>Encuentra comercios, productos y más cerca de ti.</Text>
        </View>

        <SearchField inputRef={inputRef} value={query} onChange={setQuery} onSubmit={() => run(query)}
          onClear={() => { setQuery(''); setTerm(''); setResults(null); }} />

        {!query.trim() && !term && <EditorialRail title="Sugerencias para ti"
          items={homeEditorialSelections} variant="discovery" testID="search-editorial-section" />}

        <RecentSearches terms={recent} expanded={expanded} onPick={run}
          onToggle={() => setExpanded(current => !current)} />
        {Array.isArray(categories.rows) && categories.rows.length > 0
          ? <CategoryTiles categories={categories.rows} onPick={run}
            onMore={() => router.push('/explorar')} />
          : categories.rows === 'error' && !discoveryUnavailable ? <SectionState title="No pudimos cargar las categorías"
            action="Reintentar" onAction={categories.retry} /> : null}
        {discoveryUnavailable && <SectionState title="No pudimos cargar contenido para explorar"
          action="Reintentar" onAction={() => { categories.retry(); featured.retry(); }} />}
        {!term && Array.isArray(categories.rows) && !categories.rows.length && Array.isArray(featured.rows) && !featured.rows.length &&
          <SectionState title="No hay contenido para explorar por ahora" />}

        {term ? <View style={styles.block}>
          <View style={styles.resultsHeader}>
            <Text accessibilityRole="header" numberOfLines={2} style={styles.resultsTitle}>
              Resultados para “{term}”
            </Text>
            {data && <Text accessibilityLiveRegion="polite" style={styles.resultsCount}>{visibleTotal} resultados</Text>}
          </View>

          {loading ? <SectionState title="Buscando…" busy />
            : searchFailed ? <SectionState title="No pudimos completar la búsqueda" detail="Revisa tu conexión e inténtalo de nuevo."
              action="Reintentar" onAction={() => setAttempt(value => value + 1)} />
            : total === 0 ? <SearchEmptyResults onEdit={() => inputRef.current?.focus()} />
            : visibleTotal === 0 ? <SectionState title="Ningún resultado con estos filtros"
              detail="Quita los filtros para ver todas las coincidencias."
              action="Quitar filtros" onAction={clearFilters} />
            : <>
              <ResultsTabs tab={tab} storeCount={filteredStores.length} productCount={filteredProducts.length}
                onSelect={setTab} />
              <SearchFilterChips tab={tab} categories={presentCategories} filters={filters}
                onToggleOpenNow={toggleOpenNow} onToggleCheapest={toggleCheapest}
                onToggleCategory={toggleCategory} onClear={clearFilters} />
              {tab === 'stores' ? (
                stores.length === 0
                  ? <SectionState title="No hay comercios para esta búsqueda" action="Ver productos" onAction={() => setTab("products")} />
                  : filteredStores.length === 0
                    ? <SectionState title="Ningún comercio coincide con los filtros" action="Quitar filtros" onAction={clearFilters} />
                    : filteredStores.map(store => <StoreResultCard key={store.id} store={store}
                      types={storeTypes(store)} onPress={() => router.push(`/tienda/${store.id}`)} />)
              ) : (
                filteredProducts.length === 0
                  ? <SectionState title="No hay productos para esta búsqueda" action="Ver comercios" onAction={() => setTab("stores")} />
                  : <View style={styles.grid}>
                    {filteredProducts.map(product => <ProductResultCard key={product.id} product={product}
                      onPress={() => router.push(`/tienda/${product.restaurant_id}`)} />)}
                  </View>
              )}
            </>}
        </View> : null}

        {featuredSection}
        {featured.rows === 'error' && !discoveryUnavailable && <SectionState title="No pudimos cargar los productos destacados"
          action="Reintentar" onAction={featured.retry} />}
      </View>
    </ScrollView>

    <BottomNavigation current="buscar" accentActive />
  </SafeAreaView>;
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
  block: { gap: 12 },
  resultsHeader: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'space-between', gap: 8 },
  resultsTitle: { flex: 1, color: colors.ink, fontFamily: bold, fontSize: 19, lineHeight: 24 },
  resultsCount: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 12 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: 20 },
});
