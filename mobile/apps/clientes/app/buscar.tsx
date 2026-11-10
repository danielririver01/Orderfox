import { useLocalSearchParams } from 'expo-router';
import { DiscoveryScreen } from '../components/discovery-ui';
import { discovery } from '../lib/discovery';
import { useListings } from '../lib/useListings';

export default function SearchScreen() {
  const { q } = useLocalSearchParams<{ q?: string }>();
  const query = typeof q === 'string' ? q.trim() : '';
  const categories = useListings(discovery.categories);

  return (
    <DiscoveryScreen
      key={query}
      current="buscar"
      categories={categories.rows}
      initialQuery={query}
      placeholder="Buscar categorías, productos o tiendas"
    />
  );
}
