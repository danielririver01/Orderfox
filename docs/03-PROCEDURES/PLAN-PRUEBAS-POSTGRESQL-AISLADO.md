# Misión 02 — Aislamiento y propuesta de pruebas PostgreSQL

Fecha: 2026-11-18. La incorporación de la suite PostgreSQL es una propuesta;
esta misión no la habilita ni crea bases, roles, servicios o infraestructura.

## Suite SQLite protegida

Ejecutar con el entorno existente:

```powershell
.\.venv\Scripts\python.exe -m pytest -m "marketplace or core" --no-cov
.\.venv\Scripts\python.exe -m pytest
```

`tests/conftest.py` instala `tests/isolation.py` antes de importar la aplicación.
La instalación deshabilita dotenv, sustituye credenciales y fija SQLite en
memoria. Se bloquean conexiones salientes de sockets, conexiones PostgreSQL
directas y motores SQLAlchemy externos. SQLite solo admite memoria y archivos
temporales resueltos dentro del directorio temporal del proceso; no se admiten
URI SQLite `file:` ni parámetros que redirijan la conexión.
La única excepción de artefactos permite a la propia biblioteca `coverage.py`
abrir su archivo configurado por pytest-cov y sus fragmentos; no permite al
código de aplicación abrir ese archivo ni otras bases fuera de temporales.

`create_app(config=None)` aplica la configuración antes de inicializar las
extensiones. En pruebas, el scheduler no se inicializa ni arranca salvo que el
test habilite `SCHEDULER_ENABLED=True`; ese test debe detener su instancia en un
`finally`. No se inicializa Sentry. El correo propio honra `TESTING` y
`MAIL_SUPPRESS_SEND`, devuelve éxito de captura y guarda el contenido en
`app.extensions['mail_outbox']`. La fixture limpia el buzón entre casos.

El servidor efímero `tests/browser/merchant_dossier_server.py` usa las mismas
guardas, SQLite temporal y configuración previa. Puede escuchar en loopback,
pero no abrir conexiones salientes. Sus endpoints `__test__` nunca se registran
en la aplicación normal.

Estas guardas previenen accidentes en pytest y el harness indicado; no son un
sandbox contra código malicioso. No protegen herramientas ejecutadas aparte
como psql, scripts de diagnóstico, k6 o scanners. No apuntarlos al servidor de
desarrollo habitual ni asumir que una URL `localhost` identifica una base de
pruebas. Los ensayos PostGIS existentes en CI mantienen sus propias guardas.

## Por qué una suite separada

SQLite no reproduce row locks, concurrencia de PostgreSQL, consultas espaciales
ni todas sus restricciones y transacciones. La suite rápida debe conservar su
aislamiento: no añadir un switch que la redirija al `DATABASE_URL` del equipo.

Propuesta: `tests_postgresql/`, con conftest independiente, y
`pytest-postgresql.ini`. El conftest de `tests/` no debe cargarse para esa suite.
Actualmente la factory rechaza PostgreSQL con `TESTING=True`. La etapa siguiente
deberá ampliar ese validador con un perfil que admita exclusivamente el destino
provisionado y verificado descrito abajo, antes de `db.init_app`; no bastará con
añadir una bandera que permita cualquier URL PostgreSQL. Mantener `TESTING=True`
para preservar la supresión de correo, Sentry y scheduler en esa futura suite.
El futuro comando sería:

```text
python -m pytest -c pytest-postgresql.ini tests_postgresql -m integration
```

## Entorno y verificaciones previas obligatorias

1. Reutilizar la imagen PostGIS ya declarada en CI, en un job independiente y
   efímero. No añadir un servicio permanente ni conectarse al PostgreSQL local
   del propietario. Para ejecución local, exigir una instancia desechable
   equivalente creada explícitamente después de revisar esta propuesta.
2. Consumir exclusivamente `TEST_POSTGRESQL_URL`; sin fallback a `DATABASE_URL`,
   `.env`, secretos de despliegue ni credenciales de la aplicación real.
3. El provisionador crea una base con nombre único `velzia_test_<nonce>` y un
   rol exclusivo. Preinstala PostGIS/pg_trgm y concede solo lo necesario dentro
   de esa base. El rol de pruebas no es superusuario ni tiene CREATEDB,
   CREATEROLE, replicación o permisos en bases ajenas. No ejecutar las pruebas
   con el rol administrador del contenedor.
