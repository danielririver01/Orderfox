# Explorar — vapor A1 con PNG y Animated

> Ajuste posterior autorizado: escape máximo de 12 px y vapor más perceptible. Ver [VAPOR-ESCAPE12-EXPLORAR-GO-2026-11-24.md](VAPOR-ESCAPE12-EXPLORAR-GO-2026-11-24.md). La grabación y el confinamiento completo descritos aquí corresponden a la primera prueba.

Estado de esta primera prueba: sustituida por la versión con escape de 12 px enlazada arriba, **aprobada visualmente por el propietario el 24 de noviembre de 2026**. Las observaciones y pendientes de revisión de este informe describen la primera prueba, no el estado de aprobación de la versión vigente.

## Alcance

Se implementa A1 sobre la versión más reciente de Explorar, según la confirmación explícita del propietario. Se mantienen el contenedor, composición, círculo, fotografías, texto, destinos, flotación y tiempos de transición del escenario: espera 2600 ms, salida 360 ms y entrada 520 ms. No se modifican backend, contratos API, dependencias, otras aplicaciones ni reglas comerciales.

El vapor utiliza tres PNG RGBA difuminados, con ciclos de 3400/3900/4300 ms, pequeños desplazamientos verticales/laterales y opacidad variable. El máximo de opacidad de cada capa es 0,28/0,19/0,12, adicional al alfa de la textura. No hay nubes, partículas, filtros CSS ni vídeo dentro de la aplicación. Las texturas se generan de forma reproducible con biblioteca estándar de Python; no requieren instalar herramientas.

Las capas quedan totalmente confinadas al círculo mediante `overflow: hidden`; no se utiliza el escape opcional de 8–12 px. El movimiento acompaña al mismo grupo que entra y sale al cambiar de producto, y las capas se reinician por identificador al cambiar la selección.

## Selección y ciclo de vida

`lib/explore-scenario.ts` contiene la selección manual de identificadores del escenario existente: 5, 6, 8, 9, 14, 17, 18, 19, 20, 22, 24 y 25. La adaptación a `ShowcaseItem` establece `steam` únicamente por esa selección; no deduce temperatura a partir de nombres, categorías o fotografías. La selección es configuración del escenario, no un nuevo atributo del backend; debe mantenerse explícitamente si cambia ese catálogo.

Se requiere fotografía, pantalla enfocada, aplicación activa, círculo visible y movimiento permitido para montar las capas. El estado inicial de movimiento reducido es conservador hasta obtener la preferencia del sistema; también se escucha su cambio en ejecución. Al desmontar el vapor se detienen y reinician sus animaciones.

Web utiliza `IntersectionObserver`, que considera el recorte del scroll. Android/iOS miden la intersección del círculo con el viewport real del `ScrollView`, cada 200 ms mientras el producto puede animarse. La referencia del viewport se expone mediante un proveedor sin añadir contenedores visuales ni cambiar propiedades del scroll.

## Archivos

- `mobile/apps/clientes/components/product-steam.tsx`: capas PNG y Animated, solo opacidad y transformaciones, con driver nativo en Android/iOS.
- `mobile/apps/clientes/assets/steam/wisp-{plume,drift,veil}.png`: tres texturas transparentes.
- `scripts/testing/generate_steam_png.py`: generador reproducible, sin dependencias externas.
- `mobile/apps/clientes/lib/explore-scenario.ts`: selección explícita.
- `mobile/apps/clientes/lib/use-product-visibility.ts`: observación y medición del círculo.
- `mobile/apps/clientes/components/product-viewport.tsx`: referencia al viewport existente.
- `mobile/apps/clientes/components/discovery-ui.tsx`: sustituye el scroll por ese proveedor equivalente; conserva sus propiedades y estilos. Archivo de 442 líneas; no se amplía con la lógica de medición. Separar buscador y navegación sería una tarea futura independiente.
- `mobile/apps/clientes/components/explore-showcase.tsx`: integra vapor y pausa segura, sin cambiar la composición ni tiempos aprobados.
- `mobile/apps/clientes/app/explorar.tsx`: pasa la selección explícita al escenario.
- `tests/browser/go_product_steam.cjs`: contratos y grabación real de la implementación.
- `tests/browser/go_catalog_fixtures.cjs`: conserva la fotografía particular de cada producto sintético en lugar de reemplazarlas todas por la misma.

