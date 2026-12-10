# Relevo del marketplace y punto de reanudación

Corte original: 4 de diciembre de 2026. **Daniel reanudó el desarrollo el 7 de
diciembre de 2026.** Última actualización de este relevo: **9 de diciembre de 2026**.
Conservar este contexto y revalidar código/Linear antes de actuar.

## Último avance: M09 nativa y trazabilidad financiera (9 de diciembre)

**Aprobación visual M09 ya registrada.** Daniel: «Apruebo esas vistas». Cubre M09,
sus estados y la confirmación de desconexión de
`propuesta-hub-mp/capturas/propuesta-m09.png`, autorizando implementarlas en Hub
con la identidad y composición presentadas. Está anotado en
`propuesta-hub-mp/README.md`; **no volver a pedir esa aprobación** ni tratarla como
pendiente aunque otro documento antiguo diga lo contrario. La aprobación **no**
acredita conexión real con MP ni cierra VLZ-58.

**M09 nativa validada visualmente en web (9 de diciembre).** Archivos nuevos:
`mobile/apps/comercios/components/hub-mp.tsx`,
`hub-mp-icons.tsx`, `lib/use-hub-mp.ts`, `lib/hub-mp-api.ts`,
`lib/hub-mp-flow.ts`. Entrada desde el estado de un comercio aprobado mediante
`components/application-status.tsx` y `components/hub-onboarding.tsx`. Incluye
navegador externo, consulta al volver vía AppState/foco, confirmación de
desconexión, estados alternativos y descarte de respuestas tras desmontar o
cambiar de sesión. `npm run typecheck --workspace @velzia/comercios` **aprobado**
el 9 de diciembre (tsc sin salida) tras corregir la firma del navegador inyectable
en `use-hub-mp.ts`; `node tests/mobile/hub_mp.cjs` **aprobado** de nuevo tras el
ajuste de iconos.

**Harness de QA aislado operativo.** `scripts/testing/prepare_hub_mp_qa.cjs`
genera `mobile/.pytest_cache/hub-mp-qa` (no toca configuraciones de producto),
monta el componente real dentro de `OperationsShell product="hub"` con API y
navegador simulados y se exporta a web offline con `expo export -p web`.
Runner `tests/browser/hub_mp_m09.cjs`: **23 comprobaciones, 0 fallos, 9 capturas,
0 solicitudes a proveedores** (`{"checks":23,"failed":0,"screenshots":9,
"provider_requests":0}`). Las capturas y la app sintética se borraron tras la
aprobación (D. pidió no dejar artefactos en disco); se regeneran con
`node scripts/testing/prepare_hub_mp_qa.cjs` y el export web antes del runner.
Comparado con las capturas aprobadas: estructura, copy, tipografía, tarjeta,
botón lima y paleta `#526b2b` coinciden. Corrección aplicada: el modal de
desconexión usaba `link` en vez de `link_off`; se añadió el icono nativo `unlink`
en `hub-mp-icons.tsx`. La nota «Simulación de diseño» del prototipo no va al
producto y se mantiene ausente. Detalle en `propuesta-hub-mp/README.md`.
**Falta:** validación en emulador/dispositivo Android (áreas seguras y lector de
pantalla) y la conexión real a MP, que sigue sin sandbox configurado. No hay
emulador ni Metro arrancados para M09. AVD disponible `Pixel_10_Pro_XL`; SDK en
`C:\Users\danie\AppData\Local\Android\Sdk`. Chromium y playwright-core ya están
en caché: no instalar dependencias por inercia.

**Trazabilidad financiera corregida con defecto reproducido.** Con varias
preferencias candidatas, el webhook aceptaba el pago guardando
`provider_preference_id = NULL`. La corrección consulta los recursos oficiales
(pago, merchant order y preferencia), verifica el snapshot y guarda una prueba
inmutable; no levanta bloqueos del checkout ni autoriza un segundo cobro.
Archivos: `app/services/marketplace_payment_provenance.py`,
`app/models/mp_payment_proof.py`,
`migrations/versions/508bc2d3e4f5_mp_payment_proof.py`,
`tests_postgresql/test_mp_payment_provenance.py`; también cambiaron el receptor
de notificaciones, el procesador de pagos y la lectura compartida de preferencias.
Validación: **103 pruebas PostgreSQL aprobadas** (32 s, sin fallos, errores ni
omisiones) y **39 locales** de validación de pagos y cadena de migraciones.
JUnit: `.pytest_cache/mp-provenance-final-postgresql/postgresql.xml`. Solo se
simuló Mercado Pago; PostgreSQL y las transacciones fueron reales.

