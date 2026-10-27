# Rediseño Warm-Dark Veylix — Handoff de estado

**Rama:** `main` · **Estado:** rediseño en curso (dashboard + auth público; ver §4 y §5)
**Último commit incluido:** tooltips del sidebar a `fixed` (misma causa que el menú de perfil, §6.9)
**Trampa nueva:** §6.7 — si el JS reinyecta markup, el rediseño no está hecho (Categorías lo pagó)
**Fecha:** 2026-10-27

> Este documento es el punto de entrada para cualquier agente o persona que retome
> el rediseño. Describe **qué está hecho, con qué reglas, qué falta y qué trampas
> ya nos costaron un bug**. Todas las reglas de proyecto siguen en
> [AGENTS.md](../../AGENTS.md).

---

## 1. Cómo retomar en otra herramienta

El trabajo vive en el repo, no en el editor. Basta con:

```
Lee AGENTS.md y docs/02-GUIDES/GUIDE-11_Rediseno_Warm_Dark_Velzia.md.
Continúa el rediseño warm-dark Veylix por los últimos commits de main,
respetando los tokens de app/static/CSS/design_tokens.css y la anatomía
descrita (KPI row + bento 12-col + cards #1d1913).
```

Si cambias de **máquina**, primero `git push origin main` (ver §7).

---

## 2. Paleta exacta

Todo sale de `app/static/CSS/design_tokens.css` (Fase 0, commit `b2c3e0d`).
Los **nombres** de variables son los legacy a propósito: 78 templates las leen.

| Token | Valor | Uso |
|-------|-------|-----|
| `--bg-deep` | `#14110c` | Fondo de página, headers sticky (`bg-[#14110c]/90 backdrop-blur`) |
| `--bg-surface` | `#1d1913` | **Toda card.** Es el color que más se repite en el rediseño |
| `--bg-surface-hover` | `#262019` | Hover de superficies |
| `--primary` | `#eebf4e` | Ámbar. Acento único: labels, iconos, botón primario |
| `--primary-strong` | `#d9a12e` | Hover/estado activo del ámbar |
| `--on-primary` | `#1f1809` | Texto sobre ámbar |
| `--success` | `#3ecf8e` | Confirmado, cobrado, caja abierta |
| `--danger` | `#e8785a` | Cancelado, error |
| `--info` | `#7cc0f0` | Entregado, promedio por pedido |
| `--text-main` | `#efe9dc` | Texto principal (crema, no blanco puro) |
| `--text-muted` | `#b3aa97` | Texto secundario |
| `--text-dim` | `#8a8272` | Texto terciario |
| `--border-subtle` | `rgba(239,233,220,0.06)` | Borde de cards (`border-white/[0.06]`, mismo valor) |
| `--radius-card` | `18px` | Cards |
| `--radius-inner` | `9px` | Elementos internos (en la práctica se usan `rounded-lg`/`rounded-xl`) |

**Chips translúcidos** (fondo 12–14 % + texto sólido, nunca relleno):

```html
style="background: rgba(238,191,78,0.12); color: #eebf4e;"   <!-- ámbar / pendiente -->
style="background: rgba(62,207,142,0.12); color: #3ecf8e;"   <!-- verde / confirmado -->
style="background: rgba(124,192,240,0.12); color: #7cc0f0;"  <!-- azul / entregado -->
style="background: rgba(232,120,90,0.12); color: #e8785a;"   <!-- rojo / cancelado -->
```

Tipografía: `Manrope` para todo (headings 800, cifras `font-black tracking-tight`).
Iconografía: **Material Symbols Outlined** (`<span class="material-symbols-outlined">`), nunca emojis.

---

## 3. Anatomía compartida (aplicar a toda pantalla)

1. **Contenedor**
   `max-w-[1600px] mx-auto px-4 md:px-8 lg:px-10 pb-16 pt-6 md:pt-8`
2. **Header** — H1 `text-xl md:text-2xl lg:text-3xl font-black tracking-[-0.04em] text-white`
   + subtítulo `text-sm text-zinc-400`. En Pedidos va en `<header>` sticky
   `bg-[#14110c]/90 backdrop-blur border-b border-white/[0.06]`.
3. **KPI row** — `grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6`, cada card con
   icono en cuadro tintado `w-8 h-8 rounded-lg` + label `text-[11px] font-black uppercase tracking-widest text-gray-500`
   + cifra `text-3xl md:text-4xl font-black text-white tracking-tight`.
4. **Bento grid** — `grid grid-cols-1 lg:grid-cols-12 gap-3 md:gap-4 lg:gap-5`.
   Toda sección dentro del grid **debe** declarar su `lg:col-span-N`
   (omitirlo la colapsa a 1/12 → bug ya corregido en `507309a`).
   **Excepción:** pantallas cuyo panel abre/cierra el JS cambiando clases
   (Categorías) mantienen el contrato `md:grid-cols-1` → `md:grid-cols-[1fr_380px]`;
   ahí no se usa 12-col para no pelear con el JS.
