/* Copilot VZ — fábrica de gráficas Chart.js (módulo sin estado propio).
 * Extraído de insights.js en la Fase 3: misma paleta, misma tipografía y
 * mismas opciones profesionales. El registro de instancias del chat
 * (chatCharts) se queda en insights.js; el visor de exportar gestiona
 * las suyas. Se carga ANTES de insights.js y expone window.VzCharts.
 */
(function () {
    'use strict';

const CHART_FONT = "Outfit, system-ui, -apple-system, 'Segoe UI', sans-serif";
const CHART_PALETTE = ['#eebf4e', '#7cc0f0', '#3ecf8e', '#e8785a', '#b3aa97', '#f2ca6b', '#8a8272'];

function hexToRgba(hex, a) {
    const h = (hex || '#FF7A1A').replace('#', '');
    const r = parseInt(h.substring(0, 2), 16) || 0;
    const g = parseInt(h.substring(2, 4), 16) || 0;
    const b = parseInt(h.substring(4, 6), 16) || 0;
    return `rgba(${r},${g},${b},${a})`;
}
function makeGradient(ctx, color, h) {
    const g = ctx.createLinearGradient(0, 0, 0, h || 300);
    g.addColorStop(0, hexToRgba(color, 0.38));
    g.addColorStop(1, hexToRgba(color, 0.0));
    return g;
}
function buildDatasets(chartData, ctx) {
    const ctype = chartData.type || 'line';
    const raw = chartData.datasets || [];
    const datasets = raw.map((d, i) => {
        const color = CHART_PALETTE[i % CHART_PALETTE.length];
        const data = Array.isArray(d.data)
            ? d.data.filter((v) => typeof v === 'number' && !isNaN(v))
            : [];
        const base = {
            label: d.label || `Serie ${i + 1}`,
            data,
            borderColor: color,
            backgroundColor: color,
            tension: 0.35,
            pointRadius: 3,
            pointHoverRadius: 5,
            borderWidth: 2,
        };
        if (ctype === 'line') {
            base.fill = true;
            base.backgroundColor = makeGradient(ctx, color, 300);
        } else if (ctype === 'bar') {
            base.fill = false;
            base.backgroundColor = hexToRgba(color, 0.85);
            base.borderWidth = 0;
            base.borderRadius = 6;
        }
        return base;
    });
    if ((ctype === 'doughnut' || ctype === 'pie') && datasets[0]) {
        const sliceColors = (raw[0].data || []).map((_, i) => CHART_PALETTE[i % CHART_PALETTE.length]);
        datasets[0] = Object.assign(datasets[0], {
            backgroundColor: sliceColors,
            borderColor: '#0c0c0f',
            borderWidth: 2,
            hoverOffset: 8,
        });
    }
    return datasets;
}
function createChart(canvas, chartData, responsive, showTitle) {
    const ctx = canvas.getContext('2d');
    const ctype = chartData.type || 'line';
    const labels = (chartData.labels || [])
        .filter((l) => l !== null && l !== undefined)
        .map(String);
    const datasets = buildDatasets(chartData, ctx);
    const isPie = ctype === 'doughnut' || ctype === 'pie';
    return new Chart(ctx, {
        type: ctype,
        data: { labels, datasets },
        options: {
            responsive: responsive !== false,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                title: {
                    display: showTitle !== false && !!chartData.title,
                    text: chartData.title,
                    color: '#e5e5e5',
                    font: { family: CHART_FONT, size: 14, weight: '700' },
                    padding: { bottom: 12 },
                },
                legend: {
                    position: isPie ? 'bottom' : 'top',
                    labels: {
                        color: '#c9c9c9',
                        font: { family: CHART_FONT, size: 12 },
                        usePointStyle: true,
                        pointStyle: 'circle',
                        boxWidth: 8,
                        padding: 16,
                    },
                },
                tooltip: {
                    backgroundColor: 'rgba(18,18,22,0.96)',
                    titleColor: '#ffffff',
                    bodyColor: '#e5e5e5',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    padding: 10,
                    cornerRadius: 8,
                    displayColors: true,
                    usePointStyle: true,
                    titleFont: { family: CHART_FONT },
                    bodyFont: { family: CHART_FONT },
                },
            },
            scales: isPie ? {} : {
                x: {
                    ticks: { color: '#8a8a8a', font: { family: CHART_FONT, size: 11 } },
                    grid: { color: 'rgba(255,255,255,0.04)', drawBorder: false },
                    border: { display: false },
                },
                y: {
                    ticks: { color: '#8a8a8a', font: { family: CHART_FONT, size: 11 } },
                    grid: { color: 'rgba(255,255,255,0.04)' },
                    border: { display: false },
                    beginAtZero: true,
                },
            },
        },
    });
}

    window.VzCharts = { createChart: createChart };
})();
