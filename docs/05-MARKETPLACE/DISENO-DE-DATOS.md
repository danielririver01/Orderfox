# Diseño de datos — Marketplace PostgreSQL + PostGIS (VLZ-43)

> **Decisión actual:** domicilio gratis desde $40.000 en productos, inclusive; Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo, el cliente paga el domicilio completo. Sin cargo adicional obligatorio al comercio; el repartidor recibe íntegro lo ofrecido. Por debajo del umbral: zona de promesa $5.000 hasta 2 km + $700 por km adicional iniciado; cobertura extendida $6.500 hasta 2 km + $900 por km adicional iniciado. Mapa e integración y liquidación requieren validación. No reactivar tarifas históricas. Ver `TARIFAS-V1.md`.

> **Tarea:** VLZ-43 (Fase 0 · Descubrimiento) · **Fecha:** 2026-10-28
> **Insumos:** [AUDITORIA-BACKEND.md](AUDITORIA-BACKEND.md) (VLZ-39), [MAPA-DE-BRECHAS.md](MAPA-DE-BRECHAS.md)
> (VLZ-40, decisiones D1–D6) y las decisiones de dinero (VLZ-41 ✅, VLZ-37).
> **Entregable:** modelo de datos construible + plan de migraciones que **no rompe el SaaS en producción**.

## Principios

1. **Aditivo o nada:** las tablas vivas (`restaurants`, `orders`) solo reciben columnas *nullable* o con
   default; todo lo demás son tablas nuevas. Ningún `ALTER` destructivo, ningún renombre.
2. **Convenciones del repo:** PK enteras autoincrementales, tablas en plural `snake_case`, montos en
   **pesos enteros** (como `Product.price` y `Order.total` — prohibido float para dinero), fechas con el
   `AwareDateTime` de `app/models/core.py` (UTC).
3. **Lo nuevo vive en `app/models/marketplace.py`** (un solo módulo nuevo, importado por `app/models/__init__.py`);
   las extensiones a `restaurants`/`orders` se agregan en su modelo actual. Nada se mueve de sitio.
4. **Postgres es la fuente de verdad.** Redis solo espeja lo efímero (presencia del repartidor, ofertas en
   vuelo para pintar la app); si Redis muere, no se pierde ni un peso ni una asignación.
5. **PostGIS solo donde aporta:** puntos (comercio, dirección, repartidor) y polígonos (zonas). El resto
   son índices B-tree de toda la vida. Se adopta **GeoAlchemy2** (la librería estándar para esto; única
   dependencia nueva, justificada: sin ella tocaría SQL crudo inmantenible).
6. **Visibilidad por actor** (decisión del fundador): el modelo lo guarda todo, pero la API solo muestra
   a cada quien **su** plata. El repartidor ve su pago y sus bonos — jamás el % de comisión (ese se le
   cobra al comercio; no sale de su bolsillo) —; el comercio ve sus ventas, la tarifa de MP y su comisión;
   el cliente ve el total antes de pagar; el libro mayor es interno. Regla de oro: **lo ofrecido en una
   oferta es lo pagado** — nunca se descuenta nada del pago prometido al repartidor.
7. **Sin secretos por oscuridad:** ningún actor necesita ver el negocio de otro, pero ningún número de
   *su* dinero le es oculto a su dueño. Si mañana alguien pregunta, todo se puede mostrar.
8. **Cobertura sin muro** (decisión del fundador): el polígono de `delivery_zones` define qué podemos
   **prometer** (tarifa estándar + ETA firme), jamás si podemos **vender**. La viabilidad de cada pedido
   la deciden la ruta comercio→cliente, el precio/tiempo mostrados antes de pagar y la aceptación de un
   repartidor. Fuera de zona = cobertura extendida (`zone_id` nulo en el pedido), nunca rechazo por
   geografía; el mapa de calor de la demanda real alimenta la expansión de la zona de promesa.

## Diagrama (núcleo)

