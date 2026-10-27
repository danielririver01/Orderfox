/* Copilot VZ — constructores de HTML y fechas (módulo sin estado).
 * Extraído de insights.js en la Fase 3: funciones que reciben datos y
 * devuelven texto/HTML o elementos sueltos, sin tocar el estado del
 * chat (solo globales: Date, URL, document, localStorage — y el
 * escapeHtml de VzMarkdown, que se carga antes). Expone window.VzRender.
 */
(function () {
    'use strict';

    const { escapeHtml } = window.VzMarkdown;

function formatDateLabel(dateStr) {
    if (!dateStr) return '';
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return '';
    const dateOnly = new Date(date.getFullYear(), date.getMonth(), date.getDate());
    const diffDays = Math.round((today - dateOnly) / (1000 * 60 * 60 * 24));
    if (diffDays === 0) return 'TODAY';
    if (diffDays === 1) return 'YESTERDAY';
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }).toUpperCase();
}

function convGroupLabel(c) {
    if (c.pinned) return 'Fijadas';
    const d = new Date(c.updated_at || c.created_at || Date.now());
    const startOfDay = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate());
    const diff = Math.round((startOfDay(new Date()) - startOfDay(d)) / 86400000);
    if (diff <= 0) return 'Hoy';
    if (diff === 1) return 'Ayer';
    if (diff <= 7) return 'Últimos 7 días';
    if (diff <= 30) return 'Últimos 30 días';
    return 'Anteriores';
}

const ES_MONTHS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
    'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
function formatEsDate(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    return `${d.getDate()} de ${ES_MONTHS[d.getMonth()]}`;
}

function normalizeStr(s) {
    return (s || '').toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '');
}

function renderSourcePreview(sources, activeIdx) {
    var src = sources[activeIdx];
    var siteName = '';
    try { siteName = new URL(src.url).hostname.replace('www.', ''); } catch (e) { siteName = src.title.split(' ')[0]; }
    var faviconLetter = (siteName || src.title || '?')[0].toUpperCase();
    var hasNav = sources.length > 1;

    var navHtml = '';
    if (hasNav) {
        navHtml =
            '<div class="vz-source-preview-nav">' +
                '<button class="vz-source-preview-nav-btn" data-dir="prev" ' + (activeIdx === 0 ? 'disabled' : '') + '>&larr;</button>' +
                '<span class="vz-source-preview-counter">' + (activeIdx + 1) + '/' + sources.length + '</span>' +
                '<button class="vz-source-preview-nav-btn" data-dir="next" ' + (activeIdx === sources.length - 1 ? 'disabled' : '') + '>&rarr;</button>' +
            '</div>';
    }

    return navHtml +
        '<div class="vz-source-preview-header">' +
            '<span class="vz-source-preview-favicon">' + escapeHtml(faviconLetter) + '</span>' +
            '<span class="vz-source-preview-site">' + escapeHtml(siteName) + '</span>' +
        '</div>' +
        '<div class="vz-source-preview-title">' + escapeHtml(src.title || 'Fuente') + '</div>' +
        (src.snippet ? '<div class="vz-source-preview-date" style="margin-bottom:4px;color:var(--text-dim);line-height:1.4;">' + escapeHtml(src.snippet.substring(0, 120)) + '...</div>' : '') +
        '<div class="vz-source-preview-date">' + escapeHtml(src.url) + '</div>' +
        '<div class="vz-source-preview-arrow"></div>';
}

function renderThinkingSteps(steps) {
    if (!steps || !steps.length) return null;
    var totalTime = steps.reduce(function (sum, s) { return sum + (s.duration_ms || 0); }, 0);
    var wrap = document.createElement('div');
    wrap.className = 'vz-thinking-wrap';
    var saved = localStorage.getItem('copilot_thinking_collapsed');
    wrap.dataset.collapsed = saved !== null ? saved : 'true';

    // Header
    var header = document.createElement('div');
    header.className = 'vz-thinking-header';
    header.innerHTML =
        '<span class="material-symbols-outlined" style="font-size:14px;color:var(--primary);">psychology_alt</span>' +
        '<span style="font-size:11px;font-weight:600;color:var(--text-muted);">Proceso del sistema</span>' +
        '<span style="font-size:10px;color:var(--text-dim);margin-left:auto;">' + totalTime + 'ms</span>' +
        '<span class="material-symbols-outlined vz-thinking-chevron" style="font-size:14px;margin-left:4px;transition:transform 0.2s;color:var(--text-dim);">expand_more</span>';
    header.addEventListener('click', function () {
        var collapsed = wrap.dataset.collapsed === 'true';
        wrap.dataset.collapsed = collapsed ? 'false' : 'true';
        localStorage.setItem('copilot_thinking_collapsed', wrap.dataset.collapsed);
        var chevron = header.querySelector('.vz-thinking-chevron');
        if (chevron) chevron.style.transform = collapsed ? 'rotate(180deg)' : '';
    });

    // Set initial chevron state
    if (wrap.dataset.collapsed === 'false') {
        var ch = header.querySelector('.vz-thinking-chevron');
        if (ch) ch.style.transform = 'rotate(180deg)';
    }

    // Steps body
    var body = document.createElement('div');
    body.className = 'vz-thinking-body';
    steps.forEach(function (step, i) {
        var el = document.createElement('div');
        el.className = 'vz-thinking-step';
        el.innerHTML =
            '<span class="material-symbols-outlined" style="font-size:13px;color:var(--primary);">' + (step.icon || 'check_circle') + '</span>' +
            '<span style="font-size:11px;flex:1;color:var(--text-muted);">' + escapeHtml(step.label) + '</span>' +
            '<span style="font-size:10px;color:var(--text-dim);">' + (step.duration_ms || 0) + 'ms</span>';
        el.style.opacity = '0';
        el.style.transform = 'translateY(4px)';
        setTimeout(function () {
            el.style.transition = 'opacity 0.2s, transform 0.2s';
            el.style.opacity = '1';
            el.style.transform = 'translateY(0)';
        }, i * 80);
        body.appendChild(el);
    });

    wrap.appendChild(header);
    wrap.appendChild(body);
    return wrap;
}

    window.VzRender = { formatDateLabel: formatDateLabel, convGroupLabel: convGroupLabel, formatEsDate: formatEsDate, normalizeStr: normalizeStr, renderSourcePreview: renderSourcePreview, renderThinkingSteps: renderThinkingSteps };
})();
