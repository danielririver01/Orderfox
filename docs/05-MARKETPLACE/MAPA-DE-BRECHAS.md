# Mapa de brechas — del SaaS por restaurante al Marketplace (VLZ-40)

> **Tarea:** VLZ-40 (Fase 0 · Descubrimiento) · **Fecha:** 2026-10-28
> **Insumo:** [AUDITORIA-BACKEND.md](AUDITORIA-BACKEND.md) (VLZ-39) + Dossier VELZIA.
> Cada brecha trae **decisión propuesta** y dueño. Lo marcado *(ratificar)* necesita el OK del fundador
> antes de construir; el resto es decisión técnica registrada.

## Principio rector

El marketplace se monta **extendiendo** el modelo actual: campos nuevos *nullable* en las tablas vivas y
**entidades satélite nuevas** para lo que no existe. Jamás renombrar, partir o re-significar tablas del SaaS
en producción. Un `Restaurant` = un comercio con **dos vitrinas**: su menú QR de siempre y la vitrina
marketplace (opt-in). La API nueva vive en `/api/v1/marketplace/...`; la actual no se toca.

## Las brechas y su decisión

### B1 · Cliente final — no existe como actor
Hoy el pedido guarda `customer_name`/`customer_phone` como texto libre; los únicos humanos del sistema son
dueños (`User` + Clerk) y empleados (PIN).
**Decisión: entidad nueva `customers`** (+ `customer_addresses`), autenticada con Clerk reutilizando el
puente `mobile_sync` (Clerk → JWT propio), enlazada por `clerk_id`. **No** meter clientes en `users`:
esa tabla tiene semántica de staff (`restaurant_id`, `pin_hash`, roles) y cada pantalla del panel la consulta;
contaminarla pone en riesgo el SaaS por cero ganancia. · *Dueño: diseño VLZ-43 · build Fase 1 (VLZ-32)*

### B2 · Comercio marketplace — activación y aprobación
Hoy `Restaurant` nace del registro SaaS y su `is_active` depende de la suscripción.
**Decisión: extender `restaurants`** con `marketplace_enabled` (opt-in), `marketplace_status`
(`pending/approved/rejected/suspended` + motivo registrado), `address` y ubicación (punto PostGIS) + `zone_id`.
Un restaurante SaaS actual activa su vitrina con **el mismo catálogo**; un comercio solo-marketplace puede
existir sin suscripción (el gate del marketplace **no** cuelga de `subscription_state`). · *Diseño VLZ-43 · build Fase 1*

### B3 · Taxonomía y descubrimiento multitienda
Hoy `Category` es interna de cada restaurante y descubrir = conocer el `slug`.
**Decisión: taxonomía global nueva** `marketplace_categories` (Comida, Supermercado, Ropa, Tiendas…) con
tabla puente hacia restaurantes; el `Category` interno no se toca. Descubrimiento: endpoint nuevo de
catálogo por **zona** (PostGIS), con búsqueda de texto (`pg_trgm`) sobre comercios y productos, abierto/cerrado
y tiempo estimado (`estimated_time` ya existe). · *Build Fase 1 · contrato VLZ-44*

### B4 · Horarios y disponibilidad
Hoy solo hay `is_open` (interruptor manual) y `Product.is_sold_out` (sin cantidades).
**Decisión: tabla nueva `business_hours`** (día/abre/cierra por comercio) y "abierto ahora" calculado en el
servidor; `is_open` queda como override ("cerrar ya"). Stock por cantidades queda **fuera del MVP**: el
dossier pide disponibilidad visible, no inventario fino. · *Build Fase 1*

