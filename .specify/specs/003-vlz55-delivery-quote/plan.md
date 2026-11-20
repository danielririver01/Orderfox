# Plan: VLZ-55 — Cotización de entrega

1. Adaptador `GoogleRoutesProvider` para Google Routes API v2, con timeout, field mask, parseo de distancia/ETA y errores controlados; Haversine reservado a tests.
2. Configuración server-side `GOOGLE_ROUTES_API_KEY`; sin clave en producción, responder 503 (no presentar estimación como ruta real).
3. Endpoint `POST /api/v1/marketplace/delivery/quote`; origen de ubicación persistida, destino pin, clasificación PostGIS ST_Covers y tarifa promesa/extendida.
4. Tests del provider mockeando HTTP, zona geográfica y no-creación de pedido.
5. Validar con key de desarrollo y staging real (pendiente; no poner la clave en Git/chat).