5. **Card** — `bg-[#1d1913] rounded-[18px] border border-white/[0.06] p-4 md:p-5 shadow-lg shadow-black/10`.
   Sin gradientes, sin glassmorphism salvo el `.glass-surface` legacy.
6. **Estados** — siempre **texto + color**, nunca solo color (accesibilidad).
7. **Botón primario** — `bg-[#eebf4e] hover:bg-[#f2ca6b] text-[#1f1809] font-black`
   con `min-h-[44px]` en móvil.
8. **FAB** — usa `.vz-fab` de `app/static/CSS/dashboard.css` (icono + label, no icono mudo).

---

## 4. Pantallas terminadas

### 4.1 Inicio — `app/template/dashboard/index.html` (482 líneas)

- Hero con saludo (`narrative`) + veredicto comparativo (`comparative`), chips de rango Hoy/Este mes y toggle de tienda abierta/cerrada.
- **KPI row de 4**: Has vendido hoy (ámbar) · Cobrado hoy (verde, con alerta "Falta cobrar $X" → Caja) · Por confirmar (ámbar, ancla `#atencion`) · Entregados hoy (azul → Pedidos).
- **Se eliminaron** los 3 contadores redundantes que duplicaban el KPI row.
- Bento 12-col: primeros pasos (solo si `first_steps.completo == false`), gráficas asimétricas 3:2 (`lg:col-span-8` / `lg:col-span-4`), pedidos por estado.
- Charts en `app/static/js/` con paleta nueva (commit `f421339`).

### 4.2 Pedidos — `orders.html` + `_orders_list.html` + `_orders_table.html`

- **Desktop (`lg+`)**: "Order Book" — card `#1d1913` con header (label ámbar `Order Book` + `Pedidos de hoy` + contador), tabla con columnas Pedido · Cliente · Productos · Total · Estado · Acción.
  - Fila clickeable: `tr[data-order-id]` + `data-search="#pedido cliente"` → abre `openOrderDetail(id)`.
  - Chip de estado por fila; acciones **contextuales**: `Confirmar` (pendiente) / `Entregar` (confirmado) / `Reabrir` (cancelado) / `Completado` (entregado).
  - Fila atenuada según estado: cancelado `opacity-60` + `line-through`, entregado `opacity-75 hover:opacity-100`.
- **Móvil (`< lg`)**: listas por estado (`_orders_list.html`), no tabla.
- **Buscador live** en el header (`#orders-search` → `filterOrdersTable()` en `orders-page.js`) que filtra filas por `data-search`.
- **Panel de detalle** (`#order-detail-panel`, 380 px, `md:flex` + `sticky top-24`) cargado por AJAX (`order-detail-panel.js`).
- Botón de orden (`#sort-toggle-btn`) y de sonido (`#sound-toggle-btn`) **dicen su estado** ("Más antiguos", "Sin sonido"), no son iconos mudos.
- Modal de confirmación propio (`#order-confirm-modal`) reemplaza `confirm()` nativo.

### 4.3 Caja — `cash_register.html` + `_cash_orders_table.html`

- **KPI row de 4**: Cobrado · Pedidos cobrados · Promedio por pedido · Pendientes de cobro.
- **Bento 8/4**: izquierda = filtros (7 rangos: Hoy, Ayer, 7 días, 30 días, Mes pasado, Este año, Personalizado, con validación `#custom-range-error`) + Order Book de cobrados (Pedido · Cliente · Método · Total · Detalle) + lista móvil; derecha = Pendientes de cobro (con badge y "Registrar pago") + Cierres anteriores.
- El `<tbody>` lo llena **el JS** (`cash-register.js` → `renderOrders`); el HTML es solo un shell.
- Botón flotante "Cerrar caja" + modal de cierre con resumen y advertencia de irreversibilidad.
- FAB "Asistente" (Copilot de Caja) en `cash-register-copilot.js` + `.css`.

### 4.4 Mesas — `tables.html` + `js/tables-qr.js`

- **KPI row de 4**: Mesas (ámbar, `tables|length`) · Capacidad total (verde, suma de `table.capacity`, muestra `—` + "Sin capacidad definida" si ninguna la tiene) · Pedidos por QR ("Activado" / "Bloqueado" según `has_table_qr_access`) · Menú digital (enlace al menú público Astro, `target="_blank"`; si no hay mesas, tarjeta informativa sin enlace).
- **Bento 8/4**: izquierda = grid de tarjetas de mesa (1 col móvil, 2 desde `sm`), cada una con nombre, `Mesa nº id`, capacidad si existe, chip verde "Activa", botón `Ver QR` y `Eliminar`. Derecha = visor QR (`#qr-section`, sticky) con placeholder y tarjeta activa: QR **sobre fondo blanco** (es lo que lo hace escaneable), enlace del menú copiable y descarga.
- **Móvil (< lg)**: el visor no existe; `handleQRClick` en `tables-qr.js` corta en `window.innerWidth < 1024` y navega a `tables.qr`.
- **Sin plan**: se mantiene el blur + overlay de upsell (`premium-lock-container`), ahora warm-dark; el botón `Eliminar` queda inerte por `pointer-events-none` (igual que antes).
- **Refactor incluido**: `handleQRClick`, `clearTableQR` y `copiarURLMenu` salieron del `<script>` inline a `app/static/js/tables-qr.js` (mismos nombres, expuestos en `window` para los `onclick`), y se eliminó el `<style>` que forzaba `#qr-section` — ahora basta `hidden lg:block` (verificado en `output.css`). También se corrigió el markup del botón `Eliminar`, que tenía el `>` de cierre ausente y el icono duplicado.

