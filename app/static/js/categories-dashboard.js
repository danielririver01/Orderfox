/**
 * Categories Dashboard - Panel de formulario (Desktop/Tablet)
 * Patrón: products.html + modifiers-modal.js
 */

let editingCategoryId = null;
// true cuando el usuario pulsó "Quitar" en la foto: al guardar se manda
// delete_image=true para que el backend borre la imagen de la categoría.
let pendingImageClear = false;

/** Pinta la vista previa de la foto (data URL o URL de la categoría). */
function setImagePreview(url) {
    const box = document.getElementById('form-image-preview');
    const clearBtn = document.getElementById('form-image-clear');
    if (!box) return;

    if (url) {
        box.innerHTML = `<img src="${url}" alt="" class="w-full h-full object-cover">`;
        box.classList.remove('border-dashed');
        if (clearBtn) clearBtn.classList.remove('hidden');
    } else {
        box.innerHTML = '<span class="material-symbols-outlined text-gray-600 text-[22px]" aria-hidden="true">image</span>';
        box.classList.add('border-dashed');
        if (clearBtn) clearBtn.classList.add('hidden');
    }
}

function openCategoryForm(categoryId = null) {
    const grid = document.getElementById('categories-grid');
    const panelWrapper = document.getElementById('category-form-panel-wrapper');

    // Expandir grid a 2 columnas
    if (grid) {
        grid.classList.remove('md:grid-cols-1');
        grid.classList.add('md:grid-cols-[1fr_380px]');
    }
    // Mostrar panel derecho
    if (panelWrapper) {
        panelWrapper.classList.remove('hidden');
        panelWrapper.classList.add('md:block');
    }

    // Ocultar FAB de escritorio
    const addBtn = document.getElementById('desktop-add-category-btn');
    if (addBtn) {
        addBtn.classList.add('hidden');
        addBtn.classList.remove('md:flex');
    }

    // Bloquear scroll del body en desktop para que no se mueva la lista de atrás
    document.body.style.overflow = 'hidden';

    // Enfocar el panel para que las flechas del teclado funcionen
    setTimeout(() => {
        const scrollArea = document.getElementById('form-scroll-area');
        if (scrollArea) scrollArea.focus();
    }, 50);

    resetForm();

    if (categoryId) {
        editingCategoryId = categoryId;
        document.getElementById('form-subtitle').textContent = 'Editando';
        document.getElementById('form-title').textContent = 'Editar Categoría';
        document.getElementById('form-delete-btn').classList.remove('hidden');
        loadCategoryData(categoryId);
    } else {
        editingCategoryId = null;
        document.getElementById('form-subtitle').textContent = 'Nueva Categoría';
        document.getElementById('form-title').textContent = 'Crear Categoría';
        document.getElementById('form-delete-btn').classList.add('hidden');
    }

    setTimeout(() => {
        document.getElementById('form-name').focus();
    }, 100);
}

function closeCategoryForm() {
    const grid = document.getElementById('categories-grid');
    const panelWrapper = document.getElementById('category-form-panel-wrapper');

    // Ocultar panel
    if (panelWrapper) {
        panelWrapper.classList.add('hidden');
        panelWrapper.classList.remove('md:block');
    }

    // Mostrar FAB de escritorio
    const addBtn = document.getElementById('desktop-add-category-btn');
    if (addBtn) {
        addBtn.classList.remove('hidden');
        addBtn.classList.add('md:flex');
    }
    
    // Volver a 1 columna
    if (grid) {
        grid.classList.remove('md:grid-cols-[1fr_380px]');
        grid.classList.add('md:grid-cols-1');
    }

    // Restaurar scroll del body
    document.body.style.overflow = '';

    resetForm();
    editingCategoryId = null;
}

function resetForm() {
    document.getElementById('form-category-id').value = '';
    document.getElementById('form-name').value = '';
    document.getElementById('form-description').value = '';
    document.getElementById('form-is-active').checked = true;
    document.getElementById('form-name-error').classList.add('hidden');
    document.getElementById('form-name-error').textContent = '';

    const imageInput = document.getElementById('form-image');
    if (imageInput) imageInput.value = '';
    pendingImageClear = false;
    setImagePreview(null);

    const saveBtn = document.getElementById('form-save-btn');
    saveBtn.disabled = false;
    saveBtn.innerHTML = 'Guardar';
}

