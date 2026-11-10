# Auditoría del backend Flask — base para el Marketplace (VLZ-39)

> **Tarea:** VLZ-39 (Fase 0 · Descubrimiento) · **Fecha:** 2026-10-28
> **Método:** inventario de modelos, rutas y servicios del repo en `main` (8e88663) contra lo que exige
> el Dossier VELZIA. Veredictos: **Reutilizable** (tal cual) · **Adaptable** (base buena, cambios acotados) ·
> **Construir** (no existe o no sirve para el marketplace).

## Inventario en una mirada

- **Modelos** (`app/models/`): `Restaurant`, `User`, `Category`, `Product`, `Modifier`, `Table`,
  `Order`/`OrderItem`/`OrderEvent`/`OrderCounter`, `Reservation`, `CashRegister`, `Expense`,
  recompensas, tokens IA, Copilot (conversaciones, memoria, benchmarks). **38 migraciones Alembic.**
- **API JSON** (`app/routes/api_*`): `/api/auth`, `/api/orders`, `/api/products`, `/api/categories`,
  `/api/dashboard`, `/api/tables`, `/api/reservations`, `/api/public`, `/api/v1/webhooks`, `/api/docs`
  (OpenAPI con apispec). Todo lo del comercio ya se protege con **JWT** (`get_current_restaurant_jwt`).
- **Servicios** (`app/services/`): pedidos, productos, suscripciones (Mercado Pago), auth, notificaciones
  (ntfy + email), caja, reservas, Copilot. Lógica de negocio fuera de las rutas — buena costumbre que se mantiene.
- **Infra:** PostgreSQL (psycopg2), **Redis ya está en el stack** (docker-compose + cliente; hoy usado
  opcionalmente por el rate limiter), Cloudinary (imágenes), Sentry, APScheduler (sin Celery), Gunicorn.

## Veredicto por dominio

| # | Dominio | Veredicto | Base actual | Qué falta para el marketplace |
|---|---|---|---|---|
| 1 | Identidad y cuentas | **Adaptable** | Clerk (dueños web) + JWT propio con `mobile_sync` (Clerk→JWT, pensado para móvil) + empleados con PIN | Los actores **cliente final** y **repartidor** no existen; `User` está atado a un restaurante (`restaurant_id`, `role`) — decidir: roles nuevos sobre `User` vs entidades separadas (insumo VLZ-40) |
| 2 | Comercios y catálogo | **Adaptable** | `Restaurant` ≈ comercio; `Category`/`Product`/`Modifier` con CRUD JWT completo; menú Astro por slug | `Restaurant` **no tiene dirección ni coordenadas**; falta aprobación de comercio por operador (hoy `is_active` es de suscripción); la taxonomía multicategoría del marketplace (comida/súper/ropa) no es el `cuisine_type` actual |
| 3 | Pedidos | **Adaptable** (la mejor base) | `Order` con `idempotency_key`, estados, totales en pesos enteros; `OrderEvent` = auditoría por transición (actor, tipo, JSON); `api_orders` con pago/estado/recibo | Cliente como texto libre (`customer_name/phone`) sin cuenta; sin dirección de entrega, sin costo de domicilio, sin comisión congelada, sin estados de despacho |
| 4 | Pagos y dinero | **Construir** | Mercado Pago integrado pero para **suscripciones del SaaS** (preferences de Checkout Pro en `subscription_service`) y webhooks en `/api/v1/webhooks` | Cobro marketplace con **reparto a comercios** (¿split de MP en CO? → VLZ-41), libro mayor, liquidaciones, reembolsos de pedidos. Nada de eso existe |
| 5 | Despacho y geo | **Construir** | Nada: sin PostGIS, sin zonas, sin repartidores, sin GPS | Todo el dominio; a favor: Redis en el stack sirve para ofertas con vencimiento y presencia de repartidores |
| 6 | Notificaciones | **Adaptable** | ntfy por restaurante (pedido/reserva nuevos) + Flask-Mail | Push móvil (Expo/FCM/APNs) no existe; el **cliente final no tiene ningún canal** hoy |
| 7 | Admin y reportes | **Adaptable** | Dashboard por comercio (Warm-Dark del menú digital) reutilizable como referencia de datos para Velzia Hub, no como identidad visual (ver [PALETA-VELZIA-V1.md](PALETA-VELZIA-V1.md)); patrones de agregación del Copilot (`PlatformBenchmark`) | Consola del **operador VELZIA** (aprobar comercios/repartidores, zonas, tarifas, conciliación) no existe |
| 8 | Datos e infraestructura | **Adaptable** | Postgres + Alembic (38 migraciones, cadena sana), Redis, Cloudinary, Sentry, scheduler | Habilitar **PostGIS** en la BD real (Oracle) sin romper producción; versionar la API (`/api/v1/...`) para las apps sin tocar lo que ya consume el panel |

