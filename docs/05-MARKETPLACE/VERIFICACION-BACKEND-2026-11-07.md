# Verificación del backend marketplace — 2026-11-06

- Head Alembic de esta rama: `7e5f6a7b8c9d` (auditoría VLZ-54; tests validan head único). No se ejecutó migración contra PostgreSQL real.
- Tests ejecutados: M1 + M2 + discovery + horarios + delivery quote + route cache + alta/revisión manual + guards: **47 passed**.
- OpenAPI 3.0.3 publicado y validado estructuralmente.
- Endpoints marketplace: `/categories`, `/stores`, `/stores/<id>`, `/search`, `/delivery/quote`, `/merchant/onboarding`, `/operator/pending`, `/operator/stores/<id>/review`, `/openapi.json` (prefijo `/api/v1/marketplace`).
- Alta inicial: dueño envía solicitud; queda `pending`, no publicada. Operador puede revisar, aprobar/rechazar con motivo; auditoría registra actor, acción, motivo y fecha.
- La cotización usa coordenadas del comercio persistidas; no confía en coordenadas de origen del cliente. Test SQLite usa WKT; falta PostGIS real.
- Cache de rutas TTL 5 min es por proceso; despliegue multi-worker requiere cache compartido.
- No se considera validada la suite completa del repositorio, la migración real en staging ni proveedor real de rutas.
