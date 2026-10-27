/* ==========================================================================
   pos-cart.js — carrito del POS del empleado (crear y editar pedido).
   Lo usan employees/order_create_pos.html y order_edit_pos.html a través de
   employees/_pos_form.html, así que la lógica vive en un solo sitio.

   Datos (no lógica) llegan en #pos-config como JSON:
     initialItems  items ya cargados al editar: [{product_id, quantity}]
     emptyMessage  aviso si se envía sin productos
     lockSeconds   >0 activa el bloqueo anti doble toque (crear pedido)

   Los nombres y precios se leen de las tarjetas del menú (data-*), nunca se
   parsea el HTML ni se interpola el nombre del producto sin escapar.
   ========================================================================== */
(function () {
    'use strict';

    var form = document.getElementById('pos-form');
    if (!form) return;

    var cfg = {};
    try {
        cfg = JSON.parse((document.getElementById('pos-config') || {}).textContent || '{}');
    } catch (err) {
        cfg = {};
    }

    var cart = new Map();      // pid (string) -> { name, price, qty }
    var products = new Map();  // pid (string) -> { name, price }

    document.querySelectorAll('.ep-product').forEach(function (card) {
        products.set(String(card.dataset.pid), {
            name: card.dataset.name || '',
            price: Number(card.dataset.price || 0)
        });
    });

    (cfg.initialItems || []).forEach(function (item) {
        var pid = String(item.product_id);
        var qty = Number(item.quantity) || 0;
        if (qty <= 0) return;
        var info = products.get(pid) || { name: 'Producto ' + pid, price: 0 };
        cart.set(pid, { name: info.name, price: info.price, qty: qty });
    });

    function formatMoney(value) {
        return '$' + Number(value).toLocaleString('es-CO');
    }

    function addProduct(pid) {
        var info = products.get(String(pid));
        if (!info) return;
        var item = cart.get(String(pid));
        if (item) {
            item.qty += 1;
        } else {
            cart.set(String(pid), { name: info.name, price: info.price, qty: 1 });
        }
        renderCart();
    }

    function changeQty(pid, delta) {
        var item = cart.get(String(pid));
        if (!item) return;
        item.qty += delta;
        if (item.qty <= 0) cart.delete(String(pid));
        renderCart();
    }

    function qtyButton(pid, delta, icon, label) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'ep-qty-btn';
        btn.dataset.pid = pid;
        btn.dataset.delta = String(delta);
        btn.setAttribute('aria-label', label);

        var iconSpan = document.createElement('span');
        iconSpan.className = 'material-symbols-outlined';
        iconSpan.textContent = icon;
        btn.appendChild(iconSpan);
        return btn;
    }

    function cartRow(pid, item) {
        var row = document.createElement('div');
        row.className = 'ep-cart-row';

        var info = document.createElement('div');
        info.className = 'ep-cart-row__info';

        var name = document.createElement('span');
        name.className = 'ep-cart-row__name';
        name.textContent = item.name;

        var unit = document.createElement('span');
        unit.className = 'ep-cart-row__unit';
        unit.textContent = formatMoney(item.price) + ' c/u';

        info.appendChild(name);
        info.appendChild(unit);

        var controls = document.createElement('div');
        controls.className = 'ep-cart-row__controls';
        controls.appendChild(qtyButton(pid, -1, 'remove', 'Quitar uno de ' + item.name));

        var qty = document.createElement('span');
        qty.className = 'ep-cart-row__qty';
        qty.textContent = String(item.qty);
        controls.appendChild(qty);

        controls.appendChild(qtyButton(pid, 1, 'add', 'Agregar uno de ' + item.name));

        var amount = document.createElement('span');
        amount.className = 'ep-cart-row__amount';
        amount.textContent = formatMoney(item.price * item.qty);

        row.appendChild(info);
        row.appendChild(controls);
        row.appendChild(amount);
        return row;
    }

    function renderCart() {
        var container = document.getElementById('cart-items');
        var countEl = document.getElementById('cart-count');
        var totalEl = document.getElementById('pos-total');
        var itemsInput = document.getElementById('items-json');
        if (!container || !totalEl || !itemsInput) return;

        var items = [];
        var total = 0;

        container.replaceChildren();

        if (cart.size === 0) {
            var empty = document.createElement('p');
            empty.className = 'ep-cart-empty';
            empty.textContent = 'Toca los productos del menú para agregarlos';
            container.appendChild(empty);
        } else {
            cart.forEach(function (item, pid) {
                total += item.price * item.qty;
                items.push({ product_id: parseInt(pid, 10), quantity: item.qty });
                container.appendChild(cartRow(pid, item));
            });
        }

        countEl.textContent = cart.size === 0
            ? 'Sin productos'
            : (cart.size === 1 ? '1 producto' : cart.size + ' productos');
        totalEl.textContent = formatMoney(total);
        itemsInput.value = JSON.stringify(items);
    }

    /* ── Eventos (delegación: no hay onclick en el HTML) ── */

    var grid = document.getElementById('products-grid');
    if (grid) {
        grid.addEventListener('click', function (e) {
            var card = e.target.closest('.ep-product');
            if (card) addProduct(card.dataset.pid);
        });
    }

    var cartBox = document.getElementById('cart-items');
    if (cartBox) {
        cartBox.addEventListener('click', function (e) {
            var btn = e.target.closest('.ep-qty-btn');
            if (!btn) return;
            changeQty(btn.dataset.pid, Number(btn.dataset.delta));
        });
    }

    var search = document.getElementById('product-search');
    if (search) {
        search.addEventListener('input', function () {
            var term = this.value.toLowerCase().trim();
            var visible = 0;
            document.querySelectorAll('.ep-product').forEach(function (card) {
                var show = (card.dataset.name || '').toLowerCase().includes(term);
                card.style.display = show ? '' : 'none';
                if (show) visible++;
            });
            var noResults = document.getElementById('no-results-message');
            if (noResults) noResults.classList.toggle('hidden', visible > 0);
        });
    }

    /* Anti doble-envío: el doble tap móvil puede disparar dos submits casi
       simultáneos y crear pedidos duplicados. Barreras:
         1. Validación de carrito vacío SIEMPRE primero (para no deshabilitar
            el botón sin explicar el motivo).
         2. Lock de N segundos por timestamp.
         3. data-submitting + botón deshabilitado.
       En crear pedido además se rellena la clave de idempotencia: si el
       servidor ya creó el pedido, devuelve el original en vez de duplicarlo. */
    var lastSubmitAt = 0;

    form.addEventListener('submit', function (e) {
        var items = [];
        try {
            items = JSON.parse(document.getElementById('items-json').value || '[]');
        } catch (err) {
            items = [];
        }

        if (items.length === 0) {
            e.preventDefault();
            alert(cfg.emptyMessage || 'Selecciona al menos un producto.');
            return;
        }

        var lockMs = (Number(cfg.lockSeconds) || 0) * 1000;
        if (form.dataset.submitting === '1' || (lockMs && Date.now() - lastSubmitAt < lockMs)) {
            e.preventDefault();
            return;
        }

        lastSubmitAt = Date.now();
        form.dataset.submitting = '1';

        var btn = form.querySelector('button[type="submit"]');
        if (btn) btn.disabled = true;

        var keyInput = document.getElementById('idempotency-key');
        if (keyInput) {
            keyInput.value = keyInput.value || (
                window.crypto && crypto.randomUUID
                    ? crypto.randomUUID()
                    : 'pos-' + Date.now() + '-' + Math.random().toString(36).slice(2)
            );
        }
    });

    renderCart();
})();
