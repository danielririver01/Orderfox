/**
 * Products Management - Velzia
 */

// Toggle Product Status
// El chip se busca por data-attribute, no por id: la misma fila se renderiza
// dos veces (búsqueda + vista "Todos") y con getElementById solo se
// actualizaba la copia que está oculta.
async function toggleProduct(id, newState, url = null) {
    const badges = document.querySelectorAll(`[data-product-status="${id}"]`);
    const toggles = document.querySelectorAll(`input[data-product-id="${id}"]`);
    const endpoint = url || `/products/${id}/status`;

    // Actualización inmediata (Optimista) en TODAS las copias del chip
    const apply = (active) => {
        badges.forEach((badge) => {
            badge.className = active ? 'vz-chip vz-chip--on' : 'vz-chip vz-chip--off';
            const text = badge.querySelector('[data-product-status-text]');
            if (text) text.textContent = active ? 'Activo' : 'Inactivo';
        });
        toggles.forEach(t => t.checked = active);
    };

    apply(newState);

    try {
        const response = await fetch(endpoint, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ is_active: newState })
        });
        
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || 'Error al actualizar');
        }

    } catch (error) {
        apply(!newState); // revertir UI

        if (window.showToast) {
            window.showToast(error.message || 'Error de conexión. Intenta de nuevo.', 'error');
        }
    }
}


// Toggle "Agotado" (hoy no hay) — no saca el producto del menú,
// los clientes lo ven tachado. El chip ámbar dice el ESTADO; el botón
// (gris) dice la ACCIÓN: "Se acabó" o "Ya hay".
async function toggleSoldOut(id, btn) {
    const willBeSoldOut = btn.getAttribute('data-sold-out') !== 'true';

    const apply = (soldOut) => {
        document.querySelectorAll(`.sold-out-btn[data-pid="${id}"]`).forEach((b) => {
            b.setAttribute('data-sold-out', soldOut ? 'true' : 'false');
            const label = b.querySelector('.sold-out-label');
            const icon = b.querySelector('.sold-out-icon');
            if (label) label.textContent = soldOut ? 'Ya hay' : 'Se acabó';
            if (icon) icon.textContent = soldOut ? 'check_circle' : 'no_meals';
            b.title = soldOut
                ? 'Volvió a haber: tus clientes podrán pedirlo otra vez'
                : 'Hoy no hay: tus clientes lo verán tachado en el menú';
        });
        document.querySelectorAll(`[data-sold-out-chip="${id}"]`).forEach((c) => {
            c.classList.toggle('hidden', !soldOut);
        });
    };

    apply(willBeSoldOut);

    try {
        const response = await fetch(`/products/${id}/sold-out`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ is_sold_out: willBeSoldOut })
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.message || data.error || 'Error al actualizar');
        }
        if (window.showToast) {
            window.showToast(willBeSoldOut
                ? 'Listo: tus clientes lo verán como agotado.'
                : 'Listo: ya se puede pedir otra vez.', 'success');
        }
    } catch (error) {
        apply(!willBeSoldOut); // revertir
        if (window.showToast) {
            window.showToast(error.message || 'No se pudo cambiar. Revisa tu conexión e intenta de nuevo.', 'error');
        }
    }
}


// Close Delete Modal
function closeDeleteModal() {
    const modal = document.getElementById('deleteModal');
    if (modal) {
        modal.classList.add('hidden');
        document.body.style.overflow = 'auto';
    }
}

/* showToast — defined in toast.js */

// Live Search Functionality
document.addEventListener('DOMContentLoaded', () => {
    const searchInput = document.getElementById('search-input');
    const productCards = document.querySelectorAll('.product-card');
    const noResults = document.getElementById('no-results');
    const messages = document.querySelectorAll('.flash-message');

    // PAGINATION LOGIC
    initializeCategoryPagination();

    // 1. Live Search
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const term = e.target.value.toLowerCase().trim();
            let visibleCount = 0;

            // Hide pagination and show all products when searching
            document.querySelectorAll('.category-group').forEach(group => {
                const groupProducts = group.querySelectorAll('.pagination-item');
                let groupVisibleCount = 0;

                groupProducts.forEach(card => {
                    const name = card.dataset.name?.toLowerCase() || "";
                    const description = card.dataset.description?.toLowerCase() || "";

                    if (name.includes(term) || description.includes(term)) {
                        card.style.display = 'block';
                        groupVisibleCount++;
                        visibleCount++;
                    } else {
                        card.style.display = 'none';
                    }
                });

                // Show/hide pagination based on search
                const paginationControls = group.querySelector('.pagination-controls');
                if (term === '') {
                    // Reset pagination when search is cleared
                    resetCategoryPagination(group);
                    paginationControls.style.display = 'flex';
                } else {
                    paginationControls.style.display = 'none';
                }
            });

            if (noResults) {
                noResults.classList.toggle('hidden', visibleCount > 0 || term === '');
            }
        });
    }

    // 2. Auto-hide flash messages
    messages.forEach(msg => {
        setTimeout(() => {
            msg.style.opacity = '0';
            msg.style.transition = 'opacity 0.5s ease';
            setTimeout(() => msg.remove(), 500);
        }, 5000);
    });

    // 3. Escape key to close modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeDeleteModal();
        }
    });
});

