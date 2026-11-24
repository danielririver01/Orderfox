import type { MarketplaceCategory, MarketplaceStore } from '@velzia/api-client';
import type { Href } from 'expo-router';
import { heroBanner } from './home';

export type PromoSlide = {
  id: string; title: string; body: string; label: string; action: string;
  photo?: string | null; href: Href;
};
export type PromoSlides = readonly [PromoSlide, PromoSlide, PromoSlide, PromoSlide];
export type EditorialItem = { id: string; title: string; photo: string; href: Href };

const photo = (id: string) =>
  `https://images.unsplash.com/photo-${id}?q=85&w=900&h=1200&auto=format&fit=crop&crop=center`;

/** Configuración editorial, sin descuentos, precios ni condiciones comerciales. */
export const homePromoConfig: PromoSlides = [
  { id: 'discover', label: 'Descubre Velzia', title: 'Tu próximo antojo',
    body: 'Productos y comercios de tu zona.', action: 'Explorar',
    photo: heroBanner.photo, href: '/explorar' },
  { id: 'store', label: 'Comercios', title: 'Conoce sus sabores',
    body: 'Explora el catálogo de los comercios.', action: 'Ver comercios',
    photo: null, href: '/explorar' },
  { id: 'category', label: 'Por categoría', title: 'Una pausa para ti',
    body: 'Encuentra algo que te guste.', action: 'Descubrir',
    photo: photo('1509042239860-f550ce710b93'), href: '/explorar' },
  { id: 'dessert', label: 'Para descubrir', title: 'Un toque dulce',
    body: 'Explora postres.', action: 'Descubrir', photo: photo('1578985545062-69928b1d9587'),
    href: { pathname: '/buscar', params: { q: 'Postres' } } },
];

/** Se respeta el primer comercio del orden recibido; no se altera el ranking. */
export function homePromoSlides(stores: MarketplaceStore[], categories: MarketplaceCategory[], config = homePromoConfig): PromoSlides {
  const store = stores[0];
  const cafe = categories.find(category => ['cafe', 'cafeteria', 'cafetería'].includes(category.slug));
  return [
    config[0],
    store ? { ...config[1], title: store.name, label: 'Conoce este comercio', body: 'Descubre su catálogo.',
      action: 'Ver tienda', photo: store.cover_image, href: `/tienda/${store.id}` as Href } : config[1],
    cafe ? { ...config[2], title: cafe.name, body: 'Explora esta categoría.',
      href: { pathname: '/buscar', params: { q: cafe.name } } } : config[2],
    config[3],
  ];
}

/** Fotografías de referencia ya utilizadas por GO; piezas de descubrimiento, no ofertas. */
export const homeEditorialSelections: readonly EditorialItem[] = [
  { id: 'flavours', title: 'Sabores para descubrir', photo: photo('1555939594-58d7cb561ad1'), href: '/explorar' },
  { id: 'coffee', title: 'Café a tu ritmo', photo: photo('1509042239860-f550ce710b93'),
    href: { pathname: '/buscar', params: { q: 'Café' } } },
  { id: 'dessert', title: 'Un toque dulce', photo: photo('1578985545062-69928b1d9587'),
    href: { pathname: '/buscar', params: { q: 'Postres' } } },
];
