# Buscar — sugerencias editoriales de Velzia GO

Implementación del 23 de noviembre de 2026 según la misión explícita del propietario y su captura de «Sugestões para você». Alcance: añadir una sección editorial debajo del buscador vacío; conservar la pantalla y los resultados existentes.

## Composición y contenido

Se estudió la referencia antes de modificar los componentes. Se adoptaron título de sección sencillo, tarjeta vertical grande con fondo carbón, título corto centrado arriba, fotografía protagonista, esquinas redondeadas y parte de la siguiente tarjeta visible. No se copiaron fotografías, logotipos, marcas de productos ni textos promocionales de iFood.

La nueva sección se llama **Sugerencias para ti**. Usa la variante `discovery` del componente editorial compartido con Inicio: ancho del 80 % del espacio disponible, relación 3:4, separación 12 dp y radio 24 dp. La fotografía ocupa el 78 % inferior, con transición suave desde el fondo oscuro. El título admite hasta dos líneas, sin botones interiores, iconos, precios, calificaciones, descuentos ni insignias. El resto conserva el tema claro, Plus Jakarta Sans y la navegación vigente.

Se reutilizan las tres selecciones ya existentes en `homeEditorialSelections`: descubrimiento de sabores, café y postres, con sus fotografías y destinos funcionales. Son contenido editorial genérico, no promociones comerciales ni imágenes atribuidas a comercios concretos. No se añaden datos ficticios de producción. Su configuración no depende de que el catálogo tenga resultados: un catálogo vacío o temporalmente inaccesible no convierte estas piezas existentes en ofertas. Si la configuración editorial no contiene elementos, el componente no dibuja una fila vacía.

La fila se muestra únicamente cuando tanto el campo recortado como el término activo están vacíos. Se oculta desde el primer carácter, antes del debounce, y reaparece al limpiar. Las búsquedas, pestañas de comercios/productos, recientes, categorías y destacados existentes conservan su implementación. Las sugerencias no se mezclan con los resultados activos. Toda la tarjeta abre el destino existente.

## Archivos de esta misión

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/app/buscar.tsx` | Integra las sugerencias inmediatamente después del buscador, solo sin consulta. |
| `mobile/apps/clientes/components/editorial-cards.tsx` | Añade una variante grande y un identificador configurable; conserva la variante compacta predeterminada de Inicio. |
| `mobile/apps/clientes/components/photo-shade.tsx` | Añade transición superior para la variante grande; conserva las anteriores. |
| `tests/browser/go_search_editorial.cjs` | Contratos y capturas de Buscar. Reutiliza las fixtures de catálogo existentes. |
| Este documento | Resultado, evidencia y límites. |

No se modifican reglas de negocio, APIs, autenticación, Hub, Rider, Control, dependencias ni recursos fotográficos originales. No se crean commits ni push. Los otros cambios ya presentes en el árbol de trabajo pertenecen a misiones anteriores.

## Validación

- **Test previo:** con Buscar visible y funcionando, el contrato falló por ausencia de la sección esperada: `0 !== 1`. Evidencia: `contracts-red.log`.
- **Buscar:** nueve grupos aprobados, salida 0 y cero errores JavaScript registrados. Comprueban tres tarjetas sin botones interiores, proporción y siguiente tarjeta parcialmente visible a 320/390/768 px, ausencia de desbordamiento, gesto táctil horizontal, enlace de tarjeta a búsqueda, escritura de una consulta, pestaña de productos, entrada a tienda, ocultación al escribir un solo carácter y restauración al limpiar. También prueban el contenido editorial existente con catálogo vacío, error y fotos comerciales ausentes.
- **Regresión:** los catorce grupos anteriores de Inicio/catálogo pasan con salida 0. Incluyen carrusel de tres posiciones, navegación, tarjetas compactas, carrito y opciones de producto.
- **TypeScript:** `npm run typecheck` desde `mobile/`, aprobado para clientes, comercios y repartidores.
- **Producción:** `expo export --platform all --max-workers 2`, salida 0 para web, Android e iOS, una vez retirado el alias temporal de QA. Evidencia: `build-all.log` y `export-all/`. La advertencia observada corresponde a la precedencia de `FORCE_COLOR` sobre `NO_COLOR`.
- **Sintaxis:** `node --check tests/browser/go_search_editorial.cjs` y `git diff --check` sobre las fuentes de esta misión, sin errores. Git informa normalización futura CRLF→LF en Buscar.

El arnés inicial necesitó normalizar rutas Windows para que Metro resolviera la fixture. Esa incidencia se corrigió antes de tomar el test previo como evidencia. Durante la validación se detectó además que Expo conserva pantallas anteriores ocultas: contar sus nodos confundía presencia en la pila con visibilidad. Se corrigió el contrato para comprobar la pantalla visible. Se retiró un ajuste exploratorio de sincronización de consulta; **la navegación original quedó intacta**. También se distinguieron los enlaces de resultados de los destacados existentes, que pueden mostrar el mismo producto.

## Evidencia visual

Carpeta local: `C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-search-editorial-20261123/`.

- [Revisión consolidada](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-search-editorial-20261123/revision-buscar.html).
- [Buscar implementado, 390 px](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-search-editorial-20261123/buscar-390.png).
- [Antes/después](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-search-editorial-20261123/buscar-antes-despues.jpg).
- [Comparación directa con la referencia](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-search-editorial-20261123/referencia-y-resultado.jpg).

La comparación revisada muestra fotografía grande, título breve sobre carbón y recorte de la siguiente tarjeta, sin fichas comerciales añadidas a las sugerencias. La fotografía conserva su proporción mediante `cover`; no se deforma. La referencia tiene productos recortados sobre negro; Velzia utiliza sus fotografías existentes con transición oscura, sin fabricar recortes ni sustituir imágenes.

## Entorno y límites

Pruebas manuales automatizadas en Chromium con emulación táctil, Expo QA local 8087 y API interceptada local 5999. Se bloquearon otros destinos salvo las fotografías públicas de Unsplash, almacenadas en caché. `EXPO_NO_DOTENV=1` y `EXPO_OFFLINE=1`; no se inició un backend ni se utilizaron cuentas o bases comerciales. El valor sintético de clave pública deja la sesión en estado no disponible; Buscar se verifica como navegación pública. El alias temporal del proveedor se retiró al terminar y el servidor QA quedó detenido.

Para reproducir: iniciar Expo QA en 8087 con las variables anteriores y API local 5999; ejecutar `node tests/browser/go_search_editorial.cjs` con `PLAYWRIGHT_MODULE`, `CHROMIUM_PATH` y `GO_VISUAL_ARTIFACTS` apuntando a la instalación y carpeta locales existentes. El script no instala herramientas y reutiliza `go_catalog_fixtures.cjs`. Los contratos no se incorporaron a CI.

Las capturas de seis escenarios adicionales se conservaron en `after/`. Al compararlas con las de la misión anterior, el estado de sesión/dirección difiere; por ello no se declara igualdad total de píxeles entre sesiones. Los contratos funcionales de regresión sí pasaron.

No se verificó en dispositivo físico ni se midieron FPS nativos o tiempos de red móvil. Las imágenes conservan su dependencia externa. No se ejecutó la suite Python por no haber cambios de backend. La aprobación estética final corresponde al propietario.
