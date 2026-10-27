/**
 * Equipo — interacciones de la pantalla.
 *
 * Los onclick del template llaman a estas funciones por nombre, así que se
 * exponen en window. Comportamiento idéntico al <script> inline que vivía en
 * team.html (antes de moverlo aquí).
 */
(function () {
    'use strict';

    var confirmForm = null;

    function copyLoginUrl(btn) {
        var input = btn.previousElementSibling;
        if (!input) return;
        input.select();
        input.setSelectionRange(0, 99999);
        try {
            document.execCommand('copy');
        } catch (e) { /* fallback */ }
        var original = btn.textContent;
        btn.textContent = 'Copiado ✓';
        setTimeout(function () { btn.textContent = original; }, 1500);
    }

    function togglePinForm(empId) {
        var form = document.getElementById('pin-form-' + empId);
        if (form) form.classList.toggle('hidden');
    }

    function toggleAddForm() {
        var form = document.getElementById('add-employee-form');
        if (form) form.classList.toggle('hidden');
    }

    // ── Modal de confirmación (Desactivar / Reactivar / Desbloquear) ──
    function openConfirmModal(formId, opts) {
        confirmForm = document.getElementById(formId);

        var title = document.getElementById('confirm-title');
        var message = document.getElementById('confirm-message');
        if (title) title.textContent = opts.title;
        if (message) {
            message.textContent = opts.message || (opts.variant === 'success'
                ? '¿Reactivar a ' + opts.name + '? Volverá a poder entrar con su PIN de siempre.'
                : '¿Desactivar a ' + opts.name + '? Ya no podrá entrar con su PIN. Puedes reactivarlo cuando quieras.');
        }

        var action = document.getElementById('confirm-action');
        if (action) {
            action.textContent = opts.confirmText;
            if (opts.variant === 'success') {
                action.className = 'flex-1 min-h-[44px] px-4 py-3 rounded-xl text-[11px] font-black uppercase tracking-widest text-white transition-all active:scale-95 bg-[#3ecf8e] hover:bg-[#32b87d]';
            } else {
                action.className = 'flex-1 min-h-[44px] px-4 py-3 rounded-xl text-[11px] font-black uppercase tracking-widest text-white transition-all active:scale-95 bg-[#e8785a] hover:bg-[#d9694c]';
            }
        }

        var iconWrap = document.getElementById('confirm-icon-wrap');
        var icon = document.getElementById('confirm-icon');
        if (opts.variant === 'success') {
            if (iconWrap) iconWrap.style.background = 'rgba(62,207,142,0.12)';
            if (icon) {
                icon.className = 'material-symbols-outlined text-[20px]';
                icon.style.color = '#3ecf8e';
                icon.textContent = 'person_add';
            }
        } else {
            if (iconWrap) iconWrap.style.background = 'rgba(232,120,90,0.12)';
            if (icon) {
                icon.className = 'material-symbols-outlined text-[20px]';
                icon.style.color = '#e8785a';
                icon.textContent = 'person_off';
            }
        }

        var modal = document.getElementById('confirm-modal');
        if (!modal) return;
        modal.classList.remove('hidden');
        modal.classList.add('flex');
    }

    function closeConfirmModal() {
        var modal = document.getElementById('confirm-modal');
        if (modal) {
            modal.classList.add('hidden');
            modal.classList.remove('flex');
        }
        confirmForm = null;
    }

    window.copyLoginUrl = copyLoginUrl;
    window.togglePinForm = togglePinForm;
    window.toggleAddForm = toggleAddForm;
    window.openConfirmModal = openConfirmModal;
    window.closeConfirmModal = closeConfirmModal;

    var actionBtn = document.getElementById('confirm-action');
    if (actionBtn) {
        actionBtn.addEventListener('click', function () {
            if (confirmForm) confirmForm.submit();
        });
    }

    // Cerrar con la tecla Escape
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeConfirmModal();
    });
})();
