# Plan de regreso de M1 — proteger el SaaS actual

**Estado: borrador operativo; no ensayado de punta a punta.** No autoriza fusionar,
desplegar, instalar extensiones ni restaurar producción. Responsable: operador
identificado y fundador; llenar los datos de cada ventana en un registro interno
protegido, nunca con credenciales ni datos personales en Git, Linear o chat.

## La idea en cristiano

Si al instalar los cimientos del marketplace algo falla, primero detenemos el cambio y
protegemos pedidos y pagos. Después identificamos si falló el código, la migración o la
base. Recuperamos el Velzia anterior **solo cuando sabemos que esa versión y la base son
compatibles**; restaurar toda la base es la última alternativa, porque puede borrar
pedidos y pagos recibidos después del respaldo. Nadie pulsa «deshacer» a ciegas.

## Lo que sabemos y lo que falta confirmar

- El CI del PR es un ensayo, no un despliegue. Un push a `main` con CI aprobado puede
  activar el deploy automático; **un merge no es un simulacro**. El estado y las reglas
  de aprobación del environment `production` se deben verificar, no dar por hechos.
- `deploy/update_server.sh` del repo actualiza el checkout, instala dependencias y
  construye CSS **antes** del backup y las migraciones; luego reinicia `orderfox` y
  verifica `/health`. Puede fallar después de cambiar código o dependencias sin que haya
  un rollback automático. Un proceso anterior podría seguir en memoria, pero no asumir
  qué versión atiende sin verificarla. El Astro público se despliega por otro carril.
- El script de deploy hace un respaldo cuando detecta migraciones; **un archivo creado
  no equivale a un respaldo restaurado y comprobado**. El respaldo diario reportado en
  el ensayo fue una copia anterior, no una protección actual para una futura ventana.
- Una marca de Alembic en un respaldo no asegura la revisión real de hoy ni la
  integridad del esquema. El servidor real, las extensiones, las migraciones y todos
  los procesos escritores se deben verificar en la ventana. La prueba espejo reportada
  comparó conteos: no prueba igualdad completa de contenido.
- El ensayo automático anterior está **deshabilitado**; no depender de él. No usar
  `flask db downgrade`, `git reset --hard`, `docker volume prune`, `DROP DATABASE` o
  una restauración sobre producción como diagnóstico o ensayo.

## Puerta de entrada: antes de autorizar el merge

Todo debe estar **verificado y registrado**, no solo planeado. Si falta algo: NO-GO.

1. **Personas y tiempos.** Nombrar operador, responsable de decisión, respaldo de
   contacto y canal de avisos; elegir ventana, hora límite para detenerse y cuándo
   avisar a comercios. Definir con el fundador recuperación objetivo (RTO), pérdida de
   datos aceptable (RPO) y duración máxima de interrupción; no hay cifras aprobadas aún.
2. **Destinos y servicios.** Identificar y verificar fuera del chat la base real, el
   servidor PostgreSQL y su versión, la revisión y esquema efectivos, la extensión y
   permisos de PostGIS/`pg_trgm`, espacio y salud. Inventariar procesos que escriben:
   web/workers, scheduler y jobs, webhooks/pagos, cron, scanner y cualquier integración
   que comparta la base. El Compose y los scripts del repo no prueban cuáles están
   activos en Oracle. Registrar cómo aislar cada escritor y confirmar su responsable.
3. **Foto de regreso.** Identificar el commit y los artefactos/dependencias de la
   versión *realmente en servicio*, no solo el HEAD del repo; conservarlos y comprobar
   que se pueden volver a instalar sin descargar código incierto. Revisar compatibilidad
   de esa versión con cada estado posible de la base. Identificar por separado el estado
   de Astro, configuración, secretos y extensiones; nunca exportar secretos a los logs.
4. **Respaldo recuperable reciente.** Diseñar cómo congelar escrituras para una foto
   consistente y verificar un respaldo actual y protegido, con recuperación ensayada en
   base aislada. El respaldo debe cubrir el alcance real de datos y esquema, incluidas
   dependencias externas pertinentes; comprobar por separado roles, permisos y objetos
   globales si hacen falta: un `pg_dump` de una BD no garantiza cubrirlos. Registrar
   ubicación protegida, formato, fecha, integridad, permisos, tamaño, responsable y
   resultado de restauración, sin publicar su contenido.
