import type { MarketplaceCategory } from '@velzia/api-client';

/**
 * Agrupación de categorías de Velzia GO.
 *
 * El contrato `GET /api/v1/marketplace/categories` devuelve `{id, name, slug}`:
 * una taxonomía plana donde conviven sectores comerciales (`restaurantes`,
 * `supermercados`) y tipos de cocina (`pizza`, `mexicana`). Mientras el backend
 * no exponga ese grupo, la separación se hace aquí con una lista curada.
 *
 * Todo lo que no esté en esta lista cae en «Explora categorías»: es preferible
 * mostrar una categoría nueva como sector comercial que esconderla.
 */
const cuisineTerms = new Set([
  'hamburguesas', 'hamburguesa', 'pizza', 'saludable',
  'mexicana', 'mexicano', 'colombiana', 'colombiano', 'peruana', 'venezolana', 'argentina',
  'italiana', 'italiano', 'china', 'japonesa', 'coreana', 'tailandesa', 'india', 'arabe',
  'sushi', 'tacos', 'arepas', 'sopas', 'mariscos', 'parrilla', 'asados',
  'comida', 'comida rapida', 'comidas rapidas', 'fast food', 'refrigerios',
  'postres', 'reposteria', 'panaderia', 'helados', 'cafe', 'cafeteria', 'desayunos',
  'vegana', 'vegetariana',
]);

function normalize(value: string) {
  return value.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[-_]+/g, ' ').replace(/\s+/g, ' ');
}

export type CategoryGroup = 'commerce' | 'cuisine';

export function categoryGroup(category: Pick<MarketplaceCategory, 'name' | 'slug'>): CategoryGroup {
  return cuisineTerms.has(normalize(category.slug)) || cuisineTerms.has(normalize(category.name))
    ? 'cuisine'
    : 'commerce';
}

export function splitCategories(categories: MarketplaceCategory[]) {
  return {
    commerce: categories.filter(category => categoryGroup(category) === 'commerce'),
    cuisine: categories.filter(category => categoryGroup(category) === 'cuisine'),
  };
}
