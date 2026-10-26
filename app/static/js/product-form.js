/* ==========================================================================
   Formulario de producto — vista previa de la foto y "quitar foto".
   Antes vivía inline en product_form.html (AGENTS.md: nada de JS en el HTML).
   Las funciones quedan en `window` porque el markup las llama desde onclick.
   ========================================================================== */

function previewImage(input) {
    const container = document.getElementById('image_preview_container');
    const placeholder = document.getElementById('placeholder_icon');
    const preview = document.getElementById('new_preview');
    const removeBtn = document.getElementById('remove_image_btn');
    const deleteInput = document.getElementById('delete_image_input');
    const originalImg = document.getElementById('original_img');
    const editOverlay = document.getElementById('edit_overlay');

    prepareImageUpload(input, function (dataUrl) {
        preview.src = dataUrl;
        preview.classList.remove('hidden');
        if (placeholder) placeholder.classList.add('hidden');
        if (originalImg) originalImg.classList.add('hidden');
        if (editOverlay) editOverlay.classList.add('hidden');
        removeBtn.classList.remove('hidden');
        container.classList.remove('border-dashed');
        deleteInput.value = 'false';
    });
}

function removeImage() {
    const input = document.getElementById('product_image');
    const preview = document.getElementById('new_preview');
    const placeholder = document.getElementById('placeholder_icon');
    const removeBtn = document.getElementById('remove_image_btn');
    const deleteInput = document.getElementById('delete_image_input');
    const originalImg = document.getElementById('original_img');
    const editOverlay = document.getElementById('edit_overlay');
    const container = document.getElementById('image_preview_container');

    input.value = '';
    preview.classList.add('hidden');
    preview.src = '';

    if (originalImg) {
        originalImg.classList.add('hidden');
        if (editOverlay) editOverlay.classList.add('hidden');
        deleteInput.value = 'true';
    }

    if (placeholder) placeholder.classList.remove('hidden');
    removeBtn.classList.add('hidden');
    container.classList.add('border-dashed');
}
