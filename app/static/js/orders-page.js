/**
 * orders-page.js — Funciones de la página de pedidos (sort, sonido, pending).
 * Variable LAST_ORDER_ID se inyecta desde un data-attr en el DOM.
 */
(function () {
  'use strict';

  var el = document.getElementById('orders-data');
  var LAST_ORDER_ID = el ? parseInt(el.dataset.lastOrderId || '0', 10) : 0;

  window.toggleSort = function () {
    var currentSort = localStorage.getItem('orders_sort_order') || 'asc';
    var newSort = currentSort === 'asc' ? 'desc' : 'asc';
    localStorage.setItem('orders_sort_order', newSort);

    var url = new URL(window.location);
    url.searchParams.set('sort', newSort);
    window.location.href = url.href;
  };

  window.updateSortIcon = function () {
    var url = new URL(window.location);
    var sort = url.searchParams.get('sort') || localStorage.getItem('orders_sort_order') || 'asc';
    var icon = document.getElementById('sort-icon');
    var btn = document.getElementById('sort-toggle-btn');

    if (icon) {
      icon.textContent = sort === 'asc' ? 'arrow_upward' : 'arrow_downward';
    }

    // El botón dice qué orden está aplicado ("Más antiguos" / "Más recientes")
    var label = document.getElementById('sort-label');
    if (label) {
      label.textContent = sort === 'desc' ? 'M\u00E1s recientes' : 'M\u00E1s antiguos';
    }

    if (btn && sort === 'desc') {
      btn.classList.add('bg-blue-100', 'dark:bg-blue-500/10', 'text-blue-500');
    }
  };

  window.showAllPending = function () {
    document.querySelectorAll('.pending-order-item').forEach(function (el) { el.classList.remove('hidden'); });
    var loadMore = document.getElementById('load-more-pending');
    if (loadMore) loadMore.classList.add('hidden');
  };

  // ── Paginación del Order Book (estilo Veylix: "1-15 de 42") ──────────────
  // Client-side: el fragmento trae todas las filas y aqui se ocultan las que
  // no corresponden a la página visible. El estado vive en window para que
  // sobreviva al refresh AJAX del fragmento.
  var ORDERS_PAGE_SIZE = 15;
  window.ordersPage = 1;
  window.ordersSearchTerm = '';

  function ordersAllRows() {
    return Array.prototype.slice.call(document.querySelectorAll('#orders-book tbody tr[data-search]'));
  }

  function ordersRenderPagination(visibleCount) {
    var footer = document.getElementById('orders-pagination');
    if (!footer) return;
    var totalPages = Math.max(1, Math.ceil(visibleCount / ORDERS_PAGE_SIZE));
    if (window.ordersPage > totalPages) window.ordersPage = totalPages;

    var start = visibleCount === 0 ? 0 : (window.ordersPage - 1) * ORDERS_PAGE_SIZE + 1;
    var end = Math.min(window.ordersPage * ORDERS_PAGE_SIZE, visibleCount);

    var info = document.getElementById('orders-pagination-info');
    var page = document.getElementById('orders-pagination-page');
    var prev = document.getElementById('orders-pagination-prev');
    var next = document.getElementById('orders-pagination-next');

    if (visibleCount <= ORDERS_PAGE_SIZE) {
      footer.classList.add('hidden');
      return;
    }
    footer.classList.remove('hidden');
    if (info) info.textContent = start + '\u2013' + end + ' de ' + visibleCount + ' pedidos';
    if (page) page.textContent = window.ordersPage + ' / ' + totalPages;
    if (prev) prev.disabled = window.ordersPage <= 1;
    if (next) next.disabled = window.ordersPage >= totalPages;
  }

  // Aplica búsqueda + paginación sobre las filas del Order Book.
  window.applyOrdersView = function () {
    var rows = ordersAllRows();
    var matching = [];
    var term = window.ordersSearchTerm;

    rows.forEach(function (row) {
      var hit = !term || row.dataset.search.indexOf(term) !== -1;
      if (hit) matching.push(row);
      else row.classList.add('hidden');
    });

    var totalPages = Math.max(1, Math.ceil(matching.length / ORDERS_PAGE_SIZE));
    if (window.ordersPage > totalPages) window.ordersPage = totalPages;

    var startIdx = (window.ordersPage - 1) * ORDERS_PAGE_SIZE;
    var endIdx = startIdx + ORDERS_PAGE_SIZE;

    matching.forEach(function (row, i) {
      row.classList.toggle('hidden', i < startIdx || i >= endIdx);
    });

    ordersRenderPagination(matching.length);
  };

  window.ordersGotoPage = function (p) {
    if (p < 1) return;
    window.ordersPage = p;
    window.applyOrdersView();
  };

  // Buscador del Order Book: filtra las filas de la tabla por #pedido o cliente.
  window.filterOrdersTable = function (q) {
    window.ordersSearchTerm = (q || '').trim().toLowerCase();
    window.ordersPage = 1; // búsqueda nueva → vuelve a la primera página
    window.applyOrdersView();
  };

  document.addEventListener('DOMContentLoaded', function () {
    if (typeof window.updateSortIcon === 'function') window.updateSortIcon();
    window.applyOrdersView();

    var url = new URL(window.location);
    var savedSort = localStorage.getItem('orders_sort_order');
    if (!url.searchParams.has('sort') && savedSort) {
      url.searchParams.set('sort', savedSort);
      window.location.replace(url.href);
    }
  });
})();
