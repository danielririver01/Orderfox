/* Datos identificados como sintéticos. Nunca llama al backend real. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const image = 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?q=80&w=400&auto=format&fit=crop';
const categories = [{ id: 1, name: 'Restaurantes', slug: 'restaurantes' }, { id: 2, name: 'Supermercados', slug: 'supermercados' }, { id: 3, name: 'Café', slug: 'cafe' }];
const store = { id: 1, name: 'Comercio sintético de prueba', slug: 'demo', address: 'Dirección sintética', cover_image: image, category_ids: [1], zone_id: 1, marketplace_status: 'approved', is_open_now: true, rating: null, review_count: 0, is_new: true, badge: 'Nuevo' };
// Explorar conserva dos destacados cuando el menú tiene más de dos productos.
const products = [{ id: 1, name: 'Producto de prueba con opciones', price: 24000, is_available: true, image_url: image, modifiers: [{ id: 1, name: 'Queso', price: 2000 }] }, { id: 2, name: 'Producto de prueba directo', price: 18000, is_available: true, image_url: image, modifiers: [] }, { id: 3, name: 'Producto adicional de prueba', price: 9000, is_available: true, image_url: image, modifiers: [] }];

async function installRoutes(page, { empty = false, error = false, missingPhotos = false, cacheDir } = {}) {
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.hostname === '127.0.0.1' && url.port === '8087') return route.continue();
    if (url.hostname === '127.0.0.1' && url.port === '5999') {
      const p = url.pathname;
      let data;
      if (p.endsWith('/mobile-sync')) data = { access_token: 'synthetic', refresh_token: 'synthetic' };
      else if (p.endsWith('/app-version')) data = { update_required: false };
      else if (error && !p.endsWith('/cart/addresses')) return route.fulfill({ status: 503, json: { success: false, error: 'Fallo sintético' } });
      else if (p.endsWith('/categories')) data = empty ? [] : categories;
      else if (p.endsWith('/stores')) data = empty ? [] : [{ ...store, cover_image: missingPhotos ? null : image }];
      else if (/\/stores\/\d+$/.test(p)) data = { store, products: products.map(product => ({ ...product, image_url: missingPhotos ? null : product.image_url })), categories: [] };
      else if (p.endsWith('/products/featured')) data = empty ? [] : products.map(product => ({ ...product, image_url: missingPhotos ? null : product.image_url, restaurant_id: 1, restaurant_name: store.name }));
      else if (p.endsWith('/search')) data = { stores: [store], products: products.map(product => ({ ...product, restaurant_id: 1, restaurant_name: store.name })) };
      else if (p.endsWith('/cart/addresses')) data = [];
      else if (p.endsWith('/orders')) data = { orders: [], next_cursor: null };
      else throw new Error('API sintética no definida: ' + p);
      return route.fulfill({ status: 200, json: { success: true, data }, headers: { 'Access-Control-Allow-Origin': '*' } });
    }
    if (url.hostname === 'images.unsplash.com' && cacheDir) {
      fs.mkdirSync(cacheDir, { recursive: true });
      const file = path.join(cacheDir, crypto.createHash('sha256').update(url.href).digest('hex') + '.jpg');
      if (!fs.existsSync(file)) {
        try { const response = await route.fetch({ timeout: 15000 }); if (response.ok()) fs.writeFileSync(file, await response.body()); } catch { /* El caso sin fotografía sigue siendo válido. */ }
      }
      return fs.existsSync(file) ? route.fulfill({ path: file, contentType: 'image/jpeg' }) : route.abort();
    }
    return route.abort();
  });
}
module.exports = { installRoutes, store, products };
