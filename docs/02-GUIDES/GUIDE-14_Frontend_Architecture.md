# Arquitectura Frontend ÔÇö Velzia

> **Origen:** rescatado de la rama `facotize-velz` (2026-06-13). Verificar contra el estado actual antes de citarlo.

> **Stack:** Vanilla JS + Jinja2 (Flask) + React 19 (Next.js) + Tailwind CSS v4

## Ordenfox (Flask) ÔÇö Frontend Cl├ísico

### Estructura de Archivos JS

```
app/static/js/
Ôö£ÔöÇÔöÇ public/                  # M├│dulos del men├║ p├║blico (QR)
Ôöé   Ôö£ÔöÇÔöÇ cart-core.js         # L├│gica de carrito + localStorage
Ôöé   Ôö£ÔöÇÔöÇ checkout.js          # Address modal, processOrder, success
Ôöé   Ôö£ÔöÇÔöÇ detail-panel.js      # Panel detalle producto + modificadores
Ôöé   Ôö£ÔöÇÔöÇ interactions.js      # Interacciones del men├║ 3-panel
Ôöé   ÔööÔöÇÔöÇ menu-public.js       # ORQUESTADOR (147 l├¡neas, antes 657)
Ôö£ÔöÇÔöÇ api-client.js            # [REFACTOR] Fetch wrapper unificado
Ôö£ÔöÇÔöÇ toast.js                 # [REFACTOR] Sistema de notificaciones
Ôö£ÔöÇÔöÇ event-delegation.js      # [REFACTOR] Event delegation centralizado
Ôö£ÔöÇÔöÇ image-preview.js         # [REFACTOR] Preview de im├ígenes
Ôö£ÔöÇÔöÇ auth-common.js           # Auth: monkeypatch CSRF, showToast legacy
Ôö£ÔöÇÔöÇ cart.js                  # Carrito legacy (public_base.html)
Ôö£ÔöÇÔöÇ categories.js            # Toggle categor├¡as
Ôö£ÔöÇÔöÇ categories-dashboard.js  # CRUD dashboard categor├¡as
Ôö£ÔöÇÔöÇ dashboard.js             # Stats, gr├íficos, polling pedidos
Ôö£ÔöÇÔöÇ global-search.js         # B├║squeda global productos
Ôö£ÔöÇÔöÇ modal-delete.js          # Modal de eliminaci├│n
Ôö£ÔöÇÔöÇ modifiers-modal.js       # CRUD modificadores
Ôö£ÔöÇÔöÇ order-detail-panel.js    # Panel lateral detalle pedido
Ôö£ÔöÇÔöÇ orders-realtime.js       # Polling + BroadcastChannel + sonidos
Ôö£ÔöÇÔöÇ orders.js                # Filtros y toggle lista pedidos
Ôö£ÔöÇÔöÇ order_create.js          # Crear pedido manual
Ôö£ÔöÇÔöÇ order_detail.js          # Detalle pedido con actualizaci├│n
Ôö£ÔöÇÔöÇ products.js              # Toggle productos
Ôö£ÔöÇÔöÇ products-dashboard.js    # B├║squeda + paginaci├│n productos
Ôö£ÔöÇÔöÇ qr_pages.js              # Descarga de c├│digos QR
Ôö£ÔöÇÔöÇ subscription.js          # Gesti├│n suscripci├│n
Ôö£ÔöÇÔöÇ token-wheel.js           # Indicador de tokens AI
Ôö£ÔöÇÔöÇ tailwind.app.js          # Tailwind config dashboard
ÔööÔöÇÔöÇ tailwind.login.js        # Tailwind config login
```

### Mapa de Dependencias JS

```mermaid
graph TD
    subgraph "Dashboard Pages"
        DB[dashboard.html] --> DJ[dashboard.js]
        DB --> OR[orders-realtime.js]
        DB --> TW[tailwind.app.js]
        
        PR[products.html] --> PJ[products.js]
        PR --> PD[products-dashboard.js]
        PR --> MM[modifiers-modal.js]
        PR --> IP[image-preview.js]
        
        CT[categories.html] --> CJ[categories.js]
        CT --> CD[categories-dashboard.js]
        
        OD[orders.html] --> OJ[orders.js]
        OD --> OR
        OD --> ODJ[order_detail.js]
        
        TB[tables.html] --> QR[qr_pages.js]
        
        SB[subscription.html] --> SJ[subscription.js]
        
        ST[settings.html] --> MD[modal-delete.js]
    end

    subgraph "Shared Modules"
        AC[api-client.js]
        TT[toast.js]
        ED[event-delegation.js]
        IP[image-preview.js]
    end

    subgraph "Public Menu"
        MP[menu_public.html] --> MC[public/cart-core.js]
        MP --> MX[public/checkout.js]
        MP --> MD[public/detail-panel.js]
        MP --> MI[public/interactions.js]
        MP --> MU[public/menu-public.js]
    end

    subgraph "Auth Pages"
        AL[auth/index.html] --> AC[auth-common.js]
        AL --> TW
    end

    DJ --> AC
    DJ --> TT
    PJ --> AC
    PJ --> TT
    MM --> AC
    OR --> TT
```

