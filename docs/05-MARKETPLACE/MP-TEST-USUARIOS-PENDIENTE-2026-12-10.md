# Mercado Pago: prueba de pago con usuarios de prueba — PENDIENTE

10 de diciembre de 2026. Continuación de
[MP-INTEGRACION-SANDBOX-2026-12-09.md](MP-INTEGRACION-SANDBOX-2026-12-09.md).
Los tickets VLZ-58/59/61 **siguen In Progress** y su AC de sandbox externo **no
está cumplido**.

**Decisión de Daniel (10 dic 2026):** la verificación de pago de punta a punta con
usuarios de prueba **se detiene y queda registrada como pendiente**. No se
consumen más ciclos de tiempo ni recursos en repetirla hasta nueva instrucción.
No se hacen commits, push ni cambios en producción.

## Qué se comprobó (solo lectura)

Diagnóstico sin ejecutar pruebas de pago y sin crear preferencias.

| Comprobación | Resultado |
|---|---|
| `items` no vacío y `unit_price` entero positivo | ✅ 12000 y 5000 |
| `currency_id` coherente con el país de la cuenta | ✅ `COP`; vendedor `site_id: MCO` |
| `back_urls` con formato válido | ✅ tres HTTPS estáticas |
| Token del vendedor | `TEST-`, `users/me` → 200, `TESTUSER1819612768`, etiqueta `test_user` |
| Coherencia de integración | `collector_id 2584907869` = vendedor; `client_id 2296584174259502` |
| POST `/checkout/preferences` | ✅ **201**, preferencia `2584907869-1cb4dbf3-…` guardada `ready` |
| GET de la preferencia (10 dic 18:55 UTC) | ✅ 200, `marketplace_fee` 6200, `init_point` y `sandbox_init_point` válidos |
| Token de la aplicación | `APP_USR-` (**producción**) |

**Conclusión del diagnóstico:** el backend y la API de Mercado Pago funcionaron.
La pantalla «Oh, no, algo anduvo mal» aparece dentro del checkout hospedado,
después de crear la preferencia, y no devuelve código ni cuerpo que el backend
pueda capturar. Coincide con el `reauth` 401 ya documentado el 9 de diciembre.

## Causa identificada: mezcla de las dos formas de probar MP

| Forma | Credenciales | Cuentas | Enlace que se abre |
|---|---|---|---|
| Legada | token `TEST-` | cuentas reales | `sandbox_init_point` |
| Actual | credenciales de producción | usuarios de prueba | `init_point` |

El sistema mezclaba ambas: cuentas de prueba (forma actual) con token `TEST-`
(`test_token: True`) y `sandbox_init_point` (forma legada). Esa combinación
explica el fallo del checkout. **No está verificado en el proveedor real** que
sea la única causa.

## Cambios aplicados y no verificados contra MP

| Archivo | Cambio |
|---|---|
| `app/services/marketplace_mp_client.py` | Se quitó `test_token: True`; se aceptan tokens `APP_USR-`; **nueva guarda**: `exchange()` consulta `users/me` y rechaza la conexión si el vendedor no tiene `test_user` o su id no coincide con el grant. Esa guarda es lo que mantiene el dinero ficticio ahora que no se usa `test_token`. |
| `app/services/marketplace_mp_preference_client.py` | Abre `init_point`, sin recaer en `sandbox_init_point`; admite `www.mercadopago.com.co`; deja de rechazar `live_mode: true` (MP puede marcarlo con usuarios de prueba). |
| `mobile/apps/clientes/lib/payment-api.ts` | GO acepta los mismos hosts que el backend. |
| Pruebas | `tests/test_marketplace_mp_oauth_client.py`, `tests/test_marketplace_mp_preferences.py` y los dobles de `tests_postgresql/` actualizados; casos negativos nuevos (sin `test_user`, otra cuenta, 401, timeout, dominio falso, otro país, `sandbox_init_point` como único enlace). |

## Evidencia ejecutada

- 18 pruebas nuevas fallaron **antes** del cambio por el motivo esperado.
- 103 pruebas focalizadas aprobadas (OAuth, preferencias, revocación y worker).
- `py_compile`, `ruff` y `tsc --noEmit` de `@velzia/clientes`: sin errores.
- ⚠️ **Pruebas de PostgreSQL NO ejecutadas:** el runner oficial exige Docker
  Desktop para crear la base desechable y el daemon estaba apagado. Archivos
  pendientes: `test_mp_preferences`, `test_mp_recovery`,
  `test_mp_recovery_controls`, `test_mp_revocation_worker`,
  `test_mp_payment_provenance`, `test_mp_connect`, `test_mp_preference_http`.
- ⚠️ Ningún cambio se ha probado contra Mercado Pago real.

## Lo que queda pendiente (no ejecutado)

1. Reiniciar Flask con el código nuevo.
2. Reconectar el comercio `mp-test-store` para obtener el token `APP_USR-`
   (ahora guarda uno `TEST-` de la forma legada).
3. Crear un pedido nuevo (el pedido 24 conserva el enlace sandbox anterior).
4. Pagar en ventana privada con la compradora de prueba.
5. Si sigue fallando, revisar si la app `2296584174259502` pertenece a una cuenta
   real: pasaría a requerir una aplicación creada desde un usuario de prueba.

**No se continúa con estos pasos por decisión del propietario.** Retomarlos exige
instrucción explícita.

## Seguimiento en Linear

Publicado el 10 de diciembre de 2026:

- **[VLZ-112](https://linear.app/jhoan-rivera/issue/VLZ-112)** — «Verificación de
  pago sandbox con usuarios de prueba (pendiente)». Estado Todo, etiqueta
  `pendiente-de-validacion`, épico Fase 2 (VLZ-31), relacionada con VLZ-58/59/61.
- Comentario de estado añadido en **VLZ-58**, **VLZ-59** y **VLZ-61**: sus AC de
  sandbox externo siguen sin cumplirse y permanecen In Progress.

## Texto publicado en Linear

> **VLZ-112 — Verificación de pago sandbox con usuarios de prueba (pendiente)**
>
> Hallazgo: el checkout hospedado muestra «Oh, no, algo anduvo mal» después de
> crear la preferencia correctamente (POST 201). La API no falla. La causa
> identificada es la mezcla de las dos formas de probar MP: cuentas de prueba
> (forma actual) con token `TEST-` y `sandbox_init_point` (forma legada). No está
> verificado en el proveedor que sea la única causa.
>
> Cambios aplicados, sin validar contra MP: sin `test_token`, se aceptan tokens
> `APP_USR-` con guarda `users/me` → `test_user`, se abre `init_point` y se admite
> `www.mercadopago.com.co`. Pruebas unitarias: 103 aprobadas. PostgreSQL: no
> ejecutadas (Docker apagado). Nada verificado contra el proveedor real.
>
> Pausado por decisión del propietario; se retoma solo con instrucción explícita.
