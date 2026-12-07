# VLZ-57 — Carrito de una tienda + checkout idempotente (handoff)

> **Estado:** Validado · **Tamaño:** M (3 pts) · **Depende de:** [1.5] cotización de entrega, [1.7] app Clientes (lectura)
> **Este documento es autocontenido:** quien lo retome no necesita acceso a Linear.
> **Última revisión del código:** 2026-12-03. Evidencia vigente: [cierre VLZ-57](CIERRE-VLZ57-2026-12-03.md). Las etapas propuestas de este handoff se conservan como antecedente.

La API de confirmación y el carrito de Velzia GO están conectados para domicilio.
Daniel aprobó la pantalla simplificada con fotos pequeñas el 11 de noviembre de
2026. La recogida sigue pendiente de reglas por comercio.

El contrato de confirmación requiere el `quote_token` de `POST /cart/quote`,
con vigencia de diez minutos. Firma comprador, carrito, dirección (incluido el pin guardado) y valores.
Un cambio requiere cotizar de nuevo. Para coordenadas sin dirección guardada,
`delivery.address` debe contener el texto de entrega. El pedido conserva los
valores y la fecha de la cotización en el snapshot.

La clave enviada se convierte a SHA-256 con el identificador del comprador.
Así se conserva la idempotencia por cliente sin colisionar con el índice
legacy por tienda. El reintento devuelve el pedido guardado incluso si la
cotización venció o el comercio cerró.

---

## 1. Objetivo y aceptación

Construir el **carrito de una sola tienda** y el **checkout idempotente** del marketplace:

- Los **totales los calcula el servidor** (nunca el cliente).
- El checkout usa `Idempotency-Key` (único parcial por cliente): reintentar **no duplica** el pedido.
- El cliente ve el **total completo (productos + domicilio) antes de pagar** (Ley 1480).
- **Cambiar de tienda exige vaciar el carrito** (regla de cliente + validación de servidor).

### Fuera de alcance (NO implementar aquí)
- **Pago real / Mercado Pago Connect** → tareas [2.2] y [2.3]. El pedido nace `pending` **sin** cobro.
- **Comisión y liquidación** (`commission_rules` versionadas, `marketplace_fee`, bolsa 10%) → [2.3]/VLZ-104. Dejar `commission_percent`/`commission_amount` en `NULL`.
- **Propina** (`orders.tip`): sin decisión de producto → no aceptarla todavía.
- **Cargo por servicio**: la v1 es **$0** (`service_fee = 0` como valor informativo, sin cobro).
- **Rediseños adicionales del carrito**: fuera del alcance. Conservar el carrito vigente aprobado; ver §10.

---

## 2. Qué ya existe (no reconstruir)

| Pieza | Dónde | Nota |
|---|---|---|
| Cotización de entrega (promesa/extendida) | `app/services/delivery_quote_service.py` | `quote_delivery(origin, dest, route_provider, in_promise_zone)`; tarifas promesa $5.000/2 km + $700/km, extendida $6.500/2 km + $900/km |
| Endpoint `POST /api/v1/marketplace/delivery/quote` | `app/routes/api_marketplace.py` (≈L192) | Resuelve origen con PostGIS, zona de promesa y proveedor de rutas; **cotizar nunca crea pedido** |
| Modelo de pedido con columnas marketplace | `app/models/orders.py` | `channel`, `customer_id`, `zone_id`, `delivery_address_snapshot`, `delivery_fee`, `service_fee`, `tip`, `commission_*`, `expires_at` — **todas nullable, sin migración nueva** |
| Índice único parcial de idempotencia | `app/models/orders.py` (`uq_orders_marketplace_idempotency`) | `UNIQUE(customer_id, idempotency_key) WHERE channel='marketplace'` — **usar este, NO el de `restaurant_id`** |
| Patrón de idempotencia existente | `app/services/order_service.py` (`create_order_idempotent`, `find_by_idempotency_key`) | Reintento devuelve el original; `IntegrityError` → rollback + buscar ganador |
| Creación de pedido + items | `app/services/order_service.py` (`create_order`, `add_items_to_order`, `generate_order_number`) | Reutilizar; **no** usar `public_menu_service.create_order_from_cart` (es del menú QR y no setea canal/cliente/domicilio) |
| Auth de cliente | `app/utils/jwt_auth.py` (`get_current_customer_jwt`) | Identity `customer:<id>`; devuelve `None` para tokens de panel |
| Patrón de rutas privadas de cliente | `app/routes/api_marketplace_orders.py` | Blueprint registrado desde `api_marketplace.py`; serialización + `OPENAPI` |
| Patrón de `Idempotency-Key` | `app/routes/api_marketplace_support.py` + `marketplace_support_service.py` | Patrón `^[A-Za-z0-9_-]{1,64}$`, replay y 409/200 según caso |
| Tests de cotización | `tests/test_marketplace_delivery_quote.py`, `tests/test_delivery_promise_zone.py`, `tests/test_delivery_route_cache.py` | Usar como referencia de estilo y de manejo SQLite vs PostGIS |

