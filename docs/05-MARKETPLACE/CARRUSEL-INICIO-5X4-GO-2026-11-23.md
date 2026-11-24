# Inicio — cuatro tarjetas promocionales independientes 5:4

Corrección del 23 de noviembre de 2026. La última aclaración explícita del propietario cambia la cantidad de tres a **cuatro tarjetas**. Sustituye el carrusel anterior de páginas completas y altura fija; no cambia la fila editorial vertical situada debajo.

## Implementación y alcance

Se estudió la referencia adjunta antes de editar. Se tomó la geometría de cada pieza roja individual, aproximadamente 5:4, no la proporción del conjunto exterior. No se copiaron el marco negro, colores rojos, marcas, descuentos ni fotografías de iFood.

Las cuatro tarjetas son elementos independientes de una misma fila horizontal. Cada una ocupa el 84 % del ancho interior disponible y tiene relación 5:4, radio 16 dp y separación 12 dp. Se mantienen los 16 dp laterales ya definidos por Inicio. A 390 px la tarjeta mide aproximadamente 300,72 × 240,58 dp: cabe una completa y una parte de la siguiente. El ancho máximo de la columna existente se conserva.

Cada tarjeta mantiene su foto y destino. Toda su superficie es pulsable. El contenido visible se reduce a una etiqueta breve y título de hasta dos líneas sobre la fotografía con sombreado inferior; se retira el botón interior. No se inventan descuentos ni condiciones comerciales.

Las cuatro piezas son descubrimiento general, comercio recibido del catálogo, categoría y la selección existente de postres. La cuarta utiliza la foto y título «Un toque dulce» ya presentes en GO y abre la búsqueda de Postres. La fila editorial de Inicio y las sugerencias de Buscar no cambian.

El desplazamiento se ajusta al ancho de tarjeta más 12 dp, no al ancho completo de la pantalla. Un espacio final permite alinear también la cuarta tarjeta. Los indicadores conservan su tamaño discreto, se actualizan con el gesto y permiten cambiar de posición. No hay temporizador ni reproducción automática. Al redimensionar se conserva la tarjeta activa.

Android e iOS usan `snapToInterval`; en web se habilita el ajuste CSS que React Native Web proporciona mediante `pagingEnabled`. Este último solo se activa en web para no convertir el gesto nativo en paginación de pantalla completa.

## Archivos

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/components/promo-carousel.tsx` | Geometría, separación, gesto e indicadores de cuatro tarjetas completas pulsables. |
| `mobile/apps/clientes/lib/home-promotions.ts` | Tupla de cuatro piezas y reutilización del contenido de postres. |
| `tests/browser/go_catalog_presentation.cjs` | Actualiza los contratos al requisito autorizado de cuatro tarjetas 5:4; conserva las comprobaciones de regresión. |
| Este documento y nota en el informe anterior | Identifican las especificaciones vigentes. |

Los hashes tomados al comenzar confirman que solo cambian esas dos fuentes de producción entre las 39 examinadas de GO; las otras 37 permanecen idénticas. No se modifica Buscar, Explorar, encabezado, categorías, comercios, productos, navegación, APIs, reglas de negocio, Hub ni Rider. Sin dependencias nuevas, commits ni push.

## Pruebas y evidencia

- Antes de implementar, el contrato autorizado falló por `3 !== 4`. La captura previa y `contracts-red.log` conservan esa evidencia.
- Ejecución final de navegador: **15 grupos aprobados, salida 0 y cero errores JavaScript registrados**. Incluye cuatro tarjetas 5:4, ausencia de avance automático durante la observación, gestos 1→2→3→4→3→2, indicadores, conservación de posición al redimensionar, separación de 12 dp, radio 16 dp, siguiente tarjeta parcialmente visible y ausencia de desbordamiento a 320/390/768 px.
- Se comprueban los destinos existentes de comercio, categoría y cuarta tarjeta a Postres, además de las regresiones de la fila editorial, resultados de búsqueda, agregado al carrito y producto con opciones. Vacío/error/foto ausente del catálogo conservan cuatro tarjetas utilizables.
- TypeScript del workspace pasa en las tres aplicaciones; se vuelve a comprobar clientes después del ajuste específico para React Native Web.
- Exportación final de producción para web, Android e iOS mediante `expo export --platform all --max-workers 2`: salida 0. Evidencia: `build-all.log` y `export-all/`, sin alias de identidad ni configuración temporal de Metro.
- `node --check tests/browser/go_catalog_presentation.cjs` y revisión de diferencias de los archivos editados.

La primera ejecución posterior a la implementación detectó que React Native Web no ajusta `snapToInterval` por sí solo. Se corrigió con su mecanismo existente de ajuste web y se volvió a ejecutar el contrato completo; no se relajó la comprobación del desplazamiento.

Artefactos locales:

- [Captura real de Inicio](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-home-carousel-5x4-20261123/home-initial.png).
- [Revisión consolidada: cuatro posiciones y tres anchos](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-home-carousel-5x4-20261123/revision-carrusel.html).
- [Comparación con la referencia](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-home-carousel-5x4-20261123/referencia-y-resultado.jpg).
- [Antes/después](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-home-carousel-5x4-20261123/inicio-antes-despues.jpg).

En la misma carpeta se encuentran `contracts.log`, `contracts.json`, `scope-verification.json` y los hashes de las fuentes anteriores. Los datos del comercio de las capturas están identificados como sintéticos; no representan promociones de producción.

## Entorno y límites

Chromium con emulación táctil, Expo QA local 8087 y API interceptada 5999; `EXPO_NO_DOTENV=1`, `EXPO_OFFLINE=1` y clave sintética que evita iniciar un proveedor de sesión real. Las fixtures bloquean otros destinos salvo las imágenes públicas de Unsplash, almacenadas en caché. No se ejecutó un backend ni se consultaron bases o cuentas comerciales. El servidor QA quedó detenido.

Se puede repetir con `node tests/browser/go_catalog_presentation.cjs`, definiendo `PLAYWRIGHT_MODULE`, `CHROMIUM_PATH` y `GO_VISUAL_ARTIFACTS` de la instalación existente, una vez iniciado Expo QA con los valores anteriores. No se instala ninguna herramienta.

La prueba de gestos es web; **la fluidez en Android/iOS físicos permanece pendiente**. Compilar los bundles nativos no acredita FPS ni interacción real en ambos sistemas. No se ejecuta la suite Python porque no hay cambios de backend. Las fotos conservan la dependencia externa ya existente.
