# Plan: VLZ-51 — API v1 descubrimiento

1. Servicio `app/services/marketplace_discovery_service.py`: lógica de listado/filtrado/búsqueda + cálculo `is_open_now`
2. Blueprint `app/routes/api_marketplace.py` con url_prefix `/api/v1/marketplace` y contrato OpenAPI en `/api/v1/marketplace/openapi.json`
3. Registrar blueprint en `app/__init__.py`
4. Tests en `tests/test_marketplace_api_discovery.py`
5. CI verde + evidencia en Linear VLZ-51
