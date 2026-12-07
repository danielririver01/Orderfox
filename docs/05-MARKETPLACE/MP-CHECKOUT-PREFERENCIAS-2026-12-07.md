# Preferencias de Mercado Pago: creación persistida y consulta autenticada

7 de diciembre de 2026. Avance de VLZ-61/VLZ-59, ambos In Progress.
**No se creó ninguna preferencia real ni se hicieron cobros o llamadas reales a MP.**
La API y las transacciones se probaron con Flask/PostgreSQL reales y solo la
frontera HTTP de Mercado Pago sustituida por respuestas sintéticas. No hay
cambios visuales, paquetes nuevos, modificaciones de `.env`, commit/push ni producción.

Actualización posterior: [recuperación sin repetir POST](MP-RECUPERACION-PREFERENCIAS-2026-12-07.md)
ya implementada y validada con proveedor simulado. La base local avanzó a
`2d58f9a0b1c2` con respaldo y datos anteriores conservados. Este documento
mantiene el corte de creación de preferencias; usar el nuevo detalle para
recuperación. Los criterios externos y de revocación siguen abiertos.

## Qué hace el flujo

- `POST /api/v1/marketplace/orders/{order_id}/payment-preference` requiere JWT
  de cliente activo, pedido propio marketplace pendiente y vigente, comercio
  aprobado y conexión MP utilizable. No acepta importe, cliente, credencial,
  retornos ni otros campos financieros desde JSON. El servidor calcula todo.
- Requiere `Idempotency-Key` de 16–128 caracteres seguros. Se guarda su hash,
  único por cliente. Una clave de otro pedido produce conflicto. Una preferencia
  activa del mismo pedido se reutiliza aunque llegue otra clave.
- Guarda `mp_preference_attempts` en una transacción **antes del POST externo**:
  vínculo, pedido, cliente, payload y SHA-256, expiración, clave y estado
  `processing`. El payload no contiene tokens, documentos ni datos del pagador.
- Tras el commit libera los bloqueos antes de llamar POST `/checkout/preferences`.
  Usa la credencial del comercio que fijó el vínculo, timeout y redirects
  desactivados. No hace reintentos automáticos.
- Valida la respuesta contra vendedor, pedido, ítems COP, comisión/domicilio
  congelados, metadata y expiración. Solo libera `sandbox_init_point` HTTPS de
  host sandbox permitido, sin credenciales/fragmentos y con `pref_id` idéntico.
  Un enlace de producción no sirve como fallback en este modo.
- Antes de entregar el enlace vuelve a comprobar conexión, estado del pedido,
  cliente y contenido económico frente al snapshot. Desconexión, pago ya
  observado, expiración o cambio del pedido en vuelo conservan el intento como
  `blocked`, sin entregar el enlace. No se modifica una tarifa para acomodarlo.
- `GET` en la misma ruta consulta el estado propio sin contactar MP y sin
  devolver el enlace. Un retorno del navegador no confirma pagos. Solo el
  receptor firmado + GET del pago oficial registra el pago y el libro.
- El pago conserva además `provider_preference_id` desde el intento persistido.
  El procesador histórico sigue aceptando observaciones anteriores sin esa
  referencia opcional; no se inventa una preferencia donde no se conoce.

## Estados y reintentos

| Estado persistido | Resultado |
|---|---|
| `processing` | Hay claim durable; solicitudes concurrentes no envían otro POST |
| `ready` | Recibo validado, enlace sandbox; mismo pedido reutiliza el resultado |
| `uncertain` | Timeout, 5xx, redirect o recibo no verificable: no repetir POST |
| `failed` | Rechazo definitivo 400/401/403/404/422: misma clave devuelve el mismo fallo; una nueva clave explícita permite otro intento |
| `blocked` | Se creó una preferencia verificable pero el pedido/conexión cambió; no liberar enlace ni crear otro a ciegas |

POST devuelve 200 con enlace listo o `payment_recorded`; 202 para un intento
persistido sin enlace utilizable; 409 para conflicto. Configuración/conexión no
utilizable devuelve 503. La consulta de estado informa el estado persistido del
intento y su expiración; no equivale a un cobro ni a disponibilidad de fondos.

La documentación consultada distingue la API de preferencias de Payments y
Orders. **No se encontró garantía de idempotencia remota para POST de preferencias**:
no se asume que enviar `X-Idempotency-Key` allí haga seguro repetirlo. La protección
es el claim PostgreSQL y la prohibición de reenviar resultados inciertos.

