# Drenaje de revocaciones de preferencias de Mercado Pago

9 de diciembre de 2026. Continuación local de VLZ-58/61/59; no cierra sus AC
de sandbox externo ni la integración móvil. Se revisó P-VLZ-7 en Linear:
estos tickets continúan In Progress. Sin nuevas pantallas, commits, push,
producción, llamadas reales al proveedor ni gastos.

## Problema resuelto

La desconexión ya guardaba una intención por intento, pero solo iniciaba un
cierre acotado y el resto dependía del reintento del dueño/operador. Ahora hay
un worker integrado al APScheduler existente, sin otra cola ni dependencia.
Su registro y ejecución requieren ambos flags explícitamente en `true`:

- `MP_CONNECT_REQUESTS_ENABLED`
- `MP_CONNECT_REVOCATION_WORKER_ENABLED` (nuevo; por defecto `false`).

No se han activado en el entorno local. Bajo pruebas también se fuerza el
nuevo flag a `false` salvo opt-in explícito. Registrar jobs requiere además
el arranque autorizado del scheduler; el registro entra en su contexto Flask
cuando se invoca durante el bootstrap. Los otros siete jobs se conservan.

## Comportamiento e invariantes

- Cada minuto, con flags activos, procesa hasta cinco solicitudes vencidas,
  con presupuesto de 25 segundos entre operaciones. Los límites de uso interno
  permiten 1–20 solicitudes y 1–60 segundos; se validan antes de leer la cola.
  Los timeouts de cada GET/PUT se reducen al tiempo restante. Esto no es una
  garantía de duración real frente a todas las condiciones de red.
- Solo procesa intenciones ya persistidas. No necesita mantener activo al
  dueño que solicitó desconectar; no habilita cobros nuevos ni reconecta.
- El claim se confirma antes de red y dura dos minutos. La selección descarta
  claims vigentes; la adquisición usa `FOR UPDATE SKIP LOCKED` y comprueba otra
  vez la fecha de reintento. Los commits del claim y del resultado son reales.
- Cada ejecución de una solicitud trata un ID remoto. Si quedan otros IDs
  conocidos, siguen programados; se consultan antes los aún no intentados.
  Un candidato inválido no retrasa cerrar los otros candidatos propios.
- Un fallo de proveedor se reprograma a 60, 120, 240… segundos, hasta una hora.
  Un candidato inválido espera una hora cuando no quedan otros sin consultar.
  Un error interno sin claim vivo se aplaza una hora y el lote continúa.
- No se pisa un claim vigente al gestionar un error. Si MP cerró la preferencia
  pero falló el commit del resultado, al vencer el claim se consulta GET antes
  de decidir si hace falta otro PUT. No se repite el POST de creación.
- Sin ID remoto, espera quince minutos sin llamadas externas ni supuesta
  confirmación; sigue requiriendo recuperación. Un ID descubierto tarde usa
  el cierre inmediato existente sin esperar el backoff del worker.
- Los cierres confirmados se revisan localmente al día siguiente, sin volver
  a mutar el proveedor mientras no existan IDs nuevos pendientes.
- Se conservan las verificaciones de recurso/vendedor/importes y el flujo
  GET → PUT de vigencia → GET. El worker no resuelve contradicciones de
  recuperación, no limpia bloqueos de revisión ni cambia estados de pago.
- Los logs del job muestran solo contadores de procesados, pendientes,
  confirmados y errores, sin cuerpos del proveedor, tokens ni excepciones
  que pudieran contener datos privados. Los endpoints de reintento conservan
  sus permisos y pueden actuar sin esperar el calendario automático.

## Migración y entorno local

`4f7ab1c2d3e4`, hija de `3e69a0b1c2d3`, añade únicamente `next_attempt_at` y
`retry_count` (inicialmente NULL y 0), índice y restricción de no negatividad
a `mp_preference_revocations`. Los triggers siguen protegiendo la intención
inmutable y los eventos append-only. No reescribe intentos ni pagos.

El plan `revocation-worker` del helper local comprueba las columnas esperadas
y compara hashes de todas las columnas anteriores, excluyendo solo los dos
campos añadidos al comparar la tabla alterada. Se verificó con solicitudes
existentes en PostGIS antes de aplicarlo a la base del desarrollador.

Aplicado solo en PostgreSQL loopback `orderfox:5432` después del preflight.
Respaldo custom legible de **269.135 bytes**, datos anteriores sin cambios,
sin tablas nuevas ni proveedores/scheduler iniciados. Recibo privado:
`.pytest_cache/mp-revocation-worker-local-migration.json`. Replay verificado:
`already_applied=true`. El código y la base local quedan en `4f7ab1c2d3e4`.

## Evidencia de pruebas focalizadas

- Primer test falló por módulo de worker inexistente, antes de implementarlo.
- **70 pruebas locales aprobadas**, 2,90 s: casos iniciales del worker,
  contrato de cierre, cadena de migraciones y aislamiento de arranque.
- **16 casos finales del worker aprobados**, 0,90 s, después de ampliar
  bootstrap/contexto, preservación de jobs y aislamiento de errores.
  No se suman a los 70 como si todos fueran casos distintos.
- **22 PostgreSQL aprobadas**, 18,30 s: seis casos iniciales del worker y
  dieciséis regresiones de revocación/permisos/inmutabilidad existentes.
  `.pytest_cache/mp-revocation-worker-postgresql/postgresql.xml`.
- **11 casos finales PostgreSQL del worker aprobados**, 14,86 s, cero fallos,
  errores u omisiones. Incluyen backoff persistido, workers simultáneos,
  SKIP LOCKED con fila realmente bloqueada, ausencia de red sin ID,
  múltiples candidatos, recuperación tras fallo de commit y migración
  downgrade/upgrade con datos existentes y hashes intactos.
  `.pytest_cache/mp-revocation-worker-final-postgresql/postgresql.xml`.
- Todos los PostgreSQL fueron contenedores desechables verificados y
  eliminados; únicamente el proveedor se simuló. No se repitió la suite
  general ni se ejecutaron builds móviles/SaaS ajenos al cambio.
- Sintaxis comprobada en 15 archivos Python del lote; Ruff sin avisos nuevos
  frente a HEAD (17 actuales y 17 anteriores en los archivos compartidos).
  Worker, migración, servicio de revocación, helper y pruebas afectadas pasan
  Ruff. `git diff --check` correcto; informe de Gitleaks sin hallazgos en los
  cambios y archivos nuevos, sin modificar staging ni crear commits.

Quedan pendientes la resolución operativa de contradicciones, la conexión
real sandbox y la integración con superficies aprobadas. No presentar los
resultados sintéticos como conexión o cierre remoto real validado.