### 4.5 Categorías — `categories.html` + `category_form.html` + `js/categories*.js` + `CSS/categories.css`

- **KPI row de 4**: Categorías (ámbar) · Activas (verde) · Inactivas (rojo, cifra en gris si es 0) · Con foto (azul, con "faltan N por poner"). Las cuentas salen de la lista que ya manda el route.
- **Lista de cards** (`#categories-list`, una columna): miniatura o inicial tintada, nombre, chip de estado, descripción, switch de visibilidad y acciones (editar/eliminar). Edit en desktop abre el panel; en móvil navega a `categories.edit`.
- **Panel lateral** (`#category-form-panel-wrapper`, 380 px, lo muestra el JS añadiendo `md:block` y expandiendo `#categories-grid` a `md:grid-cols-[1fr_380px]`) — por eso el grid **no** usa `lg:grid-cols-12` como Caja/Mesas: el contrato con `categories-dashboard.js` es de dos clases exactas.
- **Chips** `.cz-chip--on` / `.cz-chip--off` viven en `app/static/CSS/categories.css` (12 % de fondo, texto sólido). El JS solo intercambia `className` entre esas dos variantes.
- **KPIs en vivo**: `updateCategoryCount()` recalcula total/activas/inactivas/con foto desde el DOM, así que crear, borrar o apagar una categoría no deja números viejos.
- `category_form.html` (página aparte, la usa el móvil) quedó con header sticky, card `#1d1913` e inputs `#14110c`.

### 4.6 Productos — `products.html` + `products_category.html` + `product_form.html` + 8 parciales

- **`products.html` 536 → 86 líneas** (`f6079b6`), sin cambiar una sola clase (se comparó el HTML renderizado normalizado de los 4 estados: con productos, búsqueda, vacío y categorías). Parciales: `_products_kpi`, `_products_toolbar`, `_products_category_grid`, `_products_search_results`, `_products_list`, `_product_row`, `_products_empty_state`, `_products_modifiers_panel`, `_product_modifiers_modal`.
- **Una sola fila de producto**: `_product_row.html` la usan la búsqueda (`row_key='search'`), la vista Todos (`row_key='all'`) y `products_category.html` (`row_key='cat'`). `row_blocked` (cupo del plan lleno) la atenúa y deshabilita el switch.
- **KPI row de 4**: Productos · Activos · Agotados · Del plan (usa `current_active_count` / `plan_limits.max_products`).
- **Chips `.vz-chip`** promovidos a `CSS/dashboard.css` (`--on` / `--off` / `--warn`) porque los comparten Productos, Categorías y próximamente Mesas.
- **`product_form.html`**: header con volver arriba (`arrow_back`), columna de foto 260 px + card de datos, card «Estado y etiquetas» con los **5 toggles** vía el macro `components/field_toggle.html`, y eliminar como botón fantasma rojo. El `<script>` inline de la vista previa salió a `js/product-form.js`; `CSS/dashboard/products.css` (el viejo, en naranja) se **borró** en `(E5b)` tras comprobar que nadie lo cargaba.
- **`products_category.html` 373 → 133 líneas**: header, misma fila compartida, paginación y FABs.

### 4.7 Suscripción — `subscription.html` + shell `settings_layout.html`

