import { apiRequest, marketplaceApi } from '@velzia/api-client';
import type { MarketplaceStore } from '@velzia/api-client';

type ProductMatch = {
  id: number;
  name: string;
  price: number;
  image_url: string | null;
  restaurant_id: number;
  restaurant_name: string;
};

type SearchResults = {
  stores: MarketplaceStore[];
  products: ProductMatch[];
};

function isPublicListing(name: string) {
  // The development catalog also returns explicitly marked test merchants.
  return !/^\[test\]/i.test(name.trimStart());
}

export const discovery = {
  categories: marketplaceApi.categories,
  async stores(categoryId?: number) {
    const stores = await marketplaceApi.stores({ categoryId });
    return stores.filter(store => isPublicListing(store.name));
  },
  async search(query: string, signal: AbortSignal) {
    const params = new URLSearchParams({ q: query });
    const result = await apiRequest<SearchResults>(`/api/v1/marketplace/search?${params}`, { signal });
    return {
      stores: result.stores.filter(store => isPublicListing(store.name)),
      products: result.products.filter(product => isPublicListing(product.restaurant_name)),
    };
  },
};