**Migración `508bc2d3e4f5` aplicada en local (9 de diciembre).** El preflight
daba `4f7ab1c2d3e4 → 508bc2d3e4f5, applied false`; tras revisar la evidencia se
aplicó con el helper: revisión alcanzada, tabla `mp_payment_preference_proofs`
creada y **vacía**, datos anteriores sin cambios (digests iguales), respaldo
legible de 269.697 bytes y cero solicitudes a proveedores. Recibo
`.pytest_cache/mp-payment-proof-local-migration.json`; respaldo
`.pytest_cache/before-mp-payment-proof-20261209T153903Z.dump`. Reejecutar el
`--plan payment-proof` responde `already_applied: true`: **no volver a aplicarla**.
La base local queda en `508bc2d3e4f5`. No repetir la validación PostgreSQL del
lote por inercia: 103 aprobadas siguen vigentes y no cambió código desde entonces.

**Sandbox MP sigue sin configurar.** Faltan `MP_CONNECT_CLIENT_ID`,
`MP_CONNECT_CLIENT_SECRET`, `MP_CONNECT_REDIRECT_URI` y
`MP_CONNECT_ENCRYPTION_KEY` (solo nombres; nunca valores). No pedir secretos por
el chat. Diagnóstico sin red:
`python -m scripts.marketplace.check_mp_connect --hub-api-url https://URL-de-pruebas`.
Flags de MP y del worker permanecen apagados hasta preparar y autorizar la prueba
externa. No usar producción como callback ni declarar sandbox validado con
fixtures. Guía: [contratos Hub](MP-HUB-CONTRATOS-2026-12-09.md).

## Avance anterior: contratos Hub y propuesta M09 (9 de diciembre)

Daniel confirmó que usará **una aplicación MP existente**; no crear otra ni
reutilizar el token/webhook del SaaS por suposición. El diagnóstico local sigue
informando ausencia de Client ID/Secret, redirect y clave de cifrado. La URL
pública de Hub y el callback deben corresponder al mismo entorno de pruebas,
nunca producción.

Cliente tipado y controlador OAuth de Hub sin montarlos en una vista: JWT propio,
validación del handoff, consulta al volver, single-flight, cancelación por cambio
de sesión y errores sin datos sensibles; esquemas OpenAPI con errores de
autorización conservados. **16 tests backend**, **11 de diagnóstico**, pruebas
Node del cliente/controlador y typecheck de Hub aprobados.

La [propuesta M09](propuesta-hub-mp/README.md) queda **aprobada** (ver arriba);
sus 110 comprobaciones de navegador y las capturas de `propuesta-hub-mp/capturas/`
siguen siendo del prototipo web, no de Expo ni de una cuenta MP real. No se
cierra VLZ-58/61/59 por ella.

## Avance anterior: drenaje de revocaciones (9 de diciembre)

Objetivo continuo reactivado por Daniel: seguir dependencias de P-VLZ-7 y
validar todos los AC antes de Done. **Nuevos cambios solo locales, sin commit,
push ni producción autorizados.** HEAD sigue siendo `ca4985d`.

Implementado drenaje opt-in en el scheduler existente: lote acotado, lease
persistido, SKIP LOCKED, espera creciente, aislamiento de errores y GET antes
de repetir un cierre incierto. No repite POST ni limpia contradicciones.
Flags MP y worker siguen apagados. Nueva migración `4f7ab1c2d3e4`, aplicada
solo en local con respaldo legible de 269.135 bytes y datos anteriores intactos;
replay sin operaciones. Detalles, evidencia y límites:
[drenaje](MP-DRENAJE-REVOCACIONES-2026-12-09.md).

Validación focalizada: 70 locales iniciales y 16 casos finales del worker;
22 PostGIS iniciales (incluidas 16 regresiones) y 11 casos finales del worker.
Las ampliaciones se solapan: no sumar como casos distintos. GO sin cambios.
VLZ-58/61/59 siguen In Progress: faltan sandbox externo, resolución operativa
e integración con las superficies aprobadas. No ampliar a suite general.