4. Antes de migrar o escribir, validar URL estructurada, host/puerto provisionados,
   base y rol exactos. Rechazar parámetros capaces de sustituir host, servicio u
   opciones de conexión. El nombre terminado en `_test` no basta.
5. El provisionador crea un marcador aleatorio ligado a esta ejecución en la
   base. Comprobarlo junto con `current_database()`, `current_user`, dirección
   del servidor y privilegios del rol. Solo el destino provisionado recibe
   esta primera conexión; nunca sondear una URL arbitraria para decidir si es segura.
6. Ejecutar migraciones con ese rol y mantener mocks de proveedores, correo
   capturado, scheduler apagado y red permitida solo al servicio de pruebas.
7. Verificar de nuevo la identidad antes de limpiar. Destruir el servicio al
   terminar el job; no incluir un borrado genérico dirigido por variables del
   entorno. Conservar como artefactos únicamente logs y resultados saneados.

## Primeros contratos a comprobar

| Riesgo | Preparación y aceptación |
|---|---|
| Checkout idempotente | Dos sesiones y conexiones independientes, sincronizadas con barrera, envían la misma clave. Un pedido, sus ítems y un evento; ambas respuestas remiten al ganador. |
| Numeración de pedidos | Primeros pedidos simultáneos del mismo comercio/día. Números distintos y contador persistido coherente. |
| Último token disponible | Dos consumidores concurrentes. Solo uno consume, saldo final cero y una transacción de consumo. |
| Webhook duplicado | Entregas concurrentes de un pago simulado. Un crédito y una transacción con ese identificador. |
| Atomicidad de checkout | Provocar un error después de insertar pedido/ítems y antes de completar la operación. Una conexión nueva verifica que no quedaron escrituras parciales. |
| Persistencia de pagos/caja | Confirmar cambios desde una sesión nueva después del commit y comprobar invariantes de importes y eventos. |
| Aislamiento entre comercios | Intentos de lectura y mutación ajenos rechazados; otra conexión comprueba que el comercio atacado conserva sus datos. |

Las pruebas de concurrencia no pueden quedar envueltas en una única transacción
compartida: necesitan commits y conexiones reales independientes. Usar recursos
únicos por caso y limpieza controlada de la base provisionada. Registrar
timeouts y errores de workers; un hilo que falla no cuenta como prueba aprobada.

## Incorporación por etapas, después de revisión

1. Revisar este contrato y los permisos del rol; implementar guardas y probar
   que rechazan destinos/configuraciones inseguros antes de cualquier escritura.
2. Habilitar el job efímero con migraciones y una comprobación de persistencia.
3. Añadir los contratos anteriores empezando por checkout, contador y tokens.
   Comprobar primero el fallo esperado cuando corresponda a una regresión.
4. Publicar conteos, duración, advertencias y resultados por caso. La cobertura
   y la presencia de `with_for_update()` no sustituyen la evidencia persistida.

No se incluye mutation testing en esta propuesta ni en esta misión.

## Validación de la Misión 02

- Las tres regresiones iniciales fallaron antes de corregir configuración previa
  y supresión de SMTP; después pasaron.
- Se conservaron los 1108 casos anteriores y se añadieron 27 de aislamiento:
  1135 descubiertos y aprobados, cero fallos, omisiones o errores, en 197,69 s.
- Suite completa con cobertura y umbral original del 35 %: 66,37 % de líneas.
  Se registraron 1469 advertencias, mismo total que en la auditoría inicial.
- Las guardas bloquearon 3 intentos de red y 6 de bases inseguras, incluidos los
  intentos deliberados de las pruebas negativas y el fallback de Redis probado.
- Una primera ejecución completó sus 1132 casos pero falló al guardar cobertura:
  coverage.py también usa SQLite. Se reprodujo con una prueba nueva y se corrigió
  con la excepción restringida de artefactos descrita arriba. La corrida final
  terminó con código de salida 0, incluyendo esa regresión.
- `py_compile` y lint F821/E999: siete archivos Python verificados. Diff sin
  errores de espacios. Harness de navegador: arranque aislado, sesión sintética,
  bind de loopback y limpieza comprobados; no se ejecutó Playwright E2E.
- No se crearon ni modificaron bases PostgreSQL, servicios o dependencias.