### Template Hierarchy

```
template/
Ôö£ÔöÇÔöÇ common/
Ôöé   ÔööÔöÇÔöÇ base.html                  # ÔåÉ Layout principal (sidebar, header, scripts)
Ôöé
Ôö£ÔöÇÔöÇ public_base.html               # ÔåÉ Layout p├║blico (sin sidebar, carrito flotante)
Ôöé
Ôö£ÔöÇÔöÇ dashboard/
Ôöé   Ôö£ÔöÇÔöÇ index.html                 # Dashboard principal (extends base)
Ôöé   Ôö£ÔöÇÔöÇ productos.html             # Gesti├│n productos (extends base)
Ôöé   Ôö£ÔöÇÔöÇ categories.html            # Categor├¡as (extends base)
Ôöé   Ôö£ÔöÇÔöÇ orders.html                # Pedidos (extends base)
Ôöé   Ôö£ÔöÇÔöÇ order_detail.html          # Detalle pedido (extends base)
Ôöé   Ôö£ÔöÇÔöÇ order_create.html          # Crear pedido (extends base)
Ôöé   Ôö£ÔöÇÔöÇ tables.html                # Mesas (extends base)
Ôöé   Ôö£ÔöÇÔöÇ subscription.html          # Suscripci├│n (extends base)
Ôöé   Ôö£ÔöÇÔöÇ settings.html              # Configuraci├│n (extends base)
Ôöé   Ôö£ÔöÇÔöÇ profile_form.html          # Perfil (extends settings_layout)
Ôöé   Ôö£ÔöÇÔöÇ qr_page.html               # QR (extends base)
Ôöé   Ôö£ÔöÇÔöÇ product_form.html          # Form producto
Ôöé   Ôö£ÔöÇÔöÇ category_form.html         # Form categor├¡a
Ôöé   Ôö£ÔöÇÔöÇ products_category.html     # Productos por categor├¡a
Ôöé   Ôö£ÔöÇÔöÇ legal.html                 # T├®rminos legales
Ôöé   ÔööÔöÇÔöÇ ai_scan_redirect.html      # Redirect a Scanner IA
Ôöé
Ôö£ÔöÇÔöÇ public/
Ôöé   Ôö£ÔöÇÔöÇ menu_public.html           # Men├║ 3-panel (NO extiende public_base)
Ôöé   Ôö£ÔöÇÔöÇ menu_novedades.html        # Novedades
Ôöé   Ôö£ÔöÇÔöÇ menu_category_products.html # Productos por categor├¡a
Ôöé   Ôö£ÔöÇÔöÇ store_closed.html          # Restaurante cerrado
Ôöé   ÔööÔöÇÔöÇ footer.html                # Footer p├║blico
Ôöé
ÔööÔöÇÔöÇ auth/
    Ôö£ÔöÇÔöÇ index.html                 # Login
    Ôö£ÔöÇÔöÇ register_verify.html       # Registro paso 1
    Ôö£ÔöÇÔöÇ register_setup.html        # Setup cuenta
    Ôö£ÔöÇÔöÇ plans.html                 # Planes
    Ôö£ÔöÇÔöÇ payment.html               # Pago MP
    Ôö£ÔöÇÔöÇ forgot_password.html       # Olvid├® contrase├▒a
    Ôö£ÔöÇÔöÇ reset_password.html        # Reset contrase├▒a
    Ôö£ÔöÇÔöÇ logout_clerk.html          # Logout
    ÔööÔöÇÔöÇ sync_clerk.html            # Sync Clerk
```

### Global Context (inyectado en TODOS los templates)

```python
# Desde app/__init__.py ÔåÆ inject_global_data()
{
  'SUPPORT_PHONE': '+573000000000',
  'SUPPORT_EMAIL': 'soporte@velzia.com',
  'SCANNER_IA_URL': 'http://localhost:3000',
  'sub_status': { 'is_active': True, 'status': 'active', 'can_crud': True, ... },
  'user': <User object>,
  'is_admin': True,
  'restaurant': <Restaurant object>,
  'get_image_url': <function>  # Template global
}
```

### Patr├│n de Fetch (post-refactor)