## Avance anterior: revocación al desconectar (7 de diciembre)

Daniel autorizó expresamente subir los cambios pendientes de este chat después
de pedir inicialmente conservarlos locales. El lote incluye la continuación de
Connect, comisiones, pagos, creación/recuperación y revocación de preferencias;
solo la rama de trabajo, sin main ni producción. Verificar el resultado del push
al retomar, sin suponer autorización para cambios posteriores a este envío.

La desconexión persiste solicitudes de cierre antes de la red, bloquea reutilizar
enlaces incluso tras reconectar, conserva credenciales históricas y verifica
GET → PUT de vigencia → GET antes de confirmar cada cierre. Respuestas del POST
o recuperaciones tardías también procesan la solicitud existente. Trabajo
acotado por petición; el resto sigue en cola con endpoints de consulta y
reintento para dueño/operador. Sin drenaje autónomo instalado ni sandbox externo
validado. Las contradicciones no se resuelven automáticamente. Detalle y límites:
[revocación](MP-REVOCACION-PREFERENCIAS-2026-12-07.md).

**Head de código y base local: `3e69a0b1c2d3`**, posterior a `2d58f9a0b1c2`.
Aplicado solo en local con respaldo legible de 260.465 bytes, dos tablas nuevas
vacías y datos anteriores sin cambios. Recibo privado:
`.pytest_cache/mp-revocation-local-migration.json`. Sin proveedores/scheduler.
**70 PostGIS aprobadas** (23,89 s) y **59 focalizadas locales** (3,50 s);
JUnit `.pytest_cache/mp-revocation-final-postgresql/postgresql.xml`.
No repetir generales por este avance ni contar como aprobadas las corridas
previas fallidas. GO sin cambios visuales; nuevas vistas requieren aprobación.
VLZ-58/61/59 siguen In Progress. Flags MP apagados; sin gastos ni consultas moto.

## Estado que hay que preservar

- Rama `codex/velzia-hub-control-alta-20261204`; **último push confirmado
  `ca4985d`** («persist MP checkout and revoke disconnected preferences»), ya
  verificado en `origin` y autorizado en su momento. Todo lo posterior a ese
  envío —drenaje de revocaciones, prueba inmutable de trazabilidad y M09 nativa—
  está **solo en local, sin commit ni push**. No asumir que el trabajo posterior
  quedó respaldado ni publicarlo sin autorización nueva. Sin merge a main ni producción.
- GO conserva sus pantallas/diseño. Hub, Control y Rider usan grafito, blanco frío
  y lima aprobados. Conservar tarjetas de Control con Aprobar/Rechazar dentro.
- Aclaración explícita de Daniel del 7 de diciembre: **GO no está pausado ni
  fuera del alcance**. Continuar lógica, integraciones y desarrollo según
  dependencias. Toda vista nueva de GO debe mostrarse y aprobarse antes de
  implementarla; conservar el diseño vigente. «Dejar GO como está» protegía
  su diseño, no prohibía desarrollar sus funcionalidades.
- Autorizado el commit/push del lote pendiente del 7 de diciembre; trabajo posterior
  requiere su propia autorización. Producción no autorizada. Un push a `main` despliega.
- Las **50 consultas de moto autorizadas ya se consumieron**. No ejecutar otra vez
  `run_moto_study --approved-up-to-50`, aunque se limpie caché o cambie el mes.
  Conservar `.pytest_cache/riosucio-moto-authorized-20261204.jsonl` y el
  [recibo del estudio](datos/estudio-riosucio/resultado-estudio.json).

## Decisiones aprobadas

Alta Hub sin suscripción SaaS obligatoria, sin copia de RUT ni certificado bancario;
una autenticación Clerk y aceptación explícita desde sesión, sin segundo OTP.
Conservar evidencia/sello/usuario/UTC/dispositivo/versión del acuerdo. La API OTP
histórica conserva compatibilidad. Los pagos del comercio corresponden a Mercado Pago.

