# Control · Tarjetas y resolución de excepciones

4 de diciembre de 2026 · VLZ-54 / VLZ-80. Daniel aprobó la distribución:
«UFF mano super aprobado». Referencia: [propuesta aprobada](propuesta-control-excepciones-tarjetas/control-tarjetas-propuesta.png).

## Comportamiento implementado

La tabla se sustituye por tarjetas con hallazgo y tarea concreta. El cuerpo abre
el expediente; Rechazar/Aprobar están dentro del pie de cada tarjeta. Ambos abren
la revisión, y guardar exige confirmación y motivo. Aprobar exige además confirmar
las comprobaciones pendientes y que la excepción fue resuelta. Las comprobaciones
que el sistema ya dio como favorables se muestran, sin pedir repetirlas.

Se conserva la identidad grafito/blanco frío/lima, navegación, búsqueda, contador,
documentos privados y estados de carga, vacío, error y sesión vencida. Las acciones
no están anidadas dentro del botón del cuerpo de tarjeta. Una respuesta incierta
bloquea nuevas decisiones hasta volver a consultar el estado.

Rechazar se refiere a **esta solicitud**, con motivo; no expulsa al usuario. Se
conserva `observed` en el expediente por compatibilidad con Hub: puede corregir y
reenviar. La auditoría de la excepción distingue explícitamente `reject` de `approve`.

## Cola real y límites

Control usa `GET /operator/exceptions` y `POST /operator/exceptions/{id}/resolve`.
No consume la lista general de pendientes. Una solicitud aceptada sin verificaciones
no crea automáticamente una excepción.

El registro interno admite discrepancia de identidad, posible duplicado,
inconcluso después de agotar reintentos válidos y revisión solicitada. Exige
referencia de resultado, cuenta correlacionada, evidencia aceptada íntegra y
resultados concretos. Capturas borrosas, estados pendientes y proveedor no disponible
se rechazan como entradas de esta cola. El origen sintético solo se admite en tests.
No hay endpoint público para que un comercio invente hallazgos del proveedor.

**El orquestador y las verificaciones reales de Truora siguen pendientes.** Esta
implementación no fabrica resultados ni convierte los expedientes actuales en
excepciones. No se contrataron servicios ni se hicieron llamadas cobrables. Sin
resultados auténticos, la cola real permanece vacía; esto no equivale a aprobar.

Los endpoints históricos de revisión se conservan para compatibilidad, pero no
pueden resolver expedientes con una excepción abierta: esos casos deben pasar por
el nuevo flujo auditado. La evidencia aceptada no se reescribe al resolver.

## Persistencia y migración

`bc81e2f3a4b5` añade `merchant_exceptions` tras la migración de expedientes. Guarda
hallazgo, comprobaciones, origen/referencia, sello del expediente y resolución con
actor, motivo, confirmaciones y fecha UTC. Un índice parcial impide dos excepciones
abiertas del mismo expediente; la referencia de origen es única. Resolver bloquea
comercio, expediente y caso y confirma publicación/auditoría en una transacción.
No se permite borrar mediante downgrade un historial de excepciones con datos.

Tras validar en PostGIS desechable, se aplicaron las dos migraciones aditivas que
faltaban en PostgreSQL **local** `orderfox`, verificando destino y cadena exactos.
Solo se añadieron las tablas de expedientes/documentos/excepciones; no se arrancó
el scheduler ni se tocó producción.

## Evidencia y reproducción

- [Demo que abre sin servidor ni cuenta](control-demo/index.html), con datos ficticios.
- [Tarjetas implementadas](control-demo/capturas/control-lista.png) y
  [revisión implementada](control-demo/capturas/control-revision.png).
- Navegador con API real aislada: `.pytest_cache/control-exceptions/`, con capturas
  en 320/390/768/1024/1440 y estados de revisión, vacío y error.
- Suite completa final: **1517 aprobadas**, `.pytest_cache/control-exceptions-full-verified.log`.
  Incluye operador inactivo y las dos pruebas de retirada asíncrona de Docker.
- PostGIS desechable: **12 aprobadas**, incluidas aprobación/rechazo, decisiones
  concurrentes y rollback tras escrituras SQL; limpieza del contenedor verificada.
  XML: `.pytest_cache/control-exceptions-postgresql-final/postgresql.xml`.
- `python -m tests.browser.control_exceptions_server` y
  `node tests/browser/control_exceptions.cjs` validan la UI de producto y API aislada.
  Reiniciar el servidor para una nueva corrida: el escenario se consume al decidir.
- `node tests/browser/control_demo.cjs` valida la demo local, sin ninguna llamada de red.
- Ruff, sintaxis Python/JS y diff sin errores. GO sin diferencias.

El acceso a Control y a la cola exige operador activo; una cuenta desactivada no
recibe los hallazgos ni la evidencia del nuevo endpoint.

Capturas de la UI contra API aislada: [escritorio](control-demo/capturas/api-tarjetas-1440.png),
[móvil](control-demo/capturas/api-tarjetas-390.png), [detalle](control-demo/capturas/api-detalle.png),
[sin excepciones](control-demo/capturas/api-sin-excepciones.png) y [error](control-demo/capturas/api-error-consulta.png).

La primera suite general detectó dos expectativas de head anteriores: se añadió
la comprobación del nuevo eslabón y se mantuvo la exigencia de una única cadena.
En PostgreSQL, la guardia de perfil rechazó correctamente un fixture sin dirección;
se completó el dato sintético. También se corrigió la comprobación inmediata de
`docker --rm`: ahora espera con límite y comprueba la retirada real, cubierta por
pruebas de éxito y fallo. No se debilitaron las reglas para obtener verde.

Las verificaciones de navegador incluyen cierre de documentos/blob, motivo vacío,
cancelar confirmación, rechazo persistido, aprobación persistida cuya respuesta
se pierde sin permitir reenvío, error distinto de vacío y sesión vencida. Había
tres solicitudes pendientes y solo dos excepciones: la tercera nunca apareció.

Los anchos y controles se verificaron en navegador; no se realizó lectura con
lector de pantalla ni prueba física en tablet. El proveedor es sintético en estas
corridas: no sustituyen las pruebas reales ni cierran VLZ-54/80.

## Otras secciones de Control

Siguen en alcance del marketplace/piloto: O02 Resumen operativo, O05 Reclamos
(VLZ-62 y mesa de ayuda VLZ-79) y O06 Tablero del piloto (VLZ-76). Se construirán
según sus dependencias de pedidos, pagos, entregas y liquidación; el menú actual no
indica su exclusión ni una versión futura indefinida.

Sin commits, push ni producción.
