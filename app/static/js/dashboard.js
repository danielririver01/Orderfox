/**
 * Velzia 2.0.0 — Dashboard Inicio (v4)
 * Hero narrativo + gráficas + top productos + polling 30s.
 * Cobrado_hoy y total_sales vienen del render inicial.
 */

let currentRange = 'today';
let weeklyChart = null;
let revenueChart = null;
let currentChartMode = 'money';
let currentProductsMode = '30d';

document.addEventListener('DOMContentLoaded', () => {
    initExpiredAlertDismiss();
    initStoreToggle();
    initWeeklyChart();
    initRevenueChart();
    initHeroSparkline();
    initPayMethodsChart();
    fetchTopProducts('30d');
    setInterval(fetchCollectedToday, 30000);
    setInterval(() => {
        initWeeklyChart();
        initRevenueChart();
        fetchTopProducts(currentProductsMode);
    }, 30000);
});

/* ── Alerta de pedidos expirados (dismissible por día) ───────────────── */

function initExpiredAlertDismiss() {
    const alert = document.getElementById('expired-orders-alert');
    const dismissBtn = document.getElementById('expired-alert-dismiss');
    if (!alert || !dismissBtn) return;

    // Si ya se descartó hoy, ocultar de inmediato (sin flash del contenido).
    const today = new Date().toISOString().slice(0, 10);
    const key = 'velzia_expired_alert_dismissed';
    try {
        const saved = JSON.parse(localStorage.getItem(key) || 'null');
        if (saved && saved.date === today && saved.count === alert.dataset.count) {
            alert.remove();
            return;
        }
    } catch (e) { /* localStorage no disponible: la alerta queda visible */ }

    dismissBtn.addEventListener('click', () => {
        try {
            localStorage.setItem(key, JSON.stringify({ date: today, count: alert.dataset.count }));
        } catch (e) { /* ignore */ }
        alert.remove();
    });
}

/* ── Store Toggle ────────────────────────────────────────────────────── */

function initStoreToggle() {
    const storeToggle = document.getElementById('store-toggle');
    if (!storeToggle) return;

    storeToggle.addEventListener('change', async (e) => {
        const isOpen = e.target.checked;
        try {
            const response = await fetch("/dashboard/toggle-status", {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ is_open: isOpen })
            });

            const data = await response.json();

            if (response.status === 403 && data.error === 'upgrade_required') {
                e.target.checked = !isOpen;
                showToast(data.message, 'error');
                return;
            }

            if (!data.success) throw new Error();

            updateMenuStatusBadge(isOpen);
            updateStoreStateLabels(isOpen);

        } catch (error) {
            e.target.checked = !isOpen;
            showToast('No pudimos cambiar el estado. Revisa tu internet e inténtalo otra vez.', 'error');
        }
    });
}

/* Etiqueta del interruptor: "Abierto · Recibiendo pedidos" /
   "Cerrado · No recibes pedidos". Debe coincidir con el HTML inicial. */
function updateStoreStateLabels(isOpen) {
    const state = document.getElementById('store-state');
    const hint = document.getElementById('store-state-hint');
    if (state) {
        state.textContent = isOpen ? 'Abierto' : 'Cerrado';
        state.className = 'text-[11px] font-black uppercase tracking-widest ' +
            (isOpen ? 'text-emerald-600 dark:text-emerald-500' : 'text-red-600 dark:text-red-500');
    }
    if (hint) {
        hint.textContent = isOpen ? 'Recibiendo pedidos' : 'No recibes pedidos';
    }
}

function updateMenuStatusBadge(isOpen) {
    const elements = {
        badge: document.getElementById('menu-status-badge'),
        dot: document.getElementById('menu-status-dot-inner'),
        ping: document.getElementById('menu-status-ping'),
        text: document.getElementById('menu-status-text')
    };

    if (!elements.badge) return;

    if (isOpen) {
        elements.badge.className = "flex items-center gap-2 px-2.5 py-1 rounded-full border flex-shrink-0 bg-emerald-50 dark:bg-emerald-500/10 border-emerald-100 dark:border-emerald-500/20";
        elements.dot.className = "relative inline-flex rounded-full h-2 w-2 bg-emerald-500";
        elements.ping.className = "animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75";
        elements.text.className = "text-[11px] font-black uppercase tracking-widest text-emerald-700 dark:text-emerald-400";
        elements.text.textContent = 'Abierto';
    } else {
        elements.badge.className = "flex items-center gap-2 px-2.5 py-1 rounded-full border flex-shrink-0 bg-rose-50 dark:bg-rose-500/10 border-rose-100 dark:border-rose-500/20";
        elements.dot.className = "relative inline-flex rounded-full h-2 w-2 bg-rose-500";
        elements.ping.className = "absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75";
        elements.text.className = "text-[11px] font-black uppercase tracking-widest text-rose-700 dark:text-rose-400";
        elements.text.textContent = 'Cerrado';
    }
}

