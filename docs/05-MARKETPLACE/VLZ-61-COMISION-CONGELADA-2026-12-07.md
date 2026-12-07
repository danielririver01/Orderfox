# Cobro con `marketplace_fee` congelado

VLZ-61 [2.3], 7 de diciembre de 2026. **Avance de servidor; no cierra el ticket.**
Sin cobros, sin credenciales reales, sin llamadas a Mercado Pago, sin cambios
visuales y sin nueva dependencia.

Actualización posterior: [VLZ-59](VLZ-59-PAGOS-LEDGER-2026-12-07.md) ya añade el
esquema y procesador interno del libro. Los límites de este documento describen
el corte original de VLZ-61. El receptor HTTP y el creador se añadieron después,
según la actualización siguiente; el sandbox real sigue pendiente. Ninguno
de los dos tickets se da por cerrado.

Actualización de creación: [preferencias persistidas](MP-CHECKOUT-PREFERENCIAS-2026-12-07.md)
implementa ya el POST al adaptador, claim/idempotencia, recibo y endpoints propios,
verificados con proveedor simulado. La prueba externa y la integración visual
siguen pendientes; no se creó una preferencia real durante este desarrollo.

## Qué queda congelado al confirmar

`app/services/marketplace_commission_service.py` resuelve la regla publicada
aplicable y fija en el pedido:

- **Precedencia** `restaurante > categoría del marketplace > global`. Dos reglas
  del mismo alcance o dos categorías del comercio con porcentajes distintos
  **fallan cerrado**: no se elige "la primera".
- **Vigencia**: una regla con `valid_to` vencido o `valid_from` futuro no aplica.
  Una configuración cuyo global no está vigente no cotiza comisión.
- **Comisión** = porcentaje sobre el subtotal de **productos**, en pesos enteros
  con redondeo comercial (`ROUND_HALF_UP`). El domicilio nunca genera comisión.
- **`marketplace_fee`** = comisión + domicilio cobrado al cliente. Con domicilio
  gratis solo queda la comisión; así Velzia recibe el domicilio que paga el
  cliente y el comercio nunca lo financia.
- **Bolsa de incentivos** = porcentaje configurado (10%) sobre la comisión.

El snapshot se guarda en `orders.commission_percent`, `orders.commission_amount`
y en `orders.delivery_address_snapshot.commission` (regla, versión, fee, bolsa).
Cambiar la tarifa después exige una configuración nueva y **jamás reescribe un
pedido confirmado** (TARIFAS-V1 §7).

Una tienda sin versión publicada conserva la comisión `NULL` (comportamiento
anterior). Una cotización con versión publicada pero sin regla aplicable responde
`PRICING_UNAVAILABLE` (503) y no crea el pedido.

## Ejemplo A, peso a peso (TARIFAS-V1)

Comida, productos $100.000, ruta promesa 1,5 km, domicilio gratis desde $40.000:

| Concepto | Valor |
|---|---:|
| Comisión 12% sobre productos | $12.000 |
| Domicilio cobrado al cliente | $0 |
| `marketplace_fee` | $12.000 |
| Bolsa de incentivos (10% de la comisión) | $1.200 |
| Pago al repartidor (tarifa promesa) | −$5.000 |
| **Resultado antes de otros costos** | **$5.800** |

Bajo el umbral (productos $30.000, ruta promesa 2,5 km): comisión $3.600,
domicilio $5.700, `marketplace_fee` $9.300 y bolsa $360.

## Preferencia de pago (payload, sin cobro)

`app/services/marketplace_preference_service.py` construye y valida el payload
de Checkout Pro al comercio: líneas del pedido más domicilio cuando se cobra,
`marketplace_fee` congelado, `external_reference` del pedido y metadatos de la
regla. Rechaza pedidos sin comisión congelada, propina o cargo por servicio,
`fee` que cubra el total, líneas que no sumen el total y retornos que no sean
HTTPS (HTTP solo en loopback de desarrollo) o que lleven credenciales.

**No crea preferencias reales ni persiste pagos.** La creación, la tabla
`payments`, los webhooks idempotentes y el libro inmutable corresponden a
VLZ-59 [2.4], sujetos a la cuenta sandbox de Mercado Pago Connect (VLZ-58).

## Límites que no deben confundirse con los AC cumplidos

1. No se ha creado una preferencia real ni se ha cobrado en sandbox.
2. `payments`/`payment_events`/`ledger_entries` no existen todavía: el fee se
   congela en el pedido, no en un pago.
3. La comisión del repartidor y su liquidación siguen en fases posteriores
   (3.7/2.4); aquí solo se reserva la bolsa de incentivos.
4. El tratamiento de descuentos al calcular el umbral sigue pendiente
   (TARIFAS-V1 §1) y no se alteró.
5. La clasificación geográfica promesa/extendida sigue dependiendo del polígono
   publicado; no se certifica la promesa de doce minutos.

## Pruebas

- `tests/test_marketplace_commission.py` — **24 pruebas**: ejemplo A, umbral,
  redondeo, precedencia, ambigüedad, vigencia, inmutabilidad del snapshot,
  checkout congelado de punta a punta, `PRICING_UNAVAILABLE` y payload de
  preferencia.
- `tests_postgresql/test_pilot_publication.py::test_confirmed_order_freezes_published_commission`
  — confirma con PostgreSQL/PostGIS real que el pedido guarda 12,00%, $2.880 de
  comisión y `marketplace_fee` $7.880 (productos $24.000 + domicilio $5.000).
- Regresiones: `test_marketplace_checkout.py`, `test_marketplace_order_checkout.py`,
  `tests_postgresql/test_delivery_quote.py` y `test_approved_pilot_load.py`.

## Validación de cierre del lote

**1674 pruebas generales aprobadas** (175,26 s, `pytest -q --no-cov
-p no:randomly`) y **49 pruebas PostgreSQL/PostGIS aprobadas** en contenedor
`postgis/postgis:14-3.4` desechable, eliminado al terminar; contenedores previos
intactos. Suite rápida `marketplace or core`: 901 aprobadas. Ruff sin hallazgos
nuevos en los archivos del lote y `py_compile` correcto. Evidencia:
`.pytest_cache/vlz61-full.log` y
`.pytest_cache/vlz61-commission-postgresql/postgresql.log`.
