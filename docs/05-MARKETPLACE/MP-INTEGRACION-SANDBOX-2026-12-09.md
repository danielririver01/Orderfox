# Integración Mercado Pago Marketplace — estado 9 de diciembre de 2026

Continuación local de VLZ-58/59/61. Sin commits, push ni producción. Se usó una
aplicación **nueva** creada por instrucción expresa de Daniel («crea una nueva
app llama velzia Marketplace»), no la del SaaS.

## Aplicación creada

| Dato | Valor |
|---|---|
| Nombre | Velzia Marketplace |
| App ID | `2296584174259502` |
| Producto | Checkout Pro |
| País | MCO (Colombia) |
| Panel | https://www.mercadopago.com.co/developers/panel/app/2296584174259502 |
| Cuenta de prueba vendedora | `2584907869` (app de prueba `8125238903293993`) |
| Cuenta de prueba compradora | `3196858459` |

Credenciales de prueba disponibles vía MCP; el **Client Secret OAuth todavía no
existe** porque la app no completó su alta de credenciales de producción.

## Configuración local escrita en `.env` (sin secretos en git)

```
MP_CONNECT_CLIENT_ID=2296584174259502
MP_CONNECT_CLIENT_SECRET=            # pendiente: panel de MP
MP_CONNECT_REDIRECT_URI=https://incentives-chelsea-chairman-myself.trycloudflare.com/api/v1/marketplace/merchant/mp/callback
MP_CONNECT_ENCRYPTION_KEY=<generada, 64 chars>
MP_CONNECT_WEBHOOK_SECRET=           # pendiente: panel de MP (Webhooks > clave secreta)
MP_CONNECT_CHECKOUT_{SUCCESS,PENDING,FAILURE}_URL=<túnel>/checkout/<estado>
MP_CONNECT_REQUESTS_ENABLED=false
MP_CONNECT_REVOCATION_WORKER_ENABLED=false
```

El túnel es **efímero** (`cloudflared tunnel --url http://127.0.0.1:5000`). Si cambia
la URL hay que reiniciar el túnel, volver a registrar el Redirect URL exacto y
actualizar `MP_CONNECT_REDIRECT_URI`, los retornos de checkout y
`EXPO_PUBLIC_API_URL` de Hub. Para pruebas estables se recomienda un túnel con
nombre y dominio propio.

## Bug de vigencia corregido (hallazgo real del sandbox)

Al crear una preferencia con `expiration_date_from = ahora`, Mercado Pago
responde `201` pero con `preference_expired: true`: la prefiere vencida porque su
reloj aún no alcanzó el inicio. El checkout real la habría marcado `uncertain`.

Corrección en `app/services/marketplace_mp_checkout.py`: `VALIDITY_START_GRACE`
(5 min) hace que la preferencia nazca activa. Regresión añadida en
`tests_postgresql/test_mp_preferences.py`.

## Evidencia ejecutada

- `scripts/marketplace/verify_mp_preference_sandbox.py` contra la API real:
  preferencia `2584907869-271e4416-0c95-44a9-ad0b-46d8e9083ff8`, host
  `sandbox.mercadopago.com.co`, `_receipt` **aceptado**, `expired: false`.
  (Antes de la corrección: mismo POST, `receipt rejected` por `preference_expired`.)
- 18 pruebas PostgreSQL de `test_mp_preferences.py`: aprobadas (incluye la
  regresión nueva), contenedor desechable eliminado.
- 59 pruebas locales focalizadas de MP (preferencias, revocación, contrato Hub,
  diagnóstico): aprobadas.
- `node tests/mobile/hub_mp.cjs`: aprobado.
- Typecheck de `@velzia/comercios`: sin errores.

## Pasos manuales que solo puede hacer el propietario

1. En el panel de la app: completar el alta para obtener **Client Secret** OAuth.
2. Registrar el **Redirect URL** exacto (sin barra final):
   `https://incentives-chelsea-chairman-myself.trycloudflare.com/api/v1/marketplace/merchant/mp/callback`
3. Copiar la **clave secreta de Webhooks** del panel a `MP_CONNECT_WEBHOOK_SECRET`.
4. Con esos valores, ejecutar:
   `python -m scripts.marketplace.check_mp_connect --hub-api-url https://incentives-chelsea-chairman-myself.trycloudflare.com`
   Debe salir `configuration_complete: true`.
5. Solo entonces activar `MP_CONNECT_REQUESTS_ENABLED=true` (y el worker si se
   prueba el drenaje) y autorizar la cuenta vendedora de prueba.

## C10 de cliente implementada (9 dic 2026)