/* ── Hero narrativo: actualizar ventas + delta al cambiar Hoy/Mes ───── */

window.setDashboardRange = function(range) {
    if (currentRange === range) return;
    currentRange = range;

    const btnToday = document.getElementById('range-today');
    const btnMonth = document.getElementById('range-month');

    if (range === 'today') {
        btnToday.className = "px-3 py-1.5 rounded-lg text-[11px] font-black uppercase tracking-tight transition-all bg-white text-[#1f1809] shadow-lg";
        btnMonth.className = "px-3 py-1.5 rounded-lg text-[11px] font-black uppercase tracking-tight transition-all text-zinc-400 hover:text-white";
    } else {
        btnMonth.className = "px-3 py-1.5 rounded-lg text-[11px] font-black uppercase tracking-tight transition-all bg-white text-[#1f1809] shadow-lg";
        btnToday.className = "px-3 py-1.5 rounded-lg text-[11px] font-black uppercase tracking-tight transition-all text-zinc-400 hover:text-white";
    }

    const heroLabel = document.getElementById('hero-label');
    if (heroLabel) heroLabel.textContent = range === 'today' ? 'Has vendido hoy' : 'Has vendido este mes';

    fetchHeroData(range);
};

async function fetchHeroData(range) {
    const salesEl = document.getElementById('hero-sales');
    const deltaEl = document.getElementById('hero-delta');
    const contextEl = document.getElementById('hero-context');
    const ticketEl = document.getElementById('hero-ticket');

    if (!salesEl) return;

    salesEl.textContent = '...';

    try {
        const resp = await fetch(`/dashboard/api/stats?range=${range}`);
        const data = await resp.json();

        if (!data.success) throw new Error();

        salesEl.textContent = formatCurrency(data.total_sales);

        if (deltaEl && data.delta_pct !== null && data.delta_pct !== undefined) {
            const arrow = data.delta_pct > 0 ? '\u25B2' : data.delta_pct < 0 ? '\u25BC' : '';
            const colorClass = data.delta_pct > 0 ? 'bg-emerald-500/10 text-emerald-400'
                : data.delta_pct < 0 ? 'bg-rose-500/10 text-rose-400'
                : 'bg-gray-500/10 text-gray-400';
            deltaEl.className = `inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-black uppercase tracking-wider ${colorClass}`;
            deltaEl.innerHTML = `${arrow} ${Math.abs(data.delta_pct)}% vs ${range === 'today' ? 'ayer' : 'mes anterior'}`;
            deltaEl.style.display = '';
        } else if (deltaEl) {
            deltaEl.style.display = 'none';
        }

        if (contextEl) {
            if (data.verdict === 'comparativa') {
                const cuando = range === 'today' ? 'Ayer' : 'El mes pasado';
                const cuantos = data.previous_period_orders
                    ? ` en ${data.previous_period_orders} pedido${data.previous_period_orders === 1 ? '' : 's'}`
                    : '';
                contextEl.textContent = `${cuando} vendiste ${formatCurrency(data.previous_period_sales)}${cuantos}`;
            } else if (data.verdict === 'primeras_ventas') {
                contextEl.textContent = '\u{1F195} \u00A1Ya hiciste tus primeras ventas de hoy!';
            } else if (data.verdict === 'sin_ventas_hoy') {
                contextEl.textContent = range === 'today'
                    ? 'Hoy todavía no vendes nada.'
                    : 'Este mes todavía no vendes nada.';
            } else {
                contextEl.textContent = 'Todavía no hay ventas registradas';
            }
        }

        if (ticketEl) {
            ticketEl.textContent = data.total_orders > 0
                ? formatCurrency(Math.round(data.total_sales / data.total_orders))
                : '$0';
        }

    } catch (error) {
        console.error('Hero fetch error:', error);
        salesEl.textContent = '$ --';
    }
}