> ⚠️ En Linear, `[1.5]` (VLZ-55) figura en Backlog, pero **el código ya está implementado y con tests**. Verificarlo antes de asumir que hay que construirlo.

---

## 3. Reglas de negocio fijas (VLZ-104 / TARIFAS-V1)

- **Domicilio gratis desde $40.000 en productos, inclusive** (se evalúa **solo sobre productos**, no sobre el total).
  - `productos >= 40.000` → `charged_delivery_fee = 0` (Velzia financia; **la liquidación NO se implementa aquí**).
  - `productos < 40.000` → el cliente paga el domicilio completo cotizado.
- Zona **promesa**: $5.000 hasta 2 km + $700 por km adicional iniciado.
- Zona **extendida**: $6.500 hasta 2 km + $900 por km adicional iniciado.
- La zona extendida **nunca rechaza geográficamente**; solo encarece.
- Al confirmar el pedido se **congela la cotización** (distancia, zona, tarifa y ETA) — no recalcular después.
- Comisión documentada 12% comida / 10% supermercado, **pero su snapshot es de [2.3]**: aquí va `NULL`.
- No hay cargo por servicio en v1.

---

## 4. Contrato API propuesto

Se agrega un blueprint nuevo `app/routes/api_marketplace_checkout.py`, registrado en `api_marketplace.py` junto a `orders_bp`/`support_bp`, y sus `CHECKOUT_PATHS`/`CHECKOUT_SCHEMAS` se mezclan en el `OPENAPI` existente.

### 4.1 `POST /api/v1/marketplace/cart/quote`
Cotiza el carrito **sin crear pedido**. Requiere JWT de cliente.

**Body**
```json
{
  "store_id": 12,
  "items": [{ "product_id": 3, "quantity": 2, "modifier_ids": [7, 8] }],
  "delivery": { "address_id": 5 }
}
```
`delivery` admite `{ "address_id": N }` **o** `{ "lat": 5.42, "lng": -75.70 }` (address_id tiene prioridad y debe pertenecer al cliente).

**200**
```json
{
  "success": true,
  "data": {
    "store": { "id": 12, "name": "Ramen House", "is_open": true },
    "items": [
      { "product_id": 3, "name": "Ramen", "unit_price": 12000,
        "quantity": 2, "modifiers": [{ "id": 7, "name": "Huevo", "price": 1500 }],
        "subtotal": 27000 }
    ],
    "subtotal": 27000,
    "delivery": {
      "zone": "promise", "distance_km": 1.8, "eta_min": 30,
      "quoted_delivery_fee": 5000, "charged_delivery_fee": 5000,
      "free_delivery": false, "free_delivery_threshold": 40000
    },
    "service_fee": 0,
    "total": 32000,
    "currency": "COP"
  }
}
```