```mermaid
erDiagram
    RESTAURANTS ||--o{ PRODUCTS : vende
    RESTAURANTS ||--o{ ORDERS : recibe
    RESTAURANTS }o--o{ MARKETPLACE_CATEGORIES : clasifica
    RESTAURANTS ||--o{ BUSINESS_HOURS : horario
    DELIVERY_ZONES ||--o{ RESTAURANTS : ubica
    DELIVERY_ZONES ||--o{ CUSTOMER_ADDRESSES : contiene
    CUSTOMERS ||--o{ CUSTOMER_ADDRESSES : tiene
    CUSTOMERS ||--o{ ORDERS : pide
    ORDERS ||--|{ ORDER_ITEMS : incluye
    ORDERS ||--o{ PAYMENTS : se-paga-con
    ORDERS }o--|| COMMISSION_RULES : congela
    ORDERS ||--o{ LEDGER_ENTRIES : genera
    ORDERS ||--o| DELIVERIES : se-entrega-con
    DELIVERIES ||--o{ DELIVERY_OFFERS : ofrece
    COURIERS ||--o{ DELIVERY_OFFERS : recibe
    COURIERS ||--o{ DELIVERIES : ejecuta
    COURIERS ||--o{ COURIER_PAYOUTS : cobra
    COURIERS ||--o{ COURIER_MISSION_PROGRESS : progresa
    MISSIONS ||--o{ COURIER_MISSION_PROGRESS : define
    LEDGER_ENTRIES }o--o| COURIER_PAYOUTS : se-liquida-en
```

## Extensiones a tablas vivas (lo único que se toca)

### `restaurants` (+6 columnas, todas seguras)
| Columna | Tipo | Para qué |
|---|---|---|
| `marketplace_enabled` | bool, default `false` | Opt-in a la vitrina (D1) |
| `marketplace_status` | string, default `'none'` | `none/pending/approved/rejected/suspended` (B2) |
| `marketplace_status_reason` | text, nullable | Motivo registrado de rechazo/suspensión |
| `address` | text, nullable | Dirección visible del comercio |
| `location` | `geometry(Point, 4326)`, nullable | Punto del comercio (índice GiST) |
| `zone_id` | FK → `delivery_zones`, nullable | Zona principal del comercio |

Índice parcial `WHERE marketplace_enabled AND marketplace_status='approved'` para el catálogo.

### `orders` (+9 columnas, todas *nullable* — un pedido QR de hoy queda intacto)
`customer_id` (FK), `channel` (`qr/whatsapp/marketplace`; `NULL` = legado), `zone_id` (FK),
`delivery_address_snapshot` (JSON: la dirección tal como era al pedir), `delivery_fee`, `service_fee`,
`tip`, `commission_rule_id` (FK) + `commission_percent` + `commission_amount` (**congelados** al confirmar).
`restaurant_id NOT NULL` se mantiene: **1 pedido = 1 tienda** (D3).
Índice único parcial `(customer_id, idempotency_key) WHERE channel='marketplace'`: reintentar el checkout
no duplica el pedido (la columna `idempotency_key` ya existe).

**Cotización guardada por pedido (decisión de Daniel, pendiente de diseñar e implementar):** conservar la distancia estimada de la ruta por carretera comercio → dirección confirmada, sin sustituirla por los kilómetros redondeados para cobro; guardar la tarifa/regla aplicada y el domicilio mostrado al cliente (incluido $0 cuando corresponda). Registrar datos suficientes para reproducir la cotización, por ejemplo distancia en metros y versión de la regla; el esquema físico y la retención se definen en desarrollo. No implica guardar trayectoria GPS del repartidor. Al confirmar, congelar la cotización aceptada y no sobrescribirla por cambios posteriores de tarifas o rutas; si cambia la dirección antes de confirmar, recalcular y mostrar el nuevo total. El pago ofrecido al repartidor conserva su tratamiento propio y se paga completo. Ni columnas ni integración de mapas quedan implementadas por esta nota.

## Tablas nuevas (por dominio)

**Cliente y cobertura**
- `customers` — `clerk_id` único nullable, nombre, teléfono, email nullable, `is_active`. (B1: `users` no se toca.)
- `customer_addresses` — `customer_id` FK, etiqueta, texto, `location` Point, `zone_id` FK (calculado al guardar), instrucciones, `is_default`.
- `delivery_zones` — ciudad, nombre, `polygon geometry(Polygon, 4326)` (GiST), `base_fee`, `min_order` nullable, `is_active`. Es la **zona de promesa/tarifa** (principio 8): una dirección fuera de toda zona no se rechaza — se clasifica como cobertura extendida y su `zone_id` queda nulo. La zona v1 de Riosucio y las reglas de extendida llegan en VLZ-46.
- `marketplace_categories` + `restaurant_marketplace_categories` (PK compuesta) — taxonomía global sin tocar el `Category` interno. (B3)
- `business_hours` — `restaurant_id`, `weekday` 0–6, abre/cierra; único `(restaurant_id, weekday)`. «Abierto ahora» se calcula; `is_open` queda de override manual. (B4)

