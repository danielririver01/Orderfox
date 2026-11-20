import type { ImageSourcePropType } from 'react-native';

/**
 * Contenido de la pantalla Inicio aprobada el 12 de noviembre de 2026.
 *
 * La composición, los textos y los filtros de categorías son los aprobados.
 * Las fotos son material de referencia (el diseño original no incluye los
 * archivos sueltos); se usan fotos de alta calidad equivalentes y quedan
 * pendientes de sustituirse por las definitivas del propietario.
 */

const unsplash = (id: string, width: number) =>
  `https://images.unsplash.com/photo-${id}?q=80&w=${width}&auto=format&fit=crop&crop=center`;

export type HomeCategoryId = 'todo' | 'restaurantes' | 'supermercados' | 'cafe' | 'postres';

export type HomeCategory = {
  id: HomeCategoryId;
  name: string;
  /** Fotos solo para el filtro; «Todo» usa el icono del sistema. */
  photo?: ImageSourcePropType;
  /** Slugs reales del marketplace que agrupa cada filtro aprobado. */
  slugs: string[];
};

export const homeCategories: HomeCategory[] = [
  { id: 'todo', name: 'Todo', slugs: [] },
  {
    id: 'restaurantes',
    name: 'Restaurantes',
    photo: { uri: unsplash('1555939594-58d7cb561ad1', 240) },
    slugs: ['restaurante', 'restaurantes', 'hamburguesas', 'pizza', 'saludable', 'mexicana', 'colombiana'],
  },
  {
    id: 'supermercados',
    name: 'Supermercados',
    photo: require('../assets/explore-groceries.png'),
    slugs: ['supermercado', 'supermercados'],
  },
  {
    id: 'cafe',
    name: 'Café',
    photo: { uri: unsplash('1509042239860-f550ce710b93', 240) },
    slugs: ['cafe', 'cafetería', 'cafeteria'],
  },
  {
    id: 'postres',
    name: 'Postres',
    photo: { uri: unsplash('1578985545062-69928b1d9587', 240) },
    slugs: ['postre', 'postres', 'repostería', 'reposteria'],
  },
];

/** Banner principal aprobado (un único slide aprobado). */
export const heroBanner = {
  title: 'Promos que\nte antojan',
  body: 'Platos, combos y más\nen restaurantes de tu zona.',
  cta: 'Ver promociones',
  photo: unsplash('1568901346375-23c9450c58cd', 1200),
};

/**
 * Foto por categoría real del marketplace. Una categoría sin foto conocida
 * (por ejemplo, una categoría futura) usa una ficha con su inicial.
 */
export const categoryPhotos: Record<string, ImageSourcePropType> = {
  hamburguesas: { uri: unsplash('1568901346375-23c9450c58cd', 240) },
  pizza: { uri: unsplash('1621996346565-e3dbc646d9a9', 240) },
  saludable: { uri: unsplash('1512621776951-a57141f2eefd', 240) },
  mexicana: { uri: unsplash('1551504734-5ee1c4a1479b', 240) },
  colombiana: { uri: unsplash('1555939594-58d7cb561ad1', 240) },
  restaurantes: { uri: unsplash('1555939594-58d7cb561ad1', 240) },
  supermercados: require('../assets/explore-groceries.png'),
};
