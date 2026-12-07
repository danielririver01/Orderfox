# VLZ-59: persistencia de pagos y libro inmutable

7 de diciembre de 2026. **Avance interno; VLZ-59 sigue In Progress.**
Se aprovecha el snapshot de VLZ-61. No se han creado preferencias, cobros,
reembolsos ni llamadas a Mercado Pago. GO, producción y las credenciales SaaS
permanecen intactos; este lote queda local, sin commit/push.

Actualización posterior: [creación persistida de preferencias](MP-CHECKOUT-PREFERENCIAS-2026-12-07.md)
ya implementada y validada con proveedor simulado. Head local aplicado
`1c47e8f9a0b1` tras respaldo y verificación de datos anteriores. Este documento
conserva los cortes de validación del libro; el nuevo detalle es la referencia
vigente para el creador. No se ha probado todavía un cobro real en sandbox.

## Implementado y contrato de confianza

- Migración aditiva `fa25c6d7e8f9`, hija de `ef14b5c6d7e8`: `payments`,
  `payment_events` y `ledger_entries`. Probada solo en PostgreSQL/PostGIS
  desechable y aplicada luego solo en desarrollo junto con sus sucesoras, hasta
  `1c47e8f9a0b1`. El cargador del piloto reconoce el nuevo head sin migrar
  automáticamente ni modificar su configuración.
- `record_verified_event(credential_id, event_id, payload)` es una API **interna**.
  Su llamador debe haber consultado el pago oficial con la credencial histórica
  correspondiente. No exponerla a JSON del cliente, retornos del checkout ni al
  cuerpo del webhook. El receptor HTTP descrito abajo consulta MP y aplica esas
  comprobaciones antes de invocarla.
- Valida vendedor, pedido marketplace, moneda COP, entorno sandbox, importe
  entero exacto, fecha con zona horaria y snapshot de comisión/fee. Descarta
  datos del pagador, tarjeta y tokens; solo conserva la observación normalizada.
- Evento único por proveedor/identificador; el replay idéntico devuelve las
  mismas referencias sin escribir. Un ID reutilizado con otro contenido falla.
  Bloqueo por evento y por pedido en PostgreSQL: pago, evento y asientos se
  confirman juntos o se revierten juntos.
- Un pago aprobado por pedido: protegido por servicio e índice único parcial.
  La marca de aprobación persiste tras el reembolso, para no autorizar un
  segundo cobro del mismo pedido. Un intento rechazado sí admite otro pago.
- Una entrega distinta del mismo estado no vuelve a crear asientos. Una
  observación antigua queda registrada como `stale` sin retroceder el estado.
  Estados contradictorios con la misma fecha fallan cerrado.
- `ledger_entries` y `payment_events` rechazan UPDATE, DELETE y TRUNCATE por
  trigger. Las correcciones se agregan, nunca se reescribe el historial. El
  trigger también verifica que el asiento corresponda al evento/pago/pedido y
  que un contraasiento invierta exactamente el original, con igual actor.
- Reembolso total **ya confirmado por MP**: agrega contraasientos ligados por
  `reversal_of`, una sola vez. No ejecuta un reembolso. Los parciales y el
  reembolso recibido sin la aprobación anterior requieren conciliación; no se
  inventa una distribución ni se confirma un aviso que no se pudo procesar.

## Ejemplo y significado de los asientos

Productos $100.000, domicilio $5.700 y comisión $12.000:

| Registro | Importe COP | Significado |
|---|---:|---|
| Pago | 105.700 | Total del cliente |
| Fee congelado | 17.700 | Comisión + domicilio |
| `merchant_sale` | +100.000 | Venta bruta informativa del comercio |
| `platform_fee` | +12.000 | Comisión de Velzia |
| `delivery_fund` | +5.700 | Domicilio cobrado al cliente |

Se respeta el ejemplo de `DISENO-DE-DATOS.md`: la venta bruta del comercio es
informativa y **no se suma a las participaciones de Velzia como si fueran fondos
adicionales**. Participación del comercio antes del coste de MP: $88.000;
$88.000 + $17.700 = $105.700. No representa un saldo custodiado ni la
liquidación neta real de MP. Con domicilio gratis no se crea `delivery_fund`.

