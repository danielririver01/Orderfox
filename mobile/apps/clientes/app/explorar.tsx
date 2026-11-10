import type { MarketplaceCategory } from '@velzia/api-client';
import { useCallback, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text } from 'react-native';
import { bold, CategoryCards, colors, DiscoveryScreen, ListingSection, StoreCards } from '../components/discovery-ui';
import { discovery } from '../lib/discovery';
import { useListings } from '../lib/useListings';

export default function ExploreScreen() {
  const [selected, setSelected] = useState<MarketplaceCategory | null>(null);
  const categories = useListings(discovery.categories);
  const categoryId = selected?.id;
  const loadStores = useCallback(() => discovery.stores(categoryId), [categoryId]);
  const stores = useListings(loadStores);

  return (
    <DiscoveryScreen current="explorar" categories={categories.rows} placeholder="Buscar productos o tiendas">
      {Array.isArray(categories.rows) && categories.rows.length > 0 ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
          <CategoryChip label="Todos" selected={selected === null} onPress={() => setSelected(null)} />
          {categories.rows.map(category => (
            <CategoryChip
              key={category.id}
              label={category.name}
              selected={category.id === categoryId}
              onPress={() => setSelected(category)}
            />
          ))}
        </ScrollView>
      ) : null}

      <ListingSection
        title="Categorías"
        rows={categories.rows}
        empty="Aún no hay categorías disponibles."
        onRetry={categories.retry}
      >
        {items => <CategoryCards categories={items} selectedId={categoryId} onSelect={setSelected} />}
      </ListingSection>
      <ListingSection
        title={selected?.name ?? 'Tiendas para explorar'}
        rows={stores.rows}
        empty={selected ? 'Por ahora no hay tiendas en esta categoría.' : 'Por ahora no hay tiendas para mostrar.'}
        onRetry={stores.retry}
      >
        {items => <StoreCards stores={items} />}
      </ListingSection>
    </DiscoveryScreen>
  );
}

function CategoryChip({ label, selected, onPress }: {
  label: string;
  selected: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.chip, selected && styles.activeChip]}
    >
      <Text style={[styles.chipText, selected && styles.activeChipText]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  chips: { gap: 8 },
  chip: {
    minHeight: 44, justifyContent: 'center', paddingHorizontal: 16, paddingVertical: 8,
    backgroundColor: colors.neutral, borderRadius: 22,
  },
  activeChip: { backgroundColor: colors.ink },
  chipText: { color: colors.ink, fontFamily: bold, fontSize: 12 },
  activeChipText: { color: colors.surface },
});
