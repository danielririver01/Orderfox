# Tareas: VLZ-55

- [x] T1. Adaptador Google Routes API v2 (HTTP mock tests); Haversine solo para tests.
- [x] T2. Clasificación promesa/extendida desde polígono PostGIS; fallback distancia aislado a tests SQLite; tarifas TARIFAS-V1.
- [x] T3. Endpoint POST /api/v1/marketplace/delivery/quote; no crea pedido; errores del proveedor controlados.
- [x] T4. Tests (no crea pedido, extended sin muro, tarifa correcta, parseo Google Routes).
- [x] T5. Suite local de backend: 53 passed.
- [x] T6a. Configurar `GOOGLE_ROUTES_API_KEY` server-side en entorno local, habilitar Google Routes/Billing y validar respuesta real de Google Routes con dos cotizaciones PostgreSQL/PostGIS (HTTP 200; distancia vial y clasificación dentro/fuera de polígono).
- [ ] T6b. Configurar la clave en staging y repetir smoke test con puntos de staging.
- [ ] T7. Cache compartido si el despliegue usa múltiples workers/instancias (hoy TTL cache por proceso).