- **Shell de Ajustes** (`settings_layout.html`, lo usan 6 pantallas): header flotante con volver arriba en vez de la barra blanca `sticky`, nav lateral en card `#1d1913` (`sticky top-6`), y el `<style>` inline de `#mobile-nav-toggle` movido a `CSS/settings.css` (archivo nuevo, lo carga el layout).
- **Banners de estado**: `dormant` (azul `#7cc0f0`) y `cancellation_pending` (ámbar) sobre `#1d1913`, con su CTA.
- **Plan actual**: chip por plan (`.vz-chip--plan-emprendedor|crecimiento|trial|elite`, en `settings.css`) + 6 características en grid de 2; las no incluidas se ven grises y con el texto "No incluido en tu plan actual".
- **Estado y facturación**: miembro desde · vencimiento · estado, este último con `.vz-chip` según `sub_status.status` (verde activo, ámbar cancelación, rojo el resto). **No** se usa `sub_status.badge_class`: son clases `bg-*-100` de tema claro y, al venir de Python, Tailwind no las compila.
- **Elegir plan**: las 3 tarjetas salen de `plans` que arma el route desde `PLAN_LIMITS` / `AI_TOKEN_LIMITS` (`dashboard.py`). Antes precio y créditos estaban duplicados en el HTML. El acento de cada plan es una custom property en `.vz-plan-card--<key>` (tampoco se construyen clases Tailwind desde Jinja).
- `CSS/subscription.css` (badges naranja legacy) ya no se enlazaba desde el template y se **borró** en `(E5b)`, junto con `CSS/dashboard/products.css`. Sus clases (`plan-badge`, `lock-card-animation`) no las usaba ningún template; `.premium-blur`, que sí usa `qr_page.html`, vive también en `dashboard.css`.

### 4.8 Equipo — `team.html` + `CSS/team.css` + `js/team.js`

- **KPI row de 4**: Empleados (ámbar, `current_count`) · Meseros (azul, cuenta por `emp.role`) · Cajeros (verde, idem) · Cupo del plan (`actual/máximo`, en rojo cuando `limit_reached`, "Sin límite" si el plan no limita). El recuento se calcula en el template con un `namespace`, sin tocar el route.
- **Bento 8/4**: izquierda = formulario de alta (oculto, lo abre `toggleAddForm`) + lista de empleados en una card con `divide-white/[0.06]`; derecha = enlace de acceso del equipo (`login_url`) con botón Copiar, y card de upsell **solo** cuando el plan está lleno.
- **Chips**: rol con `rgba(...)` inline (mesero azul `#7cc0f0`, cajero verde `#3ecf8e`), estado con `.vz-chip--on/--off`, bloqueado con rojo `#e8785a`. Todos con texto, nunca solo color.
- **Se eliminó el doble tema**: fuera `bg-white dark:bg-[#141414]`, `dark:border-[#262626]` y el botón con `style="background: {{ brand }}"` (ahora el acento ámbar es el único).
- **CSS/JS inline fuera**: el `<style>` de `#mobile-nav-toggle` vive en `CSS/team.css` y las funciones (`copyLoginUrl`, `togglePinForm`, `toggleAddForm`, `openConfirmModal`, `closeConfirmModal`) en `js/team.js`, expuestas en `window` para los `onclick`. Mismos IDs de formularios (`pin-form-*`, `deactivate-form-*`…) y del modal (`#confirm-modal`): cero cambios de contrato.

### 4.9 Shell global

- `base.html` reducido de 569 → 380 líneas (`3e8254e`): CSS movido a `app/static/CSS/base.css`, viewport fix a `viewport-fix.js`. Hoy son 380 líneas.
- Sidebar flotante `rounded-2xl` con margen interno estilo Veylix; activo por `.nav-active` (desacoplado de clases Tailwind) en `sidebar.js`.
- Navegación móvil warm-dark; grupos del menú con **Material Symbols** en vez de emojis (`cdcee5d`).

---

### 4.10 Login y `/planes` (auth público) — `auth/index.html`, `auth/plans.html`

- **Login** (`index.html` + `auth.css` + `auth_index.css` + `js/auth_index.js`): conserva el split-screen (robot + light trails a la izquierda, card a la derecha), ahora en warm-dark: fondo `#14110c`, card `#1d1913` sólida (sin glassmorphism) con radio 18px, orbes y trails ámbar, texto crema `#efe9dc` / `#b3aa97` / `#8a8272` y **Manrope** (antes Plus Jakarta Sans).
- **El tema de Clerk vive en `js/auth_index.js`**: `colorText #efe9dc`, `colorInputBackground #14110c`, botón primario ámbar, inputs `#14110c` con borde crema al 8 % y `min-h-[44px]`. Las pantallas que el SDK inyecta (spinner de sync, "no tienes cuenta", error de red) se migraron en el mismo archivo — si no, quedan grises sobre el fondo nuevo (trampa §6.7).
- El título de la card se ve también en móvil: estaba `hidden md:block` y el header de Clerk va oculto, así que en el teléfono la pantalla no tenía H1 visible.
- **`/planes`** (`plans.html` + `plans.css`): header centrado con H1 `font-black tracking-[-0.04em]` y segunda línea en ámbar **sólido** (se eliminó el `linear-gradient`), grid `1 / 2 / 4` columnas (`3` cuando el trial vencido oculta la card gratuita) y `.plan-card` con radio 18px, borde crema al 6 % y hover `#262019`.
- **Un solo acento**: Crecimiento es la única CTA ámbar (`btn-primary`); trial, Emprendedor y Élite usan `btn-secondary`. Antes trial y Crecimiento competían con dos botones naranjas rellenos.
- Semántica de color: check verde `#3ecf8e` = incluido, ámbar = créditos IA. Fuera el morado de Élite y el precio con gradiente: el énfasis es `<strong>` en crema (`#efe9dc`).
- El badge deja de ser `⭐ Más Popular` (emoji + gradiente) → chip ámbar sólido con `star` de Material Symbols. `plan-tag` desapareció (lo reemplaza la línea "Luego $50.000/mes") y el trial usa la misma anatomía que las otras cards para que los divisores alineen entre columnas.
- Avisos flash: `.plan-flash--warn/--error/--info` en `plans.css` y `components/flash_messages.html` (solo lo usan pantallas de auth) dejaron las clases claras `bg-green-50`/`text-green-600` por chips translúcidos al 12 % con el color como refuerzo, siempre con texto.
- **Contratos intactos**: mismas rutas (`auth.login`, `auth.plans`, `auth.register`, `auth.renew`, `auth.logout`), mismos `{% if %}` de sesión y los textos que buscan las pruebas ("Comenzar prueba gratis", "Ya usaste tu prueba", "Salir").

