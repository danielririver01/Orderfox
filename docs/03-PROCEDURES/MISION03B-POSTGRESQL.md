# Misión 03B — Entorno PostgreSQL y primeros contratos

Fecha: 2026-11-18. Infraestructura y contratos implementados; ejecución local
real realizada en un contenedor nuevo. Workflow remoto preparado, no ejecutado.
No se hicieron commits ni push. No se cambiaron reglas de negocio ni interfaces.

## Archivos de esta misión

| Archivos | Responsabilidad |
|---|---|
| `.github/workflows/ci.yml` | Job `postgresql-transactions`, mismo PostGIS que CI, puerto dinámico, permisos de lectura, checkout del SHA exacto y artefacto JUnit. El despliegue espera ambas suites. |
| `app/runtime.py` | Perfil PostgreSQL que exige un objeto verificado y vuelve a comprobar identidad antes de inicializar extensiones. No admite binds secundarios. |
| `scripts/testing/pg_identity.py` | URL exacta, identidad CI/local, commit y huella de fuentes, contenedor, rol, privilegios, extensiones y marcador protegido. |
| `scripts/testing/provision_postgresql.py` | Base/rol únicos; extensiones y marcador creados por el provisionador. Sin borrado genérico de bases. |
| `scripts/testing/pg_process.py` | Entorno por lista permitida, sin `.env`, secretos comerciales o variables libpq; conexiones únicamente al destino provisionado. |
| `scripts/testing/run_local_postgresql.py` | Lanzador local explícito: crea, valida y elimina solo su contenedor nuevo, sin volúmenes existentes. |
| `scripts/testing/__init__.py` | Paquete de herramientas de pruebas. |
| `pytest-postgresql.ini`, `tests_postgresql/__init__.py` | Suite separada, detención en el primer fallo, fuera del descubrimiento SQLite. |
| `tests_postgresql/conftest.py`, `scenario.py` | Migraciones reales con el rol restringido, datos sintéticos, proveedor de rutas simulado y observador con conexiones nuevas. |
| `tests_postgresql/test_order_transactions.py` | Concurrencia idempotente y atomicidad con contador nuevo/existente. |
| `tests/test_postgresql_safety.py` | 55 casos unitarios de las guardas, sin servidores. |
| `tests/isolation.py`, `tests/conftest.py` | Perfil SQLite explícito y nuevas guardas incluidas en `core`; se mantienen sus bloqueos. |
| Este informe | Configuración, evidencia y límites de la ejecución. |

## Dos proveedores, ninguna simulación de identidad

### GitHub Actions

El job dedicado usa `postgis/postgis:14-3.4`, sin secretos de despliegue ni
credenciales persistidas por checkout. El provisionador exige las variables
reales de GitHub Actions, el ID de su servicio y un checkout que coincida con
`GITHUB_SHA`. Verifica Docker antes de abrir SQL. Rechaza commits o manifiestos
de otra ejecución. No se disparó un workflow sobre el HEAD anterior ni se
publicaron estos cambios.

### Docker local desechable

Solo se habilita mediante el lanzador explícito:

```powershell
.\.venv\Scripts\python.exe -B -m scripts.testing.run_local_postgresql --tests tests_postgresql/test_m1_roundtrip.py tests_postgresql/test_order_transactions.py
```

Elegir archivos o node IDs según el cambio; no se amplía la selección por defecto.
`--all` habilita expresamente toda la suite PostGIS. Sin selección, el lanzador
rechaza antes de contactar Docker. Ver la [política por superficie](../02-GUIDES/GUIDE-TEST-SELECTION.md).

El lanzador rechaza motores Docker remotos, usa la imagen ya descargada
(`--pull=never`), crea su propio ID con etiquetas de nonce/propósito, puerto
aleatorio enlazado solo a `127.0.0.1`, `--rm` y almacenamiento anónimo nuevo.
No monta carpetas ni volúmenes existentes. Se verifica de nuevo la propiedad
antes de detener ese ID; no se actúa sobre contenedores por prefijo o búsqueda.

La identidad local usa `provider=local-docker`; no falsifica `CI` o
`GITHUB_ACTIONS`. El manifiesto privado temporal liga nonce, contenedor, URL,
commit y huella SHA-256 de fuentes actuales, incluidos archivos aún no
versionados. El hash no lee `.env`. El manifiesto se elimina al terminar.

## Base, rol y guardas

- Base `velzia_test_<nonce>` y rol `velzia_role_<nonce>` nuevos por ejecución.
- Dueño de la base y del marcador: provisionador, no el rol de aplicación.
- Rol sin superusuario, CREATEDB, CREATEROLE, replicación, BYPASSRLS,
  membresías ni CONNECT a otras bases. No puede crear esquemas en la base ni
  modificar el marcador; solo crea sus tablas en `public`.
- Marcador `velzia_test_guard.identity` protegido, con nonce, proveedor,
  ejecución, intento, repositorio, commit, contenedor y huella de fuentes.
- Verificación de servidor/puerto real, rol, propietario, extensiones,
  privilegios y marcador antes de inicializar Flask y antes de migrar.
- Sesiones de verificación de solo lectura. Timeouts de conexión 5 s,
  locks 10 s, sentencias y transacciones inactivas 15 s.
- `TEST_POSTGRESQL_URL` es la única URL del perfil. Nunca hay fallback a
  `DATABASE_URL`, PostgreSQL local o credenciales comerciales.
