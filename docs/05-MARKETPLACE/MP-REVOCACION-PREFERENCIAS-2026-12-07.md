# Revocación de preferencias al desconectar Mercado Pago

> Continuación del 9 de diciembre: se implementó el [drenaje opt-in de la cola](MP-DRENAJE-REVOCACIONES-2026-12-09.md),
> todavía deshabilitado. El límite de drenaje manual descrito abajo conserva
> el contexto del corte del 7 de diciembre; no es el estado actual del código.

7 de diciembre de 2026. Continuación backend de VLZ-58/61/59; tickets sin cerrar.
Sin cambios visuales: GO sigue en desarrollo y las vistas nuevas requieren aprobación.
Daniel autorizó después el commit y push del lote pendiente a la rama de trabajo;
no autorizó producción, llamadas reales a MP ni gastos nuevos.

## Comportamiento

La desconexión conserva las credenciales históricas y bloquea cobros nuevos.
En la misma transacción persiste una solicitud de cierre para cada intento del
comercio, incluidos los que aún no tienen un ID remoto confirmado. Si esa
transacción falla, ni la desconexión ni las solicitudes se guardan parcialmente.

Una solicitud persistida impide devolver de nuevo el enlace incluso después de
reconectar la misma credencial. No se altera el snapshot de creación, la
recuperación ni el libro de pagos. Cerrar una preferencia no reembolsa pagos y
no evita la obligación de conciliar un pago iniciado antes del cierre.

El cierre usa exclusivamente la credencial histórica del vínculo persistido.
Consulta GET por ID y verifica vendedor, referencia, metadata, importes, ítems,
moneda y sandbox antes de permitir PUT. Modifica solo la vigencia: `expires`,
`expiration_date_from` y `expiration_date_to`. Después exige otro GET que
confirme la vigencia vencida y la identidad íntegra del recurso. Una respuesta
HTTP 200 al PUT no basta para declarar éxito. No se repite el POST de creación.

Un timeout, rechazo, recurso contradictorio, flag apagado o credencial vencida
conserva el trabajo pendiente; no se presenta como cierre confirmado. Un 404
no se interpreta como prueba de revocación. Un ID recuperado o una respuesta
del POST que llega después de desconectar también dispara el cierre solicitado.

## Cola y alcance operativo

- `GET /api/v1/marketplace/mp/preferences/revocations`: hasta 50 solicitudes,
  incluidas las confirmadas; usar `?after=<último attempt_id>` para continuar.
  Estados `pending`, `processing`, `confirmed`, sin tokens ni enlaces.
- `POST /api/v1/marketplace/mp/preferences/{attempt_id}/revoke`: reintenta una
  solicitud ya persistida. Solo propietario activo del comercio u operador
  global activo. No acepta credenciales, IDs remotos ni actor en el cuerpo.
  Devuelve 200 si los IDs conocidos están confirmados y 202 si queda trabajo.
- Cada ejecución trata un ID remoto. La desconexión inicia un trabajo acotado;
  las solicitudes restantes se conservan para reintentos operativos mediante
  el endpoint anterior. No hay drenaje autónomo/scheduler instalado todavía.
- Los IDs provienen del intento, su recuperación o los candidatos auditados;
  cada candidato se verifica antes de modificarlo. Uno inválido no impide
  intentar otros IDs propios en ejecuciones posteriores.
- Sin ID conocido se conserva `pending`: requiere consultar recuperación;
  no constituye ausencia remota ni permiso para crear otro cobro.
- Un lease de dos minutos, confirmado antes de la red, evita workers
  simultáneos. Tras interrupción se consulta GET antes de repetir una mutación.
  Una respuesta de un worker reemplazado no borra el claim del nuevo.
- La revocación no resuelve automáticamente contradicciones de recuperación
  ni reabre checkouts. Esa resolución operativa sigue pendiente.

## Persistencia y verificación local

Migración aditiva `3e69a0b1c2d3`, hija de `2d58f9a0b1c2`:
`mp_preference_revocations` conserva la intención/actor/UTC inmutables y permite
solo actualizar el lease; `mp_preference_revocation_events` es append-only.
Triggers impiden reescritura, borrado y TRUNCATE. El downgrade rechaza datos.

Aplicada exclusivamente en PostgreSQL local `orderfox:5432`, tras plan de solo
lectura y pruebas en PostGIS desechable. Respaldo custom legible de **260.465
bytes**; ambas tablas nuevas vacías y datos anteriores sin cambios. Recibo
privado `.pytest_cache/mp-revocation-local-migration.json`. El replay debe
devolver `already_applied` sin repetir operaciones.

## Evidencia

- **70 PostgreSQL/PostGIS aprobadas**, 23,89 s, cero fallos/errores/omisiones:
  `.pytest_cache/mp-revocation-final-postgresql/postgresql.xml`.
  Selección explícita: revocación y controles, Connect, preferencias,
  recuperación y controles; solo el proveedor se simuló. Contenedor eliminado
  y contenedores anteriores preservados.
- **59 pruebas focalizadas locales aprobadas**, 3,50 s: contrato remoto,
  endpoints/cabeceras MP, cadena de migraciones y cargador local afectado.
- Sintaxis de **65 archivos Python** comprobada; Ruff sin diagnósticos nuevos
  frente a HEAD (52 actuales frente a 53 anteriores). Los archivos de revocación
  pasan Ruff. No se refactorizaron archivos compartidos por avisos históricos.
- Se comprobaron concurrencia real, lease visible antes de red, rollback,
  credencial histórica, respuesta tardía, reconexión, permisos revocados en
  vuelo, ausencia de segundo POST y protección SQL del historial. TRUNCATE
  de intención se prueba con CASCADE para llegar al trigger, sin conformarse
  con el rechazo previo de la FK.
- Las ejecuciones anteriores con escenarios de prueba incorrectos fallaron;
  no se cuentan como aprobadas. Se corrigieron los escenarios, conservando
  las protecciones y aserciones sobre los resultados persistidos.

Fuentes oficiales consultadas: [actualizar preferencia](https://www.mercadopago.com.co/developers/en/reference/online-payments/checkout-pro-preferences/update-preference/put)
y [vigencia de preferencias](https://www.mercadopago.com.br/developers/en/docs/checkout-pro-preferences/additional-settings/term-of-preference).
Falta comprobar en sandbox externo que MP rechaza efectivamente el enlace ya
abierto. No se hicieron solicitudes reales ni se habilitaron flags/retornos.
No declarar los tickets Done ni considerar esto una validación externa.