```javascript
// api-client.js ÔÇö Fetch wrapper unificado
window.api = {
  async request(url, options = {}) {
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
    const headers = { 'X-Requested-With': 'XMLHttpRequest', ...options.headers };
    if (csrfToken) headers['X-CSRFToken'] = csrfToken;
    
    const res = await fetch(url, { ...options, headers });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  },
  
  get(url) { return this.request(url); },
  post(url, data) { return this.request(url, { method: 'POST', body: data }); },
  patch(url, data) { return this.request(url, { method: 'PATCH', body: JSON.stringify(data), headers: { 'Content-Type': 'application/json' } }); },
  delete(url) { return this.request(url, { method: 'DELETE' }); }
};
```

### Patr├│n de Toast (post-refactor)

```javascript
// toast.js ÔÇö Notificaciones unificadas
window.showToast = (message, type = 'info', duration = 3000) => {
  // type: 'success' (verde), 'error' (rojo), 'info' (azul), 'warning' (naranja)
  // Crea, muestra y auto-destruye el toast con animaci├│n
};
```

### Patr├│n de Event Delegation (post-refactor)

```javascript
// event-delegation.js
document.addEventListener('click', (e) => {
  const action = e.target.closest('[data-action]');
  if (!action) return;
  
  switch (action.dataset.action) {
    case 'toggle-product': handleToggleProduct(action.dataset.id); break;
    case 'delete-category': handleDeleteCategory(action.dataset.id); break;
    case 'open-modal': handleOpenModal(action.dataset.modal, action.dataset); break;
    // ...
  }
});
```

## Scanner IA (Next.js) ÔÇö Frontend React

### Component Tree

```
layout.tsx (ClerkProvider + fonts)
ÔööÔöÇÔöÇ LandingPage (page.tsx)
    ÔööÔöÇÔöÇ LandingHeader
        ÔööÔöÇÔöÇ ClerkUserButton

dashboard/layout.tsx (sidebar + mobile nav)
ÔööÔöÇÔöÇ dashboard/page.tsx (data fetching ÔåÆ props)
    ÔööÔöÇÔöÇ DashboardContent (client component)
        Ôö£ÔöÇÔöÇ StatCard ├ù 3
        Ôö£ÔöÇÔöÇ ChartsSection
        Ôöé   Ôö£ÔöÇÔöÇ CategoryDonutChart (SVG)
        Ôöé   Ôö£ÔöÇÔöÇ MonthlyTrendChart (SVG)
        Ôöé   ÔööÔöÇÔöÇ DailySpendingChart (SVG)
        Ôö£ÔöÇÔöÇ ReceiptScanner
        Ôöé   Ôö£ÔöÇÔöÇ ScannerIdle
        Ôöé   Ôö£ÔöÇÔöÇ ScannerPreview
        Ôöé   Ôö£ÔöÇÔöÇ ScannerAnalyzing
        Ôöé   ÔööÔöÇÔöÇ ScannerReview
        Ôö£ÔöÇÔöÇ RecentExpensesList
        Ôö£ÔöÇÔöÇ TokenBubble (sidebar)
        ÔööÔöÇÔöÇ TokenRechargeModal

dashboard/categories/page.tsx
ÔööÔöÇÔöÇ CategoriesWrapper
    Ôö£ÔöÇÔöÇ CategoryForm
    ÔööÔöÇÔöÇ CategoryCard ├ù N
        ÔööÔöÇÔöÇ DeleteModal

dashboard/activity/page.tsx
ÔööÔöÇÔöÇ RecentActivityClient
    Ôö£ÔöÇÔöÇ SearchAndFilterBar
    Ôö£ÔöÇÔöÇ ExpenseCard ├ù N
    Ôö£ÔöÇÔöÇ Pagination
    ÔööÔöÇÔöÇ EditExpenseModal
        Ôö£ÔöÇÔöÇ ReceiptImageViewer
        Ôö£ÔöÇÔöÇ ItemListEditor
        ÔööÔöÇÔöÇ DeleteConfirmationOverlay
```

### Estilos Globales (Tailwind v4 + CSS custom)

```css
/* Variables de dise├▒o */
:root {
  --bg-obsidian: #050505;
  --accent-orange: #f97316;
  --surface-glass: rgba(255,255,255,0.03);
  --border-glass: rgba(255,255,255,0.1);
}

/* Componentes reutilizables */
.obsidian-card { /* Glass card con gradiente */ }
.btn-primary { /* Bot├│n blanco ÔåÆ naranja hover */ }
.btn-accent { /* Bot├│n naranja con glow */ }
.badge-orange / .badge-emerald / .badge-ruby { /* Badges */ }
.skeleton { /* Loading shimmer */ }
```

### Temas Oscuro/Claro

- **Flask:** Usa `prefers-color-scheme` CSS + clases condicionales
- **Next.js:** Tema oscuro fijo (`#050505` fondo), sin toggle
- **Tailwind v4:** Sin dark: prefix ÔÇö todo es dark-first

---

*Documento mantenido en /docs/FRONTEND_ARCH.md*