No se revierten los ajustes recientes de categorías, fotografías u otras misiones presentes en el árbol de trabajo. Sin commits ni push.

## Validación real

- El contrato previo de visibilidad detectó tres capas todavía montadas fuera de pantalla (`3 !== 0`). Se conserva la evidencia en `contracts-red.log` de la carpeta de artefactos.
- Ejecución final específica: **10 grupos aprobados**, salida 0 y cero errores JavaScript registrados. Comprueban selección explícita, PNG cargados, opacidad/transformaciones que cambian realmente, recorte circular, retirada al salir del viewport, retorno visible, producto no seleccionado aunque contenga «caliente» en el nombre, cambio a otro seleccionado, movimiento reducido inicial y en ejecución, ausencia de fotografía y grabación real.
- Regresión: **15 grupos aprobados**, salida 0 y cero errores JavaScript registrados. Cubren el carrusel de cuatro tarjetas, navegación, catálogo, búsqueda, agregado al carrito y opciones de producto.
- `npm run typecheck` desde `mobile/`: aprobado para clientes, comercios y repartidores.
- Exportación final de producción web, Android e iOS mediante `expo export --platform all --max-workers 2`: salida 0. Los bundles incluyen las tres texturas; evidencia en `build-all.log` y `export-all/`. Esto no equivale a validación en dispositivo físico.
- `node --check` en los dos CJS afectados, `py_compile` del generador y `git diff --check` sobre los archivos de esta misión.

El arnés usa Expo web local 8087, API sintética interceptada en 5999 y clave de sesión sintética, con `EXPO_NO_DOTENV=1` y `EXPO_OFFLINE=1`. No se inicia backend ni se usan cuentas o bases comerciales. Se bloquean destinos ajenos salvo las fotos públicas existentes de Unsplash, almacenadas en caché. La grabación identifica su contenido como demostración. El servidor QA se detuvo al finalizar.

Para repetir: iniciar Expo QA en 8087 con esos valores, configurar `PLAYWRIGHT_MODULE`, `CHROMIUM_PATH` y `GO_VISUAL_ARTIFACTS` de la instalación local existente y ejecutar `node tests/browser/go_product_steam.cjs`. El script conserva el WebM original y las comprobaciones JSON. La conversión MP4 utiliza FFmpeg ya instalado, sin incorporar dependencias a la app.

## Grabación y limitación visual

- [Revisión con vídeo completo y detalle](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-steam-a1-20261123/revision-vapor.html).
- [Grabación completa: 14 segundos, H.264, 390 × 844](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-steam-a1-20261123/explorar-vapor-a1.mp4).
- [Detalle ampliado del mismo vídeo](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-steam-a1-20261123/explorar-vapor-detalle.mp4).

El vídeo se captura durante la ejecución; no se añade vapor en posproducción. El detalle solo recorta y amplía el escenario, sin incrementar opacidad, contraste o velocidad. Alterna hamburguesa y parrilla seleccionadas con café sin vapor.

**Limitación:** en un círculo de aproximadamente 124 px la percepción del vapor es muy tenue y el volumen de las capas procedurales es limitado. No se presenta como vapor fotorealista ni se afirma que el efecto despierte apetito. No se intensifica hasta convertirlo en humo. El propietario debe revisar la grabación antes de cerrar la parte visual; si no resulta convincente, esta variante permanece sin aprobación.

La grabación y los gestos se verifican en Chromium. No se han validado FPS ni interacción en Android/iOS físicos, consumo energético real o redes móviles. Las mediciones nativas requieren esa comprobación. La suite Python no se ejecuta porque no hay cambios de backend.