## Firma y recepción HTTP verificadas localmente

`marketplace_webhook_signature.verify_signature` verifica el manifiesto
`id:<data.id>;request-id:<x-request-id>;ts:<ts>;` con HMAC-SHA256 y comparación
constante. Exige los campos y rechaza duplicados/ambigüedad. Solo admite IDs
numéricos porque este flujo es de **payments**, no de otros tópicos.
La firma acredita el ID del recurso; **no autentica el JSON del aviso**.
No se agregó una ventana temporal arbitraria que descarte reentregas legítimas:
la deduplicación debe persistir en base de datos.

La migración aditiva `0b36d7e8f9a0`, hija de `fa25c6d7e8f9`, incorpora
`mp_payment_bindings`: pedido, cliente y credencial histórica inmutables por
trigger (UPDATE/DELETE/TRUNCATE rechazados). Ambas migraciones se probaron en
PostgreSQL desechable y después se aplicaron solo a la base local, ahora en
`1c47e8f9a0b1`, según el nuevo detalle y el recibo de respaldo/verificación.
No se aplicó ninguna de ellas a producción.

`marketplace_payment_notifications.register_binding` es interno y valida el
cliente activo dueño del pedido, estado pendiente, vigencia y conexión actual
del comercio aprobado. El cliente debe proceder de la autenticación del futuro
creador de preferencias. Repetir con la misma conexión devuelve el mismo vínculo.
`prepared_preference` añade `metadata.velzia_checkout_id` y una URL fija de
notificación a partir del origen configurado, conservando fee e ítems de VLZ-61.
Este helper no crea preferencias externas; el creador y sus endpoints se
implementaron después y se documentan en el nuevo detalle.

`POST /api/v1/marketplace/mp/payments/{binding_id}/notifications`:

1. Exige un único `data.id`, verifica firma y toma la credencial del vínculo
   persistido, nunca del JSON ni de un credential_id proporcionado por el aviso.
2. Consulta GET `/v1/payments/{id}` con timeout, sin seguir redirecciones y sin
   mantener transacción abierta durante la red. La desconexión posterior del
   comercio no borra este vínculo ni impide conciliar un pago anterior.
3. Valida sandbox, moneda, ID consultado, vendedor, pedido, importe y metadata
   del checkout. El cuerpo y el ID de entrega no firmado del aviso se ignoran.
4. Deduplica por hash de la observación oficial normalizada. Así una reentrega
   que consulta un estado más reciente no colisiona por reutilizar el ID del
   cuerpo; una observación idéntica no duplica nada.
5. Devuelve 200 solo tras procesar/confirmar la transacción; 401 para firma no
   verificable, 400 para referencias/consultas inválidas, 503 ante fallo del
   proveedor, configuración ausente o necesidad de conciliación. No devuelve
   credenciales, datos de tarjeta o del pagador.

Sigue deshabilitado por `MP_CONNECT_REQUESTS_ENABLED=false`; el nuevo
`MP_CONNECT_WEBHOOK_SECRET` está vacío y separado del webhook SaaS existente.
No se copió el secreto del `.env`. En pruebas, solo se sustituyó la consulta
externa con respuestas sintéticas; Flask, migraciones y persistencia fueron reales.

