# Propuesta C10 — Pago y resultado en Velzia GO

**9 de diciembre de 2026 · Aprobada por el propietario e implementada en React Native.**

> **Registro de aprobación (9 dic 2026):** el propietario aprobó la composición C10 y
> ordenó usar el **CTA naranja** del diseño aprobado (`#F2460D`), no el botón oscuro
> del código previo de C09. La implementación vive en
> `mobile/apps/clientes/components/payment-screen.tsx`, la ruta
> `mobile/apps/clientes/app/pago/[orderId].tsx` y el flujo puro
> `mobile/apps/clientes/lib/payment-flow.ts`. C09 no cambió de color.

Esta carpeta conserva la maqueta de alta fidelidad usada para aprobar la
composición. Ya no es solo una propuesta: la pantalla real replica esta
composición y los estados descritos abajo.

## Alcance

Superficie **Velzia GO**, pantalla **C10** del
[MAPA-PANTALLAS](../MAPA-PANTALLAS.md): «Pago / resultado pendiente o
confirmado». Según el mapa (líneas 314–315):

- C09 confirma el pedido y ofrece «Pago futuro → C10».
- C10 muestra **solo su total y estado propio**.
- Confirmado → C11; pendiente/incierto → consultar estado; fallo → C09 sin
  afirmar cobro.

C09 (`mobile/apps/clientes/app/carrito.tsx`) confirmaba el pedido y lo dejaba
`pending`, pero no solicitaba preferencia ni abría Mercado Pago. Ahora navega a
C10 con el id real del pedido.

![Presentación completa](capturas/propuesta-c10.png)

## Implementación conectada

| Pieza | Archivo | Responsabilidad |
|---|---|---|
| Transporte | `mobile/packages/api-client/src/index.ts` | `marketplacePaymentApi.begin/status` con `Idempotency-Key`. |
| Contrato | `mobile/apps/clientes/lib/payment-api.ts` | Valida estados, `attempt_id`, fechas y que el checkout sea HTTPS de `sandbox.mercadopago.*` con el `pref_id` correcto. |
| Flujo | `mobile/apps/clientes/lib/payment-flow.ts` | Single-flight, `opening → pending`, sin reintento automático en incierto/bloqueado, reintento solo tras fallo declarado. |
| Hook | `mobile/apps/clientes/lib/use-payment.ts` | Pedido real, AppState al volver del navegador y clave de idempotencia con `expo-crypto`. |
| Pantalla | `mobile/apps/clientes/components/payment-screen.tsx` | Composición aprobada, 9 estados, CTA naranja. |
| Ruta | `mobile/apps/clientes/app/pago/[orderId].tsx` | `CustomerGate` + C10. |

**Desvío funcional justificado:** C09 vacía el carrito al crear el pedido, así que
«fallo → C09» dejaría al usuario en un carrito vacío. C10 reintenta **en la misma
pantalla** con una clave de idempotencia nueva solo cuando el servidor declara
`failed`; su copy ya no promete volver a la confirmación. `uncertain` y `blocked`
siguen sin reintentar nunca.

## Fuentes de la identidad conservada

| Fuente | Qué se tomó |
|---|---|
| `mobile/apps/clientes/lib/colors.ts` | Lienzo `#FAF9F6`, ink `#20201E`, borde `#E1E0DA`, naranja `#F2460D`, superficies de éxito/error/aviso. |
| `mobile/apps/clientes/components/cart-ui.tsx` | Radios (16–18), tarjetas blancas con sombra suave, tipografía 15,5/17/20, CTA de 54 px con radio 27. |
| `mobile/apps/clientes/components/home-header.tsx` | Encabezado con ubicación/regreso y carrito; aquí se reduce a regreso + candado por ser flujo de pago. |
| `mobile/apps/clientes/components/discovery-ui.tsx` | Plus Jakarta Sans regular/negrita y jerarquía de títulos 30/36. |
| `docs/05-MARKETPLACE/referencias/carrito-premium-aprobada-2026-11-12.png` | Composición visual aprobada del C09: naranja de acción, total grande, tarjetas. |
| `docs/05-MARKETPLACE/DISENO-UX.md` | Regla de estados alternativos: normal, carga, vacío/terminal, error e incierto. |

## Qué se observó y qué se propone

**Observado (no se cambia):** el pedido se crea `pending`; el cobro real vive en
Mercado Pago (Checkout Pro) y el estado se confirma desde el servidor. GO no
debe capturar datos de tarjeta ni deducir un pago porque el navegador se abrió.

**Propuesto:**

1. Encabezado de flujo: regreso, número de pedido real y candado «Seguro».
2. Marca de estado (icono + color) y título con la acción del momento.
3. Tarjeta de pedido con comercio, número y **total**, con rótulo honesto:
   «Total a pagar», «Total pagado» o «Total del pedido».
4. Aviso contextual solo cuando aporta (no repetir el pago, pedido sin pagar,
   pedido no disponible).
5. CTA principal naranja y salida secundaria; **sin navegación inferior** para
   no abandonar el cobro a medias.
6. Pago delegado a Mercado Pago con texto explícito de que allí se elige el
   medio de pago. No se enumeran tarjetas, bancos ni saldos.

## Estados cubiertos

