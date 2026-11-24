import type { ImageSourcePropType } from 'react-native';

/** Iconos oficiales Lucide 1.78.0, sin redibujar. Fuentes y licencia en assets/category-icons. */
const icons = {
  all: require('../assets/category-icons/layout-grid.png'),
  dining: require('../assets/category-icons/utensils.png'),
  groceries: require('../assets/category-icons/shopping-basket.png'),
  coffee: require('../assets/category-icons/coffee.png'),
  dessert: require('../assets/category-icons/cake-slice.png'),
  burger: require('../assets/category-icons/hamburger.png'),
  pizza: require('../assets/category-icons/pizza.png'),
  leaf: require('../assets/category-icons/leaf.png'),
  taco: require('../assets/category-icons/cooking-pot.png'),
  bowl: require('../assets/category-icons/soup.png'),
  store: require('../assets/category-icons/store.png'),
} satisfies Record<string, ImageSourcePropType>;

const categoryIcons: Record<string, keyof typeof icons> = {
  todo: 'all', categorias: 'all',
  restaurante: 'dining', restaurantes: 'dining', comida: 'dining',
  supermercado: 'groceries', supermercados: 'groceries',
  cafe: 'coffee', cafeteria: 'coffee',
  postre: 'dessert', postres: 'dessert', reposteria: 'dessert',
  hamburguesas: 'burger', hamburguesa: 'burger', pizza: 'pizza',
  saludable: 'leaf', mexicana: 'taco', colombiana: 'bowl',
};

export function categoryIconSource(category: string): ImageSourcePropType {
  const slug = category.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const icon = Object.prototype.hasOwnProperty.call(categoryIcons, slug) ? categoryIcons[slug] : 'store';
  return icons[icon];
}
