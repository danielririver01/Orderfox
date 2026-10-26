/**
 * Dashboard Products - Expansión de categorías y paginación
 */

// ===== Vista: Cajones / Todos =====
const VIEW_MODE_KEY = 'velziaProductsView';
const VIEW_MODE_ACTIVE = 'bg-[#eebf4e]/10 text-[#eebf4e]';
const VIEW_MODE_INACTIVE = 'text-gray-400 hover:text-white hover:bg-white/5';

let currentViewMode = localStorage.getItem(VIEW_MODE_KEY) === 'all' ? 'all' : 'boxes';

function setActiveViewButton(mode) {
    const buttons = ['view-mode-boxes', 'view-mode-all'];
    buttons.forEach((id) => {
        const btn = document.getElementById(id);
        if (!btn) return;
        btn.classList.remove(...VIEW_MODE_ACTIVE.split(' '));
        btn.classList.remove(...VIEW_MODE_INACTIVE.split(' '));
        const isActive = (id === 'view-mode-boxes') === (mode === 'boxes');
        btn.classList.add(...(isActive ? VIEW_MODE_ACTIVE : VIEW_MODE_INACTIVE).split(' '));
    });
}

function applyViewMode(mode, searching) {
    const grid = document.getElementById('categoriesGrid');
    const allView = document.getElementById('allProductsView');
    const toggle = document.getElementById('viewModeToggle');
    if (!grid || !allView) return;
    if (toggle) toggle.classList.toggle('hidden', !!searching);
    if (searching) {
        grid.classList.add('hidden');
        allView.classList.add('hidden');
        return;
    }
    grid.classList.toggle('hidden', mode !== 'boxes');
    allView.classList.toggle('hidden', mode !== 'all');
    setActiveViewButton(mode);
}

function toggleCategory(element, categoryId) {
    const container = element.querySelector('.products-container');
    const expandIcon = element.querySelector('.expand-icon');

    if (!container) return; // Safety check

    const isExpanded = !container.classList.contains('hidden');

    if (isExpanded) {
        // Contraer
        container.classList.add('hidden');
        element.classList.remove('expanded');
        expandIcon.style.transform = 'rotate(0deg)';
    } else {
        // Expandir
        container.classList.remove('hidden');
        element.classList.add('expanded');
        expandIcon.style.transform = 'rotate(180deg)';
        initializePagination(element);
        element.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

function initializePagination(categoryElement) {
    const productsList = categoryElement.querySelector('.products-list');
    if (!productsList) return;

    const itemsPerPage = parseInt(productsList.dataset.itemsPerPage) || 6;
    const items = productsList.querySelectorAll('.pagination-item');
    const totalPages = Math.ceil(items.length / itemsPerPage);

    // Update pagination info
    const totalPagesSpan = categoryElement.querySelector('.total-pages');
    if (totalPagesSpan) totalPagesSpan.textContent = totalPages;

    // Show first page
    showPage(categoryElement, 1, itemsPerPage);

    // Setup button listeners
    const prevBtn = categoryElement.querySelector('.prev-page');
    const nextBtn = categoryElement.querySelector('.next-page');

    if (prevBtn) {
        prevBtn.onclick = () => {
            const currentPage = parseInt(categoryElement.querySelector('.current-page').textContent);
            if (currentPage > 1) {
                showPage(categoryElement, currentPage - 1, itemsPerPage);
            }
        };
    }

    if (nextBtn) {
        nextBtn.onclick = () => {
            const currentPage = parseInt(categoryElement.querySelector('.current-page').textContent);
            if (currentPage < totalPages) {
                showPage(categoryElement, currentPage + 1, itemsPerPage);
            }
        };
    }
}

function showPage(categoryElement, pageNum, itemsPerPage) {
    const productsList = categoryElement.querySelector('.products-list');
    if (!productsList) return;

    const items = productsList.querySelectorAll('.pagination-item');
    const totalPages = Math.ceil(items.length / itemsPerPage);

    if (pageNum < 1 || pageNum > totalPages) return;

    const startIndex = (pageNum - 1) * itemsPerPage;
    const endIndex = startIndex + itemsPerPage;

    items.forEach((item, index) => {
        item.style.display = (index >= startIndex && index < endIndex) ? 'flex' : 'none';
    });

    // Update UI
    const currentPageSpan = categoryElement.querySelector('.current-page');
    const prevBtn = categoryElement.querySelector('.prev-page');
    const nextBtn = categoryElement.querySelector('.next-page');

    if (currentPageSpan) currentPageSpan.textContent = pageNum;
    if (prevBtn) prevBtn.disabled = pageNum === 1;
    if (nextBtn) nextBtn.disabled = pageNum === totalPages;
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    // All products start hidden until expanded

    // Modo de vista inicial (Cajones / Todos)
    applyViewMode(currentViewMode, false);

    // Listeners de cambio de vista
    const boxesBtn = document.getElementById('view-mode-boxes');
    const allBtn = document.getElementById('view-mode-all');
    if (boxesBtn) boxesBtn.addEventListener('click', () => {
        currentViewMode = 'boxes';
        localStorage.setItem(VIEW_MODE_KEY, currentViewMode);
        applyViewMode(currentViewMode, false);
    });
    if (allBtn) allBtn.addEventListener('click', () => {
        currentViewMode = 'all';
        localStorage.setItem(VIEW_MODE_KEY, currentViewMode);
        applyViewMode(currentViewMode, false);
    });

    // Búsqueda de productos en tiempo real
    const searchInput = document.getElementById('searchProducts');
    const searchResults = document.getElementById('searchResults');
    const productItems = document.querySelectorAll('.product-result-item');

    if (searchInput && searchResults && productItems.length > 0) {
        searchInput.addEventListener('input', (e) => {
            const searchTerm = e.target.value.toLowerCase().trim();

            if (searchTerm === '') {
                // Si está vacío, restaurar la vista activa
                searchResults.classList.add('hidden');
                applyViewMode(currentViewMode, false);
            } else {
                // Mostrar resultados y ocultar vistas
                searchResults.classList.remove('hidden');
                applyViewMode(currentViewMode, true);

                // Filtrar productos
                productItems.forEach(item => {
                    const productName = item.querySelector('h3').textContent.toLowerCase();
                    const productDesc = item.querySelector('p') ? item.querySelector('p').textContent.toLowerCase() : '';

                    if (productName.includes(searchTerm) || productDesc.includes(searchTerm)) {
                        item.style.display = 'flex';
                    } else {
                        item.style.display = 'none';
                    }
                });

                // Mostrar mensaje si no hay resultados
                const visibleItems = Array.from(productItems).filter(item => item.style.display !== 'none');
                let emptyMessage = document.getElementById('no-products-message');

                if (visibleItems.length === 0) {
                    if (!emptyMessage) {
                        emptyMessage = document.createElement('div');
                        emptyMessage.id = 'no-products-message';
                        emptyMessage.className = 'text-center py-12 bg-[#1d1913] rounded-[18px] border border-dashed border-white/[0.12]';
                        emptyMessage.innerHTML = '<span class="material-symbols-outlined text-gray-600 text-[44px] mb-3">search_off</span><p class="text-sm text-gray-400 font-bold">No hay productos que coincidan</p>';
                        searchResults.appendChild(emptyMessage);
                    }
                } else if (emptyMessage) {
                    emptyMessage.remove();
                }
            }
        });
    }
});