### B5 · Cobertura geográfica
Hoy no hay nada geo (ni siquiera dirección en `Restaurant`).
**Decisión: construir `delivery_zones`** (ciudad, nombre, polígono PostGIS, tarifa base, activa) como
**zonas de promesa y tarifa, no como frontera de ventas** (decisión del fundador: *cobertura sin muro*).
Dentro de la zona: tarifa estándar y ETA garantizado. Fuera: **cobertura extendida** — la app calcula
por ruta el domicilio y el tiempo, los muestra **antes** de pagar, y el pedido sale como oferta mejor
pagada; si un repartidor acepta, hay venta. Sin aceptación en la ventana definida: recogida en tienda o
reembolso sin fricción. Ningún checkout se bloquea solo por caer fuera del polígono; los únicos «no»
son hechos (comercio cerrado, dirección imposible, nadie acepta la oferta).
La zona de promesa v1 de Riosucio y las reglas de extendida salen de VLZ-46. · *Diseño VLZ-43 · datos VLZ-46 · build Fase 1*

### B6 · El pedido marketplace
Hoy `Order` es de un restaurante, con pago registrado en caja.
**Decisión: extender `orders`** con columnas *nullable*: `customer_id`, `channel`
(`qr/whatsapp/marketplace`), snapshot de dirección de entrega, `delivery_fee`, `service_fee`, `tip`,
`commission_rule_id` + `commission_amount` (congelados al confirmar), `zone_id`. La cadena de estados se
**extiende** con `awaiting_courier → picked_up → on_the_way` sin renombrar los actuales; `OrderEvent` ya
audita cada salto. `restaurant_id NOT NULL` se mantiene: **1 pedido = 1 tienda** (regla del dossier).
· *Diseño VLZ-43 · build Fases 1–3*

### B7 · Dinero multiactor — sin custodia: Mercado Pago Connect (VLZ-41 ✅)
Hoy el dinero es 100% del restaurante; VELZIA cobra la suscripción por otro carril.
**Decisión del fundador (2026-10-28): VELZIA nunca toca la plata del pedido.** Cada comercio conecta
**su propia cuenta de Mercado Pago** (OAuth); el cliente paga en esa cuenta y el dinero le llega directo
al comercio. La comisión de VELZIA se cobra como `marketplace_fee` de MP, congelada al confirmar la
compra. Con esto **desaparecen la custodia de fondos y las liquidaciones a comercios**: quedan los
satélites de registro — `commission_rules` (versionadas), `ledger_entries` (inmutable: lo que MP reporta
por webhook) y reportes de conciliación. `Order` guarda los valores congelados. Al repartidor
**le paga VELZIA desde su comisión** (plata propia de VELZIA; el circuito se cuadra con las tarifas
de VLZ-37). · *Datos VLZ-43 · build Fase 2 (VLZ-31)*

### B8 · Repartidores y despacho
Hoy el pedido termina en el comercio.
**Decisión: construir** `couriers` (identidad propia, verificación documental, estado), `deliveries`
(1:1 con el pedido: repartidor asignado, marcas de tiempo, prueba de entrega) y `delivery_offers`
(oferta con `expires_at`; lo efímero vive en Redis, la asignación ganadora se persiste). Aceptación
**atómica**: un solo ganador vía actualización condicional — dos repartidores aceptando a la vez no pueden
ganar los dos. GPS: última posición + historial mínimo solo durante la entrega, con retención corta
(el detalle legal es de VLZ-38).
**Incentivos (idea del fundador, 2026-10-28):** dopamina sí, castigo disfrazado no. Los repartidores
confiables reciben **prioridad** (ven primero, y por unos segundos solo ellos, las mejores ofertas) más
misiones, rachas y niveles con bonos pagados desde el fee (bolsa presupuestada en VLZ-37); rechazar nunca
baja de un piso base de acceso — rechazar es un derecho del modelo — y la confiabilidad solo se mide
sobre ofertas bien ofrecidas (zona, distancia y pago razonables) premiando **completar**, no solo aceptar.
· *Diseño VLZ-43 · build Fase 3 (VLZ-34)*