El propietario aprobó la composición C10 con **CTA naranja** y autorizó la
implementación. Ya existe en `mobile/apps/clientes`:

- `app/pago/[orderId].tsx` (ruta con `CustomerGate`), montada desde C09 al crear
  el pedido.
- `components/payment-screen.tsx` (composición aprobada, 9 estados).
- `lib/payment-api.ts` (valida estados, `attempt_id`, fechas y dominio sandbox),
  `lib/payment-flow.ts` (single-flight; incierto/bloqueado sin reintento),
  `lib/use-payment.ts` (AppState y clave de idempotencia).
- `marketplacePaymentApi` en `@velzia/api-client`.

Evidencia: `node tests/mobile/go_payment.cjs` aprobado y
`npm run typecheck -w @velzia/clientes` sin errores. Captura real de la pantalla
compilada en Expo web: `docs/05-MARKETPLACE/propuesta-go-c10/capturas/implementacion/`.

**Límite:** con `MP_CONNECT_REQUESTS_ENABLED=false` y sin Client Secret, el
endpoint responde 503 `MP_CONNECT_UNAVAILABLE`; el pago sandbox de extremo a
extremo desde GO sigue pendiente de las credenciales del propietario. No se
afirma ningún cobro real.

Hub sí tiene M09 montado y probado (conecta, consulta, desconecta).

## Conexión OAuth real y primer checkout sandbox (10 dic 2026)

La URL fija de desarrollo dejó de ser un túnel efímero: túnel nombrado de
Cloudflare `velzia-dev` → `https://mp-dev.velzia.shop` apuntando a
`http://127.0.0.1:5000`. `velzia.shop` y `www` quedaron intactos (DNS-only).

### Conexión del vendedor

- OAuth completado contra la app nueva «Velzia Marketplace» (`2296584174259502`).
- Comercio de prueba `mp-test-store` (id 22) conectado; vendedor `2584907869`.
- Scopes reales de MP incluyen `urn:mp:online:*`; no caben en la columna
  `mp_credentials.scopes` (300 caracteres), por eso se persiste solo el conjunto
  reconocido (`persisted_scopes()`).
- `check_mp_connect` → `configuration_complete: true`,
  `ready_for_sandbox_payments: true`.

### Bugs corregidos con el sandbox real

- MP devuelve `token_type: "Bearer"` y **omite** `live_mode`; el token de prueba
  llega con prefijo `TEST-`. La validación exigía `live_mode` y rechazaba la
  respuesta legítima.
- La vigencia de la preferencia se comparaba a microsegundos contra una respuesta
  en milisegundos: se añadió tolerancia de 1 s en `_receipt`.

### Preferencia y checkout

- Pedido 24 (`$17.000`) tiene preferencia `ready`:
  `2584907869-1cb4dbf3-8da9-478f-b175-dfc330f1fbfa`.
- El checkout hospedado de MP llega a la pantalla de pago, **tokeniza la tarjeta
  correctamente** (`POST /v1/card_tokens` → 201, `live_mode: false`) y luego falla
  en su propia reautenticación: `POST /checkout/v1/api/reauth` → **401**, con el
  JWT de reautenticación marcado `sandbox: false` y challenge
  `EMAIL_VALIDATION`. MP muestra su página «Oh, no, algo anduvo mal».
  No se creó ningún pago ni llegó notificación. Es un fallo del comprador de
  prueba en el sandbox, no de nuestro backend.
- Salida: comprador de prueba nuevo. El comprador anterior quedó con la sesión
  marcada para reautenticación y el challenge no renderiza.

### Aclaración sobre el 405 del simulador de webhooks

El simulador del panel devolvió `405 Method Not Allowed` al probar una URL. No es
el endpoint de notificaciones: un `POST` real a
`/api/v1/marketplace/mp/payments/<binding_id>/notifications` responde **400**
(firma ausente/inválida), lo que confirma que el método sí está aceptado. La URL
probada en el simulador correspondía a una ruta solo-GET (la base o `/health`).

**Actualización 10 dic 2026:** la prueba con usuarios de prueba quedó **pausada y
documentada como pendiente** por decisión del propietario; ver
[MP-TEST-USUARIOS-PENDIENTE-2026-12-10.md](MP-TEST-USUARIOS-PENDIENTE-2026-12-10.md).
Se identificó la mezcla entre las dos formas de probar MP (token `TEST-` con
cuentas de prueba) y se aplicaron cambios no verificados contra el proveedor.

**Límite vigente:** el pago sandbox de extremo a extremo sigue sin completarse
hasta que un comprador de prueba logre pagar sin el `reauth` roto de MP. No se
afirma ningún cobro real ni se ha tocado producción.