async function loadCategoryData(id) {
    const saveBtn = document.getElementById('form-save-btn');
    saveBtn.disabled = true;
    saveBtn.innerHTML = '<div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mx-auto"></div>';

    try {
        const res = await fetch(`/api/categories/${id}`, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        const data = await res.json();

        if (!data.success) throw new Error(data.error);

        const cat = data.data;
        document.getElementById('form-category-id').value = cat.id;
        document.getElementById('form-name').value = cat.name;
        document.getElementById('form-description').value = cat.description || '';
        document.getElementById('form-is-active').checked = cat.is_active;
        pendingImageClear = false;
        setImagePreview(cat.image_url ? getFullImageUrl(cat.image_url) : null);
    } catch (err) {
        showToast(err.message || 'Error al cargar categoría', 'error');
    } finally {
        saveBtn.disabled = false;
        saveBtn.innerHTML = 'Guardar';
    }
}

async function saveCategory(e) {
    if (e) e.preventDefault();

    const name = document.getElementById('form-name').value.trim();
    const description = document.getElementById('form-description').value.trim();
    const isActive = document.getElementById('form-is-active').checked;
    const errorEl = document.getElementById('form-name-error');
    const saveBtn = document.getElementById('form-save-btn');

    errorEl.classList.add('hidden');

    if (!name) {
        errorEl.textContent = 'El nombre es obligatorio';
        errorEl.classList.remove('hidden');
        document.getElementById('form-name').focus();
        return;
    }

    saveBtn.disabled = true;
    saveBtn.innerHTML = '<div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mx-auto"></div>';

    try {
        const formData = new FormData();
        formData.append('name', name);
        formData.append('description', description);
        formData.append('is_active', isActive);
        formData.append('csrf_token', csrfToken);

        // La foto viaja en el mismo multipart: 'image' para subir/reemplazar,
        // 'delete_image' cuando se pulsó "Quitar" en una categoría existente.
        const imageInput = document.getElementById('form-image');
        if (imageInput && imageInput.files && imageInput.files[0]) {
            formData.append('image', imageInput.files[0]);
        } else if (pendingImageClear) {
            formData.append('delete_image', 'true');
        }

        let res;
        if (editingCategoryId) {
            res = await fetch(`/api/categories/${editingCategoryId}`, {
                method: 'PUT',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                body: formData
            });
        } else {
            res = await fetch('/api/categories', {
                method: 'POST',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                body: formData
            });
        }

        const data = await res.json();
        if (!data.success) throw new Error(data.error);

        if (editingCategoryId) {
            updateCategoryInList(data.data);
            showToast('Categoría actualizada', 'success');
        } else {
            addCategoryToList(data.data);
            showToast('Categoría creada', 'success');
        }

        resetForm();
        editingCategoryId = null;
        document.getElementById('form-subtitle').textContent = 'Nueva Categoría';
        document.getElementById('form-title').textContent = 'Crear Categoría';
        document.getElementById('form-delete-btn').classList.add('hidden');

        updateCategoryCount();

    } catch (err) {
        showToast(err.message || 'Error al guardar', 'error');
    } finally {
        saveBtn.disabled = false;
        saveBtn.innerHTML = 'Guardar';
    }
}

function addCategoryToList(cat) {
    const list = document.getElementById('categories-list');
    const emptyState = list.querySelector('.text-center');
    if (emptyState) emptyState.remove();

    const imageUrl = cat.image_url ? getFullImageUrl(cat.image_url) : null;
    const initial = cat.name ? cat.name[0].toUpperCase() : '?';

    // Mismo markup que el template (categories.html) para que una categoría
    // recién creada se vea idéntica a las que renderiza Jinja.
    const html = `
    <div class="category-card flex items-center gap-3 md:gap-4 p-3.5 md:p-4 bg-[#1d1913] rounded-[18px] border border-white/[0.06] shadow-lg shadow-black/10 hover:border-white/[0.12] transition-all min-w-0 overflow-hidden"
        data-category-id="${cat.id}" data-name="${cat.name.toLowerCase()}">
        <div class="w-12 h-12 rounded-xl bg-[#14110c] border border-white/[0.06] overflow-hidden flex-shrink-0">
            ${imageUrl
                ? `<img src="${imageUrl}" alt="" class="w-full h-full object-cover">`
                : `<div class="w-full h-full flex items-center justify-center font-black text-lg uppercase" style="background: rgba(238,191,78,0.12); color: #eebf4e;">${initial}</div>`
            }
        </div>
        <div class="flex-1 min-w-0">
            <h3 class="category-name font-black text-white tracking-tight text-base truncate">${escapeHtml(cat.name)}</h3>
            <div class="flex items-center gap-2 mt-1 flex-wrap">
                <span id="status-badge-${cat.id}" class="vz-chip ${cat.is_active ? 'vz-chip--on' : 'vz-chip--off'}">
                    <span id="status-dot-${cat.id}" class="vz-chip__dot" aria-hidden="true"></span>
                    <span id="status-text-${cat.id}">${cat.is_active ? 'Activa' : 'Inactiva'}</span>
                </span>
            </div>
            ${cat.description ? `<p class="text-xs text-gray-500 font-medium line-clamp-1 italic mt-1">"${escapeHtml(cat.description)}"</p>` : ''}
        </div>
        <div class="flex items-center gap-1 flex-shrink-0">
            <label class="relative inline-flex items-center cursor-pointer mr-1 md:mr-2" title="Mostrar u ocultar en el menú">
                <input type="checkbox" data-category-id="${cat.id}" class="sr-only peer" ${cat.is_active ? 'checked' : ''} aria-label="Mostrar u ocultar en el menú"
                    onchange="toggleCategory(${cat.id}, this.checked, '/categories/${cat.id}/status')">
                <div class="relative w-11 h-6 rounded-full bg-[#14110c] border border-white/[0.08] transition-colors peer-checked:bg-[#3ecf8e] peer-checked:border-[#3ecf8e] after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:h-[18px] after:w-[18px] after:rounded-full after:bg-[#efe9dc] after:transition-all peer-checked:after:translate-x-5"></div>
            </label>
            <button onclick="openCategoryForm(${cat.id})"
                class="hidden md:flex w-10 h-10 items-center justify-center text-gray-400 hover:text-[#eebf4e] hover:bg-[#eebf4e]/10 border border-white/[0.06] hover:border-[#eebf4e]/40 rounded-xl transition-all active:scale-90"
                aria-label="Editar categoría" title="Editar categoría">
                <span class="material-symbols-outlined text-[20px]">edit</span>
            </button>
            <a href="/categories/${cat.id}/edit"
                class="md:hidden w-10 h-10 flex items-center justify-center text-gray-400 hover:text-[#eebf4e] hover:bg-[#eebf4e]/10 border border-white/[0.06] hover:border-[#eebf4e]/40 rounded-xl transition-all active:scale-90"
                aria-label="Editar categoría" title="Editar categoría">
                <span class="material-symbols-outlined text-[20px]">edit</span>
            </a>
            <form action="/categories/${cat.id}/delete" method="POST" class="hidden" id="delete-form-${cat.id}">
                <input type="hidden" name="csrf_token" value="${csrfToken}">
            </form>
            <button onclick="deleteCategory(${cat.id}, '${escapeHtml(cat.name)}', '/categories/${cat.id}/delete')"
                class="w-10 h-10 flex items-center justify-center text-gray-500 hover:text-[#e8785a] hover:bg-[#e8785a]/10 border border-white/[0.06] hover:border-[#e8785a]/40 rounded-xl transition-all active:scale-90"
                aria-label="Eliminar categoría" title="Eliminar categoría">
                <span class="material-symbols-outlined text-[20px]">delete</span>
            </button>
        </div>
    </div>`;

    list.insertAdjacentHTML('beforeend', html);
}

function updateCategoryInList(cat) {
    const card = document.querySelector(`.category-card[data-category-id="${cat.id}"]`);
    if (!card) return;

    const imageUrl = cat.image_url ? getFullImageUrl(cat.image_url) : null;
    const initial = cat.name ? cat.name[0].toUpperCase() : '?';

    card.dataset.name = cat.name.toLowerCase();

    const thumb = card.querySelector('.w-12.h-12');
    if (thumb) {
        thumb.innerHTML = imageUrl
            ? `<img src="${imageUrl}" alt="" class="w-full h-full object-cover">`
            : `<div class="w-full h-full flex items-center justify-center font-black text-lg uppercase" style="background: rgba(238,191,78,0.12); color: #eebf4e;">${initial}</div>`;
    }

    const nameEl = card.querySelector('.category-name');
    if (nameEl) nameEl.textContent = cat.name;

    const badge = document.getElementById(`status-badge-${cat.id}`);
    const text = document.getElementById(`status-text-${cat.id}`);
    if (badge) {
        badge.className = cat.is_active ? 'vz-chip vz-chip--on' : 'vz-chip vz-chip--off';
    }
    if (text) text.textContent = cat.is_active ? 'Activa' : 'Inactiva';

    const toggles = card.querySelectorAll(`input[data-category-id="${cat.id}"]`);
    toggles.forEach(t => t.checked = cat.is_active);
}

function removeCategoryFromList(id) {
    const card = document.querySelector(`.category-card[data-category-id="${id}"]`);
    if (card) {
        card.style.opacity = '0';
        card.style.transform = 'translateX(20px)';
        card.style.transition = 'all 0.3s ease';
        setTimeout(() => {
            card.remove();
            updateCategoryCount();
            const list = document.getElementById('categories-list');
            if (list.querySelectorAll('.category-card').length === 0) {
                list.innerHTML = `
                <div class="text-center py-16 md:py-20 bg-[#1d1913] rounded-[18px] border border-dashed border-white/[0.12] px-6">
                    <span class="material-symbols-outlined text-gray-600 text-[48px] mb-4" aria-hidden="true">category</span>
                    <p class="text-gray-400 font-bold">No hay categorías todavía</p>
                    <p class="text-sm text-gray-500 mt-1">Las categorías son las secciones de tu menú.</p>
                    <button onclick="openCategoryForm()" class="mt-4 bg-[#eebf4e] hover:bg-[#f2ca6b] text-[#1f1809] font-black min-h-[44px] px-5 py-2.5 rounded-xl shadow-lg shadow-amber-400/20 transition-all active:scale-95 uppercase tracking-widest text-[11px]">Crear mi primera categoría</button>
                </div>`;
            }
        }, 300);
    }
}

function updateCategoryCount() {
    const cards = document.querySelectorAll('.category-card');
    const count = cards.length;
    const activas = document.querySelectorAll('.category-card input[type="checkbox"][data-category-id]:checked').length;
    const conFoto = document.querySelectorAll('.category-card img').length;

    // Subítulo del header (se deja el selector viejo como respaldo).
    const countEl = document.getElementById('categories-count');
    if (countEl) {
        countEl.textContent = count;
    } else {
        const counter = document.querySelector('header p.text-xs');
        if (counter) counter.textContent = `${count} categorías`;
    }

    // KPI row: se mantiene sincronizada con la lista al crear/borrar/activar.
    const setKpi = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value;
    };
    setKpi('kpi-total', count);
    setKpi('kpi-activas', activas);
    setKpi('kpi-inactivas', count - activas);
    setKpi('kpi-foto', conFoto);

    const fotoNota = document.getElementById('kpi-foto-nota');
    if (fotoNota) {
        fotoNota.textContent = count && conFoto < count
            ? `faltan ${count - conFoto} por poner`
            : `de ${count}`;
    }
}