> ⚠️ `auth.css` es compartido con `register_setup.html` y `register_verify.html`. Al migrar sus tokens (naranja → ámbar, Manrope) esas dos pantallas heredan el tema, pero **no** se rediseñaron: siguen siendo formularios de un paso, sin KPI row ni bento.

### 4.11 Portal de empleado (login + POS) — `employees/*`

- **Cuatro pantallas**: login por PIN, POS de crear pedido, POS de editar y detalle. Caja y mesero **siguen pendientes** (ver §5).
- **Piezas compartidas** (antes cada template repetía `<head>`, barra superior y el POS entero): `employees/_portal_head.html`, `employees/_portal_header.html` y `employees/_pos_form.html`. Tailwind va por CDN (estas pantallas no cargan `output.css`) y los tokens + componentes `ep-*` viven en `CSS/employee-portal.css`, que es lo que consumen también las filas que pinta el JS.
- **Una sola copia del POS**: `order_create_pos.html` y `order_edit_pos.html` quedaron como cáscaras que declaran `pos_action`, `pos_submit_label`, `pos_submit_icon`, `pos_show_customer`, `pos_idempotency` y `pos_initial_items`. El menú expone `data-pid` / `data-name` / `data-price`; antes el de editar deducía nombre y precio **parseando el `onclick` con una regex**.
- **`js/pos-cart.js`** compartido: carrito, total, buscador, bloqueo anti doble toque (3 s) e idempotencia (solo al crear). Las filas se arman con `createElement` + `textContent` en vez de `innerHTML` con el nombre del producto sin escapar (era un XSS del dueño contra su empleado).
- **`js/pos-order-detail.js`**: confirmar/entregar y la cancelación de dos toques. Antes `changeStatus` vivía inline y dependía del global `event`, que solo existe en Chrome al usar `onclick`.
- **Ámbar siempre**: estas cuatro pantallas ya no pintan `restaurant.brand_color` (decisión de producto). Caja y mesero lo conservan hasta su pase, así que hoy el portal mezcla acento ámbar (login/POS/detalle) con el color de marca (caja/mesero).
- **Contratos que no se tocaron**: `meta[name=csrf-token]`, `#pos-form`, `#items-json`, `#idempotency-key` (solo crear), el formato `{{ item.quantity }}x` y `{{ order.total | currency }}` del detalle, y la ausencia de datos de pago en el detalle. Cubierto por `TestPosPagesRender` en `tests/test_employees.py` (config JSON del carrito, precarga al editar y `data-*` del menú).

---

## 5. Pantallas pendientes

| Pantalla | Archivo | Por qué cuesta |
|----------|---------|----------------|
| **Formularios de pedido** | `order_create.html` (222), `order_edit.html` (151), `order_detail.html` (271), `_order_detail_fragment.html` (189) | Siguen con `#0f0f10`/`#262626`. El fragmento alimenta el panel AJAX de Pedidos: si lo cambias, revisa `order-detail-panel.js`. |
| **Ajustes / perfil** | `settings.html`, `settings_layout.html`, `profile_form.html`, `change_email.html`, `notifications.html`, `logros.html`, `qr_page.html` | Doble tema, inputs claros. |
| **Portal de empleado (resto)** | `employees/cashier.html`, `employees/waiter.html` | Siguen con `#0a0a0a`/`#141414` y pintan `brand_color`. Pasan al esquema de `CSS/employee-portal.css` + parciales cuando se retomen. |
| **Legal / emails** | `auth/privacy.html`, `auth/terms.html` (cargan `CSS/login.css`), `email/*`, `rewards/*`, `CSS/legal.css` | Siguen con `#f97316`. El login y `/planes` **ya** están hechos (§4.10); esto es lo que queda del bloque público. |

**Detalle residual dentro de pantallas ya hechas** (polish, no urgente): `index.html` conserva `#0f0f10` en el selector Hoy/Este mes y en el toggle de tienda; `cash_register.html` conserva `#0a0a0a`/`#262626` en inputs de fecha y buscador. Son neutros del tema viejo, se ven "más fríos" que `#14110c`/`#1d1913`.