Verificación automática favorable y operador solo para excepciones. Fotos borrosas,
pendientes o caídas del proveedor no deben convertirse en revisión manual universal.
Truora solo está autorizado para preparación sin contratación/cargos; no instalar
su SDK ni iniciar verificaciones reales. DocumentPicker y Sharing sí fueron autorizados.

Mandatos completos: [alta mínima](ALTA-HUB-MVP-2026-12-04.md),
[tema](propuesta-grafito-lima/README.md), [tarjetas](propuesta-control-excepciones-tarjetas/README.md),
[tarifas](TARIFAS-V1.md), [Truora pendiente](TRUORA-REQUISITOS-COSTES-2026-12-04.md).

## Punto exacto del trabajo

> **Sección histórica.** El head de código y la base local vigentes están en la
> primera sección (push `ca4985d`, base local `508bc2d3e4f5`). Los heads citados
> aquí describen cortes anteriores.

**VLZ-77 sigue In Progress.** Dependencias VLZ-48/46/37 cumplidas. Implementados:
preparación de tarifas/comisiones en BD, versiones inmutables, publicación con actor
y referencia, aviso de 15 días para sustituciones, vigencia programada, lectura por
zona y designación explícita para comercios sin zona. Los pedidos confirmados
conservan importes/versión; cotizaciones antiguas se vuelven a solicitar.

Migraciones del corte del piloto: `cd92f3a4b5c6` y `de03a4b5c6d7`.
Probadas en PostGIS efímero y aplicadas solo en local el 7 de diciembre.
Después se aplicó Connect `ef14b5c6d7e8` en local. El head del código y de la
base local es ahora `2d58f9a0b1c2` (recuperación de preferencias), después de
`1c47e8f9a0b1` (creación persistida), `0b36d7e8f9a0` (vínculo de checkout)
y `fa25c6d7e8f9` (libro de pagos). Las tres primeras migraciones de pagos se
aplicaron en un lote de cinco tablas y recuperación en otro de dos tablas,
siempre **solo en local**, con respaldos legibles y datos anteriores sin cambios.
Todas las tablas nuevas quedaron vacías y el replay no repite operaciones.
Recibos `.pytest_cache/mp-preferences-local-migration.json` y
`.pytest_cache/mp-recovery-local-migration.json` (último respaldo: 250.256 bytes).
Sin producción ni solicitudes reales a MP. Comprobar estado al retomar.
El lector nuevo necesita las tablas nuevas: verificar la BD local antes de atribuir
errores de tarifa a Google. No usar el viejo script `apply_control_local.py` para este head.

Daniel aprobó el contorno como base v0. Se cargó la nueva versión
`datos/riosucio-piloto-v1-zona-v0.json`: configuración local 1, zona 3 INACTIVA,
dos tarifas y dos comisiones, cero publicaciones. Repetir no duplica datos.
`datos/riosucio-piloto-v1.json` se conserva sin sobrescribir. Los fixtures sintéticos
no sustituyen la geometría real aprobada. Pendiente contraste operativo de accesos
y autorización de publicación; no hay zona real publicada.

El estudio OSM conserva 321 tramos, 11 elementos de interés y 5.558 edificaciones.
Las 50 rutas Google de moto dieron 48 estimaciones ≤12 minutos, mínimo 137 s y
máximo 827 s, desde un origen. No equivalen a tiempos reales de entrega ni a una
isocrona continua. Estimación de lista US$0,75 antes de impuestos sin franquicia;
factura real no comprobada. [Fuentes y límites](datos/estudio-riosucio/README.md).

Anclas en investigación: Normal Superior (Calle 11 No. 7-03, sitio institucional)
y Los Fundadores (Carrera 5 No. 11-25, SINEB). Las intersecciones OSM sirven como
referencias aproximadas, no puertas verificadas. El sector comercial temporal en
Candelaria tiene referencia municipal reciente; confirmar vigencia y accesos.
El reclutamiento VLZ-75 refina la v0 con 3–5 actores; no introducir un ciclo exigiendo
esas entrevistas antes de preparar la primera v0.

## Validación y próximos frentes

