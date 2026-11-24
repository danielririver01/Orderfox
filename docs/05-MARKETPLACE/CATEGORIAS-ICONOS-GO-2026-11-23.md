# Velzia GO — categorías con iconos

> **Antecedente sustituido:** esta versión utilizaba dibujos personalizados creados durante la intervención. Daniel los rechazó por su aspecto caricaturesco y solicitó una biblioteca profesional. La familia vigente es Lucide; ver [CATEGORIAS-LUCIDE-GO-2026-11-23.md](CATEGORIAS-LUCIDE-GO-2026-11-23.md). Las cifras y capturas de este documento describen la versión anterior.

**23 de noviembre de 2026.** Daniel autorizó implementar directamente, sin prototipo previo, la sustitución de fotografías de categorías por iconos. Esta decisión cambia su tratamiento gráfico en GO y conserva la composición aprobada y el ajuste cromático de la misma fecha.

## Implementación

Inicio, Explorar, Buscar y las tarjetas genéricas de categorías utilizan `CategoryIcon`: una familia propia de pictogramas de trazo coherente, sobre los fondos neutros existentes. La categoría seleccionada mantiene el anillo y un acento naranja sutil.

Se conservan los contenedores y sus medidas, posiciones, nombres, filtros, categorías habilitadas, orden y acciones. No se modifican las fotografías del banner, productos ni comercios. Tampoco se modifican Hub, Rider o Control.

La familia contiene 11 iconos: Todo, restaurantes, supermercado, café, postres, hamburguesa, pizza, saludable, mexicana, colombiana y comercio genérico. Esta correspondencia gráfica no crea categorías nuevas. Las categorías sin icono específico usan el comercio genérico. Los alias y tildes se normalizan solo para elegir el pictograma; no cambian consultas ni identificadores de la API.

Los SVG editables se conservan junto a PNG transparentes de 96 × 96, compatibles con el `Image` existente en Android/iOS/web. No se añadieron dependencias. Los **11 PNG suman 15.042 bytes**; las categorías ya no solicitan fotografías remotas. No se presenta este peso como una medición del ahorro total o del tiempo de arranque.

## Archivos de esta intervención

- `mobile/apps/clientes/components/category-icon.tsx`: componente decorativo reutilizable; el nombre y la acción accesibles permanecen en el control de categoría.
- `mobile/apps/clientes/lib/category-icons.ts`: recursos locales, correspondencias y fallback.
- `mobile/apps/clientes/assets/category-icons/`: 11 SVG originales, 11 PNG y documentación.
- `mobile/apps/clientes/lib/home.ts`: se retiran las referencias fotográficas de categorías; banner y reglas de filtrado intactos.
- `mobile/apps/clientes/components/home-ui.tsx`: categorías de Inicio.
- `mobile/apps/clientes/components/search-ui.tsx`: categorías y «Más categorías» de Buscar.
- `mobile/apps/clientes/app/explorar.tsx`: categorías de Explorar.
- `mobile/apps/clientes/components/discovery-ui.tsx`: tarjetas genéricas del catálogo.
- Este documento: decisión autorizada y evidencia.

El árbol ya incluía la misión cromática y cambios de otras tareas; no se atribuyen a esta intervención ni se revirtieron.

## Validación

- `npm run typecheck` desde `mobile/`: correcto en Clientes, Comercios y Repartidores.
- `expo export --platform all --max-workers 2`: correcto en web, Android e iOS, con los nuevos recursos incluidos y bundles Hermes nativos. No equivale a un APK/IPA instalado.
- Seis escenarios comparados en Expo web/Chromium a 390 × 844: Inicio, Explorar, Buscar, resultados de comercios, resultados de productos y tienda/productos.
- Los textos, fuentes y rectángulos de **197 elementos de texto** coinciden antes/después. Las imágenes interiores de categorías cambian por diseño; los contenedores no se redistribuyen.
- Se comprueba que los tres controles principales de categoría cargan recursos locales de 96 px. Las interacciones verifican selección y filtrado en Inicio/Explorar y que Buscar conserve el nombre de categoría como consulta y presente sus resultados.
- Cero excepciones JavaScript en la corrida final. Los filtros/nombres/slugs del modelo de Inicio coinciden con el estado anterior; el banner coincide íntegramente.
- Los 31 recursos gráficos originales de GO conservan sus hashes. Los nuevos pictogramas son aditivos; no se eliminaron los recursos anteriores.
- Se comprueban correspondencias, normalización de `Café` y fallback genérico; los archivos utilizados existen localmente y cada PNG pesa menos de 2,5 KB.
- `git diff --check` de la intervención, sin errores.

La configuración temporal de Metro para capturas con proveedor de identidad y API sintéticos se eliminó antes de exportar la versión final. No se accedió a producción, no se instalaron herramientas y no se hicieron commits, push ni publicaciones en Linear.

## Capturas y evidencia

Directorio de artefactos:

`C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-category-icons-20261123/`

- `categorias-implementadas.jpg`: Inicio, Explorar y Buscar implementados.
- `comparativa-categorias.jpg`: antes/después de esas tres pantallas.
- `revision-categorias.html`: las seis comparativas y tres estados de selección/búsqueda.
- `familia-iconos.png`: familia de pictogramas.
- `before/`, `after/`, `verification.json`, `verify.cjs` y `capture.cjs`: evidencia y comprobaciones locales.
- `build-all.log`: resultado de la exportación final multiplataforma.

Las capturas muestran datos sintéticos de prueba y corresponden a Expo web. No se declara validación visual en un dispositivo físico Android/iOS ni una medición de rendimiento de red real. La adaptación de accesibilidad web preexistente del estado seleccionado queda fuera de esta intervención; la selección se verificó por su borde visible y por los filtros/resultados, sin cambiar atributos o navegación.
