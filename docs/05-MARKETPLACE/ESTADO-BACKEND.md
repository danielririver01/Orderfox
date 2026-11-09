# Estado de preparación del backend marketplace

Actualizado 2026-11-06. Estado de código de esta rama; no equivale a certificación de producción.

## Implementado y probado aquí

- Base de datos marketplace M1/M2 y migraciones hasta `6d4e5f6a7b8c` (sin ejecutar contra PostgreSQL/PostGIS de producción).
- Discovery API: categorías, listado/detalle de tienda, productos y búsqueda; tiendas cerradas se conservan y se marcan.
- Cotización sin crear pedido; fuente de origen es la ubicación persistida del comercio (no acepta coordenadas de origen del cliente).
- OpenAPI 3.0.3 formal para endpoints publicados.
- Horario en `America/Bogota`, incluyendo turnos que cruzan medianoche.
- Cache TTL 5 min bounded, actualmente en memoria por proceso.
- Última verificación de tests de backend marketplace: 44 tests M1/M2/discovery/quote/onboarding/cache/guards pasan en SQLite. SQLite no valida las consultas espaciales PostGIS.

## Bloqueadores para decir “backend listo para piloto”

1. **VLZ-55 / proveedor de rutas:** hoy el fallback es Haversine multiplicado por factor de ruta; no es distancia real por calles ni ETA de proveedor. Confirmar el proveedor/configuración del piloto y probar fallbacks, timeout, error y cache.
2. **Cache en despliegue:** el cache actual no se comparte entre workers ni sobrevive reinicios. Para múltiples instancias usar cache compartido (Redis u otro), con TTL/invalidation y key versionada por proveedor.
3. **Zonas y tarifa:** contrastar clasificación promesa/extendida y tarifas con polígonos PostGIS y la regla aprobada de cobertura; agregar tests de integración contra PostgreSQL + PostGIS. No sustituir geografía por un umbral de distancia sin aprobación.
4. **VLZ-54 (parcial):** el endpoint autenticado de alta y auto-publicación por validaciones básicas ya existe. Falta integrar alertas/reportes, pausa/despublicación y revisión humana excepcional con actor/motivo/decisión auditables; la app comercios también está pendiente. No se exige aprobación manual universal.
5. **Checkout/pagos:** VLZ-57 depende de la experiencia de dirección/pin [1.7]. Antes del piloto faltan cotización final recalculada por servidor, carrito de tienda única, idempotencia de pedido y total previo al pago, luego integración/verificación de pagos según el plan del proyecto.
6. **Contrato consumible:** OpenAPI está publicado y describe los endpoints; falta validar generación/consumo tipado en `api-client` cuando exista el monorepo (VLZ-53). Mantener el contrato y response fixtures en CI.
7. **Operación de producción:** ejecutar migraciones en staging PostGIS, smoke tests, backups/restore, rate limits, observabilidad de errores/latencia, y configuración de secretos/proveedores antes de habilitar tráfico real.

## Próximo orden recomendado

1. Integración PostGIS real de discovery/quote y decisiones de zona/tarifa.
2. Acordar y conectar proveedor de rutas; cache compartido según arquitectura de despliegue.
3. Completar VLZ-54 (onboarding y operador con auditoría).
4. Implementar checkout idempotente cuando esté lista la captura de dirección/pin de [1.7].
5. CI de OpenAPI + smoke de staging + runbook de lanzamiento.