**Política de pruebas corregida por Daniel:** probar únicamente la superficie
modificada y sus dependencias demostradas. Móvil no dispara web SaaS; Control y
backend Marketplace tampoco disparan toda la web por estar en `services/models`.
Ver `AGENTS.md` y [guía de selección](../02-GUIDES/GUIDE-TEST-SELECTION.md).
El runner PostGIS exige `--tests` con archivos/node IDs o `--all` explícito.
La ejecución `.pytest_cache/mp-recovery-full.log` fue **interrumpida** durante
esta corrección; no contarla como aprobada. Siguen siendo válidas las pruebas
específicas terminadas y el JUnit de 148 PostgreSQL de recuperación. No volver
a ejecutar la combinada por inercia ni por un merge sin impacto transversal.
La selección del lanzador quedó verificada con 18 pruebas de selector/limpieza y
un único caso PostGIS real solicitado (JUnit: 1, sin fallos/errores/omisiones);
evidencias `.pytest_cache/test-selection-green.log` y
`.pytest_cache/test-selection-postgresql/selection.json`/`postgresql.xml`.
El CI y producción no se modificaron.

Trabajo de recuperación en curso: implementadas consulta GET acotada, resolución
y auditoría inmutables, permisos dueño/operador y bloqueos por contradicciones,
sin repetir POST. **148 PostGIS aprobadas**, 72,73 s, antes de corregir la política;
`.pytest_cache/mp-recovery-final-postgresql/postgresql.xml`. Se completaron las
14 pruebas focalizadas pendientes del lector/permisos (4,38 s), Ruff y sintaxis;
`.pytest_cache/mp-recovery-reader-focused.log`. No se repitió la suite amplia.
La base local quedó en `2d58f9a0b1c2` con respaldo y verificación de datos. La
recuperación conserva el claim original y no reenvía el POST. Siguiente frente:
revocar preferencias emitidas y resolver operativamente contradicciones, antes
del sandbox externo y la integración visual. La general interrumpida no bloquea
el trabajo ni debe volver a ejecutarse por inercia.
Detalle en [recuperación](MP-RECUPERACION-PREFERENCIAS-2026-12-07.md).

Respaldo autorizado del 7 de diciembre confirmado: commit `aba4a298f429d34aa4bd24bf317a502f30b1bc67`
en `origin/codex/velzia-hub-control-alta-20261204`, 53 archivos. HEAD/remoto coincidían
y el árbol estaba limpio al terminar el push. Gitleaks sin secretos; copias de BD,
`.env` y journal Google quedaron fuera. Sin merge a main ni producción.

Después de ese push comenzó VLZ-58 (In Progress): adaptador OAuth sandbox con PKCE,
renovación ligada al vendedor y protección de errores/secretos. 31 pruebas específicas
aprobadas; configuración separada/deshabilitada. Este trabajo posterior queda local,
sin autorización nueva de commit/push. Ver `MP-CONNECT-PREPARACION-2026-12-07.md` para
límites: falta persistencia segura, callbacks, endpoints, Hub y sandbox real. No saltar
la verificación de comercios ni cerrar VLZ-54/80/58 con resultados sintéticos.
Validación de esta preparación: **1632 pruebas generales aprobadas**, 386,26s,
`.pytest_cache/mp-connect-client-full.log`; Ruff/sintaxis/diff-check correctos.

Reanudación del 7 de diciembre: [propuesta de huella v0](datos/estudio-riosucio/PROPUESTA-HUELLA-V0.md)
derivada de OSM, 2,25 km², siete referencias dentro (dos colegios), **32 pruebas
PostGIS aprobadas** en el corte inicial. Daniel aprobó después la base v0 y autorizó
el resumen breve en VLZ-77: se publicó correctamente. La carga local y su replay se
comprobaron independientemente; ver `datos/carga-local-v0-2026-12-07.json`.
No publicar tarifas ni atribuir garantía universal de doce minutos a la huella.

