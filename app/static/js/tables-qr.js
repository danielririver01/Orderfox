/**
 * tables-qr.js — Visor QR de Mesas (desktop lg+).
 *
 * Los helpers viven aquí y no inline en Jinja (AGENTS.md: CSS/JS separados).
 * Se exponen en `window` porque los llama `onclick="…"` desde el HTML.
 *
 * En móvil (< 1024px) no hay visor lateral: "Ver QR" navega a la página
 * de la mesa, que es la que se imprime/comparte.
 */
(function () {
  'use strict';

  var BREAKPOINT_DESKTOP = 1024;

  window.handleQRClick = function (event, id, name, imgUrl, menuUrl, downloadUrl, mobileUrl) {
    if (event) event.preventDefault();

    // Móvil / tablet: navegación tradicional a la página del QR.
    if (window.innerWidth < BREAKPOINT_DESKTOP) {
      window.location.href = mobileUrl;
      return;
    }

    var placeholder = document.getElementById('qr-placeholder');
    var display = document.getElementById('qr-display-card');
    if (!placeholder || !display) return;

    placeholder.classList.add('hidden');
    display.classList.remove('hidden');

    var nameEl = document.getElementById('qr-table-name');
    if (nameEl) nameEl.textContent = 'Mesa: ' + name;

    var imgEl = document.getElementById('qr-image');
    if (imgEl) {
      imgEl.style.transition = 'opacity 0.25s ease';
      imgEl.style.opacity = '0';
      imgEl.onload = function () { imgEl.style.opacity = '1'; };
      imgEl.src = imgUrl + '?t=' + new Date().getTime();
    }

    var urlEl = document.getElementById('qr-menu-url');
    if (urlEl) urlEl.value = menuUrl;

    var downloadEl = document.getElementById('qr-download-btn');
    if (downloadEl) downloadEl.href = downloadUrl;
  };

  window.clearTableQR = function () {
    var placeholder = document.getElementById('qr-placeholder');
    var display = document.getElementById('qr-display-card');
    if (placeholder) placeholder.classList.remove('hidden');
    if (display) display.classList.add('hidden');
  };

  window.copiarURLMenu = function () {
    var urlInput = document.getElementById('qr-menu-url');
    if (!urlInput) return;

    urlInput.select();
    urlInput.setSelectionRange(0, 99999);

    navigator.clipboard.writeText(urlInput.value).then(function () {
      if (typeof window.showToast === 'function') {
        window.showToast('Enlace del menú copiado', 'success');
      }
    }).catch(function (err) {
      console.error('Error al copiar: ', err);
    });
  };
})();