**Dinero (sin custodia — VLZ-41)**
- `commission_rules` — alcance (`global/marketplace_category/restaurant` + `scope_id`), `percent`, `min_fee` nullable, `version`, `valid_from/valid_to`. **Jamás se edita una regla vigente:** cambiar = fila nueva con `version+1`. (B7)
- `payments` — `order_id` FK, proveedor, `provider_payment_id` **único**, `provider_preference_id`, estado, `amount`, `marketplace_fee`, marcas de tiempo. Un pedido puede reintentar: varios `payments`, **uno solo aprobado** (índice único parcial).
- `payment_events` — `(provider, provider_event_id)` **único** + payload JSON. El webhook repetido es un no-op: así se cumple la idempotencia que pide el dossier.
- `ledger_entries` — el libro **inmutable**: `order_id`, actor (`merchant/platform/courier` + id), tipo (`merchant_sale/platform_fee/courier_pay/courier_bonus/refund/adjustment`), `amount` firmado por actor, `payment_id` y `payout_id` nullable, `reversal_of` nullable, nota. **Sin UPDATE ni DELETE** (garantizado por trigger en la migración M4): corregir = contra-asiento.
- `courier_payouts` — el único desembolso que sí hace VELZIA (repartidores, desde su fee): periodo, monto, estado, referencia. Los asientos se marcan con `payout_id` al liquidar.

**Despacho e incentivos (VLZ-47)**
- `couriers` — `clerk_id` único nullable, nombre, teléfono, documento, vehículo, estado de verificación (+motivo), `is_online`, `current_location` Point + `last_location_at`, `level` (`bronce/plata/oro`), dato de pago.
- `deliveries` — `order_id` **único** (1:1), `courier_id` nullable, estado (`searching/assigned/picked_up/on_the_way/delivered/failed`), `courier_pay_amount` **congelado al asignar**, marcas de tiempo de cada salto, prueba de entrega.
- `delivery_offers` — `delivery_id`, `courier_id`, `offered_amount`, estado (`offered/accepted/rejected/expired`), `expires_at`, `responded_at`. Índice único parcial: **una sola aceptada por entrega**.
- `courier_locations` — historial mínimo durante la entrega; purga automática > 30 días (retención corta, frente VLZ-38).
- `missions` — título, regla JSON (ej. *8 entregas hoy*, *5 en hora pico*), `bonus_amount`, vigencia, zona nullable.
- `courier_mission_progress` — progreso por repartidor/misión/periodo; único `(courier_id, mission_id, period_key)`. Al completar: asiento `courier_bonus` en el ledger.
- `courier_stats` — foto calculada por job (ventanas 7/30 días): ofertas **bien ofrecidas**, aceptadas, completadas, canceladas tras aceptar. De aquí sale el `level` y la prioridad de ofertas (VLZ-47).
- `support_requests` — reclamo atado al pedido (actor, motivo, estado, resolución). El MVP de soporte (B11), sin sistema de tickets.

**Reputación (piloto)**
- `order_reviews` — reseña doble por pedido entregado: `order_id` FK **único** (una reseña por pedido), `restaurant_id` FK, `courier_id` FK, `customer_id` FK, `store_rating` entero 1–5 nullable, `store_tags` JSON, `store_comment` nullable, `store_status` (`published/pending_moderation/removed`), `merchant_reply` nullable + `merchant_reply_at` nullable, `courier_rating` entero 1–5 nullable, `courier_tags` JSON, `courier_comment` nullable (**privado**: lo ven el repartidor y VELZIA, jamás público), `created_at`. Solo la puede crear el cliente dueño de un pedido `delivered`, dentro de 7 días; cada mitad puede omitirse. En el piloto **no** existe reseña pública por producto

## Integridad y concurrencia (las recetas que no pueden fallar)

| Riesgo | Mecanismo |
|---|---|
| Webhook de MP duplicado | `payment_events` único + procesar en transacción; el repetido responde 200 sin tocar nada |
| Cliente reintenta el checkout | Único parcial `(customer_id, idempotency_key)` en `orders` |
| Comisión que cambia a mitad de camino | Snapshot en `orders` al confirmar; reglas versionadas, nunca editadas |
| Dos repartidores aceptan la misma oferta | `UPDATE ... SET status='accepted' WHERE id=? AND status='offered' AND expires_at>now()` — gana quien afecte 1 fila; respaldo: único parcial de aceptada por entrega |
| Alguien «corrige» el libro mayor | Trigger que prohíbe UPDATE/DELETE en `ledger_entries`; corrección = contra-asiento con `reversal_of` |
| Pedido en cobertura extendida | `ST_Contains(zona.polygon, dirección.location)` solo **clasifica** el nivel de servicio (promesa vs extendida) dentro de la transacción que crea el pedido; la viabilidad la deciden precio/tiempo mostrados antes de pagar + aceptación atómica de un repartidor. Sin aceptación en la ventana: recogida en tienda o reembolso |

## PostGIS en el entorno real (Oracle) — paso 0 honesto

