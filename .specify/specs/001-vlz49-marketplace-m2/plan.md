# Plan técnico: VLZ-49 — Modelo marketplace base M2

## Enfoque
Promover el prototipo validado (`scripts/marketplace/m2_draft_schema.py`, CI 40938053691) a una **migración Alembic real** en `migrations/versions/`, solo con cambios aditivos/nullable (regla D6).

## Pasos
1. **Migración M2** en `migrations/versions/`: crear `customers`, `customer_addresses`, `business_hours`; ALTER TABLE `restaurants` +6 columnas nullable; ALTER TABLE `orders` +9 columnas nullable. Orden: migración antes que código.
2. **Modelos SQLAlchemy** correspondientes en `app/`, con tipos espaciales como instancias separadas (lección GeoAlchemy2 del prototipo).
3. **Rol `operator`**: sin migración (campo texto existente); constraint/validación a nivel de modelo.
4. **Tests de modelo** en `tests/` + smoke de contratos legacy del SaaS.
5. **CI verde** antes de merge; documentar evidencia en `docs/05-MARKETPLACE/`.

## Riesgos
- Índices de idempotencia en conflicto (pendiente del prototipo) → resolver nombres/unique parciales.
- Casos de horario (`business_hours`) pendientes de definición → definir edge cases (24h, cerraduras, zonas horarias).
- PostGIS en producción (Oracle Cloud) → verificar extensión antes de aplicar columnas `geometry`.

## Verificación
- `alembic upgrade head` en PostgreSQL de prueba; `downgrade` revierte limpio (drop de lo nuevo).
- Suite CI verde incl. smoke legacy; tests de modelo nuevos pasan.
