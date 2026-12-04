# Propuesta · Alta en Velzia Hub

> Prototipo histórico. El recorrido fue aprobado por Daniel en el chat y después
> actualizado con el tema grafito/lima, alta mínima y aceptación desde la sesión.
> Mandan las [decisiones del 4 de diciembre](../ALTA-HUB-MVP-2026-12-04.md), incluida
> la eliminación del segundo OTP, RUT y certificado bancario del alta general Hub.

**3 de diciembre de 2026 · Pendiente de aprobación.** Parte de VLZ-82; prepara
el diseño de alta de VLZ-54 y la experiencia de expediente de VLZ-80. No cierra
ninguno de esos tickets ni representa una app implementada.

## Recorrido

Abrir `index.html` directamente en el navegador. No necesita servidor ni paquetes.

1. M01: cuenta propietaria existente, activación voluntaria del marketplace.
2. M02: negocio, dirección/pin de muestra, categorías y horario ilustrativos.
3. M03: identidad, RUT, cuenta propia y selfie; referencias de muestra o archivos
   locales que permanecen en el navegador y no se transmiten.
4. M04: documento de muestra, aceptación y OTP ficticio `000000`.
5. M05: solicitud pendiente, observada o aprobada; constancia de muestra.

Los controles fuera del teléfono sirven exclusivamente para revisar pantallas,
cargar referencias ficticias e inspeccionar estados. No son controles del operador
incorporados a Hub. En móvil están en la franja de revisión superior.

Se pueden inspeccionar carga, vacío, error, sin conexión, observación, aprobación y
acuerdo no publicado. Este último impide avanzar en M04. La falta de documentos y
el código incorrecto muestran una explicación; volver conserva los campos locales.

## Fuentes y límites

- `DISENO-UX.md`, `MAPA-PANTALLAS.md` M01–M05 y `ARQUITECTURA-MOVIL.md`:
  onboarding por pasos, privacidad y revisión por aplicación.
- `merchant_dossier_service.py`: cuatro documentos, formatos y límite de 3 MB;
  acuerdo publicado, OTP y revisión humana. La maqueta no sustituye sus controles.
- `ESTUDIO-VISUAL-PREMIUM.md` y `ANALISIS-VISUAL-REFERENCIAS.md`: patrones de
  jerarquía y flujos como antecedentes, sin copiar interfaces o piezas de terceros.
- Se propone aplicar la identidad Warm-Dark/dorada documentada para Hub. GO
  conserva su identidad clara aprobada. Esta propuesta no crea nuevos tokens
  obligatorios ni revoca las decisiones visuales anteriores.
- Se reutilizan Plus Jakarta Sans y Material Symbols locales y la fotografía de
  comercio de muestra de la maqueta existente. No se crearon iconos personalizados.
- Antes: `mobile/apps/comercios/app/index.tsx` muestra únicamente la base técnica.
  Después propuesto: las cinco capturas de `capturas/`; todavía **no** se cambió la app.

El pin se representa mediante coordenadas editables de muestra; **no es un mapa
implementado**. La selección final de categorías/horarios vendrá de los contratos
existentes, sin limitarla a las tres categorías y el horario ilustrados aquí.
No hay autenticación, almacenamiento, envíos, aceptación jurídica, activación,
descarga real de constancia ni conexión de pagos. El acuerdo no contiene términos
inventados y se distingue de la versión definitiva pendiente de publicación.

Esta revisión cubre únicamente el alta de Hub. Control O03/O04 necesita su propia
propuesta y aprobación; Rider, pedidos de Hub y otras pantallas siguen pendientes.
No se declara completo D.2 ni la fase de onboarding.

## Verificación realmente ejecutada

`node --check maqueta.js` y `node --check verificar.cjs`, sin errores.
`verificar.cjs` con Playwright/Chromium ya instalados: **27 comprobaciones** en
320, 390 y 1.440 px, sin errores JavaScript ni solicitudes HTTP externas.

Incluye recorrido de las cinco vistas, documento ausente, OTP incorrecto,
continuación con datos ficticios, bloqueo sin conexión/acuerdo no publicado,
corrección de solicitud observada, apertura y cierre de constancia, imagen cargada,
ausencia de desbordamiento horizontal y acción inferior dentro de la ventana.
Las capturas M01–M05 proceden de la maqueta renderizada a 390 × 844 px dentro
del navegador y fueron inspeccionadas; no son capturas de una app Expo o dispositivo.

Para repetir, definir `NODE_PATH` al Playwright existente y `CHROMIUM_PATH` al
ejecutable instalado; ejecutar `node verificar.cjs`. No instala dependencias.
No se repitió pytest: esta propuesta solo añade documentación HTML/CSS/JS aislada.
Quedan pendientes aprobación visual, lector de pantalla y pruebas nativas al
implementar. No se modificó código de GO, Hub, Rider, Control ni backend.
