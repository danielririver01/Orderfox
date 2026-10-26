/**
 * orders-realtime.js
 * Sistema de polling para detectar nuevos pedidos en tiempo real (cada 15s).
 * Soporta Notificaciones de Sistema (Browser API) y sonidos.
 */

// â”€â”€â”€ Estado del mÃ³dulo â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
let currentLastId = typeof LAST_ORDER_ID !== 'undefined' ? LAST_ORDER_ID : 0;
let soundEnabled = false;         // Controla sonido Y notificaciones de sistema
let audioCtx = null;              // Web Audio API context (lazy init)
let pollingInterval = null;
let newOrdersToastVisible = false;
let isFirstPoll = true;           // Para evitar notificar pedidos antiguos al cargar

// Canal de comunicaciÃ³n entre pestaÃ±as para evitar duplicados
const syncChannel = new BroadcastChannel('velzia_orders_sync');
if (syncChannel) {
    syncChannel.onmessage = (event) => {
        if (event.data && event.data.last_id > currentLastId) {
            currentLastId = event.data.last_id;
            // Si otra pestaÃ±a ya lo vio, nosotros no notificamos
            dismissNewOrdersToast();
        }
    };
}

// â”€â”€â”€ InicializaciÃ³n â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
document.addEventListener('DOMContentLoaded', () => {
    restoreSoundPreference();
    startPolling();

    document.addEventListener('click', unlockAudio, { once: true });
});

// â”€â”€â”€ Polling â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function startPolling() {
    // Si ya hay un intervalo, lo limpiamos para evitar duplicados
    if (pollingInterval) clearInterval(pollingInterval);
    pollingInterval = setInterval(checkForNewOrders, 10000); // 10 segundos (mÃ¡s rÃ¡pido)
}


async function checkForNewOrders() {
    try {
        const res = await fetch('/dashboard/api/check-orders');
        if (!res.ok) return;

        const data = await res.json();

        // InicializaciÃ³n del ID en la primera carga si no fue inyectado por el template
        if (isFirstPoll) {
            if (currentLastId === 0) {
                currentLastId = data.last_id;
            }
            isFirstPoll = false;
            return; // No notificar en el primer check (es el estado actual)
        }

        if (data.last_id > currentLastId) {
            // Â¡Nuevo/s pedido/s detectado/s!
            currentLastId = data.last_id;
            const count = data.pending_count;

            // Avisar a otras pestaÃ±as que ya procesamos este ID
            if (syncChannel) {
                syncChannel.postMessage({ last_id: currentLastId });
            }

            // 1. Mostrar Toast si el elemento existe (en pantalla de pedidos)
            showNewOrdersToast(count);

            // 2. NotificaciÃ³n de sistema (Browser API)
            if (soundEnabled) {
                playNotificationSound();
                showBrowserNotification(count);
            }

            // 3. Actualizar el puntito del nav badge (global)
            updateNavBadge(count);
        }

    } catch (err) {
        console.warn('[Velzia] Error en polling de pedidos:', err);
    }
}

// â”€â”€â”€ Notificaciones de Navegador â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
async function showBrowserNotification(count) {
    if (!("Notification" in window)) return;

    if (Notification.permission === "granted") {
        const title = count > 1 ? `Â¡${count} pedidos pendientes!` : 'Â¡Nuevo pedido entrante!';
        const options = {
            body: 'Revisa tu panel de administraciÃ³n para gestionar los pedidos actuales.',
            icon: '/static/img/icon-192x192.png',
            badge: '/static/img/badge-icon.png', // Icono pequeÃ±o para la barra de estado
            tag: 'new-order',
            renotify: true,
            silent: false, // Intentar que el sistema haga ruido
            vibrate: [200, 100, 200] // VibraciÃ³n en mÃ³viles
        };


        // Preferir el Service Worker si YA hay uno registrado: sus notificaciones
        // aguantan en segundo plano. Se usa getRegistration() y nunca `ready`,
        // porque `ready` es una promesa que NO se resuelve jamÃ¡s cuando no hay
        // ningÃºn SW registrado (Velzia no registra ninguno): la notificaciÃ³n
        // quedaba colgada y el fallback nunca llegaba a ejecutarse.
        try {
            if (navigator.serviceWorker) {
                const registration = await navigator.serviceWorker.getRegistration();
                if (registration && registration.showNotification) {
                    registration.showNotification(title, options);
                    return;
                }
            }
        } catch (err) {
            console.warn('[Velzia] Service Worker no disponible para notificar:', err);
        }

        // Fallback: constructor directo (funciona sin Service Worker)
        try {
            new Notification(title, options);
        } catch (err) {
            console.warn('[Velzia] No se pudo mostrar la notificaciÃ³n:', err);
        }
    } else if (Notification.permission !== "denied") {
        // Si no tenemos permiso, lo pedimos de nuevo (esto puede ser intrusivo, pero el usuario lo pidiÃ³)
        requestNotificationPermission();
    }
}


async function requestNotificationPermission() {
    if (!("Notification" in window)) return false;

    if (Notification.permission !== "granted" && Notification.permission !== "denied") {
        const permission = await Notification.requestPermission();
        return permission === "granted";
    }
    return Notification.permission === "granted";
}