- Bajo SQLite, el perfil sigue siendo `sqlite`: URL PostgreSQL y conexiones
  directas continúan rechazadas. El perfil PostgreSQL tampoco admite una URL
  arbitraria habilitada por una bandera.
- Correo capturado, scheduler y Sentry apagados. Sockets externos bloqueados;
  libpq y SQLAlchemy solo admiten los parámetros exactos del destino validado.

Se tuvieron en cuenta dos particularidades de la infraestructura:
la imagen oficial crea `template_postgis` ([script oficial](https://github.com/postgis/docker-postgis/blob/master/initdb-postgis.sh));
para comparar la dirección del servidor se utiliza `host(inet_server_addr())`,
pues la conversión `inet::text` incluye la máscara ([PostgreSQL 14](https://www.postgresql.org/docs/14/functions-net.html)).
La espera local comprueba TCP, no el socket Unix del servidor de inicialización.

## Contratos y evidencia PostgreSQL real

La aceptación procede de BACKLOG 2.1 y VLZ-57: reintentar no duplica el pedido;
una creación fallida no deja componentes parciales. No se exige continuidad de
las secuencias SERIAL: se verifica el contador de negocio.

| Caso | Qué se comprobó | Resultado real |
|---|---|---|
| Dos solicitudes con la misma clave | Dos clientes HTTP, sesiones y PID PostgreSQL distintos; barrera después de ambas consultas reales de ausencia. Respuestas 201/200, mismo pedido y total, un pedido, una línea, un evento y contador 1, observados desde otra conexión. | Aprobado |
| Rollback, contador nuevo | Fallo después de escribir realmente pedido, línea, contador y evento, antes del commit; otra conexión confirma que no queda ningún registro parcial. La clave se puede reintentar. | Aprobado |
| Rollback, contador existente | Mismo fallo, con contador inicial 7; otra conexión comprueba su restauración y que el reintento avanza solo una vez. | Aprobado |

Se sincronizó la consulta real para provocar la colisión; no se sustituyó su
resultado ni la lógica de checkout. El único proveedor externo simulado fue el
de rutas. La inyección del fallo se realizó con eventos de SQLAlchemy después
de confirmar escrituras visibles en la transacción. Los errores de workers
se propagan al test; no se toman hilos fallidos como aprobaciones.

Ejecución local real: **3 aprobados, 0 fallos, errores u omisiones; 10,29 s**.
JUnit registra 10,297 s, incluyendo su precisión adicional. Se observaron
11 advertencias existentes de `get_engine()` y `Query.get()`; no se cambiaron
esas APIs en esta misión.

Identidad del ensayo aprobado:

- Imagen: `postgis/postgis:14-3.4`.
- ID de imagen: `sha256:d803ac7dab61c5e5c36b8597e4a77d4a60be075507672e08da8aaba022dd9aaa`.
- Puerto efímero de host: `127.0.0.1:53014`, nunca 5432 del host.
- Nonce: `21f8fe5abb5c027aa398e74b`.
- HEAD: `a593ded6120140b8bf0a71a346af454eae0604d7`, más las fuentes locales.
- Huella de esas fuentes: `1cb6769e58e18077469986a6db1582eef6dab8c4b5b80baf0e0eca7049c906cd`.
- Contenedor eliminado automáticamente al detenerlo; los seis contenedores que
  estaban en ejecución antes del ensayo continuaron en ejecución. No se abrió
  una conexión SQL a ninguno de ellos ni al servicio PostgreSQL del propietario.

Los dos intentos iniciales se detuvieron en el bootstrap antes de ejecutar
contratos (conexión TCP e identidad de red). Sus contenedores también se
eliminaron. Las correcciones fueron de la herramienta de pruebas; no hubo
corrección de código de pedidos.

## Validación SQLite y workflow

Regresión SQLite final, posterior al ensayo PostgreSQL aprobado:

- **1190 aprobados; 0 fallos, errores u omisiones; 248,28 s; salida 0.**
- Se mantienen los 1135 casos anteriores y se añaden 55 casos de seguridad.
- **1469 advertencias**, mismo total observado antes de esta misión.
- Cobertura de líneas **66,38 %**, con el umbral original del 35 %.
- Sintaxis `py_compile` y lint F821/E999 correctos en 13 archivos Python del
  alcance; todos menores de 400 líneas. Diff sin errores de espacios.
- Los artefactos locales `postgresql.log`, `postgresql.xml` y el log/cobertura
  SQLite se conservaron fuera del repositorio. No incluyen el manifiesto ni
  credenciales del rol efímero.

YAML leído y comprobado localmente: misma imagen, puerto dinámico, SHA de
checkout explícito, permisos mínimos, ausencia de secretos de despliegue en
el nuevo job y dependencia de ambas suites antes de desplegar. Esto no equivale
a una ejecución remota de GitHub Actions; esa comprobación queda pendiente de
revisar y publicar el commit exacto con autorización del propietario.

## Límites y cierre

No se descubrió un defecto funcional en los tres contratos ejecutados. Estos
casos no sustituyen una auditoría de todos los intercalados posibles. No se
amplió el alcance a pagos, Rider ni funcionalidades futuras. No se instaló
Mutmut, no se modificaron reglas o diseños, y no se hicieron commits ni push.