5. **Dos caminos de recuperación.** Ensayar el regreso del código sin restaurar BD
   cuando sea compatible, y el procedimiento excepcional de recuperación completa con
   respaldo aislado. Medir tiempos y verificar pérdida potencial de datos. No asumir que
   `git revert` o un downgrade de Alembic restauran automáticamente el servicio.
6. **Pagos y pedidos.** Establecer cómo pausar o recibir webhooks sin perder eventos,
   preservar evidencia y conciliar pagos/órdenes posteriores al respaldo con el
   proveedor. No asumir que los eventos se reentregan automáticamente o que un reintento
   es inocuo. Sin estrategia comprobada para recuperar escrituras posteriores al backup,
   una restauración puede causar pérdida de información o duplicar operaciones: NO-GO.
7. **Ensayo aislado y privacidad.** Preparar réplica de infraestructura y datos
   sintéticos o copia autorizada con permisos mínimos; sin llaves productivas, redes
   a servicios externos, webhooks reales, jobs, correos ni cobros. Probar fallos descritos
   abajo; proteger y eliminar copias según el plan. No exponer la BD de prueba en red.
8. **Autorización final.** Revisar CI, versión exacta del PR, bloqueos/permisos,
   comprobación de `/health`, validación funcional y plan de comunicación. El fundador
   decide explícitamente si autoriza la ventana y el merge. Un CI verde no los autoriza.

## Si falla durante la ventana: detener, preservar, decidir

**Ante cualquier alarma:** no repetir el deploy automáticamente. El operador avisa,
congela cambios concurrentes y controla el acceso y los escritores según el plan
ensayado. No reiniciar procesos repetidamente ni habilitar pagos/webhooks sin conocer su
estado. Registrar horas, versión, paso que falló y síntomas sin volcar secretos o datos
personales. Si la información es insuficiente, mantener la operación detenida y escalar.

| Punto detectado | Comprobación y respuesta |
|---|---|
| Antes de migrar: falló actualización, dependencias, backup o preflight | Confirmar con evidencia que no se inició ninguna migración y verificar qué versión de código/dependencias atiende. Si la BD está intacta y la versión anterior es compatible, seguir el procedimiento de regreso de código ensayado. No restaurar BD por reflejo. |
| Durante migración o resultado incierto | No asumir commit ni rollback. Investigar estado de Alembic **y** esquema efectivo, transacciones y bloqueos; conservar logs y, cuando sea seguro, una copia protegida del estado posterior al fallo. No cambiar la marca con `stamp` ni reintentar hasta entender el estado. |
| Migración terminada; servicio o salud falla | Determinar si el problema es aplicación/configuración, BD o dependencia externa. Si la versión anterior es compatible con la BD actual y no afecta datos nuevos, aplicar el regreso de código ensayado. Dejar las tablas aditivas no usadas puede ser más seguro que borrarlas; no asumir compatibilidad sin pruebas. |
| Base dañada o incompatibilidad confirmada | Parar escritores y proteger evidencia/estado posterior. Evaluar punto de restauración, órdenes y pagos posteriores y su reconciliación. Solo ante decisión explícita del responsable y fundador usar el procedimiento de recuperación de BD ensayado y validado; restaurar encima puede perder datos. |
| Recuperación completa | Comprobar aplicación y dependencias, revisar consistencia de pedidos/pagos/eventos y reconciliar con proveedores antes de reabrir escrituras. Confirmar que los jobs y webhooks se reanudan de manera controlada; avisar a comercios. Registrar causa, duración y acciones pendientes. |

El responsable puede consultar los logs de CI y el estado de servicios/health para
orientarse, pero **`/health` en verde no demuestra que pagos, pedidos y webhooks estén
correctos**. Si no hay prueba de qué commit atiende, el estado es desconocido.

## Simulacro mínimo en un entorno aislado — pendiente

Registrar fecha, versión, responsable, datos sintéticos, resultado y tiempo. No hacerlo
en Oracle ni con servicios productivos conectados. Antes de la ventana:

- [ ] Restaurar un backup de ensayo en otra BD y verificar esquema, datos relevantes,
      revisión, permisos/extensiones y capacidad de iniciar una copia aislada del SaaS.
