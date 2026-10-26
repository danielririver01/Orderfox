/* Velzia - Mobile viewport fix (extraído de base.html) */
/* Suaviza el cambio de altura del viewport cuando se abre/cierra el teclado móvil. */
(function () {
  'use strict';

  var root = document.documentElement;
  var body = document.body;
  var lastHeight = 0;
  var lastWidth = 0;
  var lastKeyboard = null;
  var rafId = 0;
  var targetHeight = 0;
  var currentHeight = 0;

  function detectKeyboard(vvh, ih) {
    if (!vvh) return false;
    var diff = ih - vvh;
    return diff > 120 && vvh < ih * 0.85;
  }

  function setAppHeight(h, w) {
    if (h === lastHeight && w === lastWidth) return;
    lastHeight = h;
    lastWidth = w;
    root.style.setProperty('--app-height', h + 'px');
    root.style.setProperty('--app-width', w + 'px');
  }

  function setKeyboard(on) {
    if (on === lastKeyboard) return;
    lastKeyboard = on;
    root.classList.toggle('kb-open', on);
    body.classList.toggle('kb-open', on);
    body.style.overflow = on ? 'hidden' : '';
  }

  function tick() {
    rafId = 0;
    var diff = targetHeight - currentHeight;
    if (Math.abs(diff) < 0.5) {
      currentHeight = targetHeight;
    } else {
      currentHeight += diff * 0.35;
    }
    var vv = window.visualViewport;
    var w = vv ? vv.width : window.innerWidth;
    setAppHeight(currentHeight, w);
    if (vv) setKeyboard(detectKeyboard(vv.height, window.innerHeight));
    if (Math.abs(diff) >= 0.5) schedule();
  }

  function schedule() {
    if (rafId) return;
    rafId = requestAnimationFrame(tick);
  }

  function onViewport() {
    var vv = window.visualViewport;
    if (!vv) {
      setAppHeight(window.innerHeight, window.innerWidth);
      return;
    }
    targetHeight = vv.height;
    schedule();
  }

  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', onViewport, { passive: true });
    window.visualViewport.addEventListener('scroll', onViewport, { passive: true });
  }
  window.addEventListener('resize', onViewport, { passive: true });
  window.addEventListener('orientationchange', function () {
    setTimeout(onViewport, 250);
  }, { passive: true });

  document.addEventListener('focusin', function (e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) {
      setTimeout(onViewport, 350);
    }
  });
  document.addEventListener('focusout', function (e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) {
      setTimeout(onViewport, 350);
    }
  });

  onViewport();
})();
