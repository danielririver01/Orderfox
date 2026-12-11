/**
 * menu-page.ts — Lógica del menú público (Astro).
 * Se invoca desde [slug]/index.astro con los datos incrustados en #page-data.
 */
import type { Product } from '../lib/types';
import { createPanel } from '../lib/panel';
import { loadCart as loadStoredCart } from '../lib/cart';

export interface PageData {
  productsMap: Record<string, Product>;
  fallbackImages?: Record<string, string>;
  restaurantId: number;
  whatsappPhone: string;
  tableId: string | number | null;
  ordering: boolean;
}

export function initMenuPage(data: PageData): void {
  // Acento fijo Warm-Dark (#eebf4e en :root): el menú ya no aplica el
  // brand_color del restaurante, igual que el dashboard y la demo aprobada.

  // Altura del header flotante (referencia para barras sticky)
  const header = document.getElementById('menu-header');
  if (header) {
    const setHeaderH = (): void => {
      document.documentElement.style.setProperty('--header-h', `${header.offsetHeight}px`);
    };
    setHeaderH();
    window.addEventListener('resize', setHeaderH);
  }

  const PRODUCTS_MAP = data.productsMap;
  const RESTAURANT_ID = data.restaurantId;

  const detailPanel = document.getElementById('product-detail');
  const closeBtn = document.getElementById('close-detail');
  const addBtn = document.getElementById('add-to-cart') as HTMLButtonElement | null;
  const detailName = document.getElementById('detail-name');
  const detailDesc = document.getElementById('detail-description');
  const detailPrice = document.getElementById('detail-price');
  const detailSoldOut = document.getElementById('detail-sold-out');
  const detailQtySection = document.getElementById('detail-qty-section');
  const detailImg = document.getElementById('detail-image') as HTMLImageElement | null;
  const detailImgPlaceholder = document.getElementById('detail-image-placeholder');
  const detailModSection = document.getElementById('detail-modifiers-section');
  const modifiersList = document.getElementById('modifiers-list');
  const qtyDisplay = document.getElementById('qty-display');
  const qtyMinus = document.getElementById('qty-minus');
  const qtyPlus = document.getElementById('qty-plus');

  const detail = createPanel(detailPanel, () => closeDetail());
  let currentProductId: number | null = null;
  let currentQty = 1;

  // ── Cart helpers ──
  // Lee con TTL de 24h (lib/cart): un carrito abandonado no reaparece.
  function loadCart(): any[] {
    return loadStoredCart(RESTAURANT_ID);
  }

  function saveCart(items: any[]): void {
    const dataStore = { timestamp: Date.now(), items };
    localStorage.setItem('velziaCart_' + RESTAURANT_ID, JSON.stringify(dataStore));
    document.dispatchEvent(new CustomEvent('cart-updated'));
  }

  function showToast(msg: string, type: 'success' | 'error' | 'info' = 'info'): void {
    if (typeof (window as any).showToast === 'function') {
      (window as any).showToast(msg, type);
      return;
    }
    const container = document.getElementById('toast-container');
    if (!container) return;
    const colors: Record<string, string> = {
      success: 'bg-veg text-cta-ink',
      error: 'bg-red-600 text-white',
      info: 'bg-card text-ink border border-border-subtle',
    };
    const toast = document.createElement('div');
    toast.className = 'rounded-lg px-4 py-3 text-sm font-medium shadow-lg transition-all duration-300 ' + (colors[type] || colors.info);
    toast.textContent = msg;
    container.appendChild(toast);
    window.setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      window.setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  // ── Detalle de producto ──
  function openDetail(productId: number): void {
    const product = PRODUCTS_MAP[productId];
    if (!product) return;

    currentProductId = product.id;
    currentQty = 1;
    if (qtyDisplay) qtyDisplay.textContent = '1';

    if (detailName) detailName.textContent = product.name;
    if (detailDesc) detailDesc.textContent = product.description || '';
    if (detailPrice) detailPrice.textContent = '$' + product.price.toLocaleString('es-CO');

    const fallbackImages = data.fallbackImages || {};
    const imgSrc = product.image_url || fallbackImages[String(product.id)];
    if (imgSrc) {
      if (detailImg) {
        detailImg.src = imgSrc;
        detailImg.alt = product.name;
        detailImg.classList.remove('hidden');
      }
      if (detailImgPlaceholder) detailImgPlaceholder.classList.add('hidden');
    } else {
      if (detailImg) detailImg.classList.add('hidden');
      if (detailImgPlaceholder) {
        detailImgPlaceholder.textContent = product.name.charAt(0);
        detailImgPlaceholder.classList.remove('hidden');
      }
    }

    if (addBtn) addBtn.setAttribute('data-product-id', String(product.id));

    const soldOut = !!product.is_sold_out;

    // Agotado: se muestra el aviso, se ocultan cantidad y variantes,
    // y el botón queda desactivado con texto claro (sin jerga).
    if (detailSoldOut) {
      detailSoldOut.textContent = soldOut
        ? `Agotado hoy. ${product.name} no se puede pedir por ahora.`
        : '';
      detailSoldOut.classList.toggle('hidden', !soldOut);
    }
    if (detailQtySection) detailQtySection.style.display = soldOut ? 'none' : '';
    if (detailName) detailName.classList.toggle('line-through', soldOut);
    if (detailName) detailName.classList.toggle('text-ink-muted', soldOut);
    if (detailPrice) detailPrice.classList.toggle('line-through', soldOut);
    if (detailPrice) detailPrice.classList.toggle('text-ink-muted', soldOut);
    if (detailPrice) detailPrice.classList.toggle('text-price', !soldOut);
    if (addBtn) {
      addBtn.disabled = soldOut || !data.ordering;
      addBtn.textContent = soldOut
        ? 'Agotado hoy'
        : (data.ordering ? 'Agregar al pedido' : 'Pedidos desactivados');
      addBtn.classList.toggle('opacity-60', soldOut);
      addBtn.classList.toggle('cursor-not-allowed', soldOut);
    }

    if (detailModSection && modifiersList) {
      if (!soldOut && product.modifiers && product.modifiers.length > 0) {
        detailModSection.style.display = '';
        modifiersList.innerHTML = product.modifiers.map((mod) => `
          <label class="flex cursor-pointer items-center gap-3 rounded-xl border border-border-subtle bg-card-hover p-3 transition hover:bg-card">
            <input type="checkbox" value="${mod.id}" data-mod-name="${mod.name}" data-mod-price="${mod.extra_price}" class="h-4 w-4 rounded border-white/20 bg-card text-accent" />
            <span class="flex-1 text-sm text-ink">${mod.name}</span>
            ${mod.extra_price > 0 ? `<span class="text-xs text-ink-muted">+$${mod.extra_price.toLocaleString('es-CO')}</span>` : ''}
          </label>
        `).join('');
      } else {
        detailModSection.style.display = 'none';
        modifiersList.innerHTML = '';
      }
    }

    detail.open(closeBtn);
    const cartSidebar = document.getElementById('cart-sidebar');
    if (cartSidebar) { cartSidebar.inert = true; cartSidebar.classList.add('translate-x-full'); }
    document.getElementById('cart-overlay')?.classList.add('hidden');
    document.body.style.overflow = 'hidden';
  }

  function closeDetail(): void {
    detail.close();
    document.body.style.overflow = '';
    currentProductId = null;
  }

  // Apertura del detalle desde cards (delegación) y botones +
  document.addEventListener('click', (e) => {
    const target = e.target as HTMLElement;
    // Los controles del panel de detalle tienen sus propios listeners.
    // Sin este guard, #add-to-cart (que lleva data-product-id) reabría
    // el panel justo después de que su handler lo cierre.
    if (target.closest('#product-detail')) return;
    const addEl = target.closest('[data-add-id]') as HTMLElement | null;
    if (addEl) {
      if (!data.ordering) return;
      e.stopPropagation();
      const id = parseInt(addEl.getAttribute('data-add-id') || '0', 10);
      openDetail(id);
      return;
    }
    const card = target.closest('[data-product-id]') as HTMLElement | null;
    if (!card) return;
    e.stopPropagation();
    const id = parseInt(card.getAttribute('data-product-id') || '0', 10);
    openDetail(id);
  });

  document.addEventListener('open-product', ((e: CustomEvent) => {
    openDetail(e.detail.productId);
  }) as EventListener);

  if (closeBtn) closeBtn.addEventListener('click', closeDetail);

  if (qtyMinus) qtyMinus.addEventListener('click', () => {
    if (currentQty > 1) {
      currentQty--;
      if (qtyDisplay) qtyDisplay.textContent = String(currentQty);
    }
  });
  if (qtyPlus) qtyPlus.addEventListener('click', () => {
    if (currentQty < 99) {
      currentQty++;
      if (qtyDisplay) qtyDisplay.textContent = String(currentQty);
    }
  });

  if (addBtn) addBtn.addEventListener('click', () => {
    if (!data.ordering) return;
    const pid = parseInt(addBtn.getAttribute('data-product-id') || '0', 10);
    if (!pid) return;

    const product = PRODUCTS_MAP[pid];
    if (!product) return;
    if (product.is_sold_out) return; // Agotado: no se puede agregar.

    const modifierCheckboxes = modifiersList ? modifiersList.querySelectorAll('input[type="checkbox"]:checked') : [];
    const selectedModifiers = Array.from(modifierCheckboxes).map((cb) => {
      const val = parseInt((cb as HTMLInputElement).value, 10);
      const mod = (product.modifiers || []).find((m) => m.id === val);
      return mod || {
        id: val,
        name: cb.getAttribute('data-mod-name') || '',
        extra_price: parseInt(cb.getAttribute('data-mod-price') || '0', 10),
      };
    });

    const items = loadCart();
    const modifierIds = selectedModifiers.map((m) => m.id).sort();
    const existingIdx = items.findIndex((item: any) => {
      if (item.product.id !== product.id) return false;
      const itemModIds = (item.selectedModifiers || []).map((m: any) => m.id).sort();
      if (itemModIds.length !== modifierIds.length) return false;
      return modifierIds.every((id, i) => id === itemModIds[i]);
    });

    if (existingIdx >= 0) {
      items[existingIdx].quantity += currentQty;
    } else {
      items.push({ product, quantity: currentQty, selectedModifiers });
    }

    saveCart(items);
    showToast('Producto agregado al pedido', 'success');
    closeDetail();
    if (addBtn) {
      const originalText = addBtn.textContent;
      addBtn.classList.remove('btn-primary');
      addBtn.classList.add('bg-veg');
      addBtn.style.color = '#1F1809';
      addBtn.textContent = '✓ Agregado';
      window.setTimeout(() => {
        addBtn.classList.add('btn-primary');
        addBtn.classList.remove('bg-veg');
        addBtn.style.color = '';
        addBtn.textContent = originalText;
      }, 1500);
    }
  });

  // ── Filtro por categorías + búsqueda (sin scroll-spy) ──
  // Estado único: categoría activa ('all' = todas) + texto de búsqueda.
  // Las píldoras y los tiles comparten el mismo filtro, como el prototipo.
  const noResults = document.getElementById('no-results');
  const menuSections = Array.from(document.querySelectorAll<HTMLElement>('section[data-category-id]'));
  let activeFilter = 'all';
  let searchQuery = '';
  const normalizeSearch = (value: string): string => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('es').trim();

  function applyMenuFilter(): void {
    let totalVisible = 0;
    menuSections.forEach((section) => {
      const matchSection = activeFilter === 'all' || section.getAttribute('data-category-id') === activeFilter;
      let visibleCount = 0;
      section.querySelectorAll<HTMLElement>('[data-product-id]').forEach((card) => {
        const name = normalizeSearch((card.querySelector('h3') as HTMLElement)?.textContent || '');
        const desc = normalizeSearch((card.querySelector('p') as HTMLElement)?.textContent || '');
        const matchSearch = !searchQuery || name.includes(searchQuery) || desc.includes(searchQuery);
        const show = matchSection && matchSearch;
        card.style.display = show ? '' : 'none';
        if (show) visibleCount++;
      });
      section.style.display = visibleCount === 0 ? 'none' : '';
      totalVisible += visibleCount;
    });
    if (noResults) noResults.classList.toggle('hidden', totalVisible > 0);
  }

  function setFilter(filter: string): void {
    activeFilter = filter;
    document.querySelectorAll<HTMLElement>('[data-filter]').forEach((btn) => {
      btn.classList.toggle('nav-pill-active', btn.getAttribute('data-filter') === filter);
    });
    applyMenuFilter();
  }

  document.querySelectorAll<HTMLElement>('[data-filter]').forEach((btn) => {
    btn.addEventListener('click', () => setFilter(btn.getAttribute('data-filter') || 'all'));
  });
  document.querySelectorAll<HTMLElement>('[data-cat-tile]').forEach((tile) => {
    tile.addEventListener('click', () => {
      setFilter(tile.getAttribute('data-cat-tile') || 'all');
      document.getElementById('menu-list')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  const searchInputs = Array.from(document.querySelectorAll<HTMLInputElement>('.search-input'));
  searchInputs.forEach((input) => {
    input.addEventListener('input', (e) => {
      searchQuery = normalizeSearch((e.target as HTMLInputElement).value);
      applyMenuFilter();
    });
  });

  // Icono de búsqueda del header flotante: lleva al buscador del hero.
  document.getElementById('btn-search-focus')?.addEventListener('click', () => {
    const input = document.getElementById('menu-search') as HTMLInputElement | null;
    if (input) {
      input.scrollIntoView({ behavior: 'smooth', block: 'center' });
      window.setTimeout(() => input.focus({ preventScroll: true }), 350);
    }
  });

  // ── Deep link: #product-XXX ──
  const hash = window.location.hash;
  if (hash && hash.startsWith('#product-')) {
    const id = hash.split('-')[1];
    const card = document.querySelector(`[data-product-id="${id}"]`) as HTMLElement | null;
    if (card) {
      window.setTimeout(() => {
        card.scrollIntoView({ behavior: 'smooth', block: 'center' });
        card.style.borderColor = 'var(--brand)';
        card.style.boxShadow = '0 0 0 2px var(--brand)';
        window.setTimeout(() => {
          card.style.borderColor = '';
          card.style.boxShadow = '';
        }, 2500);
      }, 500);
    }
  }
}