---

## 6. Trampas ya pagadas (no repetirlas)

### 6.1 Encoding UTF-8 en batches PowerShell

Los reemplazos masivos con `Get-Content`/`Set-Content` de PowerShell en Windows
guardaron **CP-1252** y rompieron acentos y emojis en 61 archivos (`f0a024c`):
`Vacío` → `VacÃ­o`, `—` → `â€"`.

**Regla:** para editar en lote usar `-Encoding utf8` explícito, o mejor
`python -c` / `perl -i` / el editor. Verificar después con
`git diff --stat` + buscar `Ã`, `â€`, `Â` en el diff. Los archivos actuales ya
usan entidades HTML (`&#x00ED;`, `&#x2014;`, `&#x00F1;`) en texto Jinja sensible.

### 6.2 Tablas Jinja: `<tbody>` fijo para el JS

Bug de Caja (`6e1389e`): la tabla vivía dentro de un `{% if %}` y, con la lista
vacía, el `{% include %}` no emitía `<tbody>` → `querySelector('tbody')` devolvía
`null` y la pantalla se quedaba en "Cargando pedidos…" para siempre.

**Regla:** si el JS inyecta filas, la tabla debe ser un **shell estático**
(card + `thead` + `tbody` con una fila "Cargando…"), y el `{% if %}` va **dentro
del render del JS** o en la lista móvil, nunca envolviendo la tabla.
Y los helpers JS no se escriben inline en Jinja: archivos en `app/static/js/`.

### 6.3 Emojis → Material Symbols

Emojis en navegación y grupos del menú se ven distintos en cada SO y rompen el
look premium. Migrados a `<span class="material-symbols-outlined">` (`cdcee5d`).
Quedan emojis en textos narrativos del dashboard (`&#x1F195;`, `▲`, `⚠`) — ahí
están bien, son contenido, no chrome.

### 6.4 El AJAX de Pedidos no debe destruir el panel de detalle

`_orders_list.html` se re-renderiza completo en cada refresh en tiempo real.
Si el panel `#order-detail-panel` queda **dentro** del fragmento, el refresh lo
borra con el detalle abierto (`49af84d`). El panel vive en `orders.html`, fuera
del contenedor que refresca.

### 6.5 Archivos de 500+ líneas

`products.html` (502) supera el umbral. Antes de
modificarlo: reportar tamaño, proponer división y **esperar confirmación**
(AGENTS.md, "⚠️ REGLA: Archivos de 500+ líneas"). En la práctica lo natural es
extraer parciales `_products_*` siguiendo el patrón de `_orders_table.html` /
`_cash_orders_table.html`. `index.html` quedó en 482 (al filo: si crece ~20
líneas, entra al umbral).

### 6.6 Comillas y em-dash en Jinja

`—` literal dentro de una expresión Jinja puede auto-escaparse a `&#x2014;`
(`d8674df`). Usar la entidad directamente o `| safe` con criterio.

### 6.7 El JS que reinyecta markup arrastra el tema viejo

Categorías reveló un patrón que va a repetirse: `categories-dashboard.js`
insertaba la tarjeta de una categoría recién creada **y** el estado vacío con las
clases del tema anterior (`bg-white dark:bg-[#141414]`). El template se veía
nuevo y la tarjeta nueva aparecía clara.

**Regla:** una pantalla no está terminada hasta que el JS que genera markup
tiene exactamente el mismo markup que Jinja. Antes de dar por buena la pantalla,
busca en su JS las plantillas literales (`const html = \`...\``) y los
`className =` con colores. Se corrigió en `products.js`, `modifiers-modal.js` y
`products-dashboard.js` durante Productos E3.

### 6.9 `overflow-hidden` en el sidebar recorta lo que sale de la tarjeta

`#desktop-sidebar` es una tarjeta flotante con `overflow-hidden`. Todo lo que
se posiciona por fuera (`left-full` / `bottom-full`) **se dibuja y se recorta**.
Así, el menú del avatar (`#sidebar-dropdown`) abría invisible: el botón parecía
muerto. Se resolvió con `position: fixed` + coordenadas calculadas en
`sidebar.js` (`positionDropdown()`, recalculadas al redimensionar).

Los **tooltips de los ítems del menú** (`[data-sidebar-tip]`) tenían el mismo
problema: al colapsar el sidebar (estado por defecto) los nombres no se veían.
Ahora también son `fixed`, `sidebar.js` les pasa las coordenadas del enlace
(`positionTip()`) al `mouseenter`/`focus`, y se ocultan con
`sidebar-expanded:hidden` cuando el menú está abierto (ahí ya se lee el nombre).

