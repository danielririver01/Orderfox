# Misión 04 — Aislamiento entre comercios

Fecha: 2026-11-18. Diagnóstico terminado; corrección de producción pendiente de revisión.

## Actualización autorizada — 2 de diciembre de 2026

Daniel autorizó corregir y validar localmente el control de permisos. Esta sección
actualiza el estado; el diagnóstico original de abajo se conserva como evidencia
histórica. La evidencia permanece en el repositorio y el chat, sin publicarse en Linear.

- `app/routes/api_products.py`: control existente de propietario activo en las 11 rutas.
- `app/routes/api_categories.py`: mismo control en las 7 rutas.
- `app/utils/auth.py`: denegaciones de rol en `/api/` devuelven JSON 403 también sin XHR.
- `tests/test_catalog_api_access.py`: 14 controles nuevos de acceso directo sin XHR,
  propietario inactivo y ambos alias de cambio de foto, incluyendo propietarios
  autorizados y comprobación del estado persistido. No se simuló la autorización.
- Catálogo: **272 aprobadas**, 715 advertencias, 96,17 s.
- Suite Python completa: **1.462 aprobadas**, 2.184 advertencias, 213,65 s.
  Los 32 fallos originales quedaron resueltos sin omisiones ni cambios de expectativas.
- Sintaxis Python y `git diff --check` correctos. Revisión adicional de decoradores,
  precedencia JWT/cookie y consumidores administrativos; menú público intacto.
- Evidencia local: `.pytest_cache/linear-continuous-20261202/catalog.xml`,
  `catalog.log`, `sqlite-final.xml` y `sqlite-final.log`.

Verificación limitada a los contratos descritos; no certifica todos los permisos
del producto ni el estado de producción. Sin commits, push ni despliegue.

## Resultado

No se confirmó acceso cruzado entre comercios en los contratos evaluados. Sí se confirmó una vulnerabilidad **alta / P1 de autorización por rol** en las APIs administrativas de catálogo: meseros y cajeros pueden leer catálogo oculto y modificar productos, categorías y extras de su propio comercio. También se aceptó una escritura con la cookie de un empleado desactivado.

Los 32 casos fallidos representan distintas manifestaciones de esta ausencia de autorización, no 32 vulnerabilidades independientes. Se conservan fallidos; no se añadieron `xfail`, omisiones ni cambios de expectativas para ocultarlos. No se modificó código de producción durante esta misión.

## Contratos y alcance

- `docs/00-AS-IS/09-seguridad-alcance-y-limites.md`, §§2.1–2.2: aislamiento por restaurante, menú público accesible y separación del panel del dueño respecto a cajeros/meseros. Su revisión histórica de 11 endpoints no constituía una certificación exhaustiva.
- `docs/01-ARCHITECTURE/ARCH-01_Visión_General.md`: las vías web y API del mismo dominio delegan en servicios; los permisos deben comprobarse en backend.
- `app/routes/products.py:15–18` y `app/routes/categories.py:10–13`: el catálogo web aplica `require_role_check('owner')` antes de despachar sus rutas.
- `app/utils/auth.py:161`: la comprobación existente exige tanto rol permitido como usuario activo; no basta con restaurante activo.
- `app/services/product_service.py` y `app/services/category_service.py`: búsquedas acotadas por `restaurant_id` y validación de relaciones antes de crear recursos.
- `app/utils/subscription.py`: creación de modificadores condicionada a la funcionalidad del plan. No se inventó una prohibición de eliminar extras existentes tras cambiar de plan.

Se evaluó el catálogo administrativo SaaS Flask y su menú público. No se ampliaron los permisos a partir de funcionalidades futuras ni se modificaron reglas. No se incluyeron Clerk, pagos, Rider ni cambios de GO/Hub/Control.

## Montaje y calidad de las pruebas

Se reutilizan las fixtures `app`, `db`, `client` y los recursos `sample_*`. Cada escenario contiene dos comercios independientes, sus propietarios, categorías, productos y extras; incluye productos y categorías inactivos identificados como privados.

Las solicitudes recorren las rutas, autenticación, comprobaciones CSRF, servicios y persistencia reales. Hay controles positivos con el propietario y controles negativos para evitar falsos verdes por rutas inexistentes o formularios siempre inválidos. El JWT se firma localmente con la configuración aislada y la identidad del usuario de la fixture; no usa credenciales de despliegue.

Cada operación rechazada compara todas las columnas de categorías, productos y modificadores de ambos comercios antes y después. El observador usa otra `sqlalchemy.orm.Session`, sin autoflush ni mapa de identidad de la sesión de la ruta. En SQLite en memoria puede compartir conexión física: esto comprueba estado persistido, no concurrencia ni conexiones PostgreSQL independientes.

Solo se neutraliza `AutoPhotoService.enqueue`, trabajo externo de fotografías. No se simulan permisos, respuestas de catálogo ni consultas. Se reinicia el limitador en memoria entre escenarios para que el acceso por PIN no dependa del orden de ejecución.

