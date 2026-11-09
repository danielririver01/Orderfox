# Especificación: [1.4] API v1 de descubrimiento (VLZ-51)

**Fuente:** Linear VLZ-51 · Proyecto: VELZIA Marketplace · **Depende de:** [1.2] (M2, merged)

## Resumen
Endpoints `/api/v1/marketplace/...`: categorías marketplace, listado de tiendas (abierto ahora calculado, zona de promesa), detalle de tienda + productos, y búsqueda. OpenAPI como contrato del api-client.

## Endpoints
- `GET /api/v1/marketplace/categories` — categorías marketplace activas (`marketplace_categories`)
- `GET /api/v1/marketplace/stores?category_id=&q=&zone_id=` — tiendas `marketplace_status='approved'`; incluye `is_open_now` calculado desde `business_hours`; filtro por categoría
- `GET /api/v1/marketplace/stores/<id>` — detalle de tienda + sus productos activos
- `GET /api/v1/marketplace/search?q=` — búsqueda de tiendas y productos por texto

## Criterios de aceptación (VLZ-51)
1. OpenAPI publicado (JSON) y consumido tipado sin errores
2. Filtro por categoría funciona
3. Tienda cerrada se muestra marcada (`is_open_now=false`), nunca se oculta (cobertura sin muro)

## Reglas
- Solo tiendas `marketplace_status='approved'` y `marketplace_enabled=true`
- `is_open_now` calculado de `business_hours` (weekday hoy, opens<=now<=closes; 24h si opens==closes)
- Sin auth de cliente todavía (público); el contrato queda listo para el api-client