function confirmDeleteCategory() {
    if (!editingCategoryId) return;
    const name = document.getElementById('form-name').value;
    openDeleteModal(
        null,
        `¿Eliminar "${name}"? Se eliminarán también todos los productos asociados.`,
        `Eliminar categoría`,
        () => executeDelete(editingCategoryId)
    );
}

async function deleteCategory(id, name, fallbackUrl) {
    openDeleteModal(
        null,
        `¿Eliminar "${name}"? Esta acción no se puede deshacer.`,
        `Eliminar categoría`,
        async () => {
            try {
                const res = await fetch(`/api/categories/${id}`, {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest'
                    }
                });
                const data = await res.json();

                if (!data.success) {
                    showToast(data.error || 'Error al eliminar', 'error');
                    return;
                }

                removeCategoryFromList(id);
                showToast('Categoría eliminada', 'success');

                if (editingCategoryId === id) {
                    closeCategoryForm();
                }
            } catch (err) {
                window.location.href = fallbackUrl;
            }
        }
    );
}

async function executeDelete(id) {
    const saveBtn = document.getElementById('form-save-btn');
    saveBtn.disabled = true;
    saveBtn.innerHTML = '<div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mx-auto"></div>';

    try {
        const res = await fetch(`/api/categories/${id}`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        });
        const data = await res.json();

        if (!data.success) throw new Error(data.error);

        removeCategoryFromList(id);
        showToast('Categoría eliminada', 'success');
        closeCategoryForm();
    } catch (err) {
        showToast(err.message || 'Error al eliminar', 'error');
    } finally {
        saveBtn.disabled = false;
        saveBtn.innerHTML = 'Guardar';
    }
}

function getFullImageUrl(imagePath) {
    if (!imagePath) return null;
    if (imagePath.startsWith('http')) return imagePath;
    return `/static/${imagePath}`;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        const panel = document.getElementById('category-form-panel-wrapper');
        if (panel && !panel.classList.contains('hidden')) {
            closeCategoryForm();
        }
    }
});

/* ── Foto de la categoría ──────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
    const imageInput = document.getElementById('form-image');
    const clearBtn = document.getElementById('form-image-clear');

    if (imageInput) {
        imageInput.addEventListener('change', () => {
            if (!imageInput.files || !imageInput.files[0]) return;
            pendingImageClear = false;
            // prepareImageUpload() comprime y devuelve un data URL para la vista previa.
            if (typeof prepareImageUpload === 'function') {
                prepareImageUpload(imageInput, (dataUrl) => setImagePreview(dataUrl));
            } else {
                const reader = new FileReader();
                reader.onload = (e) => setImagePreview(e.target.result);
                reader.readAsDataURL(imageInput.files[0]);
            }
        });
    }

    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            if (imageInput) imageInput.value = '';
            pendingImageClear = true;
            setImagePreview(null);
        });
    }
});