Dos casos realizan el acceso real por PIN de mesero/cajero antes de reproducir la escritura no autorizada. Los demás escenarios parametrizados reutilizan cookies de prueba equivalentes. Se conservan las protecciones globales de aislamiento de la suite: SQLite temporal/en memoria, carga de dotenv y conexiones externas bloqueadas, scheduler y SMTP real desactivados.

## Matriz evaluada

La matriz ejecutable completa está en `tests/catalog_cases.py`: **40 combinaciones de método y ruta**, 17 API y 23 web. Las parametrizaciones y controles adicionales producen **258 pruebas nuevas**.

| Actor / intento | Superficie | Contrato esperado | Resultado observado |
|---|---|---|---|
| Propietario sobre recursos propios | 17 API × sesión/JWT; 23 web | Lectura y escritura autorizadas | Correcto: 200/201 API; 200/201/302 web según operación, con comprobación persistida |
| Propietario A sobre identificadores de B | 13 API × sesión/JWT; 19 web | 404 y catálogo intacto | Correcto en todos los casos |
| Identificador ajeno frente a inexistente | 13 API | Mismo 404 y cuerpo JSON, sin cambios | Correcto |
| Asignar categoría de B a producto de A | Crear/editar, API × sesión/JWT y web | Rechazo sin escritura | API 400; web 200 con formulario inválido, sin persistir |
| Inyectar restaurante, usuario o padre ajeno | Crear producto/categoría/extra, API × sesión/JWT | Recurso sigue perteneciendo a A | Correcto; B intacto |
| Listados con filtro de restaurante B | Productos y categorías, API × sesión/JWT | Solo recursos de A | Correcto |
| Productos filtrados por categoría de B | API × sesión/JWT | Lista vacía | Correcto, 200 |
| Solicitud sin autenticación | 17 API; 23 web | Rechazo sin cambios | API 401; web AJAX 403 |
| Mesero/cajero sobre catálogo del dueño | 23 web × ambos roles | 403 sin cambios | Correcto: 46 casos |
| Mesero/cajero, mutaciones administrativas | 12 API × ambos roles | 403 sin cambios | **Fallo: 200/201 y cambios persistidos, 24 casos** |
| Mesero/cajero, producto/categoría ocultos | API × ambos roles | 403 | **Fallo: 200 con datos ocultos, 4 casos** |
| Acceso real por PIN y edición de producto | API, ambos roles; control web previo | 403 sin cambios | **Fallo: web 403, API 200 y escritura, 2 casos** |
| Cookie de empleado desactivado | Editar producto, ambos roles | 403 sin cambios | **Fallo: 200 y escritura, 2 casos** |
| Propietario sin funcionalidad de extras | Crear extra, web/API | 403 sin cambios | Correcto |
| JWT de A junto a cookie del dueño B | Lectura API de producto/categoría | Prevalece JWT de A | Correcto; B 404, A 200 |
| Bearer inválido junto a cookie válida | Listas API | 401; sin fallback a cookie | Correcto |
| Visitante anónimo | Menú público de A y B | 200 sin recursos ocultos ni campos privados comprobados | Correcto |

Las operaciones incluyen listar, consultar, crear, editar, eliminar y activar/desactivar productos/categorías; reordenar categorías; estado y agotado web; listar, crear, activar/desactivar y eliminar extras. No existe en estas rutas una edición general de nombre/precio de modificador: no se cuenta como funcionalidad implementada sin pruebas.

## Evidencia de la vulnerabilidad

**Causa:** `app/routes/api_products.py` y `app/routes/api_categories.py` aplican `require_auth` y `require_active`, pero carecen del control de propietario usado por los blueprints web. `require_auth` acepta una sesión `employee_id`; `require_active` comprueba el comercio/suscripción, no sustituye el control del rol y estado del usuario.

Reproducción automatizada con datos sintéticos (`test_real_employee_pin_login_cannot_bypass_owner_catalog_via_api`):

1. Crear un empleado del comercio A mediante `EmployeeService.create_employee`, rol `waiter` o `cashier`, PIN sintético `3847`.
2. `POST /empleado/<slug-A>` con PIN y CSRF válidos devuelve 302. La cookie contiene `employee_id` y no `user_id`.
3. Con esa misma cookie, `GET /products/<producto-A>/edit` devuelve 403.
4. `PUT /api/products/<producto-A>` cambia nombre y precio y devuelve **200**, `success: true`.
5. La sesión observadora verifica `PUBLIC-PRODUCT-A`, precio `5000`, convertido en `UPDATED-PRODUCT`, precio `17000`. No es solo una respuesta de éxito: la escritura queda persistida.

También se comprobó lectura de `PRIVATE-PRODUCT-A`, inactivo y precio `99000`, mediante `GET /api/products/<id>`: devuelve 200 con esos datos. La prueba con empleado desactivado vuelve a demostrar cambio de nombre/precio persistido. Los diagnósticos de los fallos incluyen método, ruta, respuesta y diferencias de filas completas.

