import type { MarketplaceCategory } from '@velzia/api-client';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { CategoryIcon } from './category-icon';
import { bold, colors } from './discovery-ui';

const regular = 'Plus Jakarta Sans';

/**
 * Sección de categorías de Explorar. El mismo componente pinta los sectores
 * comerciales y los tipos de cocina: solo cambian título y datos.
 *
 * Sin fotografías ni ilustraciones: icono oficial Lucide sobre fondo neutro,
 * con el naranja reservado al estado seleccionado.
 */
export function CategorySection({ title, categories, selectedId, onSelect }: {
  title: string;
  categories: MarketplaceCategory[];
  selectedId?: number;
  onSelect: (id?: number) => void;
}) {
  if (categories.length === 0) return null;
  return <View style={styles.block}>
    <Text accessibilityRole="header" style={styles.title}>{title}</Text>
    <View style={styles.grid}>
      {categories.map(category => {
        const active = category.id === selectedId;
        return <Pressable key={category.id} accessibilityRole="button"
          accessibilityLabel={category.name}
          accessibilityHint={active ? 'Toca de nuevo para ver todo' : 'Muestra productos de esta categoría'}
          accessibilityState={{ selected: active }}
          aria-pressed={active}
          onPress={() => onSelect(active ? undefined : category.id)} style={styles.item}>
          <View style={[styles.tile, active && styles.tileActive]}>
            <CategoryIcon category={category.slug} size={32} selected={active} />
          </View>
          <Text numberOfLines={2} style={[styles.label, active && styles.labelActive]}>{category.name}</Text>
        </Pressable>;
      })}
    </View>
  </View>;
}

const styles = StyleSheet.create({
  block: { gap: 10 },
  title: { color: colors.ink, fontFamily: bold, fontSize: 19, lineHeight: 24 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 10, rowGap: 14 },
  item: { width: 80, alignItems: 'center', gap: 6 },
  tile: { width: 80, height: 80, borderRadius: 20, alignItems: 'center', justifyContent: 'center',
    backgroundColor: colors.neutral },
  tileActive: { backgroundColor: colors.selected },
  label: { color: colors.ink, fontFamily: regular, fontSize: 10.5, lineHeight: 13.5, letterSpacing: -0.1,
    textAlign: 'center' },
  labelActive: { fontFamily: bold, color: colors.accentText },
});