**Errores** (`{"success": false, "error_code": "...", "message": "..."}`)
| HTTP | `error_code` | Cuándo |
|---|---|---|
| 401 | `CUSTOMER_AUTH_REQUIRED` | Sin JWT de cliente activo |
| 400 | `CART_EMPTY` | `items` vacío |
| 400 | `CART_TOO_LARGE` | > 50 líneas |
| 400 | `INVALID_ITEM` | quantity no entero 1..99, producto inexistente/inactivo |
| 400 | `CART_STORE_MISMATCH` | algún producto pertenece a otra tienda |
| 400 | `INVALID_MODIFIER` | modificador inexistente, inactivo o de otro producto |
| 400 | `DELIVERY_REQUIRED` | falta `delivery` |
| 400 | `INVALID_COORDINATES` | lat/lng no finitos o fuera de rango |
| 404 | `ADDRESS_NOT_FOUND` | `address_id` no es del cliente |
| 400 | `STORE_REQUIRED` | falta `store_id` o no es un entero positivo |
| 404 | `STORE_NOT_FOUND` | tienda no aprobada/habilitada |
| 409 | `STORE_CLOSED` | fuera de horario (reusar lógica de `marketplace_discovery_service`) |
| 422 | `STORE_LOCATION_MISSING` | tienda sin geometría |
| 503 | `ROUTE_UNAVAILABLE` | proveedor de rutas no configurado o caído |

### 4.2 `POST /api/v1/marketplace/orders` (checkout)
Crea el pedido. Requiere JWT de cliente **+ header `Idempotency-Key`**.

**Body:** igual que el quote (+ `notes` opcional, ≤ 500 chars). Precios **nunca** vienen del cliente.

**Respuestas**
- `201` primera creación: `{ "success": true, "data": { "order": {...}, "totals": {...}, "created": true } }`
- `200` replay (misma clave): el **mismo** pedido, `"created": false`, **sin** crear otro.
- Errores: los del quote + `400 IDEMPOTENCY_KEY_INVALID` + `409 CART_CHANGED` (si el cliente manda precios/`subtotal` o un `quote_token` que ya no coincide — ver §6.3).

El objeto `order` extiende el `CustomerOrder` actual con `subtotal`, `delivery_fee`, `total`, `zone`, `distance_km`, `eta_min`.

---

## 5. Modelo de datos (sin migración nueva)

`orders` ya tiene las columnas necesarias. En la creación:

```python
Order(
    restaurant_id=store.id,
    customer_id=customer.id,
    channel='marketplace',            # ← obligatorio para el índice parcial
    order_number=OrderService.generate_order_number(store.id),
    status='pending',                 # sin pago: [2.2]/[2.3] lo moverán
    customer_name=customer.name,
    customer_phone=customer.phone,
    notes=notes,
    total=total,                      # productos + domicilio cobrado
    delivery_fee=charged_delivery_fee,
    service_fee=0,
    idempotency_key=key,
    expires_at=now + 24h,
    delivery_address_snapshot={
        "address_id": ..., "label": ..., "address": ..., "lat": ..., "lng": ...,
        "zone": "promise|extended", "distance_km": ..., "eta_min": ...,
        "quoted_delivery_fee": ..., "charged_delivery_fee": ...,
        "free_delivery": true, "threshold": 40000,
        "quoted_at": "2026-11-10T...Z"
    },
)
```
Y `OrderItem(product_name, product_price, quantity, subtotal, modifiers_snapshot=json.dumps([...]), restaurant_id=store.id)`.

> El snapshot JSON congela la cotización (exigencia de TARIFAS-V1 § “guardar la distancia calculada y la tarifa cotizada”). Si más adelante se necesitan consultas por distancia, se podrá promover a columnas con una migración aditiva; **no ahora**.

---

## 6. Reglas de validación y de idempotencia

### 6.1 Validación del carrito
1. `items` lista no vacía, ≤ 50, sin duplicados de `(product_id, sorted(modifier_ids))`.
2. `quantity` entero 1..99 (rechazar float/string).
3. Productos: existen, `is_active`, **`is_sold_out` en `False`** (agotado se rechaza con `INVALID_ITEM`: sigue visible en el menú, pero hoy no se puede pedir), `restaurant_id == store_id`.
4. Modificadores: existen, `is_active`, `modifier.product_id == product_id`.
5. Tienda: `marketplace_enabled is True` y `marketplace_status == 'approved'`; **abierta ahora** (misma función que usa el descubrimiento).
6. Si la `DeliveryZone` de la tienda define `min_order`, rechazar `subtotal < min_order` con `400 MIN_ORDER_NOT_MET`.
7. Totales: `subtotal = Σ (product.price + Σ modifier.extra_price) * quantity`; **jamás** leer precios del body.