**Cómo verificar este tipo de bug sin clic manual:** renderiza la página con
`create_app()` + `jinja_env.get_template(...).render(...)`, sírvela con un
`http.server` que mapee `/static/` a `app/static/`, y ábrela con Chrome
`--headless=new --dump-dom`. Un script en la página dispara
`new MouseEvent('mouseenter')`, fuerza `opacity`/`pointer-events` (el
`pointer-events-none` hace invisible el elemento para `elementFromPoint`) y
devuelve `getBoundingClientRect()` + `elementFromPoint()` en un `<pre>`.
Con eso se comprueba que el elemento sale del aside y que se pinta encima.

### 6.12 Una vista sin `return` da 500 aunque el cambio se guarde

El switch Activo/Inactivo de Productos hacía `PUT /products/<id>/status`, el
producto **sí** se apagaba en la base de datos y aun así el navegador recibía
500: en `update_status` el `return` de éxito había quedado como código muerto
debajo de `toggle_sold_out`. Flask lanza "view function did not return a valid
response", el JS revierte el switch y el usuario ve un error mientras el
dato quedó cambiado.

**Regla:** un endpoint que muta estado necesita su `return` en **todas** las
ramas; los bloques después de un `return` son sospecha de código muerto, no
estilo. Cubierto por `tests/test_product_status_toggle.py` (el test se verificó
contra la versión con el bug: falla sin el fix).

El CSRF de la app se valida en un `before_request` manual que no mira
`WTF_CSRF_ENABLED`; para probar un PUT/POST en tests hay que generar el token
con `flask_wtf.csrf.generate_csrf()` y mandarlo en `X-CSRFToken`.

### 6.11 IDs duplicados en el DOM: `getElementById` actualiza la copia oculta

`products.html` renderiza la búsqueda y la vista "Todos" **a la vez** (una
oculta). Con IDs como `status-badge-{{ id }}` o `product-img-{{ id }}` había dos
nodos con el mismo id y `getElementById` devolvía el primero: al guardar el
toggle el chip cambiaba en la lista que el usuario **no** estaba viendo.

Se migró a hooks por atributo —`data-product-status`, `data-product-img`,
`data-sold-out-chip`— que el JS resuelve con `querySelector`.

**Regla:** dentro de un template que renderiza dos variantes del mismo dato, un
`id` solo puede vivir en el contenedor único; para lo repetido, `data-*`.

### 6.10 CSS/JS nunca inline

Todo el rediseño usa clases Tailwind en el HTML + archivos en `app/static/CSS|js`.
Recordar `npm run build:css` (Tailwind 4, sin `tailwind.config.js`) antes de ver
clases nuevas en el navegador.

---

## 7. Antes de cerrar el portátil

1. **`git push origin main`** si `git status` muestra commits adelante de `origin/main`.
   Los commits sin pushear no sobreviven a un cambio de máquina (sí sobreviven a un
   cambio de herramienta en la misma máquina).
2. `.playwright-mcp/` (capturas de Playwright MCP) está **sin trackear** y no
   debería entrar al commit: añadirlo a `.gitignore` o borrar los archivos.
3. `Documentacion/` también está sin trackear — decidir si entra al repo.
4. Verificar que `npm run build:css` corrió después del último cambio de clases
   (revisa la fecha de `app/static/CSS/output.css`).

---

## 8. Historial del rediseño (referencia rápida)

