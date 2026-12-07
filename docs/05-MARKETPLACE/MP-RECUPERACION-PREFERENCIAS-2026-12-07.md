# Recuperación de preferencias inciertas de Mercado Pago

7 de diciembre de 2026. Avance de VLZ-58/61/59, sin cierre de tickets.
No se hicieron consultas reales a Mercado Pago ni cambios visuales. GO sigue
en desarrollo; toda vista nueva requiere revisión previa del propietario.
Sin contratación, gastos, paquetes nuevos, commit/push ni producción.

## Problema y comportamiento

Un timeout al crear la preferencia no demuestra que Mercado Pago no la haya
creado. Repetir el POST podría dejar más de un enlace. Ahora el dueño del
comercio o un operador global activo pueden consultar el resultado anterior
sin repetir el POST ni editar su historial.

- `GET /api/v1/marketplace/mp/preferences/recovery` lista hasta 50 casos
  pendientes: pedido, comercio, estado, fechas, referencias candidatas y códigos
  de motivo/acción. El dueño solo ve su comercio; el operador autorizado puede
  revisar el piloto. No se exponen tokens ni datos personales del pagador.
- `POST /api/v1/marketplace/mp/preferences/{attempt_id}/recover` usa JWT del
  personal y comprueba el alcance otra vez al guardar, después de la red.
  Rechaza actor/credencial/importes en el JSON. El cliente comprador no puede
  invocarlo. No requiere una suscripción SaaS.
- Lee el vínculo persistido y su credencial histórica, aunque el comercio se
  haya desconectado después. No reconecta la cuenta ni habilita cobros nuevos.
- Busca por `external_reference` en GET `/checkout/preferences/search`. Los
  resúmenes no bastan: consulta después cada candidato con GET por ID.
  Verifica vendedor, pedido, ítems, fee, metadata del checkout y expiración
  contra el snapshot y su SHA-256. No acepta el primer resultado a ciegas.
- Búsqueda acotada a dos páginas de cinco resultados, máximo diez candidatos,
  con presupuesto temporal y timeouts/redirects bloqueados. Una consulta
  truncada o inconsistente no libera ningún enlace ni permite otro POST.
- Solo una coincidencia completa permite guardar la recuperación. El siguiente
  POST de inicio de pago del comprador puede devolver el mismo enlace si el
  pedido, la conexión y la vigencia siguen válidos; no crea otra preferencia.
  GET de estado no entrega enlaces. El pago solo lo confirma el webhook + GET
  oficial del pago, conservando preferencia → pago → asientos.

## Evidencia que no se reescribe

Migración `2d58f9a0b1c2`, hija de `1c47e8f9a0b1`:

- `mp_preference_recoveries`: referencia validada, enlace, indicador de
  expiración remota, actor, UTC y huella del request original; una resolución
  por intento e ID remoto único.
- `mp_preference_recovery_events`: consultas y resultados, actor, UTC e IDs de
  candidatos propios, sin guardar el cuerpo completo del proveedor.

Ambas tablas prohíben UPDATE, DELETE y TRUNCATE por trigger. Otro trigger exige
que la resolución corresponda al SHA-256 del intento original. El claim original
permanece `processing` o `uncertain`; el estado utilizable se deriva de su
resolución, sin convertir ese historial en un supuesto POST exitoso.

Dos consultas simultáneas conservan una sola resolución. Si la respuesta del
POST original llega tarde y contradice el ID recuperado, el checkout se bloquea
con ambas referencias visibles para revisión. No se oculta el caso de la cola.

## Qué se decide automáticamente y qué queda pendiente

| Resultado | Comportamiento |
|---|---|
| Una coincidencia íntegra | Recuperar referencia; liberar enlace solo si aún es utilizable |
| Preferencia remota expirada | Recuperar para trazabilidad, sin enlace utilizable |
| Sin coincidencias | Mantener la incertidumbre; no es prueba de que se pueda repetir el POST |
| Varios candidatos propios válidos | Bloquear nuevos intentos de ese pedido y pedir revisión |
| Datos contradictorios del mismo checkout | Bloquear y conservar los candidatos para revisión |
| Búsqueda incompleta | No elegir ni crear nada; informar el límite |
| Proveedor no disponible | Error controlado y consulta auditada, sin resolución falsa |
| Permiso revocado durante la consulta | No guardar ni revelar el resultado al actor revocado |