### 6.2 Domicilio
- Reutilizar `quote_delivery` y la resolución de origen/zona del endpoint actual.
- **Refactor recomendado:** extraer la resolución de origen/zona + selección de proveedor a `app/services/marketplace_delivery_context.py` (`resolve_delivery_quote(store, lat, lng)`) y hacer que el endpoint existente la use. Esto evita duplicar la lógica PostGIS/SQLite y mantiene verdes `test_marketplace_delivery_quote.py` y `test_delivery_promise_zone.py`. Si el tiempo aprieta, duplicar es aceptable **solo** con un TODO explícito; preferible el refactor.
- Si `address_id`: validar que `CustomerAddress.customer_id == customer.id`; extraer lat/lng de `location` (PostGIS `ST_Y/ST_X`; SQLite WKT, igual que el endpoint actual).

### 6.3 Idempotencia (clave)
- Header `Idempotency-Key` con patrón `^[A-Za-z0-9_-]{1,64}$` (mismo que soporte).
- **Replay:** si ya existe `Order(customer_id, idempotency_key, channel='marketplace')` → devolver ese pedido con `200` y `created=false`, **sin** revalidar ni recalcular.
- **Carrera:** dos requests simultáneos → el índice único parcial frena al segundo. Capturar `IntegrityError`, `db.session.rollback()` y devolver el ganador (`created=false`). Si no aparece, re-lanzar.
- **No** usar `OrderService.find_by_idempotency_key(restaurant_id, ...)`: ese es del canal QR y usa el constraint por restaurante. Filtrar por `customer_id + channel='marketplace'`.
- El replay **no** debe consumir stock ni crear eventos.
- Opcional (si se agrega `quote_token`): el token firma `{store_id, items_hash, address_hash, total, quoted_at}`; si el body no coincide con el token → `409 CART_CHANGED`. Si no se implementa, omitir el token y documentarlo; el servidor recalcula igual.

---

## 7. Plan de implementación (pasos verificables)

### P1 — Servicio de carrito (validación + totales)
- Crear `app/services/marketplace_cart_service.py`:
  - `validate_and_price(store, items) -> (lines, subtotal, error)`
  - `apply_delivery_rules(subtotal, quote) -> delivery_block` (umbral $40.000)
  - `build_quote(store, customer, payload) -> (quote_dict, error)`
- Sin rutas todavía. **Tests unitarios** de P1 antes de seguir.

### P2 — Contexto de entrega compartido
- Extraer de `api_marketplace.py` la resolución origen/zona/proveedor a `app/services/marketplace_delivery_context.py`.
- Actualizar `delivery_quote()` para usarlo. Correr `test_marketplace_delivery_quote.py`, `test_delivery_promise_zone.py`, `test_delivery_route_cache.py`.

### P3 — Endpoint `POST /cart/quote`
- Crear `app/routes/api_marketplace_checkout.py` con `checkout_bp`.
- Serializar según §4.1; registrar en `api_marketplace.py` (`register_blueprint` + `**CHECKOUT_PATHS` + `**CHECKOUT_SCHEMAS`).
- Tests de contrato (200 + todos los errores de §4.1).

### P4 — Endpoint `POST /orders` idempotente
- `app/services/marketplace_checkout_service.py`:
  - `create_marketplace_order(customer, store, payload, key) -> (order, created, error)`
  - Replay + `IntegrityError` (§6.3).
  - Reutilizar `OrderService.generate_order_number`.
- Ruta en el mismo blueprint; serialización del pedido con totales.
- Tests: creación, replay, carrera, 401, clave inválida, carrito vacío, cross-store, tienda cerrada.

