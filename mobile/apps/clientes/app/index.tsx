import { marketplaceOrdersApi } from '@velzia/api-client';
import type { MarketplaceOrder, MarketplaceStore } from '@velzia/api-client';
import { useFonts } from 'expo-font';
import { useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { ScrollView, StatusBar, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { BottomNavigation, colors } from '../components/discovery-ui';
import { HomeHeader } from '../components/home-header';
import {
  CategoryRail, HomeSearch, Notice, RecentOrderCard, RetryAction, SectionHeader, StoreRail,
} from '../components/home-ui';
import { PromoCarousel } from '../components/promo-carousel';
import { EditorialRail } from '../components/editorial-cards';
import { homeEditorialSelections, homePromoSlides } from '../lib/home-promotions';
import { useCustomerSession } from '../components/customer-session';
import { discovery } from '../lib/discovery';
import { homeCategories } from '../lib/home';
import type { HomeCategoryId } from '../lib/home';
import { useListings } from '../lib/useListings';
import type { Listings } from '../lib/useListings';

type RecentOrder = MarketplaceOrder | 'loading' | 'signedOut' | 'error' | 'empty';

/**
 * Inicio de Velzia GO — diseño aprobado el 12 de noviembre de 2026.
 * Ajuste autorizado: carrusel de tres campañas y fila editorial debajo.
 * Se conservan categorías, pedidos recientes, comercios y navegación.
 */
export default function HomeScreen() {
  const router = useRouter();
  const session = useCustomerSession();
  const categories = useListings(discovery.categories);
  const stores = useListings(discovery.stores);
  const [selected, setSelected] = useState<HomeCategoryId>('todo');
  const [recent, setRecent] = useState<RecentOrder>('loading');
  useFonts({
    'Plus Jakarta Sans': require('../assets/PlusJakartaSans-Regular.ttf'),
    'Plus Jakarta Sans Bold': require('../assets/PlusJakartaSans-Bold.ttf'),
  });

  useEffect(() => {
    if (session.status === 'loading') {
      setRecent('loading');
      return;
    }
    if (session.status !== 'ready') {
      setRecent('signedOut');
      return;
    }
    let active = true;
    setRecent('loading');
    marketplaceOrdersApi.list().then(
      page => { if (active) setRecent(page.orders[0] ?? 'empty'); },
      () => { if (active) setRecent('error'); },
    );
    return () => { active = false; };
  }, [session.status]);

  const featured: Listings<MarketplaceStore> = useMemo(() => {
    if (!Array.isArray(stores.rows) || !Array.isArray(categories.rows)) return stores.rows;
    const slugs = homeCategories.find(category => category.id === selected)?.slugs ?? [];
    if (slugs.length === 0) return stores.rows;
    const ids = categories.rows
      .filter(category => slugs.some(slug => slug === category.slug))
      .map(category => category.id);
    return stores.rows.filter(store => store.category_ids?.some(id => ids.includes(id)));
  }, [stores.rows, categories.rows, selected]);

  const retryDiscovery = categories.rows === 'error' ? categories.retry : stores.retry;
  const campaigns = useMemo(() => homePromoSlides(
    Array.isArray(stores.rows) ? stores.rows : [],
    Array.isArray(categories.rows) ? categories.rows : [],
  ), [stores.rows, categories.rows]);

  return <SafeAreaView edges={['left', 'right']} style={styles.screen}>
    <StatusBar barStyle="dark-content" />
    <SafeAreaView edges={['top']}><HomeHeader /></SafeAreaView>

    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={styles.scroll}>
      <View style={styles.column}>
        <HomeSearch />

        <PromoCarousel slides={campaigns} />

        <EditorialRail items={homeEditorialSelections} title="Para tu antojo" />

        <CategoryRail selected={selected} onSelect={setSelected} />

        <View style={styles.section}>
          <SectionHeader title="Vuelve a pedir" action="Ver historial"
            onAction={() => router.push('/pedidos')} />
          {recent === 'loading' ? <Notice>Cargando tus pedidos recientes…</Notice>
            : recent === 'signedOut' ? <Notice>Inicia sesión para repetir un pedido.</Notice>
            : recent === 'error' ? <Notice>No pudimos cargar tus pedidos recientes.</Notice>
            : recent === 'empty' ? <Notice>Cuando hagas tu primer pedido aparecerá aquí.</Notice>
            : <RecentOrderCard order={recent}
              onPress={() => router.push(`/tienda/${recent.store_id}`)} />}
        </View>

        <View style={styles.section}>
          <SectionHeader title="Comercios destacados" action="Ver todos"
            onAction={() => router.push('/explorar')} />
          {featured === 'loading' ? <Notice>Cargando comercios…</Notice>
            : featured === 'error' ? <>
              <Notice>No pudimos cargar esta sección.</Notice>
              <RetryAction onPress={retryDiscovery} />
            </>
            : featured.length === 0 ? <Notice>Por ahora no hay comercios para mostrar.</Notice>
            : <StoreRail stores={featured.slice(0, 12)} />}
        </View>

        <View style={styles.section}>
          <SectionHeader title="Ofertas del día" action="Ver todas"
            onAction={() => router.push('/explorar')} />
          <Notice>Aún no hay ofertas activas.</Notice>
        </View>
      </View>
    </ScrollView>

    <BottomNavigation current="inicio" accentActive />
  </SafeAreaView>;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  scroll: { paddingTop: 4, paddingBottom: 28 },
  column: {
    width: '100%', maxWidth: 460, alignSelf: 'center',
    paddingHorizontal: 16, gap: 20,
  },
  section: { gap: 10 },
});