// â”€â”€â”€ AJAX Refresh (fragmento) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
async function refreshOrderList() {
    dismissNewOrdersToast();

    const container = document.getElementById('orders-container');
    if (!container) {
        // Si no estamos en la pantalla de pedidos, redirigimos
        window.location.href = '/orders/';
        return;
    }

    container.style.opacity = '0.5';
    container.style.transition = 'opacity 0.2s ease';

    try {
        const sort = localStorage.getItem('orders_sort_order') || 'asc';
        const res = await fetch(`/orders/fragment?sort=${sort}`);
        if (!res.ok) throw new Error('Fragment fetch failed');

        const html = await res.text();

        container.innerHTML = html;
        container.style.opacity = '1';

        const countEl = document.getElementById('orders-count');
        if (countEl) {
            const cards = container.querySelectorAll('[data-order-id]').length;
            countEl.textContent = `${cards} pedidos`;
        }

        if (typeof showToast === 'function') {
            showToast(' Pedidos actualizados', 'success');
        }
    } catch (err) {
        container.style.opacity = '1';
        location.reload();
    }
}

// â”€â”€â”€ UI Helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function showNewOrdersToast(pendingCount) {
    if (newOrdersToastVisible) return;

    const toast = document.getElementById('new-orders-toast');
    const msg = document.getElementById('new-orders-toast-msg');

    if (!toast || !msg) return;

    msg.textContent = pendingCount > 1
        ? `Â¡${pendingCount} pedidos pendientes!`
        : 'Â¡Nuevo pedido entrando!';

    toast.classList.remove('hidden');
    newOrdersToastVisible = true;
}

function dismissNewOrdersToast() {
    const toast = document.getElementById('new-orders-toast');
    if (toast) toast.classList.add('hidden');
    newOrdersToastVisible = false;
}

function updateNavBadge(count) {
    const badges = [
        document.getElementById('orders-nav-badge'),
        document.getElementById('sidebar-orders-badge'),
        document.getElementById('mobile-orders-badge'),
        document.getElementById('mobile-bottom-orders-badge')
    ];
    badges.forEach(badge => {
        if (!badge) return;
        if (count > 0) {
            badge.classList.remove('hidden');
        } else {
            badge.classList.add('hidden');
        }
    });
}

// â”€â”€â”€ Audio â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function unlockAudio() {
    if (!audioCtx) {
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtx.state === 'suspended') {
        audioCtx.resume();
    }
}

function playNotificationSound() {
    try {
        if (!audioCtx) {
            audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
        if (audioCtx.state === 'suspended') {
            audioCtx.resume();
        }

        const t = audioCtx.currentTime;
        const osc1 = audioCtx.createOscillator();
        const gain1 = audioCtx.createGain();
        osc1.connect(gain1);
        gain1.connect(audioCtx.destination);
        osc1.frequency.setValueAtTime(880, t);
        osc1.frequency.exponentialRampToValueAtTime(660, t + 0.15);
        gain1.gain.setValueAtTime(0.4, t);
        gain1.gain.exponentialRampToValueAtTime(0.001, t + 0.4);
        osc1.start(t);
        osc1.stop(t + 0.4);

        const osc2 = audioCtx.createOscillator();
        const gain2 = audioCtx.createGain();
        osc2.connect(gain2);
        gain2.connect(audioCtx.destination);
        osc2.frequency.setValueAtTime(1046, t + 0.18);
        osc2.frequency.exponentialRampToValueAtTime(784, t + 0.35);
        gain2.gain.setValueAtTime(0.3, t + 0.18);
        gain2.gain.exponentialRampToValueAtTime(0.001, t + 0.55);
        osc2.start(t + 0.18);
        osc2.stop(t + 0.55);

    } catch (err) {
        console.warn('[Velzia] No se pudo reproducir sonido:', err);
    }
}

// â”€â”€â”€ Toggle de sonido y notificaciones â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

/** El botÃ³n dice en palabras si los avisos con sonido estÃ¡n encendidos. */
function setSoundLabel(enabled) {
    const label = document.getElementById('sound-label');
    if (label) label.textContent = enabled ? 'Con sonido' : 'Sin sonido';
}

async function toggleSound() {
    soundEnabled = !soundEnabled;
    localStorage.setItem('velzia_sound_enabled', soundEnabled ? '1' : '0');

    const icon = document.getElementById('sound-icon');
    const btn = document.getElementById('sound-toggle-btn');

    if (soundEnabled) {
        unlockAudio();
        // Solicitar permiso de notificaciones al activar
        await requestNotificationPermission();

        if (icon) icon.textContent = 'notifications_active';
        if (btn) {
            btn.classList.add('bg-amber-100', 'dark:bg-amber-400/15', 'text-amber-400');
            btn.classList.remove('text-gray-400', 'dark:text-gray-500');
            btn.setAttribute('aria-pressed', 'true');
        }
        setSoundLabel(true);

        playNotificationSound();
        if (typeof showToast === 'function') {
            showToast('Sonido encendido. Te avisamos cuando entre un pedido.', 'success');
        }
    } else {
        if (icon) icon.textContent = 'notifications_off';
        if (btn) {
            btn.classList.remove('bg-amber-100', 'dark:bg-amber-400/15', 'text-amber-400');
            btn.classList.add('text-gray-400', 'dark:text-gray-500');
            btn.setAttribute('aria-pressed', 'false');
        }
        setSoundLabel(false);
        if (typeof showToast === 'function') {
            showToast('Sonido apagado. Los pedidos siguen llegando, pero sin aviso.', 'default');
        }
    }
}

function restoreSoundPreference() {
    const saved = localStorage.getItem('velzia_sound_enabled');
    if (saved === '1') {
        soundEnabled = true;
        const icon = document.getElementById('sound-icon');
        const btn = document.getElementById('sound-toggle-btn');
        if (icon) icon.textContent = 'notifications_active';
        if (btn) {
            btn.classList.add('bg-amber-100', 'dark:bg-amber-400/15', 'text-amber-400');
            btn.classList.remove('text-gray-400', 'dark:text-gray-500');
            btn.setAttribute('aria-pressed', 'true');
        }
        setSoundLabel(true);
    }
}