### B9 · Identidad y marca — convivencia de los dos productos
Hoy Velzia = SaaS para restaurantes.
**Decisión: una sola marca paraguas VELZIA.** El SaaS sigue siendo la
herramienta del comercio — su evolución natural es la app **Velzia Hub** — y el marketplace pone la
cara pública: app **Velzia GO** (clientes) y **Velzia Rider** (repartidores). La identidad de color del marketplace se decide en [PALETA-VELZIA-V1.md](PALETA-VELZIA-V1.md) (blanco/negro/naranja, pendiente de aprobación) y **no hereda la paleta del menú digital**; el menú QR y el panel conservan la suya. En web, `velzia.shop` presentará ambos
mundos ("gestiona tu restaurante" / "pide en tu ciudad") cuando abra el piloto. No se renombra nada del
SaaS: costo de migración de marca = cero. *(Ratificar: nombres finales de las apps en tiendas.)*
· *Fase 1 (apps) · landing en Fase 4 (VLZ-35)*

### B10 · Operador VELZIA — la consola que no existe
Hoy no hay administración global: cada restaurante se autogestiona.
**Decisión: construir consola de operador** (web, en el mismo Flask, rol operador): aprobar/rechazar
comercios y repartidores **con motivo registrado** (exigencia del dossier y del frente legal), gestionar
zonas y tarifas, vigilar pedidos y conciliación. Esqueleto en Fase 1; crece con cada fase.
· *Build progresivo Fases 1–4*

### B11 · Soporte y reclamos
Hoy el soporte es el WhatsApp del restaurante; no hay tickets.
**Decisión MVP:** reclamo desde la app atado al pedido (motivo + descripción), cola simple en la consola
del operador. Sistema de tickets completo y PQRS formal se afinan con VLZ-38 (legal) — no antes.
· *Build Fase 2, junto a cancelaciones/reembolsos*

### B12 · Notificaciones al cliente y al repartidor
Hoy ntfy avisa solo al comercio; el cliente no tiene canal.
**Decisión:** push móvil (Expo → FCM/APNs) para cliente y repartidor desde su primera fase; ntfy se queda
como canal interno del comercio. Las plantillas de eventos (estado del pedido, oferta nueva) se definen
con los flujos, no antes. · *Diseño VLZ-44 · build Fases 1 y 3*

## Decisiones estructurales (resumen)

| # | Decisión |
|---|---|
| D1 | Un solo `Restaurant` = un comercio, doble vitrina opt-in; mismo catálogo para QR y marketplace |
| D2 | Clientes y repartidores son **entidades nuevas**; la tabla `users` (staff) no se toca |
| D3 | `orders` se extiende con *nullables*; `restaurant_id NOT NULL` permanece (1 pedido = 1 tienda) |
| D4 | El dinero **no pasa por VELZIA** (Mercado Pago Connect, directo a la cuenta del comercio); satélites inmutables registran reglas, fees y movimientos; el pedido guarda snapshots |
| D5 | Todo lo geo nace con PostGIS y alcance por zona **desde la Fase 1** (no se re-hace en la Fase 5) |
| D6 | API nueva bajo `/api/v1/marketplace/*`; ningún contrato actual del SaaS se rompe |

## Fuera del MVP (registrado para que nadie lo meta por la ventana)

Multitienda con un solo pago · billetera propia o custodia de fondos · suscripciones/crédito a clientes ·
anuncios patrocinados · fidelidad compleja · optimización masiva de rutas · entregas entre ciudades ·
precios con IA · integración POS/ERP · dark stores · categorías reguladas sin validación jurídica ·
calificaciones/reseñas (el dossier no las incluye en el MVP).

## Qué desbloquea este mapa

- **VLZ-41** ya sabe dónde vive cada peso: falta decidir el riel (split de pasarela vs liquidación propia).
- **VLZ-43** tiene la lista cerrada de entidades nuevas y extendidas: puede dibujar el DER sin adivinar.
- **VLZ-44** tiene los actores y canales: puede fijar auth (Clerk + `mobile_sync`) y push por app.
