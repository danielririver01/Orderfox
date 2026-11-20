# Estado de preparación del backend marketplace

Actualizado 2026-11-09. Estado de código de esta rama; no equivale a certificación de producción.

## Implementado y probado aquí

- Base de datos marketplace M1/M2 y migración de auditoría VLZ-54 hasta `7e5f6a7b8c9d` (sin ejecutar contra PostgreSQL/PostGIS de producción).
- Discovery API: categorías, listado/detalle de tienda, productos y búsqueda; tiendas cerradas se conservan y se marcan.
- **Ranking justo (VLZ-51):** abiertas primero; relevancia por categoría/marca (match exacto > parcial); calificación verificada de la tienda solo con muestra mínima (`RATING_MIN_REVIEWS = 5`) y siempre sin la nota del repartidor; rotación determinista por hora para vendedores nuevos (`NEW_SELLER_DAYS = 30`) que promueve hasta la mitad de la primera pantalla; tope de `FIRST_SCREEN_MAX_PER_CATEGORY = 2` cupos por categoría en la primera pantalla (`FIRST_SCREEN_SIZE = 5`), sin descartar tiendas. La suscripción web y el `plan_type` no se leen: un test cubre esa regla.
- Tienda sin reseñas suficientes se devuelve con `is_new: true`, `rating: null` y `badge: "Nuevo"` (ni ventaja ni castigo). La tabla de reseñas llega con [1.7]/D.2; `_seller_rating()` es el único punto a conectar.
- Cotización sin crear pedido; fuente de origen es la ubicación persistida del comercio (no acepta coordenadas de origen del cliente).
- OpenAPI 3.0.3 formal para endpoints publicados, con los campos de ranking documentados en el esquema `Store`.
- Horario en `America/Bogota`, incluyendo turnos que cruzan medianoche.
- Cache TTL 5 min bounded, actualmente en memoria por proceso.
- Última verificación: 17 tests de discovery (8 previos + 9 de ranking justo) en verde; suite rápida `-m "marketplace or core"` en 213 passed. SQLite no valida consultas espaciales PostGIS ni migración real.

## Bloqueadores para decir “backend listo para piloto”

1. **VLZ-55 / proveedor de rutas:** adaptador Google Routes API v2 implementado. El usuario validó localmente con PostgreSQL/PostGIS y una clave server-side: dos cotizaciones HTTP 200; Google devolvió distancia vial (5.72 km en el destino extendido) y la clasificación por polígono coincidió con destino dentro/fuera. La clave no se guarda en el repo. Falta configurar cada entorno desplegado y ejecutar smoke test en staging. Sin clave, producción devuelve 503; Haversine queda solo para tests.
2. **Cache en despliegue:** el cache actual no se comparte entre workers ni sobrevive reinicios. Para múltiples instancias usar cache compartido (Redis u otro), con TTL/invalidation y key versionada por proveedor.
3. **Zonas y tarifa:** el código asigna la zona activa al pin del comercio y clasifica el destino con `ST_Covers` sobre el polígono PostGIS; SQLite conserva fallback por distancia solo para tests. Se validó localmente contra PostgreSQL/PostGIS con destinos dentro y fuera del polígono y tarifas coherentes. Falta validar los polígonos/tarifas definitivos de la ciudad piloto y repetir en staging.
4. **VLZ-54 (backend implementado, falta prueba real/UI):** alta autenticada deja la tienda pendiente; operador lista, aprueba o rechaza con motivo y auditoría. Se acordó revisión manual de todos los comercios al inicio; publicación gradual queda para más adelante si escala. Falta ejecutar migración y probar en PostgreSQL/PostGIS, además de construir las interfaces móviles.
5. **Checkout/pagos:** VLZ-57 depende de la experiencia de dirección/pin [1.7]. Antes del piloto faltan cotización final recalculada por servidor, carrito de tienda única, idempotencia de pedido y total previo al pago, luego integración/verificación de pagos según el plan del proyecto.
6. **Contrato consumible:** OpenAPI está publicado y describe los endpoints (incluidos `rating`, `review_count`, `is_new` y `badge`); falta validar generación/consumo tipado en `api-client` cuando exista el monorepo (VLZ-53). Mantener el contrato y response fixtures en CI.
7. **Operación de producción:** ejecutar migraciones en staging PostGIS, smoke tests, backups/restore, rate limits, observabilidad de errores/latencia, y configuración de secretos/proveedores antes de habilitar tráfico real.

## Próximo orden recomendado

1. Ejecutar en staging la migración `7e5f6a7b8c9d` y probar onboarding/revisión en PostgreSQL/PostGIS.
2. Resolver zonas/tarifas con PostGIS y conectar un proveedor real de rutas; después definir cache compartido según despliegue.
3. Implementar checkout idempotente cuando esté lista la captura de dirección/pin de [1.7].
4. Generar/consumir cliente tipado y agregar CI de OpenAPI, smoke tests y runbook.
5. La interfaz móvil de comercio/operator es parte de VLZ-54 y depende del monorepo móvil VLZ-53.