Última ampliación del 7 de diciembre: 35 pruebas PostGIS aprobadas (11,92s),
incluido consumo público del contorno real y snapshot de pedido, exclusivamente
en contenedor desechable con actores/rutas sintéticos; 67 específicas locales.
Adaptador Truora ampliado con consulta facial y causas estructuradas, 19 pruebas
aprobadas. Sin clave Truora configurada ni llamadas habilitadas. Se consultó al
propietario cómo obtener cotización/entorno sin cobro: autorizó el contacto comercial.
El formulario rechazó correos personales. Tras autorización explícita del destinatario
y datos, se envió solicitud a support@truora.com; Gmail confirmó SENT (conversación
1a2511a67e505a44). Pendiente respuesta, sin contrato/gastos ni prueba gratuita confirmada.
Informe y solicitud exacta en `TRUORA-REQUISITOS-COSTES-2026-12-04.md`.
Suite general final del 7 de diciembre: **1601 aprobadas**, 288,79s, evidencia
`.pytest_cache/approved-pilot-truora-full.log`; GO sin diff, Ruff/sintaxis correctos.
Ambos resúmenes autorizados están en VLZ-77. La revisión automática rechazó
inicialmente el segundo (cifras35/1601 y carga); Daniel aprobó el texto exacto y
se publicó correctamente después. El ticket permanece In Progress.

Último código antes de la pausa: **1.575 tests generales y 31 PostgreSQL aprobados**.
Evidencia local: `.pytest_cache/pilot-publication-full.log` y
`.pytest_cache/pilot-publication-final-postgresql/postgresql.log`. Revisar vigencia
de esos resultados después de cambios; no interpretarlos como aprobación del mapa.

Reanudación tras el límite de uso: se completó la validación final del lote
VLZ-58 de persistencia/callback (migración `ef14b5c6d7e8`, head local aplicado y
tablas vacías). **1650 pruebas generales aprobadas** (185,80 s) y **48 pruebas
PostgreSQL/PostGIS aprobadas**, incluido `tests_postgresql/test_mp_connect.py` (14),
en contenedor desechable eliminado y sin llamadas reales al proveedor. Evidencia:
`.pytest_cache/mp-connect-persistence-postgresql/postgresql.log`. Sigue sin
autorización de commit/push para este avance; no tocar producción ni GO.
Las 50 consultas de moto siguen consumidas: no repetirlas.

VLZ-61 [2.3] avanzado el mismo 7 de diciembre, sin cerrar el ticket: al confirmar
se congela la comisión publicada (precedencia restaurante > categoría > global,
fallo cerrado ante ambigüedad), el `marketplace_fee` (comisión + domicilio cobrado)
y la bolsa de incentivos en el pedido; el ejemplo A de TARIFAS-V1 cuadra peso a
peso y subir la tarifa no altera pedidos anteriores. Se añadió el payload validado
de preferencia al comercio **sin crear preferencias reales ni pagos**: `payments`,
webhooks y ledger son VLZ-59 [2.4]. Validación: **1674 pruebas generales**
(175,26 s) y **49 PostgreSQL/PostGIS** en contenedor desechable, incluida la
nueva de comisión congelada; Ruff y sintaxis correctos. Evidencia:
`.pytest_cache/vlz61-full.log` y
`.pytest_cache/vlz61-commission-postgresql/postgresql.log`. Ver
[detalle](VLZ-61-COMISION-CONGELADA-2026-12-07.md).

