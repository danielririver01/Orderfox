/* Copilot VZ — cliente HTTP del chat (módulo puro, sin estado).
 * Extraído de insights.js en la Fase 3: envoltorios finos sobre fetch
 * que devuelven el JSON ya parseado. Sin tokens CSRF: la API de
 * /insights y las de onboarding/categorías/productos se autentican
 * por cookie de sesión. Se carga ANTES de insights.js y expone
 * window.VzApi.
 */
(function () {
    'use strict';

async function apiGet(url) {
    const r = await fetch(url, { headers: { 'Accept': 'application/json' } });
    return r.json();
}
async function apiSend(url, body) {
    const r = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(body),
    });
    return r.json();
}
async function apiPatch(url, body) {
    const r = await fetch(url, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(body),
    });
    return r.json();
}
async function apiDelete(url) {
    const r = await fetch(url, {
        method: 'DELETE',
        headers: { 'Accept': 'application/json' },
    });
    return r.json();
}

async function apiForm(url, form) {
    const r = await fetch(url, { method: 'POST', credentials: 'same-origin', body: form });
    return r.json();
}

    window.VzApi = { apiGet: apiGet, apiSend: apiSend, apiPatch: apiPatch, apiDelete: apiDelete, apiForm: apiForm };
})();
