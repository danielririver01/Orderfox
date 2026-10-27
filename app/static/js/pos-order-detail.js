/* ==========================================================================
   pos-order-detail.js — acciones del detalle de pedido en el portal del
   empleado. Reusa PATCH /orders/<id>/status (endpoint del dueño, protegido
   por @require_role) y el POST de cancelación del portal.

   Antes vivía inline en el template y `changeStatus` dependía del global
   `event`, que solo existe en Chrome al usar onclick. Ahora el botón se pasa
   como argumento desde su propio listener.
   ========================================================================== */
(function () {
    'use strict';

    var meta = document.querySelector('meta[name="csrf-token"]');
    var csrfToken = meta ? meta.getAttribute('content') : '';

    async function changeStatus(btn, orderId, status) {
        if (btn) btn.disabled = true;
        try {
            var res = await fetch('/orders/' + orderId + '/status', {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify({ status: status })
            });
            var data = await res.json();
            if (res.ok && data.success) {
                window.location.reload();
                return;
            }
            alert(data.error || 'No se pudo actualizar el pedido');
        } catch (err) {
            alert('Error de conexión. Inténtalo de nuevo.');
        }
        if (btn) btn.disabled = false;
    }

    document.querySelectorAll('[data-status]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            changeStatus(btn, btn.dataset.orderId, btn.dataset.status);
        });
    });

    /* Cancelar pide dos toques (sin confirm() nativo). El primer toque arma el
       botón 3 s; el segundo envía el formulario. */
    document.querySelectorAll('[data-cancel-form]').forEach(function (btn) {
        var original = btn.innerHTML;

        btn.addEventListener('click', function () {
            if (btn.dataset.armed === '1') {
                var form = document.getElementById(btn.dataset.cancelForm);
                if (form) form.submit();
                return;
            }

            btn.dataset.armed = '1';
            btn.innerHTML = '<span class="material-symbols-outlined">warning</span> ¿Seguro?';

            setTimeout(function () {
                delete btn.dataset.armed;
                btn.innerHTML = original;
            }, 3000);
        });
    });

    /* Polling cada 30 s si la vista define data-pending-count (ej. mesero y caja) */
    var body = document.body;
    if (body && body.dataset && body.dataset.pendingCount !== undefined) {
        var lastId = parseInt(body.dataset.lastId || '0', 10);
        var pendingCount = parseInt(body.dataset.pendingCount || '0', 10);
        setInterval(async function () {
            try {
                var res = await fetch('/dashboard/api/check-orders');
                var data = await res.json();
                if (data && (data.pending_count !== pendingCount || (data.last_id || 0) !== lastId)) {
                    window.location.reload();
                }
            } catch (e) { /* sin conexión: reintenta en el siguiente ciclo */ }
        }, 30000);
    }
})();