| Commit | Qué hizo |
|--------|----------|
| `b2c3e0d` | Fase 0 — tokens warm-dark (vars backward-compatible) |
| `3e8254e` | Fase 1 — `base.html` 569→380, extrae `base.css` y `viewport-fix.js` |
| `cc4fb43` | Fase 1 — sidebar flotante + nav móvil + `.nav-active` |
| `f421339` | Fase 2a — dashboard index a warm-dark, Chart.js con paleta nueva |
| `6aaab75` | Fase 2b — migración naranja→ámbar en 51 templates |
| `d909680` | Fase 2c — migración en 15 JS + fix `.nav-active` |
| `f0a024c` | Fix mojibake UTF-8/CP-1252 en 61 archivos |
| `1c71fac` | Fase 3 — bento grid del index |
| `507309a` | Fix sección sin `lg:col-span-12` colapsada a 1/12 |
| `49af84d` | Order Book en Pedidos + fix AJAX que borraba el panel de detalle |
| `ba094f9` | KPI row de Inicio, fuera contadores redundantes |
| `7426287` | Rediseño warm-dark completo (13 commits agrupados) |
| `1a721ce` | Order Book de Caja (KPI row, tabla, bento 8/4, modal) |
| `01d6f85`→`6e1389e` | Diagnóstico (logs) + fix del `<tbody>` faltante en Caja |
| `cdcee5d` | Emojis de grupos del menú → Material Symbols |
| `9443e8e` | Fase 4 — Mesas warm-dark (KPI row, bento 8/4, visor QR, JS a `tables-qr.js`) |
| `45fac12` | Fase 5 — Categorías warm-dark (KPI row, cards, panel, chips `cz-chip`, `categories.css`) + modal de borrado global |
| `f9cccdf` | Fix — menú del perfil: dropdown a `fixed` (el `overflow-hidden` del sidebar lo recortaba) |
| `898a329` | Fix — Categorías permite subir/quitar foto (el KPI "Con foto" era siempre 0) |
| `f6079b6` | Fase 6a — `products.html` 536→86 en 8 parciales (refactor puro, HTML idéntico) |
| `1f80fb2` | Fase 6b — Productos: header, KPI row de 4 y tarjetas de categoría |
| `e85dafb` | `.vz-chip` compartido en `dashboard.css` |
| `ede305a` | Fase 6c — fila de producto única, panel de combos y modal en warm-dark |
| (E4) | Fase 6d — `product_form.html` y `products_category.html` en warm-dark, `js/product-form.js` |
| (E5) | Fase 7 — Suscripción warm-dark + shell de Ajustes (`settings.css`, chips y cards de plan) |
| (E5b) | Fix — `PUT /products/<id>/status` devolvía 500 al cambiar el estado (return muerto); se borran `CSS/dashboard/products.css` y `CSS/subscription.css` |
| (E6) | Fase 8 — Equipo warm-dark (KPI row, bento 8/4, chips de rol/estado, `team.css` + `team.js`); `.vz-chip.hidden` para que el chip Agotado sí se oculte |
| (E7) | Fase 9 — Login y `/planes` warm-dark: tokens de `auth.css` a ámbar, tema de Clerk en `auth_index.js`, `/planes` con un único CTA ámbar, flash de auth a chips translúcidos |
| (E8) | Fase 10 — Portal de empleado: login + 3 formularios de pedido en warm-dark; parciales `_portal_head` / `_portal_header` / `_pos_form`, `employee-portal.css`, `pos-cart.js` y `pos-order-detail.js` |

---

## 9. Checklist de verificación (obligatorio por cada cambio)

Siempre en la raíz del repo, con la venv activa:

```powershell
# 1. Sintaxis de los templates tocados (parsea Jinja, detecta includes rotos)
.\.venv\Scripts\python.exe -c "from app import create_app; app=create_app(); [app.jinja_env.get_template(t) for t in ['dashboard/index.html']]; print('OK')"

# 2. Sintaxis de JS tocados
node --check app/static/js/mi-archivo.js

# 3. CSS (Tailwind 4 escanea templates: obligatorio si hay clases nuevas)
npm run build:css

# 4. Secretos
npm run audit:gitleaks

# 5. Suite completa SOLO si se tocó models/services/routes/utils/auth (ver AGENTS.md)
```

Reglas de oro para no repetir bugs:

- **Nunca** editar en lote con PowerShell `Get-Content`/`Set-Content` sin `-Encoding UTF8`
  (añade BOM y/o mojibake). Usar el editor o scripts Python.
- **Toda sección dentro de un bento grid 12-col necesita `lg:col-span-*`** (si falta → 1/12 de ancho).
- **Si el JS llena una tabla, la tabla debe existir en el HTML sin `{% if %}` alrededor** (shell con `<tbody>`).
- **No meter funciones JS dentro de Jinja** (`{{ formatCOP(...) }}` no existe).
- **Nada de emojis en chrome de UI** (menú, botones, labels): Material Symbols.
- Verificar en **móvil (< lg)** y **desktop (lg+)**: las tablas son `hidden lg:block`
  y necesitan su alternativa móvil (`lg:hidden`).

---

## 10. Prompt listo para pegar en otra herramienta

```
Continúa el rediseño warm-dark (inspirado en Veylix) de Velzia/Orderfox.

1. Lee AGENTS.md y docs/02-GUIDES/GUIDE-11_Rediseno_Warm_Dark_Velzia.md completos.
2. Revisa los últimos commits de main (cdcee5d y anteriores) para ver el estilo
   exacto ya aplicado.
3. La próxima pantalla pendiente es Mesas (app/template/dashboard/tables.html,
   233 líneas). Aplica la misma anatomía que Caja/Pedidos:
   KPI row de 4 cards + bento grid 12-col + cards #1d1913 con radius 18px,
   borde white/[0.06] y chips de estado translúcidos al 12%.
   Mantén mobile-first: si agregas tabla en desktop, deja lista/tarjetas en móvil.
4. No cambies IDs ni funciones que use el JS existente. Si el JS llena la tabla,
   deja un <tbody> fijo en el HTML.
5. Verifica con el checklist del §9 (parse Jinja, node --check, npm run build:css,
   gitleaks) y haz commit separado por pantalla.
6. Si un archivo supera las 500 líneas, repórtalo y espera confirmación antes de tocarlo.
```

Si la herramienta nueva no tiene acceso al historial de esta conversación, con
esos dos archivos + el repo tiene todo lo necesario. Las decisiones de diseño
(qué se replicó de Veylix y qué no) están en el §3 y §4 de este guide.