VLZ-59 [2.4] pasó a In Progress: implementadas las tablas de pagos, eventos y
libro inmutable, el procesador transaccional interno para observaciones oficiales,
idempotencia/concurrencia, aprobación única por pedido y contraasientos de
reembolso total ya confirmado. Después se conectó el receptor HTTP firmado con
consulta GET del pago, credencial histórica desde vínculo inmutable y deduplicación
por observación oficial, probado con proveedor simulado. **No hay creación de
preferencias reales ni validación sandbox externa todavía**.
No invocar el procesador con el JSON del webhook o con retornos del comprador.
73 pruebas PostgreSQL/PostGIS aprobadas en contenedor desechable (16,24 s),
incluidos 24 casos nuevos de libro; 25 casos unitarios de firma/normalización.
Suite general del lote: **1700 aprobadas**, 190,75 s,
`.pytest_cache/vlz59-full.log`; Ruff sin nuevos avisos y sintaxis correcta.
Revisión posterior pedida por Daniel: detectado y corregido rechazo no controlado
de `status` malformado, con dos regresiones rojas antes de corregir. Pruebas
reforzadas con bloqueos simultáneos observados en PostgreSQL, causa SQL exacta
y cinco mutaciones en memoria detectadas por las aserciones de negocio.
Resultado actualizado: **1702 generales** (192,37 s) y **79 PostgreSQL/PostGIS**
(17,58 s), sin fallos ni omisiones en el JUnit de PostGIS. Evidencias
`.pytest_cache/vlz59-quality-full.log` y
`.pytest_cache/vlz59-quality-final-postgresql/postgresql.xml`.
Ampliación posterior de recepción HTTP: **1703 generales** (208,02 s) y
**99 PostgreSQL/PostGIS** (19,26 s), más 42 específicas de Connect/migraciones.
Avisos firmados consultan el recurso oficial con credencial histórica desde
`mp_payment_bindings`; el cuerpo no decide estado/pago/evento. Valida metadata
de checkout, vendedor, pedido, importe y sandbox; no duplica por reentregas.
Los vínculos son inmutables. No se preparan pagos nuevos de pedidos cancelados,
vencidos o clientes inactivos. Evidencia `.pytest_cache/vlz59-notifications-full.log`
y `.pytest_cache/vlz59-notifications-verified-postgresql/postgresql.xml`.
`MP_CONNECT_WEBHOOK_SECRET` separado y vacío; llamadas reales siguen apagadas.
Después se implementó el creador persistido de preferencias, sin llamadas reales:
POST/GET `/orders/{order_id}/payment-preference`, JWT de cliente activo dueño del
pedido, fee congelado y vínculo histórico; claim antes de red, un intento activo
por pedido, clave idempotente por cliente y ningún POST repetido tras resultado
incierto. Recibo verificado y enlace solo sandbox. La notificación verificada
conserva preferencia → pago → asientos; crear enlace no marca pagado.
**1728 generales** (203,89 s), **124 PostgreSQL/PostGIS** (24,58 s), 54 específicas,
Ruff/sintaxis correctos; `.pytest_cache/mp-preferences-full.log` y
`.pytest_cache/mp-preferences-final-postgresql/postgresql.xml`.
VLZ-61 pasó de Backlog a In Progress; no se cerraron 58/61/59. Faltan recuperación
operativa, revocar preferencias ya emitidas cuando corresponda, integración con
GO/Hub y sandbox externo. Una desconexión bloquea POST nuevos/entregas del enlace,
pero no se debe afirmar que ya revoca remotamente un enlace abierto en MP.
Retornos HTTPS `MP_CONNECT_CHECKOUT_*_URL` vacíos; flag de solicitudes false.
Detalle: [preferencias](MP-CHECKOUT-PREFERENCIAS-2026-12-07.md).
No cambiar las credenciales/webhook SaaS para conectar Marketplace por suposición.
Detalle, evidencias y próximo paso en
[VLZ-59-PAGOS-LEDGER-2026-12-07.md](VLZ-59-PAGOS-LEDGER-2026-12-07.md).
La base local está en `2d58f9a0b1c2`; sin nuevo commit/push ni producción.
Daniel indicó que puede crear/configurar lo que falte para integrar MP. Antes
de pedir una app nueva, revisar la existente: en `.env` solo se identificaron
los nombres `MP_ACCESS_TOKEN` y `MP_WEBHOOK_SECRET`, sin configuración OAuth.
No se copiaron valores ni se habilitaron llamadas. Client ID/Secret y autorización
por vendedor no se sustituyen con el token actual; no pedir claves en el chat.

Hub/Control VLZ-54/80 y prototipo global VLZ-82 siguen sin cierre: falta Truora real,
captura biométrica y pruebas externas completas; iOS/lector de pantalla pendientes.
Los siguientes frentes son Mercado Pago (58/61/59), pedidos y despacho según
dependencias. Resumen O02, Reclamos O05 (62/79) y Tablero O06 (76) siguen dentro del
plan del piloto, no se descartaron para otra versión.

Para continuar: revisar `git status` sin descartar nada, consultar Linear P-VLZ-7,
verificar PostgreSQL local sin imprimir secretos, completar VLZ-77 y cerrar cada
ticket solo con todos sus AC. Sin Oracle/SSH/deploy ni gastos nuevos por iniciativa propia.

## AGENTS.md

Se acordó dejar reglas generales e índice en la raíz y separar guías detalladas
por tema. La reorganización grande sigue pendiente; no se hizo al preparar el
relevo. El archivo tenía 690 líneas: no refactorizarlo completo sin acordar el alcance.
