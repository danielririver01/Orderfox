# Plan: VLZ-55 — Cotización de entrega

1. `app/services/delivery_quote_service.py`: adaptador de rutas (interfaz `RouteProvider`, impl `HaversineRouteProvider` por defecto; Google Routes cuando haya API key), cálculo de tarifa promesa/extendida, clasificación de zona con `delivery_zones` (PostGIS) o fallback por distancia
2. Endpoint `POST /api/v1/marketplace/delivery/quote` {store_id, address lat/lng}
3. Tests con rutas sintéticas; verificar que no crea pedido