/* ── Gráfica barras: ventas semana ──────────────────────────────────── */

/* ── Sparkline en la KPI principal (últimos 7 días) ─────────────────── */

function initHeroSparkline() {
    const svg = document.getElementById('hero-sparkline');
    if (!svg) return;

    fetch('/dashboard/api/revenue-trend')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (!data.success || !data.data || !Array.isArray(data.data.values)) return;
            var values = data.data.values.slice(-7);
            if (values.length < 2) return;

            var max = Math.max.apply(null, values);
            var min = Math.min.apply(null, values);
            var span = (max - min) || 1;
            var w = 140, h = 32, pad = 2;

            // Puntos de la polilínea (x distribuido, y invertido: más venta = más alto)
            var pts = values.map(function(v, i) {
                var x = pad + (i * (w - pad * 2)) / (values.length - 1);
                var y = h - pad - ((v - min) / span) * (h - pad * 2);
                return [Math.round(x * 10) / 10, Math.round(y * 10) / 10];
            });
            var line = pts.map(function(p) { return p[0] + ',' + p[1]; }).join(' ');

            var allZero = max === 0;
            var stroke = allZero ? '#4b4b4b' : '#eebf4e';

            var inner = '<polyline points="' + line + '" fill="none" stroke="' + stroke +
                '" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>';

            // Relleno suave bajo la línea (solo si hay ventas)
            if (!allZero) {
                var area = pad + ',' + (h - pad) + ' ' + line + ' ' + pts[pts.length - 1][0] + ',' + (h - pad);
                inner += '<polygon points="' + area + '" fill="url(#spark-fill)"/>' +
                    '<defs><linearGradient id="spark-fill" x1="0" y1="0" x2="0" y2="1">' +
                    '<stop offset="0%" stop-color="#eebf4e" stop-opacity="0.25"/>' +
                    '<stop offset="100%" stop-color="#eebf4e" stop-opacity="0"/></linearGradient></defs>';
            }

            svg.innerHTML = inner;
            svg.setAttribute('role', 'img');
            svg.setAttribute('aria-label', 'Tendencia de ventas de los últimos 7 días');
        })
        .catch(function() {});
}

/* ── Dona: métodos de pago de lo cobrado hoy ────────────────────────── */

var payMethodsChart = null;

function initPayMethodsChart() {
    var canvas = document.getElementById('pay-methods-chart');
    var dataEl = document.getElementById('pay-methods-data');
    if (!canvas || !dataEl) return;

    var breakdown;
    try { breakdown = JSON.parse(dataEl.textContent); } catch (e) { return; }
    if (!breakdown || typeof breakdown !== 'object') return;

    var LABELS = { cash: 'Efectivo', nequi: 'Nequi', bancolombia: 'Bancolombia', card: 'Tarjeta' };
    var COLORS = { cash: '#eebf4e', nequi: '#7cc0f0', bancolombia: '#3ecf8e', card: '#e8785a' };

    var entries = Object.keys(breakdown)
        .filter(function(m) { return breakdown[m] && breakdown[m].orders > 0; })
        .map(function(m) { return { key: m, label: LABELS[m] || m, orders: breakdown[m].orders, total: breakdown[m].total }; });

    if (!entries.length) return;
    if (payMethodsChart) { payMethodsChart.destroy(); payMethodsChart = null; }

    payMethodsChart = new Chart(canvas.getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: entries.map(function(e) { return e.label; }),
            datasets: [{
                data: entries.map(function(e) { return e.total; }),
                backgroundColor: entries.map(function(e) { return COLORS[e.key] || '#8a8272'; }),
                borderWidth: 0,
                hoverOffset: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '68%',
            plugins: {
                legend: {
                    position: 'right',
                    labels: { color: '#b3aa97', font: { size: 11, weight: 'bold' }, boxWidth: 10, boxHeight: 10, borderRadius: 4, useBorderRadius: true }
                },
                tooltip: {
                    backgroundColor: 'rgba(15,15,16,0.9)',
                    titleFont: { weight: 'bold', size: 11 },
                    bodyFont: { size: 11 },
                    padding: 8,
                    cornerRadius: 8,
                    callbacks: {
                        label: function(ctx) {
                            var e = entries[ctx.dataIndex];
                            return ' ' + e.orders + ' pedido' + (e.orders !== 1 ? 's' : '') + ' · ' + formatCurrency(e.total);
                        }
                    }
                }
            }
        }
    });
}


