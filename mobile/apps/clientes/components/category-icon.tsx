import { Image } from 'react-native';
import { categoryIconSource } from '../lib/category-icons';
import { colors } from '../lib/colors';

/** Decorativo: el nombre y estado accesible pertenecen al control de categoría. */
export function CategoryIcon({ category, size = 32, selected = false }: {
  category: string; size?: number; selected?: boolean;
}) {
  return <Image accessible={false} source={categoryIconSource(category)} resizeMode="contain"
    style={{ width: size, height: size, tintColor: selected ? colors.accentText : colors.ink }} />;
}
