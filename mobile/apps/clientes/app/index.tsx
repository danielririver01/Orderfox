import { CategoryCards, DiscoveryScreen, ListingSection, StoreCards } from '../components/discovery-ui';
import { discovery } from '../lib/discovery';
import { useListings } from '../lib/useListings';

export default function HomeScreen() {
  const categories = useListings(discovery.categories);
  const stores = useListings(discovery.stores);

  return (
    <DiscoveryScreen current="inicio" categories={categories.rows} placeholder="¿Qué necesitas hoy?">
      <ListingSection title="Categorías" rows={categories.rows} empty="Aún no hay categorías disponibles.">
        {items => <CategoryCards categories={items} />}
      </ListingSection>
      <ListingSection title="Tiendas destacadas" rows={stores.rows} empty="Por ahora no hay tiendas para mostrar.">
        {items => <StoreCards stores={items} />}
      </ListingSection>
    </DiscoveryScreen>
  );
}
