/**
 * Contenido de la pantalla Inicio aprobada el 12 de noviembre de 2026.
 *
 * La composición, los textos y los filtros de categorías son los aprobados.
 * Las categorías usan pictogramas locales por autorización del propietario
 * del 23 de noviembre de 2026. La fotografía del banner se conserva.
 */

const unsplash = (id: string, width: number) =>
  `https://images.unsplash.com/photo-${id}?q=80&w=${width}&auto=format&fit=crop&crop=center`;

export type HomeCategoryId = 'todo' | 'restaurantes' | 'supermercados' | 'cafe' | 'postres';

export type HomeCategory = {
  id: HomeCategoryId;
  name: string;
  /** Slugs reales del marketplace que agrupa cada filtro aprobado. */
  slugs: string[];
};

export const homeCategories: HomeCategory[] = [
  { id: 'todo', name: 'Todo', slugs: [] },
  {
    id: 'restaurantes',
    name: 'Restaurantes',
    slugs: ['restaurante', 'restaurantes', 'hamburguesas', 'pizza', 'saludable', 'mexicana', 'colombiana'],
  },
  {
    id: 'supermercados',
    name: 'Supermercados',
    slugs: ['supermercado', 'supermercados'],
  },
  {
    id: 'cafe',
    name: 'Café',
    slugs: ['cafe', 'cafetería', 'cafeteria'],
  },
  {
    id: 'postres',
    name: 'Postres',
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
