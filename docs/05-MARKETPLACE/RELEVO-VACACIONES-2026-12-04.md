# Relevo del marketplace y punto de reanudación

Corte original: 4 de diciembre de 2026. **Daniel reanudó el desarrollo el 7 de
diciembre de 2026.** Conservar este contexto y revalidar código/Linear antes de actuar.

## Estado que hay que preservar

- Rama `codex/velzia-hub-control-alta-20261204`; último push confirmado `75bed73`.
  Ese era el respaldo previo al lote del 7 de diciembre. Daniel autorizó después
  «Suba los cambios pendientes y despues continua con la tarea»: publicar el lote
  en esta misma rama, sin merge a main ni producción. Verificar HEAD/remoto al retomar;
  no asumir que el trabajo posterior a ese envío también quedó respaldado.
- GO conserva sus pantallas/diseño. Hub, Control y Rider usan grafito, blanco frío
  y lima aprobados. Conservar tarjetas de Control con Aprobar/Rechazar dentro.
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

**VLZ-77 sigue In Progress.** Dependencias VLZ-48/46/37 cumplidas. Implementados:
preparación de tarifas/comisiones en BD, versiones inmutables, publicación con actor
y referencia, aviso de 15 días para sustituciones, vigencia programada, lectura por
zona y designación explícita para comercios sin zona. Los pedidos confirmados
conservan importes/versión; cotizaciones antiguas se vuelven a solicitar.

Migraciones nuevas: `cd92f3a4b5c6` y `de03a4b5c6d7` (head actual del código).
Probadas en PostGIS efímero y aplicadas solo en local el 7 de diciembre.
Última migración local comprobada: `de03a4b5c6d7`; comprobar estado real al retomar.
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