Fuentes oficiales consultadas el 7 de diciembre:
[crear preferencia](https://www.mercadopago.com.co/developers/en/reference/online-payments/checkout-pro-preferences/create-preference/post),
[vigencia](https://www.mercadopago.com.co/developers/en/docs/checkout-pro-preferences/additional-settings/term-of-preference),
[idempotencia en Payments/Refunds](https://www.mercadopago.com.co/developers/en/news/2023/01/04/Idempotency-key-usage-will-be-mandatory).

## Persistencia y protección

Migración aditiva `1c47e8f9a0b1`, hija de `0b36d7e8f9a0`, probada en PostGIS
desechable y aplicada después **solo en local** junto con las dos intermedias
desde `ef14b5c6d7e8`. Sin producción. Se verificó PostgreSQL loopback
`orderfox:5432`, respaldo custom legible y los conteos/huellas de todas las
tablas anteriores: ningún dato anterior cambió. Las cinco tablas nuevas quedaron
vacías. Repetir el script detecta la revisión aplicada sin migrar otra vez.
El cargador del piloto reconoce el nuevo head sin aplicarlo automáticamente.

Evidencia local: `.pytest_cache/mp-preferences-local-migration.json`; respaldo
privado de 219.721 bytes en la ruta indicada por ese recibo. Script específico
`scripts/marketplace/apply_mp_preferences_local.py`, solo lectura por defecto;
`--apply` exige el origen exacto y rechaza destinos distintos al PostgreSQL local.
No inicia `create_app`, scheduler ni proveedores. El flag de solicitudes MP se
comprobó después y sigue en false; no se escribieron secretos ni datos de muestra.

Índice único parcial: un intento activo por pedido. Índice único de clave por
cliente y de ID de preferencia remota. Triggers rechazan DELETE/TRUNCATE,
modificaciones al claim/payload/expiración y reescritura de resultados finales.
Las correcciones necesitan un mecanismo explícito de recuperación; no se
restablece `processing` editando una fila final.

El helper de vínculos se separó en una operación que permite al creador mantener
el bloqueo del pedido y confirmar vínculo + claim juntos. El registro interno
histórico conserva su comportamiento y commit propio.

## Configuración pendiente y límites para Done

`MP_CONNECT_REQUESTS_ENABLED` sigue apagado. Se añadieron vacíos, con defaults
de prueba también vacíos:

- `MP_CONNECT_CHECKOUT_SUCCESS_URL`
- `MP_CONNECT_CHECKOUT_PENDING_URL`
- `MP_CONNECT_CHECKOUT_FAILURE_URL`

Deben ser retornos HTTPS estáticos del servidor. No se inventaron rutas de GO
ni se presentó el callback técnico como pantalla terminada. El inicio desde GO
utilizará las superficies aprobadas; cualquier nueva vista requiere propuesta
visual y aprobación previa. GO sigue en desarrollo, no está congelado.

Antes de cerrar VLZ-58/61/59 faltan:

1. Revisar la aplicación MP existente antes de pedir otra; obtener Client ID,
   Secret, retorno OAuth/PKCE y entorno sandbox colombiano por canal seguro.
   No copiar el token/webhook SaaS por suposición ni pedir secretos en el chat.
2. Probar la respuesta y los enlaces reales del modo de prueba contratado/configurado;
   el adaptador actual exige sandbox. Contrastar fee retenido y gastos reales
   de MP frente al importe esperado, sin tratar el libro como saldo custodiado.
3. Completar la superficie de gestión y la resolución operativa de
   contradicciones. La API de búsqueda/recuperación ya está implementada,
   auditada y validada con proveedor simulado, sin repetir el POST. Falta la
   interfaz aprobada y la verificación externa.
4. Expirar/revocar en MP las preferencias **ya emitidas** cuando corresponda
   desconexión/cancelación. La guarda actual impide nuevos POST/entregas del
   enlace y bloquea resultados en vuelo, pero no se debe afirmar que un enlace
   ya abierto en MP quedó revocado remotamente. Este AC de desconexión no se
   da por cerrado hasta integrar y verificar esa operación.
5. Integración GO/Hub y prueba externa completa: compra, rechazo, reentrega,
   desconexión, expiración y recuperación, con capturas y aprobación de nuevas
   vistas cuando aplique. No marcar Done basándose solo en respuestas simuladas.

## Evidencia

- **1728 pruebas generales aprobadas**, salida 0, 203,89 s;
  `.pytest_cache/mp-preferences-full.log`.
- **124 PostgreSQL/PostGIS aprobadas**, 24,58 s, JUnit con cero fallos,
  errores u omisiones; `.pytest_cache/mp-preferences-final-postgresql/postgresql.xml`
  y `postgresql.log`. Contenedor propio eliminado, contenedores previos conservados.
- **54 específicas aprobadas** de recibos/URLs/permisos, cadena de migraciones
  y cargador; `.pytest_cache/mp-preferences-unit.log`.
- Ruff limpio en archivos nuevos/ruta/servicios/auxiliares de este lote;
  sintaxis de 19 archivos Python comprobada y `git diff --check` correcto.
  Se conservan los avisos históricos del agregado de modelos y settings.
- Claim visto desde conexión independiente antes del POST, solicitudes
  solapadas sin segundo POST, timeout/5xx/redirect/JSON inválido sin reenvío,
  nueva clave tras rechazo definitivo, colisión entre pedidos, recibos
  contradictorios y dominios engañosos rechazados, desconexión/cambio de importe
  en vuelo, estado consultado con JWT y enlace preferencia → pago → asientos.
- Pruebas escritas antes del servicio (`mp-preferences-red/postgresql.log`).
  Una regresión nueva demostró la liberación de un enlace con importe cambiado
  durante la red antes de corregirlo (`mp-preferences-freeze-red/postgresql.log`).
  Un ID remoto sintético compartido entre casos se aisló por checkout, sin
  debilitar su unicidad real. La prueba de TRUNCATE del vínculo ahora usa
  CASCADE para llegar al trigger aun con la nueva FK: sigue exigiendo la causa
  SQL exacta y no acepta un error cualquiera como éxito.
- Recibo local con hashes: `.pytest_cache/mp-preferences-receipt.json`.
