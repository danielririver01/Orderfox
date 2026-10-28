/*
 * insights_memory.js — Panel «Lo que el Copilot recuerda de ti» (M2).
 *
 * Vive dentro del modal de Ajustes del Copilot: lista los recuerdos
 * del usuario, permite crear/editar/borrar, maneja el interruptor
 * general y dibuja el consumo contra el tope de su plan.
 * Todo el texto del usuario se pinta con textContent (nunca
 * innerHTML); los únicos innerHTML son iconos constantes propios.
 */
window.VzMemory = (function () {
    var els = {};
    var state = { enabled: true, limits: null };

    function $(id) { return document.getElementById(id); }

    function showError(msg) {
        if (!els.error) return;
        if (msg) {
            els.error.textContent = msg;
            els.error.hidden = false;
        } else {
            els.error.hidden = true;
            els.error.textContent = '';
        }
    }

    function setSwitch(on) {
        if (!els.toggle) return;
        els.toggle.setAttribute('aria-checked', String(on));
        els.toggle.style.backgroundColor = on ? '#eebf4e' : 'rgba(255,255,255,0.15)';
        var knob = els.toggle.querySelector('span');
        if (knob) knob.style.transform = on ? 'translateX(18px)' : 'translateX(0)';
    }

    function api(method, url, body) {
        var opts = {
            method: method,
            headers: { 'Content-Type': 'application/json' }
        };
        if (body !== undefined) opts.body = JSON.stringify(body);
        return fetch(url, opts).then(function (r) {
            return r.json().then(function (data) {
                return { ok: r.ok, status: r.status, data: data };
            });
        });
    }

    function renderUsage() {
        if (!state.limits) return;
        var used = state.limits.used || 0;
        var max = state.limits.max_memories || 0;
        els.usageText.textContent = used + ' de ' + max + ' recuerdos';
        els.usagePlan.textContent = 'Plan ' + (state.limits.plan_name || '');
        var pct = max > 0 ? Math.min(100, Math.round(used * 100 / max)) : 0;
        els.usageBar.style.width = pct + '%';
        if (max > 0 && used >= max) {
            els.usageBar.classList.add('at-cap');
            els.usageText.textContent += ' · Límite alcanzado';
        } else {
            els.usageBar.classList.remove('at-cap');
        }
    }

    function makeBadge(kind, source) {
        var b = document.createElement('span');
        b.className = 'vz-memory-badge' + (kind === 'preference' ? ' preference' : '');
        var label = kind === 'preference' ? 'Preferencia' : 'Hecho';
        if (source === 'auto') label += ' · Sugerido';
        b.textContent = label;
        return b;
    }

    function makeItem(memory) {
        var item = document.createElement('div');
        item.className = 'vz-memory-item';

        var main = document.createElement('div');
        main.className = 'vz-memory-main';
        var text = document.createElement('p');
        text.className = 'vz-memory-text';
        text.textContent = memory.content;
        main.appendChild(text);
        main.appendChild(makeBadge(memory.kind, memory.source));

        var actions = document.createElement('div');
        actions.className = 'vz-memory-actions';

        var editBtn = document.createElement('button');
        editBtn.type = 'button';
        editBtn.className = 'vz-memory-iconbtn';
        editBtn.title = 'Editar';
        editBtn.innerHTML = '<span class="material-symbols-outlined">edit</span>';
        editBtn.addEventListener('click', function () {
            startEdit(item, main, memory);
        });

        var delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.className = 'vz-memory-iconbtn danger';
        delBtn.title = 'Borrar';
        delBtn.innerHTML = '<span class="material-symbols-outlined">delete</span>';
        delBtn.addEventListener('click', function () {
            if (delBtn.classList.contains('armed')) {
                delBtn.disabled = true;
                api('DELETE', '/insights/api/memory/' + memory.id)
                    .then(function (res) {
                        if (res.ok && res.data.success) {
                            load();
                        } else {
                            showError('No pude borrar ese recuerdo. Inténtalo de nuevo.');
                            load();
                        }
                    })
                    .catch(function () {
                        showError('Sin conexión para borrar el recuerdo.');
                        delBtn.disabled = false;
                    });
            } else {
                delBtn.classList.add('armed');
                delBtn.textContent = '¿Borrar?';
                setTimeout(function () {
                    delBtn.classList.remove('armed');
                    delBtn.innerHTML = '<span class="material-symbols-outlined">delete</span>';
                }, 2600);
            }
        });

        actions.appendChild(editBtn);
        actions.appendChild(delBtn);
        item.appendChild(main);
        item.appendChild(actions);
        return item;
    }

    function startEdit(item, main, memory) {
        var wrap = document.createElement('div');
        wrap.className = 'vz-memory-edit';
        var input = document.createElement('input');
        input.type = 'text';
        input.maxLength = 300;
        input.value = memory.content;

        var save = document.createElement('button');
        save.type = 'button';
        save.className = 'save';
        save.textContent = 'Guardar';
        save.addEventListener('click', function () {
            var content = input.value.trim();
            if (!content) {
                showError('El recuerdo no puede quedar vacío.');
                return;
            }
            save.disabled = true;
            api('PATCH', '/insights/api/memory/' + memory.id, { content: content })
                .then(function (res) {
                    if (res.ok && res.data.success) {
                        showError(null);
                        load();
                    } else {
                        showError((res.data && res.data.message) || 'No pude guardar el cambio.');
                        save.disabled = false;
                    }
                })
                .catch(function () {
                    showError('Sin conexión para guardar el cambio.');
                    save.disabled = false;
                });
        });

        var cancel = document.createElement('button');
        cancel.type = 'button';
        cancel.textContent = 'Cancelar';
        cancel.addEventListener('click', function () { load(); });

        wrap.appendChild(input);
        wrap.appendChild(save);
        wrap.appendChild(cancel);
        item.replaceChild(wrap, main);
        input.focus();
        input.setSelectionRange(input.value.length, input.value.length);
    }

    function render(data, limits) {
        state.enabled = data.enabled !== false;
        state.limits = limits;
        setSwitch(state.enabled);
        renderUsage();
        els.list.innerHTML = '';
        (data.active || []).forEach(function (m) {
            els.list.appendChild(makeItem(m));
        });
        els.empty.hidden = (data.active || []).length > 0;
        els.offNote.hidden = state.enabled;
        els.input.disabled = !state.enabled;
        els.addBtn.disabled = !state.enabled;
    }

    function load() {
        showError(null);
        api('GET', '/insights/api/memory')
            .then(function (res) {
                if (res.ok && res.data.success) {
                    render(res.data.data, res.data.limits);
                } else {
                    showError('No pude cargar tu memoria.');
                }
            })
            .catch(function () {
                showError('Sin conexión para cargar tu memoria.');
            });
    }

    function init() {
        els.toggle = $('settings-memory-toggle');
        els.list = $('memory-list');
        els.empty = $('memory-empty');
        els.input = $('memory-new-input');
        els.addBtn = $('memory-add-btn');
        els.error = $('memory-error');
        els.offNote = $('memory-off-note');
        els.usageText = $('memory-usage-text');
        els.usagePlan = $('memory-usage-plan');
        els.usageBar = $('memory-usage-bar');
        if (!els.list || !els.toggle) return;

        var btnOpen = $('btn-settings');
        if (btnOpen) btnOpen.addEventListener('click', load);

        els.toggle.addEventListener('click', function () {
            var next = !state.enabled;
            setSwitch(next);
            api('PUT', '/insights/api/memory/settings', { enabled: next })
                .then(function (res) {
                    if (res.ok && res.data.success) {
                        state.enabled = next;
                        load();
                    } else {
                        setSwitch(state.enabled);
                        showError('No pude cambiar el interruptor.');
                    }
                })
                .catch(function () {
                    setSwitch(state.enabled);
                    showError('Sin conexión para cambiar el interruptor.');
                });
        });

        function submitNew() {
            var content = (els.input.value || '').trim();
            if (!content) return;
            els.addBtn.disabled = true;
            api('POST', '/insights/api/memory', { content: content })
                .then(function (res) {
                    if (res.ok && res.data.success) {
                        els.input.value = '';
                        showError(null);
                        load();
                    } else {
                        showError((res.data && res.data.message) || 'No pude guardar ese recuerdo.');
                        els.addBtn.disabled = !state.enabled;
                    }
                })
                .catch(function () {
                    showError('Sin conexión para guardar el recuerdo.');
                    els.addBtn.disabled = !state.enabled;
                });
        }

        els.addBtn.addEventListener('click', submitNew);
        els.input.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                submitNew();
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    return { load: load };
})();