El impacto demostrado es administración indebida y lectura privada **dentro del comercio del empleado**. No se presenta como una fuga entre comercios: los intentos cruzados evaluados devolvieron 404 y conservaron sus filas.

## Ejecución final

Windows, Python del `.venv` existente, SQLite aislado; sin instalaciones ni uso del PostgreSQL local/comercial. PostgreSQL no fue necesario para contratos de autorización HTTP y filtrado por comercio sin requisitos de concurrencia o semántica específica del motor.

| Grupo | Descubiertas | Correctas | Fallidas | Errores | Omitidas |
|---|---:|---:|---:|---:|---:|
| Suite previa a esta misión | 1190 | 1190 | 0 | 0 | 0 |
| `test_catalog_isolation.py` | 178 | 178 | 0 | 0 | 0 |
| `test_catalog_permissions.py` | 80 | 48 | 32 | 0 | 0 |
| **Total SQLite** | **1448** | **1416** | **32** | **0** | **0** |

Corrida completa: **256,87 s**, salida **1**, **2037 advertencias**; cobertura de líneas **69,86 %** frente al umbral existente de 35 %. La cobertura no sustituye estos contratos ni compensa los fallos.

Se ejecutó `python -B -m pytest -q --tb=short -p no:cacheprovider` con JUnit y cobertura dirigidos fuera del repositorio. La suite previa no presentó regresiones; la suite total queda roja por el defecto que los nuevos contratos hacen visible.

Las advertencias incluyen `LegacyAPIWarning` de `Query.get()` en SQLAlchemy y `SAWarning` por coerción de subconsulta y búsqueda con identidad primaria nula. No se modificaron en esta misión. El registro completo conserva sus ubicaciones y frecuencias.

Verificaciones adicionales: compilación de sintaxis de los cinco archivos Python afectados, `flake8 --select=F821,E999` y `git diff --check`, sin errores. Git notificó conversiones CRLF/LF pendientes en archivos preexistentes ajenos a esta misión.

Las ejecuciones exploratorias no se suman al inventario final: hubo una invocación JUnit mal formada sin descubrimiento y una prueba de control con el plural incorrecto `/api/categorys`. Se corrigió ese error del harness; su control y los casos de ID inexistente pasaron después (14 correctas). Los resultados de la tabla proceden exclusivamente de la corrida completa final.

Artefactos reales, en `C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/`:

- `mision04-full.log`: ejecución, advertencias, cobertura y resumen de fallos.
- `mision04-full.xml`: 1448 casos JUnit y evidencia de diferencias persistidas.
- `mision04-coverage.json` y `mision04.coverage`: cobertura de esta ejecución.

## Archivos de esta misión

| Archivo | Cambio |
|---|---|
| `tests/catalog_cases.py` | Matriz de rutas y cargas sintéticas |
| `tests/catalog_support.py` | Dos comercios, autenticación y observador persistido |
| `tests/test_catalog_isolation.py` | 178 contratos de aislamiento y controles positivos/negativos |
| `tests/test_catalog_permissions.py` | 80 contratos de permisos, con 32 fallos conservados |
| `tests/conftest.py` | Dos nombres añadidos a `CORE_FILES` para la selección rápida |
| Este documento | Informe y propuesta pendiente |

El árbol de trabajo ya contenía cambios de otras misiones y del proyecto; no se revirtieron ni se atribuyen a este trabajo. No se realizaron commits ni push.

## Propuesta para revisión, sin implementar

1. Aplicar a las APIs administrativas de productos y categorías el control existente `require_role('owner')` o su equivalente compartido, después de autenticación y comercio activo. Debe comprobar también `User.is_active`.
2. Conservar los contratos observados: anónimo API 401, rol insuficiente 403, recurso ajeno 404 y menú público accesible. No introducir un owner obligatorio en `require_auth` global: afectaría flujos legítimos de empleados fuera del catálogo.
3. Ejecutar primero estos 258 contratos y después la suite completa. Revisar explícitamente foto/adjuntos y cualquier ruta administrativa adicional antes de declarar cerrado todo el dominio.

## Límites y riesgos pendientes

- No se ejecutaron `swap-photo` de web/API ni cargas/reemplazos de archivos. La API muestra el mismo patrón de decoradores, pero no se declara explotación dinámica de esas operaciones.
- Los alias POST adicionales de ciertos toggles/estados/eliminaciones web no se ejecutaron individualmente. El guard compartido se revisó en fuente; no equivale a evidencia de cada alias.
- No se emitió un token de empleado por un proveedor externo; la reproducción confirmada usa el acceso real por PIN y su cookie. Los JWT de propietario se generan en el entorno aislado.
- No se auditaron todos los dominios, interfaces o permisos de Velzia. Tampoco concurrencia, PostgreSQL ni estado de producción.
- Los campos privados comprobados del menú público son los marcados como ocultos y `pin_hash`, `clerk_id`, `ntfy_topic`, `subscription_expires_at`; no es una revisión exhaustiva de todos los datos sensibles posibles.
- El defecto funcional permanece sin corregir conforme a la restricción de la misión. Se entrega evidencia y propuesta antes de tocar producción.