### P5 — OpenAPI + api-client
- Añadir `CHECKOUT_PATHS`/`CHECKOUT_SCHEMAS` (ya en P3/P4).
- `mobile/packages/api-client/src/index.ts`:
  - `marketplaceCartApi.quote(payload)`
  - `marketplaceCheckoutApi.create(payload, idempotencyKey)`
  - Tipos `MarketplaceCartQuote`, `MarketplaceCheckoutResult`.
- `npm run typecheck` (workspace `mobile/`).

### P6 — Pantalla de carrito en Velzia GO (**gated por diseño**)
- **No** crear un diseño nuevo. Si Daniel aprueba el carrito, implementar en `mobile/apps/clientes/app/carrito.tsx` respetando luz `#FBF8FF` + naranja `#F2460D` + Plus Jakarta Sans y los estados vacío/cargando/error.
- Regla de cliente: al agregar un producto de otra tienda, mostrar confirmación "vaciar carrito" (Zustand en `mobile/apps/clientes/lib/`).
- Si el diseño no está aprobado, **entregar P1–P5 y dejar P6 bloqueado**; no simular compra real ni botones falsos.

### P7 — Verificación
- `pytest -m "marketplace or core" --no-cov`
- Suite completa antes de merge (toca `models`/`routes`/`services`).
- `npm run typecheck` en `mobile/`.
- Prueba manual con el backend local (`:5000`) y Expo (`:3000`) si P6 existe.

---

## 8. Plan de tests (archivo nuevo `tests/test_marketplace_checkout.py`)

Por prefijo, `test_marketplace_*` entra **automáticamente** en la suite rápida (`tests/conftest.py`, `MARKETPLACE_PREFIXES`). No hace falta marcar a mano.

Casos mínimos:
1. Quote 200 con totales correctos (productos + modificadores + domicilio).
2. **Umbral exacto**: subtotal 40.000 → `charged_delivery_fee = 0`; 39.999 → paga domicilio.
3. Umbral en zona **extendida** (también gratis desde 40.000).
4. `delivery_fee` de promesa y de extendida con los ejemplos de TARIFAS-V1 (3,2 km → $6.400 promesa; $8.300 extendida).
5. Precios del cliente **ignorados** (body trae `price`/`subtotal` falsos y el servidor usa el catálogo).
6. `CART_STORE_MISMATCH` (producto de otra tienda) → 400.
7. Producto inactivo / **producto agotado** / modificador de otro producto → 400.
8. `quantity` 0, negativa, decimal o string → 400.
9. Tienda cerrada → 409; tienda no aprobada → 404.
10. Sin JWT → 401.
11. `Idempotency-Key` inválida → 400.
12. Checkout crea `channel='marketplace'`, `customer_id`, `delivery_fee`, snapshot con `distance_km`/`zone`/tarifa.
13. **Replay**: mismo key → mismo `order.id`, `created=false`, sin segundo pedido (contar filas).
14. **Carrera**: simular `IntegrityError` (p. ej. monkeypatch a `db.session.commit`) → devuelve el ganador y no duplica.
15. `address_id` de otro cliente → 404.
16. `MIN_ORDER_NOT_MET` si la zona fija `min_order`.
17. Pedido visible luego en `GET /api/v1/marketplace/orders` (integración con lo ya construido).

Regla de la casa: cada bug encontrado se cubre con un test que lo reproduce.

---

## 9. Archivos a crear / tocar

**Crear**
- `app/services/marketplace_cart_service.py`
- `app/services/marketplace_checkout_service.py`
- `app/services/marketplace_delivery_context.py` (P2, recomendado)
- `app/routes/api_marketplace_checkout.py`
- `tests/test_marketplace_checkout.py`

**Modificar**
- `app/routes/api_marketplace.py` (registrar blueprint + OpenAPI)
- `mobile/packages/api-client/src/index.ts`
- (solo si P6 aprobado) `mobile/apps/clientes/app/carrito.tsx`, `mobile/apps/clientes/lib/cart.ts`

**No tocar**
- `.github/workflows/ci.yml` (prohibido)
- `message_handler.py`, sanitización de Copilot
- Lógica/constraint de idempotencia del canal QR (`uq_orders_restaurant_idempotency`)
- `public_menu_service.create_order_from_cart`

---

## 10. Restricciones de diseño / producto

