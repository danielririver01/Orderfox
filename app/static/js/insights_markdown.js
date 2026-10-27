/* Copilot VZ — render de markdown seguro (módulo puro, sin estado).
 * Extraído de insights.js en la Fase 3: escapa primero y luego aplica
 * formato. Soporta encabezados, negrita/cursiva, código inline y en
 * bloque (con botón copiar), enlaces, listas y tablas.
 * Se carga ANTES de insights.js y expone window.VzMarkdown.
 */
(function () {
    'use strict';

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// Markdown seguro: escapa primero, luego aplica formato. Soporta
// encabezados, negrita/cursiva, código inline y en bloque (con botón
// copiar), enlaces, listas con viñeta y numeradas, y tablas.
function renderMarkdown(src) {
    const codeBlocks = [];
    let raw = String(src || '');
    // Los bloques ``` se apartan antes de escapar para no romperlos.
    raw = raw.replace(/```(\w*)\n?([\s\S]*?)(?:```|$)/g, (m, lang, code) => {
        codeBlocks.push({ lang: lang || '', code: code });
        return '\u0001' + (codeBlocks.length - 1) + '\u0001';
    });
    let s = escapeHtml(raw);
    // El \n? final es CLAVE: sin consumir el salto, el ^ de la siguiente
    // iteración no calza y el + casa línea por línea (buildMdTable
    // recibía una sola fila y devolvía el texto crudo: las tablas no
    // se renderizaban). Con \n? el bloque completo llega a buildMdTable.
    s = s.replace(/(?:^\s*\|.*\|[ \t]*\n?)+/gm, (block) => buildMdTable(block));
    s = s
        .replace(/^###\s+(.+)$/gm, '<h3 class="vz-md-h">$1</h3>')
        .replace(/^##\s+(.+)$/gm, '<h2 class="vz-md-h">$1</h2>')
        .replace(/^#\s+(.+)$/gm, '<h1 class="vz-md-h">$1</h1>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/__(.+?)__/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/_(.+?)_/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code class="vz-md-code">$1</code>')
        .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
            '<a href="$2" target="_blank" rel="noopener noreferrer" class="vz-link-orange">$1</a>')
        .replace(/^\s*[-*]\s+(.+)$/gm, '<li class="u">$1</li>')
        .replace(/^\s*\d+[.)]\s+(.+)$/gm, '<li class="o">$1</li>')
        .replace(/(<li class="u">[\s\S]*?<\/li>)(?:\s*<li class="u">[\s\S]*?<\/li>)*/g,
            (m) => '<ul class="vz-md-ul">' + m + '</ul>')
        .replace(/(<li class="o">[\s\S]*?<\/li>)(?:\s*<li class="o">[\s\S]*?<\/li>)*/g,
            (m) => '<ol class="vz-md-ol">' + m + '</ol>')
        .replace(/\n/g, '<br>');
    s = s.replace(/\u0001(\d+)\u0001/g, (m, i) => renderCodeBlock(codeBlocks[Number(i)]));
    return s;
}

function buildMdTable(block) {
    const rows = block.trim().split('\n')
        .map((l) => l.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim()));
    if (rows.length < 2) return block;
    const isSep = (r) => r.every((c) => /^:?-{2,}:?$/.test(c || '-'));
    const head = rows[0];
    const body = rows.slice(1).filter((r) => !isSep(r));
    let html = '<div class="vz-md-table-wrap"><table class="vz-md-table"><thead><tr>' +
        head.map((c) => '<th>' + c + '</th>').join('') + '</tr></thead><tbody>';
    body.forEach((r) => {
        html += '<tr>' + r.map((c) => '<td>' + c + '</td>').join('') + '</tr>';
    });
    return html + '</tbody></table></div>';
}

function renderCodeBlock(block) {
    if (!block) return '';
    const code = escapeHtml(block.code.replace(/\n+$/, ''));
    const lang = escapeHtml(block.lang || 'código');
    return '<div class="vz-md-pre"><div class="vz-md-pre-head"><span>' + lang + '</span>' +
        '<button type="button" class="vz-md-copy" data-copy-code>Copiar</button></div>' +
        '<pre><code>' + code + '</code></pre></div>';
}

    window.VzMarkdown = { escapeHtml: escapeHtml, renderMarkdown: renderMarkdown, buildMdTable: buildMdTable, renderCodeBlock: renderCodeBlock };
})();