## Hallazgos que cambian el plan (para bien)

1. **Ya existe el puente móvil de identidad:** `POST /api/auth/mobile_sync` verifica el JWT de Clerk y
   emite el JWT propio. Las apps Expo no parten de cero en auth — parten de aquí (decisión fina en VLZ-44).
2. **El pedido ya nace auditable e idempotente:** `OrderEvent` + `idempotency_key` son exactamente lo que
   el dossier pide para trazabilidad y para no cobrar dos veces. La máquina de estados se extiende, no se rehace.
3. **El dinero del SaaS y el del marketplace son flujos distintos:** hoy MP cobra *suscripciones a
   restaurantes*; el marketplace cobra *pedidos de clientes* y reparte. Comparten SDK y webhooks, no lógica.
4. **Redis ya vive en el stack** (compose + cliente): ofertas de entrega con `expires_at`, presencia
   on/off del repartidor y colas ligeras no requieren infra nueva en el piloto.
5. **El menú público actual no cobra en línea al cliente:** el checkout del menú usa token anti-bot y el
   pago se registra en caja (`payment_method` cash/nequi/bancolombia/card, `paid_at`). El checkout con
   pasarela del marketplace es construcción nueva (Fase 2), no un retoque.

## Superficie API v1 sugerida para las apps (a detallar en VLZ-44)

Nuevo prefijo `/api/v1/marketplace/...` conviviendo con lo actual, sin romper el panel:

- `auth/` — cliente final y repartidor (registro, sesión; reusa Clerk + `mobile_sync` si se decide así)
- `catalog/` — descubrimiento multitienda por zona, búsqueda, ficha de comercio y productos
- `orders/` — checkout del cliente, mis pedidos, seguimiento por estados
- `merchant/` — pedidos entrantes y preparación (evolución de `/api/orders`), saldos y liquidaciones
- `courier/` — disponibilidad, ofertas con vencimiento, aceptación atómica, ganancias
- `operator/` — aprobaciones, zonas, tarifas y conciliación (solo operador VELZIA)

## Riesgos y notas honestas

- **Convivencia SaaS ↔ marketplace sobre las mismas tablas** (`Restaurant`, `Product`, `Order`): es la
  decisión estructural de VLZ-40. Extender con campos nullable es seguro; renombrar o partir tablas, no.
- **`Order.total` en pesos enteros**: el marketplace debe mantener esa convención en comisión y domicilio.
- **PostGIS en producción (Oracle):** validar imagen/extensión y respaldo antes de la primera migración geo (VLZ-43).
- **No tocar** los contratos vigentes del SaaS (verdad de Caja por `paid_at`, límites por plan, memoria del Copilot).

## Insumo directo para las demás tareas de Fase 0

- **VLZ-40 (brechas):** los dominios 1, 2 y 3 definen dónde el modelo se extiende y dónde nace paralelo.
- **VLZ-41 (pasarela):** el punto de partida es `subscription_service` + `/api/v1/webhooks`; la pregunta es el split.
- **VLZ-43 (datos):** dominios 3 y 5 fijan las entidades nuevas (cliente, dirección, zona, oferta, asignación, libro mayor).
- **VLZ-44 (Expo):** dominios 1 y 6 fijan auth y push; la superficie v1 de arriba es el contrato inicial.
