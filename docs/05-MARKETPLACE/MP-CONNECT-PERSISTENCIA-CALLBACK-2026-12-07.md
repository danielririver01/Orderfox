# Connect: persistencia cifrada y callback del servidor

VLZ-58, 7 de diciembre de 2026. Preparación **solo sandbox**, sin credenciales
reales, pagos, nueva dependencia, cambios visuales ni cierre del ticket.

## Flujo implementado

1. Un propietario activo de un comercio aprobado crea un intento mediante JWT.
   El comercio/actor se obtienen del servidor, no del cuerpo del cliente. No se
   exige suscripción SaaS ni se sustituye la verificación de Hub.
2. Se guardan hashes de state y ticket, PKCE/state cifrados, actor, comercio,
   generación, UTC y vencimiento de diez minutos. El móvil recibe únicamente el
   enlace de handoff, sin llaves MP ni verifier.
3. El navegador consume una sola vez el ticket. Recibe una cookie aleatoria
   HttpOnly, SameSite=Lax, Secure con HTTPS y path limitado al callback; en BD se
   guarda su hash. El servidor redirige al OAuth oficial con PKCE S256.
4. El callback comprueba state, cookie, vigencia, generación, actor y aprobación.
   Confirma el consumo antes del POST al proveedor. Dos workers no intercambian
   el mismo código; un timeout o fallo posterior de BD no vuelve a habilitarlo.
5. Solo el resultado sandbox válido crea una credencial cifrada y conecta el
   comercio. Se vuelve a comprobar el estado tras la llamada: una desconexión,
   otro intento o un cambio de propietario/alta invalida la respuesta en vuelo.
   El retorno ofrece solo un estado, sin tokens ni redirección arbitraria a Hub.

## Datos e invariantes

Migración aditiva `ef14b5c6d7e8`, posterior a `de03a4b5c6d7`:

- `mp_credentials`: pares cifrados y rotables, vendedor, permisos, vigencia e
  historial por comercio. Contexto criptográfico ligado a comercio/ID/propósito.
- `mp_connections`: referencia vigente, estado y generación para invalidar
  respuestas concurrentes. No se guardan tarjetas ni se custodian fondos.
- `mp_oauth_attempts`: prueba temporal de correlación y consumo, sin código OAuth
  en claro; elimina state/verifier cifrados al consumir/cancelar.
- `mp_connection_events`: auditoría sin secretos; PostgreSQL rechaza UPDATE/DELETE.
  El downgrade se niega a borrar estas tablas si conservan datos.

Clave dedicada `MP_CONNECT_ENCRYPTION_KEY`, de al menos32 caracteres de alta
entropía; no reutilizar SECRET_KEY, credenciales SaaS o clave de documentos.
No cambiarla sin conservar/migrar de forma segura las credenciales históricas.
`MP_CONNECT_REQUESTS_ENABLED` sigue false y el entorno de tests elimina claves
heredadas. Las operaciones de escritura requieren PostgreSQL por sus bloqueos.

La renovación confirma un claim durable antes del POST y actualiza el par completo
en una transacción. Un resultado incierto bloquea nuevas operaciones y reintentos
automáticos. Desconectar conserva el historial y no reactiva nada al recibir una
respuesta tardía. Existe renovación **interna** para un pago anterior aun con la
conexión desconectada; requiere propietario activo y IDs de un pago previamente
autorizado por el futuro servicio de reembolso. No hay endpoint para elegir una
credencial histórica desde el teléfono ni se implementó un reembolso en este lote.

`for_new_payment` exige comercio aprobado, conexión activa y credencial válida.
Los futuros pagos VLZ-61 deben invocarlo dentro de su guarda/transacción; este lote
no convierte pedidos pendientes en pagos ni altera los pedidos existentes.

## API técnica

Prefijo `/api/v1/marketplace`:

| Método/ruta | Permiso y resultado |
|---|---|
| POST `/merchant/mp/authorizations` | Propietario activo; enlace temporal de inicio |
| GET `/merchant/mp/browser` | Ticket de un solo uso; cookie y303 al proveedor |
| GET `/merchant/mp/callback` | State + cookie iniciadora; resultado mínimo |
| GET `/merchant/mp` | Propietario activo; estado sin credenciales |
| DELETE `/merchant/mp` | Propietario activo; bloquea nuevos cobros sin borrar historial |
| POST `/merchant/mp/refresh` | Propietario activo; renovación serializada del par vigente |

Cookies, códigos y tokens quedan fuera de Sentry en estas rutas mediante un
procesador del scope de petición; conserva tipo y función del error. Cabeceras
no-store/no-referrer y ausencia de URLs arbitrarias. Antes de habilitar un callback
externo, configurar también proxy/servidor para no registrar queries sensibles;
el código Python no controla los access logs de infraestructura.

## Extracción autorizada y pruebas

La prueba HTTP detectó que el after_request global sobrescribía no-referrer.
Daniel autorizó «Autorizar esa extracción puntual» para cumplir AGENTS.md:
se trasladó únicamente la función de cabeceras a `app/security_headers.py`;
`app/__init__.py` pasó de510 a469 líneas. Prueba de equivalencia conserva CSP/HSTS,
permisos y cabeceras anteriores; Connect usa la política de privacidad estricta.

El primer ensayo falló por servicio inexistente; las pruebas de privacidad y de
renovación histórica también se ejecutaron en rojo antes de implementarlas.
Logs: `.pytest_cache/mp-connect-persistence-red/`, `.pytest_cache/mp-privacy-red.log`,
`.pytest_cache/mp-existing-refresh-red/`.

Validación final del lote (reanudación del 7 de diciembre): **1650 pruebas
generales aprobadas** (185,80 s, `pytest -q --no-cov -p no:randomly`) y **48
pruebas PostgreSQL/PostGIS aprobadas** en contenedor `postgis/postgis:14-3.4`
desechable, incluidas las 14 de `tests_postgresql/test_mp_connect.py`; el
contenedor se eliminó y los contenedores previos se conservaron
(`.pytest_cache/mp-connect-persistence-postgresql/postgresql.log`). Las 44
pruebas específicas de Connect (endpoints, cabeceras, privacidad y cliente OAuth)
pasan. Ruff no añade hallazgos nuevos: los 33 avisos de `app/__init__.py` y
`settings.py` ya existen en `HEAD`; los archivos nuevos están limpios. Migración
local `ef14b5c6d7e8` aplicada y sus cuatro tablas verificadas vacías, sin
credenciales reales ni solicitudes al proveedor.

## Pendiente antes de Done

Conexión real de una aplicación y vendedor sandbox de Colombia, PKCE habilitado,
redirect HTTPS exacto registrado, credenciales/clave por canal seguro y permiso
para habilitar las solicitudes. Captura/retorno final de Hub con diseño aprobado,
recuperación operativa de resultados inciertos y AC completos de VLZ-58. La interfaz
técnica del callback no se presenta como pantalla de producto terminada.
La activación de Hub sigue esperando Truora; no se activa por conectar MP.
Sin producción, nuevos commits ni push autorizados para este avance.