// ===== PAGINATION FUNCTIONS =====
function initializeCategoryPagination() {
    document.querySelectorAll('.category-group').forEach(group => {
        const grid = group.querySelector('.category-products-grid');
        const itemsPerPage = parseInt(grid.dataset.itemsPerPage) || 6;
        const items = grid.querySelectorAll('.pagination-item');
        const totalPages = Math.ceil(items.length / itemsPerPage);

        // Update UI with total pages
        group.querySelector('.total-pages').textContent = totalPages;

        // Hide items beyond first page
        items.forEach((item, index) => {
            item.style.display = index < itemsPerPage ? 'block' : 'none';
        });

        // Setup pagination buttons
        const prevBtn = group.querySelector('.prev-page');
        const nextBtn = group.querySelector('.next-page');
        const currentPageSpan = group.querySelector('.current-page');

        prevBtn.addEventListener('click', () => {
            const currentPage = parseInt(currentPageSpan.textContent);
            if (currentPage > 1) {
                goToPage(group, currentPage - 1, itemsPerPage);
            }
        });

        nextBtn.addEventListener('click', () => {
            const currentPage = parseInt(currentPageSpan.textContent);
            if (currentPage < totalPages) {
                goToPage(group, currentPage + 1, itemsPerPage);
            }
        });

        // Update product count in category title
        updateProductCount(group, items.length);
    });
}

function goToPage(group, pageNum, itemsPerPage) {
    const grid = group.querySelector('.category-products-grid');
    const items = grid.querySelectorAll('.pagination-item');
    const totalPages = Math.ceil(items.length / itemsPerPage);

    if (pageNum < 1 || pageNum > totalPages) return;

    const startIndex = (pageNum - 1) * itemsPerPage;
    const endIndex = startIndex + itemsPerPage;

    items.forEach((item, index) => {
        item.style.display = (index >= startIndex && index < endIndex) ? 'block' : 'none';
    });

    // Update UI
    const currentPageSpan = group.querySelector('.current-page');
    currentPageSpan.textContent = pageNum;

    const prevBtn = group.querySelector('.prev-page');
    const nextBtn = group.querySelector('.next-page');

    prevBtn.disabled = pageNum === 1;
    nextBtn.disabled = pageNum === totalPages;

    // Scroll to category
    group.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function resetCategoryPagination(group) {
    const grid = group.querySelector('.category-products-grid');
    const itemsPerPage = parseInt(grid.dataset.itemsPerPage) || 6;
    const items = grid.querySelectorAll('.pagination-item');

    items.forEach((item, index) => {
        item.style.display = index < itemsPerPage ? 'block' : 'none';
    });

    group.querySelector('.current-page').textContent = '1';
    group.querySelector('.prev-page').disabled = true;
    group.querySelector('.next-page').disabled = items.length <= itemsPerPage;
}

function updateProductCount(group, count) {
    const countSpan = group.querySelector('.product-count');
    if (countSpan) {
        countSpan.textContent = count;
    }
}

// 1-Click Swap for AutoPhoto
async function swapProductPhoto(productId, event) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    // Un producto puede estar en la vista de búsqueda y en la lista a la vez.
    const btns = document.querySelectorAll(`[data-swap-btn="${productId}"]`);
    const imgs = document.querySelectorAll(`[data-product-img="${productId}"]`);
    const btn = (event && event.currentTarget) || btns[0];
    if (!btn) return;

    const originalContent = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="material-symbols-outlined text-[13px]">hourglass_top</span>';

    try {
        const response = await fetch(`/products/${productId}/swap-photo`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
            },
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            // Si no hay pool, mostrar info en vez de error
            if (data.error && data.error.includes('No hay mas opciones')) {
                if (window.showToast) {
                    window.showToast('Esta foto fue asignada automáticamente. No hay alternativas en el pool.', 'info');
                }
                btn.innerHTML = originalContent;
                btn.disabled = false;
                return;
            }
            throw new Error(data.error || data.message || 'Error al cambiar la foto');
        }

        if (data.image_url) {
            imgs.forEach((img) => { img.src = data.image_url; });
        }

        if (data.pool_remaining === 0) {
            btns.forEach((b) => b.remove());
        } else {
            btn.innerHTML = originalContent;
            btn.disabled = false;
        }

        if (window.showToast) {
            window.showToast('Foto actualizada', 'success');
        }
    } catch (error) {
        btn.disabled = false;
        btn.innerHTML = originalContent;
        if (window.showToast) {
            window.showToast(error.message || 'No se pudo cambiar la foto', 'error');
        }
    }
}