- [ ] Simular fallo **antes** de migrar y volver al código anterior compatible.
- [ ] Simular fallo de migración y verificar el estado real antes de decidir; también
      simular fallo de health después de aplicar M1. Probar el regreso de código sin
      destruir tablas cuando sea compatible.
- [ ] Ensayar recuperación desde respaldo en una BD nueva, validar datos, pagos y
      pedidos sintéticos posteriores y cómo se reconciliarían; demostrar tiempos y RPO.
- [ ] Comprobar aislamiento de webhooks, tareas y servicios externos, limpieza segura
      de copias y que no se borran backups ni volúmenes ajenos.
- [ ] Registrar go/no-go con RTO/RPO, responsables y plan de comunicación aprobados.

**Estado de este documento:** plan preparado, simulacro integral y parámetros de
recuperación pendientes. [RUTA-MIGRACION-M1.md](RUTA-MIGRACION-M1.md) describe la
ruta de Alembic; [ARRANQUE-M1.md](ARRANQUE-M1.md) conserva la evidencia reportada.
[SIMULACRO-MESA-M1.md](SIMULACRO-MESA-M1.md) contiene un guion para practicar
las decisiones con personas; prepararlo no significa que se haya realizado.

## Simulacro sintético parcial en CI

Se añadió `scripts/marketplace/test_m1_recovery.py` al CI del PR. Utiliza dos bases
vacías creadas desde `template0` **en el PostgreSQL desechable de CI** y únicamente
registros ficticios. El programa exige `CI=true`, una habilitación explícita y dos
nombres de base concretos en `127.0.0.1:5432`, rechaza opciones en la URL, esquemas no sistema, tablas, vistas, secuencias y
extensiones adicionales, y no hereda las opciones `PG*` del entorno. Son barreras contra
errores de operación, no un sandbox contra actores maliciosos. No ejecutarlo en una
máquina con datos reales ni en Oracle; no recibe ni restaura respaldos de producción.

El ejercicio cubre: respaldo lógico y rechazo de un archivo corrupto; fallo inducido
antes del commit de los cambios M1 y comprobación de que las tablas nuevas se revierten;
lectura de filas ficticias después de aplicar M1; restauración del backup a otra BD
vacía; y demostración de que un pedido ficticio posterior al backup **no se recupera**
automáticamente. El resultado de CI debe comprobarse para la revisión correspondiente.

**Límites de este ensayo de recuperación:** es una prueba parcial de transacciones y
datos inventados; ejecuta la migración mediante Alembic sobre un esquema reducido. Por
sí sola no ensaya el deploy ni la versión anterior. El ensayo de aplicación descrito
abajo añade un smoke separado, pero ninguno prueba un fallo real de salud, roles
globales, pagos, webhooks, conciliación ni tiempos/RPO de Oracle. No resuelven ni
marcan completos los puntos pendientes del simulacro integral y no autorizan desplegar.

