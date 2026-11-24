import { Pressable, ScrollView, StyleSheet, Text } from 'react-native';
import { bold, colors } from './discovery-ui';

/**
 * Filtros rápidos de Buscar. Solo se muestran las opciones que tienen datos
 * reales en el contrato de `/search`: `is_open_now` y `category_ids` en
 * comercios, `price` en productos. No hay distancia ni tarifa de envío por
 * tienda, así que no existen chips de cercanía ni de envío gratis.
 */
export type SearchFilters = {
  openNow: boolean;
  cheapest: boolean;
  categories: number[];
};

export const EMPTY_SEARCH_FILTERS: SearchFilters = { openNow: false, cheapest: false, categories: [] };

function FilterChip({ label, accessibilityLabel, selected, onPress }: {
  label: string;
  accessibilityLabel: string;
  selected: boolean;
  onPress: () => void;
}) {
  return <Pressable accessibilityRole="checkbox" accessibilityLabel={accessibilityLabel}
    accessibilityState={{ checked: selected }} aria-checked={selected} onPress={onPress}
    style={[styles.chip, selected && styles.chipActive]}>
    {selected && <Text accessible={false} style={styles.check}>✓</Text>}
    <Text numberOfLines={1} style={[styles.chipText, selected && styles.chipTextActive]}>{label}</Text>
  </Pressable>;
}

export function SearchFilterChips({ tab, categories, filters, onToggleOpenNow, onToggleCheapest, onToggleCategory, onClear }: {
  tab: 'stores' | 'products';
  categories: { id: number; name: string }[];
  filters: SearchFilters;
  onToggleOpenNow: () => void;
  onToggleCheapest: () => void;
  onToggleCategory: (id: number) => void;
  onClear: () => void;
}) {
  const active = tab === 'stores'
    ? filters.openNow || filters.categories.length > 0
    : filters.cheapest;

  return <ScrollView horizontal showsHorizontalScrollIndicator={false}
    contentContainerStyle={styles.row} accessibilityLabel="Filtros rápidos">
    {tab === 'stores' && <>
      <FilterChip label="Abiertos ahora" selected={filters.openNow}
        accessibilityLabel="Mostrar solo comercios abiertos ahora" onPress={onToggleOpenNow} />
      {categories.map(category => <FilterChip key={category.id} label={category.name}
        selected={filters.categories.includes(category.id)}
        accessibilityLabel={`Filtrar por ${category.name}`}
        onPress={() => onToggleCategory(category.id)} />)}
    </>}
    {tab === 'products' && <FilterChip label="Menor precio" selected={filters.cheapest}
      accessibilityLabel="Ordenar productos por menor precio" onPress={onToggleCheapest} />}
    {active && <Pressable accessibilityRole="button" accessibilityLabel="Quitar filtros" onPress={onClear}
      style={styles.clear}>
      <Text style={styles.clearText}>Limpiar</Text>
    </Pressable>}
  </ScrollView>;
}

const styles = StyleSheet.create({
  row: { gap: 8, paddingVertical: 2 },
  chip: {
    height: 36, paddingHorizontal: 13, borderRadius: 18, flexDirection: 'row', alignItems: 'center', gap: 5,
    backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border,
  },
  chipActive: { backgroundColor: colors.selected, borderColor: colors.accent },
  chipText: { color: colors.ink, fontFamily: 'Plus Jakarta Sans', fontSize: 12.5 },
  chipTextActive: { color: colors.accentText, fontFamily: bold },
  check: { color: colors.accentText, fontFamily: bold, fontSize: 11 },
  clear: {
    height: 36, paddingHorizontal: 13, borderRadius: 18, justifyContent: 'center',
    backgroundColor: colors.neutral,
  },
  clearText: { color: colors.link, fontFamily: bold, fontSize: 12.5 },
});