function initWeeklyChart() {
    const canvas = document.getElementById('weekly-bar-chart');
    if (!canvas) return;

    fetch('/dashboard/api/weekly-stats')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (!data.success || !data.data) return;
            var d = data.data;
            var values = currentChartMode === 'money' ? d.money : d.orders;
            var label = currentChartMode === 'money' ? 'Ventas ($)' : 'Pedidos (#)';
            var color = currentChartMode === 'money' ? '#30A46C' : '#eebf4e';

            if (weeklyChart) {
                weeklyChart.data.labels = d.labels;
                weeklyChart.data.datasets[0].data = values;
                weeklyChart.data.datasets[0].label = label;
                weeklyChart.data.datasets[0].backgroundColor = color;
                weeklyChart.update();
            } else {
                weeklyChart = new Chart(canvas.getContext('2d'), {
                    type: 'bar',
                    data: {
                        labels: d.labels,
                        datasets: [{
                            label: label,
                            data: values,
                            backgroundColor: color,
                            borderRadius: 6,
                            borderSkipped: false,
                            maxBarThickness: 32
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false },
                            tooltip: {
                                backgroundColor: 'rgba(15,15,16,0.9)',
                                titleFont: { weight: 'bold', size: 11 },
                                bodyFont: { size: 11 },
                                padding: 8,
                                cornerRadius: 8,
                                callbacks: {
                                    label: function(ctx) {
                                        return currentChartMode === 'money'
                                            ? formatCurrency(ctx.raw)
                                            : ctx.raw + ' pedidos';
                                    }
                                }
                            }
                        },
                        scales: {
                            x: {
                                grid: { display: false },
                                ticks: { color: '#6B7280', font: { size: 10, weight: 'bold' } }
                            },
                            y: {
                                beginAtZero: true,
                                grid: { color: 'rgba(255,255,255,0.04)' },
                                ticks: {
                                    color: '#6B7280',
                                    font: { size: 10 },
                                    callback: function(v) {
                                        return currentChartMode === 'money'
                                            ? '$' + (v >= 1000 ? (v / 1000) + 'k' : v)
                                            : v;
                                    }
                                }
                            }
                        }
                    }
                });
            }
        })
        .catch(function() {});
}

window.setChartMode = function(mode) {
    if (currentChartMode === mode) return;
    currentChartMode = mode;

    var btnMoney = document.getElementById('chart-mode-money');
    var btnOrders = document.getElementById('chart-mode-orders');

    if (mode === 'money') {
        btnMoney.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all bg-white text-black";
        btnOrders.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all text-zinc-500 hover:text-zinc-300";
    } else {
        btnOrders.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all bg-white text-black";
        btnMoney.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all text-zinc-500 hover:text-zinc-300";
    }

    initWeeklyChart();
};

/* ── Top productos ──────────────────────────────────────────────────── */

function fetchTopProducts(mode) {
    var days = mode === 'today' ? 1 : 30;
    var list = document.getElementById('top-products-list');
    if (!list) return;

    fetch('/dashboard/api/top-products?days=' + days)
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (!data.success || !data.data || data.data.length === 0) {
                list.innerHTML = '<p class="text-sm font-bold text-gray-400">Todavía no has vendido nada' +
                    (currentProductsMode === 'today' ? ' hoy.' : ' en los últimos 30 días.') + '</p>';
                return;
            }
            var html = '';
            data.data.forEach(function(item, i) {
                html += '<div class="flex items-center justify-between py-2 px-3 rounded-xl bg-white/[0.03] dark:bg-white/[0.02] border border-white/[0.04]">';
                html += '  <div class="flex items-center gap-3 min-w-0">';
                html += '    <span class="text-xs font-black text-gray-500 w-4">' + (i + 1) + '.</span>';
                html += '    <span class="text-xs font-bold text-white truncate">' + item.name + '</span>';
                html += '  </div>';
                html += '  <div class="flex items-center gap-3 flex-shrink-0">';
                html += '    <span class="text-[11px] font-bold text-gray-500">' + item.qty +
                    (item.qty === 1 ? ' vendido' : ' vendidos') + '</span>';
                html += '    <span class="text-xs font-black text-gray-300">' + formatCurrency(item.revenue) + '</span>';
                html += '  </div>';
                html += '</div>';
            });
            list.innerHTML = html;
        })
        .catch(function() {
            list.innerHTML = '<p class="text-sm font-bold text-gray-400">No pudimos cargar la lista. Revisa tu internet.</p>';
        });
}