**Evidencia del 2026-10-29:** en el commit `e4808ac`, la corrida de GitHub
[40923928586](https://github.com/danielririver01/Orderfox/actions/runs/40923928586)
aprobó el paso «Rehearse M1 recovery with synthetic data», además del resto de CI;
el job de despliegue no se ejecutó por ser un PR. En desarrollo se aprobaron 835
pruebas locales (antes de añadir el reporte de etapas al simulacro). Los controles de
URL/entorno fueron probados aparte. Este resultado corresponde únicamente al alcance
parcial descrito; los ensayos integrales y la preparación operativa siguen pendientes.

## Ensayo de aplicación anterior y fallo de salud simulado

Se amplió el ensayo sintético de CI para extraer el código anterior fijo a este PR
(commit `8872134a0aa0881b7f1952ea3bb095402e8578fb`) y ejecutar una copia de la app
actual y otra de la anterior en procesos aislados, mediante Flask test client. En la
base desechable con el esquema completo se crea un restaurante y un pedido con pago
**ficticios**. Se inyecta un error de conexión en `/health` de la app actual y se
comprueba 503; luego la app anterior debe leer ese pedido y responder 200 tanto antes
como después de aplicar M1, sin borrar las nuevas tablas. También se revisa tras la
ida y vuelta de la migración. El resultado se comprueba en CI para el commit ejecutado.

Los procesos de prueba no cargan `.env`, no arrancan scheduler, usan credenciales de
prueba y bloquean conexiones Python externas. El destino PostgreSQL se valida como la
BD sintética local de CI. Los tiempos que se imprimen miden el smoke en ese entorno,
no son RTO/RPO reales ni una promesa de recuperación en Oracle.

**Evidencia del 2026-10-29:** la corrida de PR
[40926433675](https://github.com/danielririver01/Orderfox/actions/runs/40926433675),
para el commit `22e91dd8978348c89eabe6c9baeffbab14f85a81`, aprobó el paso
«Prepare PostGIS and isolated M1 test database», que ejecuta este ensayo, y el paso
«Rehearse M1 recovery with synthetic data». El job `test` terminó correctamente y el
job de despliegue a Oracle fue omitido. La versión anterior probada es la referencia
fija indicada arriba; no se ha verificado que sea la versión que sirve en producción.

**Aún no es un despliegue ni rollback integral:** no arranca/revierte systemd o
Gunicorn, no cambia código real de un servidor, el fallo se inyecta y no es una caída
real de la base, y no prueba Mercado Pago, reintentos de webhook, conciliación de
pedidos posteriores ni recuperación de todos los servicios/escritores de producción.
Los controles, responsables, backup actualizado y ventana autorizada siguen pendientes.

## Comparación de evidencia ficticia después de restaurar

El ensayo `test_m1_recovery.py` también crea una tabla **de juguete**, que no es el
modelo de pagos del producto. Tras el respaldo inventa un pedido y pagos posteriores y
conserva una lista de observaciones ficticias en memoria, separada del backup. Al
restaurar compara esa lista con las filas restauradas: señala un pedido ausente, un
pago ausente de un pedido que sí existía y un identificador con observaciones
contradictorias; avisos idénticos no generan hallazgos duplicados. La comparación no
escribe, reenvía ni reconstruye nada. `synthetic_reconciliation.py` y sus pruebas son
solo un ejemplo didáctico con identificadores marcados `fake-`, no una herramienta
para datos reales ni un sistema de conciliación.

**Limitaciones decisivas:** el supuesto libro externo se fabricó para el ensayo; no
se ha demostrado dónde conservar evidencia real fuera de la BD, ni su integridad,
completitud, fuente, protección o conciliación. No se consultó al proveedor ni se probó
el flujo del marketplace (todavía por implementar). Los importes y estados del ejemplo
no representan todos los casos reales, como pagos parciales, reembolsos o disputas.
Coincidir en esta comparación no autoriza reabrir ni hacer movimientos. La revisión
humana y un procedimiento operativo verificado siguen siendo necesarios.

**Evidencia del 2026-10-29:** el commit `a164e412e2440baae652b3f43ae2fc1629145521`
aprobó [CI 40928459874](https://github.com/danielririver01/Orderfox/actions/runs/40928459874),
incluidos los pasos de recuperación sintética y pruebas. Localmente se aprobaron 859
pruebas; la comparación tras `pg_restore` se ejecutó en el PostgreSQL de CI.

### Hallazgo separado: recarga de tokens del SaaS

Al probar con proveedor simulado una notificación firmada de recarga de tokens ya
existente, se reprodujo un error 500 (`UnboundLocalError`): una importación local de
`User` ocultaba la importación del módulo. Se corrigió esa importación y se agregaron
pruebas del endpoint con SDK simulado: firma válida y duplicado **secuencial** acreditan
una vez; firma inválida y pago pendiente no acreditan. Se requiere CI para la revisión
correspondiente. Esto no prueba concurrencia ni entrega o reintentos reales del
proveedor, no resuelve la recuperación después de una restauración y no implementa
pagos de pedidos del marketplace.

## Restaurar el esquema completo y abrirlo con la versión anterior

El ensayo `test_m1_full_restore.py`, exclusivo del PostgreSQL desechable de GitHub
CI, utiliza la BD sintética con el esquema completo y M1 instalada. Hace un respaldo
lógico, modifica **después** el importe de un pedido ficticio y restaura la copia en
otra BD vacía. Comprueba las tablas y la revisión Alembic, y que el pedido restaurado
conserva el importe anterior, no el cambio posterior. Luego carga el código anterior
fijo `8872134a0aa0881b7f1952ea3bb095402e8578fb` mediante Flask test client: debe leer
el pedido y responder `/health` 200 sobre la copia restaurada.

El script exige activación explícita en GitHub CI, dos nombres exactos de BD locales,
URL sin opciones, una carpeta anterior dentro de `RUNNER_TEMP` y destino vacío. El
smoke bloquea conexiones Python externas, no carga `.env` ni inicia scheduler. El
archivo generado es temporal y solo contiene datos de la prueba; no usar el script en
máquinas con datos reales. Estos controles evitan errores comunes; no son un sandbox
contra quien manipule deliberadamente el entorno.

**Límites:** se prueba la estructura generada por migraciones en CI, no un respaldo
real ni equivalencia integral de todos los datos y permisos; no se ensayan roles
PostgreSQL globales, procesos de servidor, conciliación real, Mercado Pago ni escrituras
posteriores recuperadas. El tiempo que se imprime no representa un RTO de producción.
La compatibilidad observada se limita a los accesos y a la versión fija probados; no se
ha verificado que dicha versión sea la que atiende el servicio real.

**Evidencia del 2026-10-29:** en el commit `67580712848468e46562d297bc2aa47efd3664ae`,
[CI 40931110886](https://github.com/danielririver01/Orderfox/actions/runs/40931110886)
aprobó el paso «Rehearse full-schema restore and previous app» y el resto del job de
pruebas. En desarrollo pasaron 45 pruebas focales de controles y ejemplos sintéticos.
La observación se limita al escenario de prueba descrito arriba.

## Caída real del PostgreSQL desechable de CI

El ensayo `test_m1_db_outage.py` se diseñó para ejecutarse **solo en el runner
hospedado de GitHub Actions**, después de restaurar la copia sintética de esquema
completo. Comprueba que la app anterior lee el pedido y devuelve `/health` 200, detiene
el contenedor PostGIS del job, comprueba un 503 de conexión real (sin inyectar una
excepción), vuelve a arrancar el contenedor y verifica de nuevo la lectura y el 200.
El contenedor se reinicia incluso si falla la prueba de la caída; no se borran datos,
contenedores ni volúmenes deliberadamente.

El programa exige activación explícita, las URL y el directorio sintéticos ya validados,
un identificador de contenedor del servicio de CI y un runner hospedado. También
comprueba imagen, estado y puerto antes de detenerlo y no hereda `DOCKER_HOST`. Estos
controles reducen errores, no son protección contra manipulación deliberada. Nunca
usarlo en máquinas propias ni con servicios o datos reales.

**Evidencia del 2026-10-29:** en el commit `4f82f0f9484475e1e60cefd26c48d5e55284699f`,
[CI 40932862997](https://github.com/danielririver01/Orderfox/actions/runs/40932862997)
aprobó «Rehearse real PostGIS outage and recovery in CI» y la suite. Se validaron en
local 56 pruebas focales, incluidas las guardas y el reinicio ante errores del ensayo.

**Límites:** la caída es real para ese contenedor desechable, no reproduce todas las
fallas posibles ni el comportamiento de servicios en producción. La aplicación corre
como Flask test client en procesos nuevos, no como Gunicorn/systemd ni con tráfico,
webhooks o trabajos en vuelo. El ensayo no demuestra cómo recuperar escrituras perdidas,
ni mide el RTO/RPO real. El tiempo de CI no es una promesa de recuperación.

Se preparó un segundo ensayo `test_m1_same_app_outage.py` para mantener **una misma
instancia Flask** viva durante otra caída del mismo servicio desechable: se comprueba
200 y lectura del pedido antes, 503 durante la desconexión real y 200 con lectura tras
reiniciar. Usa las mismas guardas, reinicio en `finally`, red externa bloqueada y un
entorno de variables mínimo. Sigue siendo un cliente de prueba, no Gunicorn/systemd ni
tráfico real.

**Evidencia:** [CI 40933650265](https://github.com/danielririver01/Orderfox/actions/runs/40933650265)
aprobó «Rehearse outage in one running Flask instance» en el commit
`c5131cad48fb375d7b3779fb2d616afa384ea32c`; el otro ensayo de caída y la suite también
pasaron. En local se aprobaron 59 pruebas focales. Esto no completa el simulacro
operativo integral ni demuestra recuperación de escrituras o pagos reales.
