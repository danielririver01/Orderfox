# Preparación de Mercado Pago Connect para Hub

9 de diciembre de 2026. VLZ-58 sigue In Progress: el AC exige conexión real de
un vendedor sandbox. Daniel confirmó que usará **una aplicación existente**;
no se debe crear otra por suposición ni copiar el token del cobro SaaS.
Nuevos cambios solo locales, sin commits, push, producción ni gastos.

## Qué se implementó sin cambiar la interfaz

`hub-mp-api.ts` consume las cuatro operaciones existentes con el JWT de Hub:
estado, autorización, desconexión y renovación. No envía actor, credenciales MP
ni IDs remotos en el cuerpo. Valida los DTOs y descarta datos inesperados.
El estado nunca incluye Client Secret, tokens MP, cuenta bancaria o saldos.

El enlace de handoff debe tener el mismo origen público del API, la ruta exacta
`/api/v1/marketplace/merchant/mp/browser` y un solo ticket opaco válido. HTTPS,
salvo loopback HTTP de desarrollo; sin credenciales en URL, fragmentos ni
parámetros de retorno. El enlace debe seguir vigente. Esto requiere configurar
el mismo origen público para Hub y el callback cuando se prepare el sandbox.

`hub-mp-flow.ts` prepara el estado de M09 sin montarlo en la app. Mantiene una
operación en vuelo, espera el retorno y consulta GET, sin interpretar parámetros
de deep links como éxito. Dos eventos de retorno mientras termina el navegador
se agrupan en una consulta posterior; no se pierde ese refetch. `dispose()`
aborta y descarta respuestas tardías al cambiar sesión o desmontar la vista.
Los errores mostrados son textos seguros y no copian URLs/códigos/excepciones.
Desconectar requiere confirmación explícita del futuro consumidor visual.

El adaptador de navegador y los eventos AppState todavía no están conectados
a una pantalla. No se guardan enlaces/tickets en SecureStore ni en estado
de pantalla, y no se instalaron SDKs o dependencias nuevas.

Se publicaron esquemas precisos en OpenAPI para las respuestas Hub, incluidos
los errores 400/401/403/503 de autorización que antes se perdían al declarar
solo el 201. Los endpoints mantienen el comportamiento y permisos existentes.

## Preparar la aplicación existente

1. En los detalles de la aplicación existente de Mercado Pago, revisar OAuth,
   PKCE y el redirect HTTPS exacto para este backend. No cambiar el webhook SaaS.
2. Guardar solo en el `.env` privado del backend `MP_CONNECT_CLIENT_ID`,
   `MP_CONNECT_CLIENT_SECRET`, `MP_CONNECT_REDIRECT_URI` y una clave de cifrado
   `MP_CONNECT_ENCRYPTION_KEY` de al menos 32 caracteres. Nunca en `EXPO_PUBLIC_*`,
   código, capturas, mensajes, logs ni commits. Conservar cualquier clave de
   cifrado que ya proteja credenciales; no regenerarla sobre datos existentes.
3. Hub usa `EXPO_PUBLIC_API_URL` con el mismo origen público del callback,
   correspondiente al entorno de pruebas local autorizado, no al SaaS productivo.
   Ruta del callback: `/api/v1/marketplace/merchant/mp/callback`.
4. Ejecutar el diagnóstico sin red, sustituyendo solo la URL pública:
   `python -m scripts.marketplace.check_mp_connect --hub-api-url https://api.example.test`.
   Sale 0 si la forma local está completa y 2 si falta configuración; no muestra
   valores, no escribe `.env`, no verifica el proveedor ni activa flags.
5. Mantener `MP_CONNECT_REQUESTS_ENABLED=false` y
   `MP_CONNECT_REVOCATION_WORKER_ENABLED=false` durante esta preparación.
   Antes de pruebas externas: cuenta de vendedor sandbox de Colombia, permisos
   pertinentes y supresión de queries sensibles en los access logs del callback.

Fuentes oficiales consultadas el 9 de diciembre:
[credenciales](https://www.mercadopago.com.co/developers/en/docs/your-integrations/credentials),
[detalles y PKCE](https://www.mercadopago.com.co/developers/en/docs/your-integrations/application-details?scope=prod),
[OAuth](https://www.mercadopago.com.co/developers/en/docs/security/oauth/creation).
El Client ID/Secret identifican la aplicación OAuth; el grant de vendedor de
prueba se valida separadamente. Su mera presencia no acredita un sandbox.

## Diseño pendiente y validación

La nueva [propuesta visual M09](propuesta-hub-mp/README.md) conserva la identidad
aprobada de Hub y está pendiente de aprobación específica. No se añadió una
ruta/pantalla ni se modificaron el alta, GO, Rider o Control.

- Prueba inicial del cliente móvil en rojo por módulo inexistente.
- `node tests/mobile/hub_mp.cjs`: transporte JWT real del api-client, navegador
  simulado y cero red. Rechaza URLs y DTOs inválidos, agrupa acciones, descarta
  resultados tardíos y consulta el servidor al volver. El retorno del navegador
  no decide la conexión ni se vuelca a estado.
- Typecheck del workspace `@velzia/comercios` correcto.
- **16 pruebas backend focalizadas aprobadas**, 2,48 s: OpenAPI publicado,
  correspondencia de campos HTTP, permisos y cabeceras de privacidad.
- **11 pruebas del diagnóstico local aprobadas**, 0,94 s, sin intentos de red.
- La propuesta pasó **110 comprobaciones de navegador** sin errores JS ni
  solicitudes externas; no representa validación de una pantalla nativa.

No se repitieron suites PostgreSQL ni generales: estos cambios son contratos,
cliente de Hub y una maqueta; no cambian la persistencia ni mueven dinero.
Faltan aprobación visual, integración nativa del navegador/retorno, sandbox real
y cierre de los AC completos. No marcar Done con resultados simulados.