Hoy no hay PostGIS en ningún lado (el compose ni siquiera define Postgres: la BD vive en el servidor).
Antes de la migración M1, en ventana de mantenimiento y **con backup previo**:

```sql
SELECT version();
SELECT name, default_version FROM pg_available_extensions WHERE name IN ('postgis','pg_trgm');
```

- Si `postgis` está disponible: `CREATE EXTENSION postgis; CREATE EXTENSION pg_trgm;` con el superusuario
  del servidor — **fuera de Alembic** (la migración M1 solo *verifica* y aborta con mensaje claro si falta,
  el patrón guard que esta casa ya aprendió a golpes).
- Si no está: instalar el paquete PostGIS acorde a la versión mayor de Postgres del servidor (o migrar la
  BD al contenedor `postgis/postgis`) y repetir. Sin esto no hay Fase 1 geo.
- **Plan B registrado** (solo si el paso 0 se embolata): piloto con `lat/lng` float y punto-en-polígono en
  la app; se migra a PostGIS cuando la extensión exista. Es plan B, no el diseño.

## Plan de migraciones (todas aditivas, en orden)

| # | Contenido | Riesgo | Rollback |
|---|---|---|---|
| **M1** | Guard de extensiones + `delivery_zones`, `marketplace_categories` + puente | Nulo (tablas nuevas) | Drop de lo creado |
| **M2** | `restaurants` +6 columnas + `business_hours` | Nulo (nullable/default) | Drop de columnas nuevas |
| **M3** | `customers`, `customer_addresses` | Nulo | Drop |
| **M4** | `orders` +9 columnas + `commission_rules`, `payments`, `payment_events`, `ledger_entries` (+trigger) | Bajo: índices sobre `orders` en horario valle | Drop |
| **M5** | `couriers`, `deliveries`, `delivery_offers`, `courier_locations` | Nulo | Drop |
| **M6** | `courier_payouts`, `missions`, `courier_mission_progress`, `courier_stats`, `support_requests`, `order_reviews` | Nulo | Drop |

Reglas de despliegue: migración **antes** que el código que la usa; el backend viejo ignora todo lo nuevo
(por eso lo nullable importa); las apps móviles se publican después y toleran backend sin marketplace
(el runbook del dossier pide compatibilidad con apps viejas). El despliegue automático a `main` respalda
la BD antes de migrar — este plan se apoya en eso.

## Aceptación: el flujo completo, peso a peso (ejemplo A de TARIFAS-V1: productos $100.000, ruta promesa 1,5 km)

1. **Descubrir:** el cliente ve comercios `approved`; la cotización por ruta clasifica su entrega
   (promesa vs. extendida) sin jamás bloquear la compra por geografía (cobertura sin muro).
2. **Pedir:** `orders` nace con `channel='marketplace'`, snapshot de dirección, `delivery_fee=4500`
   (tarifa v1: base promesa) y la comisión **congelada** de `commission_rules` (12% comida) →
   `commission_amount=12000`. Ítems en `order_items`.
3. **Pagar:** `payments` registra el intento; el webhook (deduplicado en `payment_events`) lo deja
   `approved` con `marketplace_fee=16500` (comisión 12.000 + domicilio 4.500, dos líneas visibles
   para el comercio). La plata llega a la cuenta MP **del comercio** (VLZ-41).
4. **Registrar:** `ledger_entries`: `merchant_sale +100000` (informativo del comercio), `platform_fee
   +12000` y `delivery_fund +4500` (VELZIA). Ni un peso «queda en el aire»: cada monto tiene tabla, actor y momento.
5. **Entregar:** `delivery_offers` → un repartidor acepta atómicamente → `deliveries` con
   `courier_pay_amount=5000` congelado (fórmula de TARIFAS-V1); al entregar, asiento `courier_pay +5000` (+ `courier_bonus` si
   completó misión) y todo se suma en su próximo `courier_payouts`.
6. **Si hay reembolso:** `payments.status='refunded'` + contra-asientos con `reversal_of`. Nada se borra.

## Decisiones de modelado (registro corto)

- **PK enteras** en todo lo nuevo: consistencia con el repo y joins baratos; ningún actor necesita UUID público.
- **Operador VELZIA** = `users.role='operator'` con `restaurant_id NULL` (la columna ya es nullable y el rol es texto): consola sin tabla nueva de admins.
- **Nivel del repartidor** = campo en `couriers`, recalculado por job desde `courier_stats`; sin tabla de niveles en el MVP.
- **Snapshots JSON** donde el repo ya lo hace (`delivery_address_snapshot`, como `OrderEvent.metadata`): el pasado no se reescribe cuando el cliente edita su libreta.