| Estado | Título | CTA | Regla |
|---|---|---|---|
| Por pagar | Paga tu pedido. | Pagar con Mercado Pago | Abre el checkout externo. |
| Abriendo | Abriendo Mercado Pago… | Deshabilitado | No afirma que el pago se inició. |
| Pendiente | Tu pago está en revisión. | Consultar estado | Prohíbe repetir el pago. |
| Confirmado | Pago confirmado. | Ver mi pedido (C11) | Solo tras confirmación del servidor. |
| No completado | El pago no se completó. | Intentar de nuevo | Afirma que no hubo cobro; reintenta en C10 solo si el servidor lo declara `failed`. |
| Incierto | No pudimos confirmar tu pago. | Consultar estado | Nunca reintenta a ciegas. |
| No disponible | Este pedido ya no está disponible. | Volver al carrito | Terminal; sin cobro asociado. |

| Por pagar | Pendiente | Confirmado |
|---|---|---|
| ![Por pagar](capturas/ready.png) | ![Pendiente](capturas/pending.png) | ![Confirmado](capturas/confirmed.png) |

| Fallo | Incierto | No disponible |
|---|---|---|
| ![Fallo](capturas/failure.png) | ![Incierto](capturas/uncertain.png) | ![No disponible](capturas/unavailable.png) |

## Exclusiones deliberadas

- No se muestran marcas de tarjeta, cuotas, bancos, saldo Velzia ni cupones.
- No se inventan medios de pago: se verifican con el proveedor.
- No se afirma un cobro, una aprobación ni un plazo.
- No se incluye navegación inferior ni promociones.
- Los datos (`#VZ-1042`, Demo Burger, `$40.700`) son **de muestra**.

## Medidas y accesibilidad

- Anchos revisados: **360, 390 y 448 px**, además de la presentación a 1100 px.
- CTA 54 px, secundario 48 px, regreso 44 × 44 px; todos los objetivos ≥ 44 px.
- Contraste: ink sobre lienzo, blanco sobre naranja `#F2460D`, texto de aviso
  sobre su superficie tonal.
- `aria-live="polite"` en avisos y mensajes de simulación; foco visible con
  contorno de 3 px.
- Animación de carga desactivada con `prefers-reduced-motion`.
- El estado nunca depende solo del color: icono + rótulo textual.

## Capturas de la implementación real

![Los nueve estados implementados](capturas/implementacion/c10-implementacion.png)

Estas capturas **no** son la maqueta: se obtuvieron de la pantalla React Native
compilada por Expo web, con identidad y API sintéticas (sin backend, sin cuentas
ni cobros). El arnés está en `tests/browser/go_payment_c10.cjs`; usa un alias
temporal de Metro para la identidad de QA, retirado al terminar. Resultado: **9
estados capturados, 0 errores de página**.

![Flujo por pagar → abriendo → pendiente → confirmado](capturas/implementacion/c10-flujo-implementacion.png)

## Evidencia ejecutada

```bash
node docs/05-MARKETPLACE/propuesta-go-c10/verificar.cjs
```

Resultado: **151 comprobaciones aprobadas**, 0 errores de página y 0 peticiones
externas. Valida estados, desborde horizontal, objetivos táctiles, avisos
preventivos, cambio de ancho y el recorrido por pagar → abriendo y fallo →
reintento. Capturas en [`capturas/`](capturas):

```bash
node tests/mobile/go_payment.cjs
npm run typecheck -w @velzia/clientes
```

Transporte JWT, validación del checkout sandbox, single-flight, estados
inciertos sin reintento y reintento tras fallo: aprobados. Typecheck de
`@velzia/clientes`: sin errores. El flujo no presiona ningún cobro real.

- `ready.png`, `opening.png`, `pending.png`, `confirmed.png`, `failure.png`,
  `uncertain.png`, `unavailable.png` (390 px)
- `propuesta-c10.png` (presentación completa)
- `responsive-360.png`

## Decisión de color resuelta

La captura aprobada del C09 usa **CTA naranja**, mientras `cart-ui.tsx` pinta el
suyo con `colors.action` (`#292927`). El propietario aprobó C10 con el **naranja**
(`#F2460D`). C10 lo aplica; C09 no se modificó para evitar un cambio de diseño no
solicitado.

## Siguiente paso y límite actual

1. ~~Implementar C10 conservando esta composición.~~ Hecho.
2. ~~Añadir la llamada a `payment-preference` y abrir el `checkout_url`.~~ Hecho
   con `expo-web-browser` y validación estricta del host sandbox.
3. Estados simulados: cubiertos por `tests/mobile/go_payment.cjs`
   (transporte JWT, validación, single-flight, incierto sin reintento y reintento
   tras fallo). `npm run typecheck -w @velzia/clientes` pasa.
4. **Pendiente real:** el OAuth Connect sigue bloqueado porque falta
   `MP_CONNECT_CLIENT_SECRET` en el entorno local y `MP_CONNECT_REQUESTS_ENABLED`
   no está activo. Sin esas credenciales, el backend responde 503
   `MP_CONNECT_UNAVAILABLE` y no es posible ejercer un pago sandbox de extremo a
   extremo desde GO. No se afirma un cobro real.

**Estado:** composición y CTA aprobados; implementación técnica conectada al
contrato existente. Existe captura real de la pantalla compilada en Expo web
(`capturas/implementacion/`). La comprobación en dispositivo o emulador nativo y
el pago sandbox de extremo a extremo siguen pendientes de credenciales y build.