La cola devuelve `LOOKUP_PROVIDER`, `REVIEW_MATCHES` o `REVOKE_PREFERENCE`,
según lo que se sabe. Los bloqueos por candidatos contradictorios no se limpian
por una búsqueda posterior vacía: requieren una resolución operativa explícita,
todavía pendiente. No se autoriza un segundo cobro para salir de un error.

Fuentes oficiales consultadas:
[búsqueda](https://www.mercadopago.com.co/developers/en/reference/online-payments/checkout-pro-preferences/search-preferences/get),
[consulta por ID](https://www.mercadopago.com.co/developers/en/reference/online-payments/checkout-pro-preferences/get-preference/get).
La búsqueda del proveedor se limita a los últimos 90 días; un resultado vacío
no demuestra ausencia histórica. No se instaló ningún SDK ni se activó la API.

## Límites y siguiente trabajo

La recuperación no revoca enlaces ya emitidos ni reembolsa dinero. Sigue
pendiente el cierre remoto de preferencias al desconectar/cancelar, con su
confirmación y auditoría. Referencia para ese trabajo:
[actualizar preferencia](https://www.mercadopago.com.co/developers/en/reference/online-payments/checkout-pro-preferences/update-preference/put).
También faltan la resolución operativa de contradicciones, las superficies
GO/Hub/Control aprobadas y la prueba sandbox externa con la aplicación MP real.

Los flags y retornos siguen sin habilitar; no se copiaron el Access Token ni el
webhook SaaS. No declarar Done por los resultados sintéticos. El script local
solo admite planes acotados y PostgreSQL loopback `orderfox:5432`, con respaldo
previo y verificación de tablas/datos anteriores. El plan de recuperación se
comprobó primero sin `--apply` y se aplicó tras validar el alcance afectado.
La base local quedó en `2d58f9a0b1c2`: las dos tablas nuevas vacías y los
conteos/huellas de todas las tablas anteriores sin cambios. Respaldo custom
legible de 250.256 bytes, en la ruta privada del recibo
`.pytest_cache/mp-recovery-local-migration.json`. El replay devuelve
`already_applied=true` y no repite la migración. No se usó `create_app`,
scheduler ni proveedores durante esa operación.

## Validación

- Evidencia anterior revalidada: **148 PostgreSQL/PostGIS aprobadas**, 72,73 s,
  cero fallos, errores u omisiones en
  `.pytest_cache/mp-recovery-final-postgresql/postgresql.xml`. No se volvió a
  ejecutar esa suite al retomar, porque el comportamiento validado no cambió.
- Pendiente concreto terminado: **14 pruebas del lector/permisos aprobadas**,
  4,38 s, `.pytest_cache/mp-recovery-reader-focused.log`. Incluye el rechazo
  adicional de paginación que salta resultados, sin extenderse al SaaS.
- Ruff correcto en archivos de recuperación y contratos afectados; sintaxis
  de 13 archivos comprobada. Recibo de huellas/evidencias:
  `.pytest_cache/mp-recovery-receipt.json`, ignorado por Git junto con el respaldo.
- La ejecución combinada `.pytest_cache/mp-recovery-full.log` se interrumpió
  al corregir la política de selección y **no está aprobada**. La política
  vigente no exige repetirla: se verificó el código y sus contratos afectados.
- Casos comprobados con persistencia real: recuperación sin reescribir el
  claim, ausencia de segundo POST, coincidencias múltiples o contradictorias,
  consulta incompleta, credencial histórica desconectada, actor ajeno/revocado,
  dos workers, expiración remota, triggers y SHA original, respuesta original
  tardía contradictoria y enlace posterior al pago/asientos. Solo el proveedor
  se simuló; no se simularon PostgreSQL, los commits ni sus efectos.

VLZ-58/61/59 siguen In Progress. No hay sandbox externo validado, revocación
remota ni interfaz nueva de recuperación aprobada/implementada. Sin nuevo
commit/push ni producción.
