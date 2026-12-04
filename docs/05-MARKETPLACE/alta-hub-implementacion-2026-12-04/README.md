# Alta Hub · Implementación local del 4 de diciembre de 2026

Implementa las [decisiones aprobadas](../ALTA-HUB-MVP-2026-12-04.md) sobre el
recorrido M01–M05. No representa el cierre de VLZ-54/80 ni una activación automática
operativa. GO conserva sus archivos e identidad existentes.

## Comparación visual

Referencia vigente: [Hub aprobado grafito/lima](../propuesta-grafito-lima/capturas/hub-documentos.png).
Se conservan blanco frío, grafito, lima, Jakarta, jerarquía de títulos, progreso,
campos claros y filas de documentos con iconos. Los cambios de contenido responden
a decisiones posteriores: solo identidad/selfie, sin copia de RUT/certificado
bancario y sin segundo código de aceptación. El mapa web ofrece coordenadas; la
vista nativa reutiliza Maps cuando está configurado.

Las capturas muestran datos y acuerdo **sintéticos**, sin validez comercial:
El botón flotante de herramientas en Android pertenece a Expo Go, no a Hub.

- [M02 · Negocio](M02-negocio.png).
- [M03 · Documentos](M03-documentos.png).
- [M04 · Acuerdo y aceptación explícita](M04-acuerdo.png).
- [M05 · Solicitud recibida](M05-pendiente.png).
- [M05 · Excepción observada](M05-observado.png).
- [M05 · Excepción resuelta, ancho 320](M05-aprobado-320.png).
- [Categorías vacías](M02-categorias-vacias.png), [consulta fallida](error-consulta.png)
  y [acuerdo no publicado](M03-sin-acuerdo.png).
- Android: [documentos](android-M03.png), [acuerdo](android-M04.png),
  [recibida](android-M05.png) y [selector de constancia](android-constancia.png).

## Comprobaciones

| Comprobación | Evidencia |
|---|---|
| Suite completa, sin cobertura | 1504 aprobadas; `.pytest_cache/hub-full-acceptance.log` |
| Aceptación y permisos | 3 aprobadas; incluye una prueba añadida después de recoger la suite completa |
| PostGIS desechable | 8 aprobadas; `.pytest_cache/hub-postgresql-acceptance/postgresql.xml`; limpieza comprobada |
| Navegador, componentes reales y API Flask aislada | 14 grupos aprobados; [resultado](resultado.json) |
| Android, emulador Pixel 10 Pro XL / Expo Go 58 | Perfil, selector nativo, multipart real, aceptación y selector PDF aprobados; [resultado](android-resultado.json) |
| Regresión de archivos nativos | `node tests/mobile/hub_documents.cjs`: bytes, nombre/MIME, convertidor real de Expo, validación, cancelación y limpieza de PDF en éxito/error |
| TypeScript | Tres apps aprobadas; Hub comprobado otra vez tras restaurar iconos |
| Exportaciones Expo de Hub | Web, Android e iOS aprobadas; `.pytest_cache/hub-export-final.log`; sin publicar builds |
| Ruff, sintaxis Python/JS y espacios del diff | Sin errores |
| Aislamiento de GO | Diff vacío de `mobile/apps/clientes` y componentes compartidos preexistentes |

La suite completa produjo advertencias de deprecación; sus guardas bloquearon
3 intentos de red y 6 accesos a DB insegura provocados por pruebas de aislamiento.
PostGIS se ejecutó en un contenedor creado exclusivamente para la corrida;
se eliminó ese contenedor y se preservaron los anteriores.

El navegador prueba cargas reales de archivos sintéticos, perfil obligatorio,
recuperación tras perder la respuesta de subida, reanudación, consentimiento,
ausencia del segundo código/correo, constancia privada, observación/corrección sin
borrar evidencia, resolución de excepción, tres anchos y estados alternativos.
La autenticación externa Clerk se sustituye solo en la app de QA; no demuestra
un acceso real con el proveedor. La resolución sintética del operador tampoco
demuestra clasificación automática de excepciones.

La prueba nativa detectó y permitió corregir dos defectos: conservar el
desplazamiento de un paso largo recortaba el encabezado del siguiente; enviar
objetos `{uri}` no es compatible con el fetch de Expo 58. Las pruebas de regresión
fallaron antes de las correcciones y pasaron después. Se usan archivos que
implementan Blob; en Android se conserva el `content://` autorizado por el selector,
sin pedir permisos generales ni borrar el original. Esto evita también la copia
global de DocumentPicker que Expo Go no permite leer desde el sandbox de FileSystem.
La constancia abrió el selector del sistema y se canceló sin enviarla a ninguna app.
El encabezado Android respeta la altura de la barra del sistema; se espera a que
termine de cargar la tipografía local antes de mostrar el contenido. La última
corrida nativa completa verificó también esa separación y el cambio de paso.

## Reproducción

Desde la raíz: `node scripts/testing/prepare_hub_qa.cjs` y
`python -m tests.browser.hub_onboarding_server`. El servidor usa datos aislados,
Clerk/correo sintéticos y puerto 5100. En `mobile/.pytest_cache/hub-qa`, iniciar
Expo web offline en 8091 con API pública local y clave Clerk pública sintética.
Ejecutar `node tests/browser/hub_onboarding.cjs` con Playwright/Chromium existentes.
Las fixtures nunca se importan desde configuraciones de las apps de producto.

Para Android se usó únicamente el AVD existente, iniciado sin ventana, en modo
`-read-only -no-snapshot-save`, con Expo Go ya instalado y `adb reverse` de 8091/5100.
Copiar el PNG sintético a `/sdcard/Download/hub-sintetico.png` y ejecutar
`python -m scripts.testing.check_hub_android --fresh`. Este runner comprueba que el
servidor local sea la fixture antes de reiniciarla y solo interactúa con Expo QA,
el selector de documentos y el selector PDF. Se cerró el emulador temporal al acabar.
Esperar a que Android termine de arrancar y mantener la UI del emulador operativa.
Una corrida temprana se interrumpió por ANR de System UI durante el arranque junto
a la compilación; se recuperó Android y se repitió la corrida completa en verde.
El runner ahora comprueba el arranque y navega explícitamente a Descargas, sin
depender de la carpeta anterior del selector. También espera a que aparezca el
selector PDF antes de comprobarlo.

## Pendientes

No hay llamadas cobrables ni contratación de Truora. Faltan cuenta/entorno
autorizado, coste confirmado, captura/prueba de vida real, correlación de resultados,
política de decisión y cola exclusiva de excepciones. También falta publicar el
acuerdo definitivo configurado; se bloquea el envío cuando no está disponible.
Faltan autenticación real de Clerk, ejecución iOS y lector de pantalla. Android
se comprobó con identidad sintética y servicios locales, no con Truora operativo.

Sin commits, push, producción ni cambios de GO. Los tickets permanecen en progreso.
