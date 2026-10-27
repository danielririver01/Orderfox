// UI Optimista para Toggle
async function toggleCategory(id, newState, url = null) {
    const badge = document.getElementById(`status-badge-${id}`);
    const text = document.getElementById(`status-text-${id}`);
    const toggles = document.querySelectorAll(`input[data-category-id="${id}"]`);
    const endpoint = url || `/categories/${id}/status`;

    let oldClasses, oldText;
    if (badge) {
        oldClasses = badge.className;
        oldText = text ? text.textContent : '';

        // Los colores del chip viven en CSS (.vz-chip--on / --off): aquí solo
        // se intercambia la variante, no una lista de utilidades de Tailwind.
        badge.className = newState ? 'vz-chip vz-chip--on' : 'vz-chip vz-chip--off';
        if (text) text.textContent = newState ? 'Activa' : 'Inactiva';
    }

    toggles.forEach(t => t.checked = newState);

    try {
        const response = await fetch(endpoint, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: JSON.stringify({ is_active: newState })
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Error al actualizar');

        // Mantiene los KPIs (Activas / Inactivas) sincronizados con la lista.
        if (typeof updateCategoryCount === 'function') updateCategoryCount();

    } catch (error) {
        if (badge) {
            badge.className = oldClasses;
            if (text) text.textContent = oldText;
        }

        toggles.forEach(t => t.checked = !newState);
        
        if (window.showToast) {
            window.showToast(error.message || 'Error de conexión. Intenta de nuevo.', 'error');
        }
    }
}

// Search and UI Functionality
document.addEventListener('DOMContentLoaded', () => {
    const searchInput = document.getElementById('search-input');
    const categoryCards = document.querySelectorAll('.category-card');
    const noResults = document.getElementById('no-results');
    const messages = document.querySelectorAll('.flash-message');

    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const term = e.target.value.toLowerCase().trim();
            let visibleCount = 0;

            categoryCards.forEach(card => {
                const name = card.dataset.name || "";
                
                if (name.includes(term)) {
                    card.style.display = 'flex';
                    visibleCount++;
                } else {
                    card.style.display = 'none';
                }
            });

            if (noResults) {
                noResults.classList.toggle('hidden', visibleCount > 0 || term === '');
            }
        });
    }

    messages.forEach(msg => {
        setTimeout(() => {
            msg.style.opacity = '0';
            msg.style.transition = 'opacity 0.5s ease';
            setTimeout(() => msg.remove(), 500);
        }, 5000);
    });
});