Fuentes oficiales consultadas el 7 de diciembre:
[notificaciones](https://www.mercadopago.com.co/developers/en/docs/checkout-pro-preferences/additional-settings/optional-notifications?scope=prod),
[consulta del pago](https://www.mercadopago.com.co/developers/en/reference/payments/_payments_id/get).

## Próximo trabajo para cerrar el flujo, sin saltar VLZ-58/61

1. Validar en sandbox real el creador persistido ya implementado, sus respuestas
   y enlaces; terminar recuperación de resultados inciertos y revocación de
   enlaces emitidos. El flujo local completo sigue usando proveedor simulado.
2. Añadir recuperación operativa de entregas pendientes de conciliación. El
   receptor ya funciona con proveedor simulado; una respuesta 503 conserva la
   posibilidad de reentrega y no debe tratarse como entrega completada.
3. Completar sandbox colombiano con el propietario. Verificar allí el campo
   real de fee retenido y conciliarlo con el snapshot, no confundir el importe
   esperado con una liquidación real. Probar aprobados, rechazos, repeticiones,
   desconexión, reembolsos y retorno Hub conforme a su diseño aprobado.
4. Integrar los estados de pedido y recuperación operativa según las tareas
   dependientes. Aquí no se alteró el estado operativo del pedido ni su caja SaaS.

## Credenciales existentes y acuerdo con el propietario

Daniel autorizó continuar e indicó que puede crear/configurar lo que falte para
integrar todo. Solo se comprobaron los **nombres** del `.env`: existen
`MP_ACCESS_TOKEN` y `MP_WEBHOOK_SECRET`, sin configuración OAuth Connect.
No se copiaron valores ni se habilitaron llamadas. No es obligatorio crear otra
cuenta/app por pertenecer a otro producto: antes hay que comprobar en el panel
si la aplicación existente admite la configuración de marketplace/OAuth/PKCE y
el retorno requerido. Para Connect hacen falta Client ID, Client Secret y la
autorización individual del vendedor; el Access Token actual no la sustituye.
No pedir claves en el chat. No tocar la app ni el webhook SaaS sin revisar su uso.
[Contrato OAuth oficial](https://www.mercadopago.com.co/developers/es/docs/security/oauth/creation).

## Evidencia de validación

- **1700 pruebas generales aprobadas** (190,75 s),
  `.pytest_cache/vlz59-full.log`. Los guardas bloquearon 3 intentos de red y 6
  de base insegura de casos negativos existentes; no hubo llamadas reales a MP.
- **73 pruebas PostgreSQL/PostGIS aprobadas** (16,24 s), incluidas 24 nuevas
  de libro y dinero. `.pytest_cache/vlz59-ledger-final-postgresql/postgresql.log`.
  Contenedor propio eliminado y contenedores anteriores conservados.
- **53 específicas aprobadas** de firma/normalización, cadena de migraciones y
  compatibilidad del cargador local; 25 de ellas son nuevas de firma/datos.
- `py_compile` correcto en los 12 archivos Python del lote. Ruff limpio en
  archivos nuevos y auxiliares modificados; `app/models/__init__.py` conserva
  exactamente los 19 avisos anteriores de HEAD (2 I001, 10 RUF100, 7 F401).
  No se reorganizaron las importaciones históricas como cambio colateral.
- `git diff --check` correcto. Sin cambios en GO ni validación visual atribuida
  a esta tarea de servidor.

Las pruebas se escribieron primero: el primer intento aislado falló al importar
el servicio aún inexistente (`.pytest_cache/vlz59-red/postgresql.log`). Una
ejecución intermedia detectó IDs sintéticos compartidos entre casos sobre la
misma base: se aislaron por credencial, conservando los replays y colisiones
intencionales dentro de cada caso. No se debilitó la unicidad global real.

## Revisión adicional de calidad solicitada por Daniel

Los resultados anteriores sí se comprobaron: el informe JUnit de PostgreSQL
registra 73 casos, cero fallos, errores u omisiones; 24 pertenecen al libro.
Sin embargo, las pruebas concurrentes originales podían pasar con ejecución
secuencial, y algunas pruebas SQL aceptaban cualquier `DBAPIError`. Esas
limitaciones se corrigieron, sin confundir ejecución verde con cobertura completa.

- Se reprodujo un defecto de validación: `status=[]` o `status={}` lanzaban
  `TypeError` en vez de `PaymentError`. Dos regresiones fallaron antes de la
  corrección (`.pytest_cache/vlz59-status-regression-red.log`); después pasan
  los 27 casos de normalización/firma (`vlz59-status-regression-green.log`).
  No se detectó escritura de dinero incorrecta por este defecto: el procesador
  ya hacía rollback; ahora el rechazo es controlado.
- Una prueba nueva mantiene bloqueado el pedido desde una conexión y observa
  en `pg_stat_activity` a dos workers distintos esperando bloqueos a la vez.
  Solo entonces libera el pedido y verifica un pago, un evento y tres asientos.
  No depende de suponer simultaneidad por usar `ThreadPoolExecutor`.
- Las pruebas de inmutabilidad exigen el mensaje del trigger y SQLSTATE 55000.
  La aprobación única exige el nombre `uq_payment_order_approval`. Los intentos
  de contraasiento inválido y origen incorrecto exigen sus mensajes específicos.
  Un fallo de permisos/conexión no puede satisfacer esas comprobaciones.
- Se alteraron cinco comportamientos **solo en memoria**, con restauración
  automática por fixture: omitir asientos, cambiar comisión +$1, domicilio +$1,
  omitir los contraasientos y atribuir la comisión al actor incorrecto. En los
  cinco casos las aserciones originales de negocio fallan por el resultado
  incorrecto; la prueba de calidad lo exige explícitamente. No se trata de
  cinco cobros externos ni de mutaciones permanentes del código.
- Resultado PostgreSQL revisado: **79 aprobadas**, cero fallos/errores/omisiones,
  17,58 s. Evidencia `.pytest_cache/vlz59-quality-final-postgresql/postgresql.xml`
  y `postgresql.log`; contenedor propio eliminado, servicios previos conservados.

Suite general tras la corrección: **1702 aprobadas**, 192,37 s y salida 0,
`.pytest_cache/vlz59-quality-full.log`. Ruff, sintaxis y `git diff --check`
correctos en los archivos de la revisión. Recibo local con hashes de los cuatro
archivos Python revisados: `.pytest_cache/vlz59-quality-receipt.json`.
El sandbox real sigue pendiente: estas pruebas no certifican todavía el flujo
externo completo de Mercado Pago. La recepción HTTP se añadió después, según
la sección correspondiente, sin atribuirle una prueba real del proveedor.

## Validación del receptor y vínculo de checkout

- **1703 pruebas generales aprobadas**, salida 0, 208,02 s;
  `.pytest_cache/vlz59-notifications-full.log`.
- **99 PostgreSQL/PostGIS aprobadas**, JUnit con cero fallos, errores u omisiones,
  19,26 s; `.pytest_cache/vlz59-notifications-verified-postgresql/postgresql.xml`
  y `postgresql.log`. Contenedor propio eliminado, servicios anteriores conservados.
- **42 específicas aprobadas** de Connect/cabeceras/privacidad/migraciones y
  compatibilidad del cargador; `.pytest_cache/vlz59-notifications-targeted.log`.
- Ruff limpio en los archivos nuevos y ruta ampliada; sintaxis comprobada y
  `git diff --check` correcto. No se añadieron paquetes ni se modificó `.env`.
- Red inicial: servicio todavía inexistente
  (`.pytest_cache/vlz59-notifications-red/postgresql.log`). La comprobación de
  ciclo de vida detectó que se podía preparar un payload para un pedido cancelado;
  se reprodujo antes de corregir (`vlz59-notification-lifecycle-red/postgresql.log`).
  Ahora se rechazan cancelados, vencidos y clientes inactivos, sin impedir que
  una notificación histórica concilie un dinero ya recibido.
- Casos HTTP adicionales: firma inválida sin GET, flag apagado sin GET, datos
  contradictorios en el cuerpo ignorados, ID consultado/vendedor/pedido/metadata
  incorrectos rechazados, fallo 503 del proveedor recuperable, redirects y JSON
  inválido no confirmados, query duplicada rechazada, reentrega con estado más
  reciente y vínculo persistido inmutable. IDs/eventos y asientos se verifican
  consultando PostgreSQL, no se sustituyó su persistencia por mocks.
- Recibo local con hashes de implementación/pruebas:
  `.pytest_cache/vlz59-notification-receipt.json`.

VLZ-59 permanece In Progress. Sin preferencias reales ni sandbox externo completo,
sin nuevos commits/push y sin producción. GO continúa su desarrollo según
dependencias; toda nueva vista debe ser revisada y aprobada antes de implementarse.
