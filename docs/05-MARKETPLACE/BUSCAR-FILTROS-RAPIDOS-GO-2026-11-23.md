# Buscar — filtros rápidos (Velzia GO)

Misión 01 de las cinco mejoras aprobadas (23 de noviembre de 2026). Alcance exclusivo: la pantalla **Buscar** de Velzia GO. Las demás misiones no se tocan.

## 1. Inspección previa

Antes de escribir código se revisó lo existente:

- **Sin filtros ni ordenamiento.** `app/buscar.tsx` solo separaba resultados en pestañas Comercios/Productos y reutilizaba `CategoryTiles` para lanzar búsquedas por nombre de categoría.
- **Contrato `GET /api/v1/marketplace/search?q=`** (`app/routes/api_marketplace.py` → `marketplace_discovery_service.search`). Tiendas: `id`, `name`, `slug`, `address`, `cover_image`, `zone_id`, `is_open_now`, `rating`, `review_count`, `is_new`, `badge`, `category_ids`. Productos: `id`, `name`, `price`, `image_url`, `restaurant_id`, `restaurant_name`.
- **Lo que no existe en el contrato:** distancia o coordenadas por tienda, y tarifa de envío por tienda. `free_delivery` solo aparece en la cotización del carrito (`/cart/quote`), que exige un carrito y una dirección.

## 2. Filtros implementados

| Chip | Pestaña | Dato real que lo respalda | Efecto |
|---|---|---|---|
| Abiertos ahora | Comercios | `is_open_now` | Oculta comercios cerrados |
| Categoría (chips por categoría presente) | Comercios | `category_ids` + catálogo real | Unión de categorías seleccionadas |
| Menor precio | Productos | `price` | Orden ascendente, desempate alfabético |

- Los chips de categoría se generan **solo** con categorías que ya aparecen en los resultados de esa búsqueda (máximo 6). Las categorías paraguas (`restaurantes`, `supermercados`) se usan únicamente si no hay ninguna más específica.
- La selección de categorías es múltiple y se combina con «Abiertos ahora» mediante **Y** entre grupos y **O** dentro de categorías.
- «Menor precio» es un orden, no un filtro: no reduce resultados y puede desactivarse con el mismo chip.
- Al cambiar el término de búsqueda los filtros se reinician, para que un filtro no se arrastre a una búsqueda donde no corresponde.

### No implementados, y por qué

- **Más cercanos:** no hay distancia ni coordenadas en el contrato de búsqueda. Inventarla en el cliente sería mostrar un dato falso.
- **Entrega gratis:** no hay tarifa de envío por tienda en `/search`. Solo existe en la cotización del carrito con dirección.
- **Categoría en Productos:** el resultado de producto no incluye su categoría de marketplace; deducirla por el comercio ocultaría productos válidos cuya tienda no aparece en la lista.

Implementar cualquiera de los tres exige ampliar el contrato del backend, lo que esta misión prohíbe sin autorización.

## 3. Comportamiento y estados

- Chips de 36 dp, desplazamiento horizontal, estado activo con fondo `selected`, borde `accent` y marca ✓.
- Chip **Limpiar** (etiqueta accesible «Quitar filtros») aparece solo con algún filtro activo.
- Los contadores de las pestañas y el total del encabezado reflejan el resultado filtrado; el total se anuncia con `accessibilityLiveRegion="polite"`.
- Estados cubiertos: carga, error de red, búsqueda sin coincidencias (existente), **sin resultados por filtros** («Ningún resultado con estos filtros» + Quitar filtros) y **sin comercios por filtros** («Ningún comercio coincide con los filtros» + Quitar filtros).
- Sin cambios en tarjetas de producto, fotografías, sugerencias editoriales, tipografía, paleta, navegación ni backend.

## 4. Archivos

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/components/search-filters.tsx` | Nuevo: tipo `SearchFilters`, estado vacío y fila de chips accesible (`role="checkbox"` + `aria-checked`). |
| `mobile/apps/clientes/app/buscar.tsx` | Estado de filtros, derivación de categorías presentes, listas filtradas, conteos y estados vacíos. |

No se añadieron dependencias ni se modificaron endpoints.

## 5. Verificación ejecutada

- `npx tsc --noEmit --project apps/clientes` → sin errores (también `npm run typecheck` de los tres workspaces en la pasada previa).
- Capturas reales de la app (Expo web, Chromium headless vía CDP) a **390 dp** y **320 dp**, con datos de demostración del seed:
  - `media/filtros-buscar-antes-vs-despues-go.png` — antes/después en Comercios («Demo») y Productos («pollo»).
  - `media/filtros-buscar-estados-go.png` — Abiertos ahora, combinación Abiertos + Saludable, sin resultados, sin comercios, Menor precio y 320 dp.
- Verificado en la captura: `aria-checked` pasa de `false` a `true` al pulsar, y vuelve a `false` al limpiar.
- Verificado el orden por precio: 13.900 → 19.500 → 21.900.
- Verificado que «Quitar filtros» restaura los 5 comercios y que el contador vuelve a su valor original.

### Nota sobre los datos de la demostración

El arnés local sirve los datos del seed con **Demo Tacos marcado como cerrado** para poder ejercitar «Abiertos ahora»; en producción `is_open_now` lo decide el backend con los horarios reales. El arnés también filtra tiendas por nombre, igual que `search()`.

## 6. Límites

- Comprobado en Expo web/Chromium, no en dispositivo físico ni en Hub/Rider/Control.
- No se añadieron pruebas automatizadas de UI: el repositorio tiene contratos browser en `tests/browser/` pero Playwright no está instalado en este entorno; la evidencia es captura real más typecheck.
- No se probó con catálogos de producción; las fotografías son las de demostración del seed.
- No hay commit ni push. El árbol conserva cambios de misiones anteriores.
