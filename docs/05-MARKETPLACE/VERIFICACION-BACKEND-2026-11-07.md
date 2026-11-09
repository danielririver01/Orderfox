# Verificación del backend marketplace — 2026-11-06

- Cadena Alembic verificada estáticamente: 44 revisiones, head único `6d4e5f6a7b8c`, sin `down_revision` faltante. No se ejecutó migración contra PostgreSQL real.
- Tests ejecutados: M1 + M2 + API discovery + horarios + delivery quote + route cache + alta de comercio gradual + guards: **44 passed**.
- No se considera validada la suite completa del repositorio ni la integración real con PostGIS/proveedor de rutas.
- Endpoints implementados para el api-client: `/api/v1/marketplace/categories`, `/stores`, `/stores/<id>`, `/search`, `/delivery/quote`, `/openapi.json`.
- La ruta usa coordenadas del comercio persistidas (PostGIS en producción, WKT en SQLite tests); rechaza ubicaciones ausentes y no confía en coordenadas de origen enviadas por el cliente.
- Cache de rutas TTL 5 min implementada en proceso. En despliegue multi-worker debe sustituirse/respaldarse con cache compartida (p. ej. Redis); aún falta validar proveedor de rutas contratado (VLZ-42) y la cotización contra PostGIS real.