- Conservar el carrito vigente y la barra compacta aprobados. La vista de direcciones y pin recibió aprobación de Daniel el 3 de diciembre de 2026: [evidencia](DIRECCIONES-PIN-GO-2026-12-03.md). Las propuestas históricas de Stitch no sustituyen estas decisiones.
- No afirmar que existe pago, cupones, propina o checkout multicomercio.
- Domicilio vs. recogida: Daniel decidió que el cliente pueda elegir; **recogida** no se implementa en esta tarea (requiere reglas de disponibilidad/horario por comercio). Si se agrega, `delivery_fee = 0` y `zone = 'pickup'`, pero **solo** con aprobación explícita.
- Textos en español de Colombia, COP, sin inventar datos.

---

## 11. Comandos de trabajo

```powershell
$env:PYTHON_DOTENV_DISABLED = '1'
.\.venv\Scripts\python.exe -m pytest tests/test_marketplace_checkout.py tests/test_marketplace_order_checkout.py --no-cov
.\.venv\Scripts\python.exe -B -m scripts.testing.run_local_postgresql --tests tests_postgresql/test_order_transactions.py tests_postgresql/test_delivery_quote.py --artifacts .pytest_cache/vlz57-postgresql
cd mobile; npm run typecheck --workspace @velzia/clientes
```

> Pytest usa SQLite aislado. El runner PostgreSQL exige Docker y verifica un contenedor PostGIS efímero exclusivo antes de migrar o borrar. No usar `.env`, el servicio PostgreSQL local ni bases comerciales para estas pruebas.

Actualización del 7 de diciembre: seleccionar por cambio, sin suite SaaS ni todos
los workspaces por defecto. Estos ejemplos corresponden al checkout; para otro
flujo elegir sus archivos. Ver la [política vigente](../02-GUIDES/GUIDE-TEST-SELECTION.md).

---

## 12. Trampas conocidas (leer antes de codificar)

1. **`flask` del PATH no es el de la venv** → usar `.\.venv\Scripts\python.exe -m flask`.
2. **Idempotencia equivocada:** usar `uq_orders_marketplace_idempotency` (customer + canal), no el de restaurante.
3. **`channel` NULL/`'qr'`** rompe el índice parcial y `GET /orders`: setear `'marketplace'` siempre.
4. **Total = productos + domicilio cobrado**; el umbral se evalúa **solo con productos**.
5. **No confiar en el cliente**: precios, subtotal, delivery_fee y total se recalculan.
6. **PostGIS vs SQLite:** en tests por defecto corre SQLite (sin PostGIS); el código ya tiene fallback WKT. No romper el camino Postgres.
7. **`GOOGLE_ROUTES_API_KEY`** ausente en producción → 503; en tests se usa Haversine.
8. **Carrera de idempotencia:** sin `rollback()` previo, el `IntegrityError` deja la sesión inutilizable.
9. **No crear migraciones** para columnas que ya existen en `orders`.
10. **CORS:** si se prueba la app web, servir Expo en `:3000` (orígenes permitidos: 3000/4321/5173). `:8081` **no** está permitido.
11. **Tests intermitentes:** si aparece uno, encontrar la causa raíz; nunca ignorarlo.

---

## 13. Checklist de cierre (definición de terminado)

- [x] `POST /cart/quote` y `POST /orders` documentados en OpenAPI y consumidos por el api-client tipado.
- [x] Totales de servidor; umbral $40.000 probado en ambos lados y en ambas zonas.
- [x] Reintento de checkout **no** duplica (test por conteo de filas + carrera).
- [x] Cambio de tienda exige vaciar carrito (validación `CART_STORE_MISMATCH` + regla de UI).
- [x] Cotización congelada en `delivery_address_snapshot` al crear el pedido, incluido el pin.
- [x] `pytest -m "marketplace or core" --no-cov` verde: 713 casos.
- [x] Suite completa verde: 1.483 casos; merge aún no realizado.
- [x] `npm run typecheck` verde en la validación GO precedente; sin cambios móviles posteriores en VLZ-57.
- [x] Sin afirmar pago/comisión/liquidación implementados.
