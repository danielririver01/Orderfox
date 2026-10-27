/* Copilot VZ — exportar y portapapeles (módulo sin estado).
 * Extraído de insights.js en la Fase 3: copiar texto (con fallback
 * para navegadores sin Clipboard API), construir la transcripción en
 * Markdown y descargar archivos .md / .png generados en el momento.
 * showToast es global (toast.js). Se carga ANTES de insights.js y
 * expone window.VzExport.
 */
(function () {
    'use strict';

function copyText(text) {
    const done = () => showToast('Copiado al portapapeles');
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text));
    } else {
        fallbackCopy(text);
    }
}
function fallbackCopy(text) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); showToast('Copiado al portapapeles'); } catch (e) { /* noop */ }
    document.body.removeChild(ta);
}
function buildTranscriptMd(messages, title) {
    let md = `# ${title || 'Estratega Analysis'}\n\n`;
    (messages || []).forEach((m) => {
        const who = m.role === 'user' ? 'Tú' : 'Estratega';
        md += `**${who}:**\n${m.content}\n\n`;
    });
    return md;
}
function downloadMd(title, text) {
    const safe = (title || 'analisis-copilot-vz')
        .replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '-').slice(0, 60)
        || 'analisis-copilot-vz';
    const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = safe + '.md';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function downloadChartPng(chart, title) {
    const url = chart.toBase64Image('image/png', 1);
    const safe = (title || 'grafica-copilot-vz')
        .replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '-').slice(0, 60)
        || 'grafica-copilot-vz';
    const a = document.createElement('a');
    a.href = url;
    a.download = safe + '.png';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

    window.VzExport = { copyText: copyText, buildTranscriptMd: buildTranscriptMd, downloadMd: downloadMd, downloadChartPng: downloadChartPng };
})();
