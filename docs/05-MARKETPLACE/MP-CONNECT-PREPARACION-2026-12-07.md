# Mercado Pago Connect: preparación independiente de Truora

VLZ-58, 7 de diciembre de 2026. **En progreso, sin conexión real ni cobros.**
Se avanza el contrato servidor que pueden usar comercios ya aprobados; no se
elimina la dependencia funcional del alta Hub ni se aprueba ningún expediente.

## Implementado y probado

`app/services/marketplace_mp_client.py` incorpora:

- Generación aleatoria de verifier y challenge PKCE S256; URL de autorización
  con state opaco, sin secretos, PII ni verifier en sus parámetros.
- Intercambio authorization_code y renovación refresh_token, exclusivamente al
  endpoint OAuth oficial, por POST sin redirecciones ni reintentos automáticos.
- `test_token=true` en ambos grants; rechazo de respuestas con live_mode distinto
  de false. No inferir sandbox por el prefijo del access token.
- Validación de tipo bearer, ID del vendedor, expiración recibida, tokens completos
  y permisos write/offline_access. Renovación ligada al vendedor esperado, con
  devolución de access y refresh nuevos para su posterior persistencia conjunta.
- Tiempo de espera acotado; errores de red, JSON, redirección y servidor se marcan
  inciertos. Los códigos y tokens no se reproducen en mensajes ni repr del resultado.
  No reenviar un grant incierto suponiendo que Mercado Pago no lo procesó.

Configuración separada de los cobros SaaS, sin reutilizar `MP_ACCESS_TOKEN`:
`MP_CONNECT_CLIENT_ID`, `MP_CONNECT_CLIENT_SECRET`, `MP_CONNECT_REDIRECT_URI` y
`MP_CONNECT_REQUESTS_ENABLED=false`. La suite de pruebas descarta credenciales
heredadas y mantiene la red deshabilitada por defecto. No se editó `.env` ni se
creó aplicación/cuenta del proveedor.

La URL de retorno debe ser estática, sin query/fragment/credenciales. Se permite
HTTP únicamente en loopback para desarrollo; su aceptación/registro en Mercado
Pago debe comprobarse, no se presume. Para pruebas externas usar HTTPS registrado.

## Límites que no deben confundirse con los AC cumplidos

El adaptador no es todavía el flujo OAuth completo ni una cuenta conectada:

1. Falta persistir intentos de un solo uso y su asociación con actor/comercio,
   vencimiento y verifier cifrado. El state recibido debe comprobarse antes de
   intercambiar códigos; generar uno no demuestra protección CSRF completa.
2. Falta el arranque/callback con vínculo seguro al navegador iniciador y sin
   retorno arbitrario controlado por el cliente. No pasar JWT de Hub en URLs.
   Usar un handoff de un solo uso hacia el navegador, cookie HttpOnly/SameSite
   adecuada al retorno y state/nonce ligados al intento. No registrar el código
   temporal, el verifier ni tokens en logs, query strings de retorno a Hub o Sentry.
3. Falta almacenamiento cifrado e historial de credenciales, renovación atómica,
   exclusión entre workers y recuperación de resultados inciertos. Conservar el
   contexto de pagos anteriores al desconectar; bloquear credenciales para cobros
   nuevos. No borrar evidencia ni reescribir pedidos existentes.
4. Faltan endpoints por propietario activo, estado público sin llaves y conexión
   visual de Hub conforme a su diseño aprobado; GO permanece intacto.
5. Falta configurar una aplicación MP autorizada y usuarios de ensayo de Colombia,
   completar consentimiento OAuth sandbox y comprobar desconexión/renovación reales.
   No se han usado las credenciales SaaS ni realizado llamadas autenticadas.
6. El cobro `marketplace_fee` y su snapshot se implementan en VLZ-61; los webhooks y
   libro mayor en VLZ-59. Este cliente no permite vender ni mueve dinero.

Hasta completar lo anterior y los AC de sandbox, **no marcar VLZ-58 Done**.
No se tocó producción ni se incorporaron dependencias nuevas.

## Evidencia y fuentes

Primero falló la colección por adaptador inexistente:
`.pytest_cache/mp-connect-client-red.log`. Después **31 pruebas específicas**
aprobadas: PKCE, asociación del vendedor, rotación, red deshabilitada, aislamiento
del SaaS y entorno de tests, grants incompletos/de producción rechazados, causas
HTTP/timeout/JSON y ausencia de reintentos o filtraciones. Ruff/sintaxis correctos.
Suite general ampliada: **1632 aprobadas**, 386,26s, evidencia
`.pytest_cache/mp-connect-client-full.log`. Las tres tentativas de red y seis
conexiones inseguras bloqueadas corresponden a las pruebas negativas de aislamiento;
no hubo llamadas reales a Mercado Pago. No corresponde cerrar los AC de sandbox.

Fuentes oficiales revisadas el 7 de diciembre:
[creación OAuth y PKCE](https://www.mercadopago.com.co/developers/es/docs/security/oauth/creation),
[renovación](https://www.mercadopago.com.co/developers/es/docs/security/oauth/renewal),
[referencia del endpoint](https://www.mercadopago.com.co/developers/en/reference/authentication/oauth/_oauth_token/post),
[cuentas de prueba](https://www.mercadopago.com.co/developers/en/docs/your-integrations/test/accounts).
Las capacidades documentadas no equivalen a validación de nuestra cuenta/aplicación.

El arranque central `app/__init__.py` tiene510 líneas y no se modificó. Se propone
separar su registro de blueprints cuando corresponda; cualquier cambio allí requiere
la confirmación que exige AGENTS.md. La API marketplace ya permite blueprints hijos,
así que no convertir esa deuda en un bloqueo artificial del trabajo independiente.
