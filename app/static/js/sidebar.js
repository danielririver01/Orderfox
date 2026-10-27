(function () {
    'use strict';

    var SIDEBAR_KEY = 'velzia_sidebar';
    var NAV_GROUPS_KEY = 'velzia_desktop_nav_groups';
    var aside = document.getElementById('desktop-sidebar');
    var content = document.getElementById('main-content');
    var toggleBtn = document.getElementById('sidebar-toggle');
    var dropdown = document.getElementById('sidebar-dropdown');
    var avatarBtn = document.getElementById('sidebar-avatar-btn');
    var EXPANDED_CLASS = 'sidebar-expanded';

    function getState() {
        try { return localStorage.getItem(SIDEBAR_KEY) || 'collapsed'; }
        catch (e) { return 'collapsed'; }
    }

    function isExpanded() { return getState() === 'expanded'; }

    function applyState() {
        if (!aside || !content) return;
        if (isExpanded()) {
            aside.classList.add(EXPANDED_CLASS);
            content.classList.remove('lg:ml-[88px]');
            content.classList.add('lg:ml-[252px]');
        } else {
            aside.classList.remove(EXPANDED_CLASS);
            content.classList.remove('lg:ml-[252px]');
            content.classList.add('lg:ml-[88px]');
            collapseAllItems();
        }
        closeDropdown();
    }

    function collapseAllItems() {
        var items = document.querySelectorAll('#desktop-nav .nav-group-items');
        items.forEach(function (el) { el.style.maxHeight = '9999px'; });
    }

    function toggleSidebar() {
        var newState = isExpanded() ? 'collapsed' : 'expanded';
        try { localStorage.setItem(SIDEBAR_KEY, newState); } catch (e) { /* ignore */ }
        applyState();
        if (isExpanded()) initAccordion();
    }

    /* ── Accordion ── */
    function initAccordion() {
        var state;
        try { state = JSON.parse(localStorage.getItem(NAV_GROUPS_KEY) || '{}'); }
        catch (e) { state = {}; }
        var groups = document.querySelectorAll('#desktop-nav .nav-group');
        groups.forEach(function (group) {
            var name = group.getAttribute('data-group');
            var items = group.querySelector('.nav-group-items');
            var chevron = group.querySelector('.nav-chevron');
            var hasActive = items.querySelector('.nav-active') !== null;
            var shouldOpen;
            if (state.hasOwnProperty(name)) shouldOpen = state[name];
            else if (name === 'operacion') shouldOpen = true;
            else shouldOpen = hasActive;
            if (shouldOpen) {
                items.style.maxHeight = items.scrollHeight + 'px';
                if (chevron) chevron.style.transform = 'rotate(180deg)';
            } else {
                items.style.maxHeight = '0px';
            }
        });
    }

    window.toggleNavGroup = function (name) {
        if (!isExpanded()) return;
        var group = document.querySelector('#desktop-nav .nav-group[data-group="' + name + '"]');
        if (!group) return;
        var items = group.querySelector('.nav-group-items');
        var chevron = group.querySelector('.nav-chevron');
        var isOpen = items.style.maxHeight && items.style.maxHeight !== '0px';
        if (isOpen) {
            items.style.maxHeight = '0px';
            if (chevron) chevron.style.transform = '';
        } else {
            items.style.maxHeight = items.scrollHeight + 'px';
            if (chevron) chevron.style.transform = 'rotate(180deg)';
        }
        var state;
        try { state = JSON.parse(localStorage.getItem(NAV_GROUPS_KEY) || '{}'); }
        catch (e) { state = {}; }
        state[name] = !isOpen;
        localStorage.setItem(NAV_GROUPS_KEY, JSON.stringify(state));
    };

    /* ── Avatar Dropdown ── */
    /**
     * El <aside> del sidebar tiene `overflow-hidden` (es una tarjeta flotante
     * redondeada), así que un dropdown `absolute left-full` quedaba recortado
     * fuera de la tarjeta: el botón parecía muerto. Ahora es `fixed` y aquí se
     * le calculan las coordenadas respecto al avatar.
     */
    function positionDropdown() {
        if (!dropdown || !avatarBtn) return;
        var rect = avatarBtn.getBoundingClientRect();
        var width = dropdown.offsetWidth || 224;   /* w-56 */
        var left = Math.min(rect.right + 8, window.innerWidth - width - 8);
        dropdown.style.left = Math.max(8, left) + 'px';
        dropdown.style.bottom = Math.max(8, window.innerHeight - rect.bottom) + 'px';
    }

    function toggleDropdown(e) {
        e.stopPropagation();
        if (!dropdown) return;
        var isOpen = !dropdown.classList.contains('hidden');
        if (isOpen) {
            closeDropdown();
        } else {
            dropdown.classList.remove('hidden');
            positionDropdown();
            dropdown.style.opacity = '0';
            dropdown.style.transform = 'scale(0.95)';
            requestAnimationFrame(function () {
                dropdown.style.transition = 'opacity 150ms, transform 150ms';
                dropdown.style.opacity = '1';
                dropdown.style.transform = 'scale(1)';
            });
        }
    }

    function closeDropdown() {
        if (!dropdown) return;
        dropdown.style.opacity = '0';
        dropdown.style.transform = 'scale(0.95)';
        setTimeout(function () { dropdown.classList.add('hidden'); }, 150);
    }

    /**
     * Tooltips de los ítems del menú.
     * Tienen que ser `fixed`: el <aside> y el <nav> usan overflow-hidden/auto y
     * recortaban el `absolute left-full` (los nombres no se veían al colapsar).
     * Aquí solo se les pasan las coordenadas del enlace que los dispara.
     */
    function positionTip(tip) {
        var anchor = tip.parentElement ? tip.parentElement.querySelector('a, button') : null;
        if (!anchor) return;
        var rect = anchor.getBoundingClientRect();
        var half = (tip.offsetHeight || 24) / 2;
        var top = rect.top + rect.height / 2;
        top = Math.min(Math.max(top, half + 8), window.innerHeight - half - 8);
        tip.style.left = (rect.right + 12) + 'px';
        tip.style.top = top + 'px';
    }

    function initNavTooltips() {
        document.querySelectorAll('#desktop-sidebar [data-sidebar-tip]').forEach(function (tip) {
            var anchor = tip.parentElement ? tip.parentElement.querySelector('a, button') : null;
            if (!anchor) return;
            var show = function () { positionTip(tip); };
            anchor.addEventListener('mouseenter', show);
            anchor.addEventListener('focus', show);
        });
    }

    /* ── Init ── */
    document.addEventListener('DOMContentLoaded', function () {
        applyState();
        initNavTooltips();
        if (isExpanded()) initAccordion();

        if (toggleBtn) toggleBtn.addEventListener('click', toggleSidebar);
        if (avatarBtn) avatarBtn.addEventListener('click', toggleDropdown);

        document.addEventListener('click', function (e) {
            if (dropdown && !dropdown.classList.contains('hidden') &&
                !dropdown.contains(e.target) && !avatarBtn.contains(e.target)) {
                closeDropdown();
            }
        });

        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') closeDropdown();
        });

        /* Mantiene el menú pegado al avatar si cambia el tamaño de la ventana. */
        window.addEventListener('resize', function () {
            if (dropdown && !dropdown.classList.contains('hidden')) positionDropdown();
        });
    });
})();
