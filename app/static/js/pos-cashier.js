/* ==========================================================================
   pos-cashier.js — pantalla de caja del portal de empleado.
   Cobro de pedidos (efectivo, Nequi, Bancolombia, tarjeta), cálculo de vuelto,
   modal de cambio, cancelación en dos toques y polling automático.
   ========================================================================== */
(function () {
    'use strict';

    var meta = document.querySelector('meta[name="csrf-token"]');
    var csrfToken = meta ? meta.getAttribute('content') : '';

    function parseMoney(raw) {
        if (raw === null || raw === undefined) return 0;
        var cleaned = String(raw).replace(/[.\s]/g, '').trim();
        var n = parseInt(cleaned, 10);
        return isNaN(n) ? 0 : n;
    }

    function formatMoney(amount) {
        return '$' + Number(amount).toLocaleString('es-CO');
    }

    async function registerPayment(orderId, method, amountReceived) {
        var payload = { payment_method: method };
        if (amountReceived !== null && amountReceived !== undefined) {
            payload.amount_received = amountReceived;
        }
        var res = await fetch('/orders/' + orderId + '/payment', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken || ''
            },
            body: JSON.stringify(payload)
        });
        return res.json();
    }

    function showChangeModal(change) {
        var amtEl = document.getElementById('change-amount');
        if (amtEl) amtEl.textContent = formatMoney(change);
        var modal = document.getElementById('change-modal');
        if (modal) {
            modal.classList.remove('hidden');
            modal.classList.add('flex');
        }
    }

    function closeChangeModal() {
        var modal = document.getElementById('change-modal');
        if (modal) {
            modal.classList.add('hidden');
            modal.classList.remove('flex');
        }
        window.location.reload();
    }

    function updateChangePreview(orderId, orderTotal) {
        var input = document.getElementById('cash-amount-' + orderId);
        var preview = document.getElementById('change-preview-' + orderId);
        var value = document.getElementById('change-value-' + orderId);
        var warn = document.getElementById('cash-warn-' + orderId);
        if (!input || !preview || !value) return;

        var amount = parseMoney(input.value);
        if (amount <= 0) {
            preview.classList.add('hidden');
            return;
        }

        var diff = amount - orderTotal;
        preview.classList.remove('hidden');

        if (diff > orderTotal) {
            value.textContent = formatMoney(diff);
            value.className = 'text-base font-black text-[#e8785a]';
            preview.style.borderColor = 'rgba(232, 120, 90, 0.3)';
            preview.style.background = 'rgba(232, 120, 90, 0.05)';
            if (warn) warn.classList.remove('hidden');
        } else if (diff > 0) {
            value.textContent = formatMoney(diff);
            value.className = 'text-base font-black text-[#3ecf8e]';
            preview.style.borderColor = 'rgba(62, 207, 142, 0.25)';
            preview.style.background = 'rgba(62, 207, 142, 0.05)';
            if (warn) warn.classList.add('hidden');
        } else if (diff === 0) {
            value.textContent = '$0 (Exacto)';
            value.className = 'text-base font-black text-[#efe9dc]';
            preview.style.borderColor = 'rgba(239, 233, 220, 0.1)';
            preview.style.background = 'rgba(255, 255, 255, 0.02)';
            if (warn) warn.classList.add('hidden');
        } else {
            value.textContent = 'Faltan ' + formatMoney(Math.abs(diff));
            value.className = 'text-base font-black text-[#e8785a]';
            preview.style.borderColor = 'rgba(232, 120, 90, 0.25)';
            preview.style.background = 'rgba(232, 120, 90, 0.04)';
            if (warn) warn.classList.add('hidden');
        }
    }

    async function handleDirectPayment(btn, orderId, method) {
        if (btn) { btn.disabled = true; btn.style.opacity = '0.5'; }
        try {
            var data = await registerPayment(orderId, method, null);
            if (data.success) {
                window.location.reload();
            } else {
                alert(data.error || 'No se pudo registrar el pago');
                if (btn) { btn.disabled = false; btn.style.opacity = '1'; }
            }
        } catch (e) {
            alert('Error de conexión. Inténtalo de nuevo.');
            if (btn) { btn.disabled = false; btn.style.opacity = '1'; }
        }
    }

    async function handleCashPayment(btn, orderId) {
        var input = document.getElementById('cash-amount-' + orderId);
        var errBox = document.getElementById('cash-error-' + orderId);
        if (!input) return;

        var amount = parseMoney(input.value);
        if (!amount || amount <= 0) {
            if (errBox) {
                errBox.textContent = 'Indica cuánto recibiste del cliente';
                errBox.classList.remove('hidden');
            }
            input.focus();
            return;
        }

        if (errBox) errBox.classList.add('hidden');
        if (btn) { btn.disabled = true; btn.style.opacity = '0.5'; }

        try {
            var data = await registerPayment(orderId, 'cash', amount);
            if (data.success) {
                var change = (data.data && data.data.change_due) ? data.data.change_due : 0;
                if (change > 0) {
                    showChangeModal(change);
                } else {
                    window.location.reload();
                }
            } else {
                if (errBox) {
                    errBox.textContent = data.error || 'No se pudo registrar el pago';
                    errBox.classList.remove('hidden');
                } else {
                    alert(data.error || 'No se pudo registrar el pago');
                }
                if (btn) { btn.disabled = false; btn.style.opacity = '1'; }
            }
        } catch (e) {
            alert('Error de conexión. Inténtalo de nuevo.');
            if (btn) { btn.disabled = false; btn.style.opacity = '1'; }
        }
    }

    // Delegación de eventos para la pantalla de caja
    document.addEventListener('click', function (e) {
        // Toggle panel de cobro
        var toggleBtn = e.target.closest('[data-toggle-pay]');
        if (toggleBtn) {
            var orderId = toggleBtn.dataset.togglePay;
            var panel = document.getElementById('pay-panel-' + orderId);
            if (panel) panel.classList.toggle('hidden');
            return;
        }

        // Abrir bloque de efectivo
        var openCashBtn = e.target.closest('[data-open-cash]');
        if (openCashBtn) {
            var oId = openCashBtn.dataset.openCash;
            var cashBox = document.getElementById('cash-box-' + oId);
            if (cashBox) {
                cashBox.classList.toggle('hidden');
                if (!cashBox.classList.contains('hidden')) {
                    var inp = document.getElementById('cash-amount-' + oId);
                    if (inp) inp.focus();
                }
            }
            return;
        }

        // Pago digital directo (nequi, bancolombia, card)
        var payMethodBtn = e.target.closest('[data-pay-method]');
        if (payMethodBtn) {
            var method = payMethodBtn.dataset.payMethod;
            var orderIdVal = payMethodBtn.dataset.orderId;
            handleDirectPayment(payMethodBtn, orderIdVal, method);
            return;
        }

        // Confirmar pago en efectivo
        var confirmCashBtn = e.target.closest('[data-confirm-cash]');
        if (confirmCashBtn) {
            var cashOrderId = confirmCashBtn.dataset.confirmCash;
            handleCashPayment(confirmCashBtn, cashOrderId);
            return;
        }

        // Cerrar modal de vuelto
        if (e.target.closest('[data-close-change-modal]')) {
            closeChangeModal();
            return;
        }

        // Cancelación en dos toques
        var cancelBtn = e.target.closest('[data-cancel-form]');
        if (cancelBtn) {
            if (cancelBtn.dataset.armed === '1') {
                var form = document.getElementById(cancelBtn.dataset.cancelForm);
                if (form) form.submit();
                return;
            }

            cancelBtn.dataset.armed = '1';
            var original = cancelBtn.innerHTML;
            cancelBtn.innerHTML = '<span class="material-symbols-outlined text-[15px]">warning</span> ¿Seguro?';

            setTimeout(function () {
                delete cancelBtn.dataset.armed;
                cancelBtn.innerHTML = original;
            }, 3000);
            return;
        }
    });

    // Escuchar inputs de efectivo para previsualizar el cambio
    document.addEventListener('input', function (e) {
        var input = e.target.closest('[data-cash-input]');
        if (input) {
            var orderId = input.dataset.cashInput;
            var total = parseFloat(input.dataset.orderTotal || '0');
            updateChangePreview(orderId, total);
        }
    });

    // Polling cada 30 segundos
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
            } catch (err) { /* sin conexión */ }
        }, 30000);
    }
})();