window.setProductsMode = function(mode) {
    if (currentProductsMode === mode) return;
    currentProductsMode = mode;

    var btnToday = document.getElementById('products-mode-today');
    var btn30d = document.getElementById('products-mode-30d');

    if (mode === 'today') {
        btnToday.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all bg-white text-black";
        btn30d.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all text-zinc-500 hover:text-zinc-300";
    } else {
        btn30d.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all bg-white text-black";
        btnToday.className = "px-2.5 py-1 rounded-md text-[11px] font-black uppercase tracking-tight transition-all text-zinc-500 hover:text-zinc-300";
    }

    fetchTopProducts(mode);
};

/* ── Cobrado hoy (polling) ──────────────────────────────────────────── */

function fetchCollectedToday() {
    fetch('/dashboard/api/collected-today')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (!data.success || !data.data) return;
            var el = document.getElementById('hero-collected-today');
            if (el) el.textContent = formatCurrency(data.data.collected);
            var soldEl = document.getElementById('hero-sold-today');
            if (soldEl) soldEl.textContent = formatCurrency(data.data.sold);
        })
        .catch(function() {});
}

/* ── Gráfica línea: tendencia de ingresos 30d ───────────────────────── */

function initRevenueChart() {
    var canvas = document.getElementById('revenue-trend-chart');
    if (!canvas) return;

    fetch('/dashboard/api/revenue-trend')
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (!data.success || !data.data) return;
            var d = data.data;
            var hasData = d.values.some(function(v) { return v > 0; });

            if (!hasData) {
                if (revenueChart) { revenueChart.destroy(); revenueChart = null; }
                return;
            }

            if (revenueChart) {
                revenueChart.data.labels = d.labels;
                revenueChart.data.datasets[0].data = d.values;
                revenueChart.update();
            } else {
                revenueChart = new Chart(canvas.getContext('2d'), {
                    type: 'line',
                    data: {
                        labels: d.labels,
                        datasets: [{
                            label: 'Ingresos',
                            data: d.values,
                            borderColor: '#eebf4e',
                            borderWidth: 2,
                            pointRadius: 0,
                            pointHoverRadius: 4,
                            pointHoverBackgroundColor: '#eebf4e',
                            tension: 0.3,
                            fill: false
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false },
                            tooltip: {
                                backgroundColor: 'rgba(15,15,16,0.9)',
                                titleFont: { weight: 'bold', size: 11 },
                                bodyFont: { size: 11 },
                                padding: 8,
                                cornerRadius: 8,
                                callbacks: {
                                    label: function(ctx) {
                                        return formatCurrency(ctx.raw);
                                    }
                                }
                            }
                        },
                        scales: {
                            x: {
                                grid: { display: false },
                                ticks: {
                                    color: '#6B7280',
                                    font: { size: 9, weight: 'bold' },
                                    maxTicksLimit: 7,
                                    maxRotation: 0
                                }
                            },
                            y: {
                                beginAtZero: true,
                                grid: { color: 'rgba(255,255,255,0.04)' },
                                ticks: {
                                    color: '#6B7280',
                                    font: { size: 10 },
                                    callback: function(v) {
                                        return '$' + (v >= 1000 ? (v / 1000) + 'k' : v);
                                    }
                                }
                            }
                        }
                    }
                });
            }
        })
        .catch(function() {});
}

/* ── Util ───────────────────────────────────────────────────────────── */

function formatCurrency(value) {
    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        maximumFractionDigits: 0
    }).format(value);
}
