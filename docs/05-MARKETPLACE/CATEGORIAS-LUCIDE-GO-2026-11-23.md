# Velzia GO — corrección de categorías con Lucide oficial

**23 de noviembre de 2026.** El propietario rechazó los iconos personalizados por su aspecto caricaturesco y solicitó una biblioteca profesional, uniforme y sin caritas. Esta intervención sustituye esa familia; no rediseña las pantallas.

## Procedencia revisada

Los iconos anteriores de `assets/category-icons` eran dibujos SVG creados durante la intervención anterior del agente y exportados a PNG. No provenían de una biblioteca. Se retiraron de la familia utilizada por GO.

Se revisaron dependencias y archivos del proyecto: GO no tiene instalados Lucide, React Native SVG, Expo Vector Icons, Tabler o Phosphor. Material Symbols se usa en el SaaS/Astro, pero no está integrado en GO. Para seguir la referencia solicitada sin añadir dependencias nativas o cambiar el componente de imagen, se incorpora un subconjunto de los recursos oficiales de **Lucide**.

## Biblioteca y selección

- Biblioteca: [Lucide](https://lucide.dev/guide/), versión **1.78.0**.
- Fuente fijada: [commit e00b2b26350fe4dfb6f5273aa366f94974430903](https://github.com/lucide-icons/lucide/tree/e00b2b26350fe4dfb6f5273aa366f94974430903/icons).
- SVG originales sin redibujar ni modificar geometría, sobre retícula de 24 × 24, trazo oficial de **2 px**, extremos y uniones redondeados.
- Licencia y atribuciones oficiales conservadas en `assets/category-icons/LICENSE-LUCIDE`.
- `lucide-manifest.json` conserva versión, commit, nombre, URL de origen y SHA-256 de los 11 SVG.

| Categoría existente | Icono oficial |
|---|---|
| Todo / Más categorías | `layout-grid` |
| Restaurantes | `utensils` |
| Supermercados | `shopping-basket` |
| Café / cafeterías | `coffee` |
| Postres / repostería | `cake-slice` |
| Hamburguesas | `hamburger` |
| Pizza | `pizza` |
| Saludable | `leaf` |
| Mexicana | `cooking-pot` |
| Colombiana | `soup` |
| Otras categorías | `store` |

No se crean categorías nuevas. Para las cocinas se usan símbolos generales de preparación/comida de la misma biblioteca, sin inventar un taco u otro dibujo propio.

Los PNG de 96 × 96 son conversiones técnicas de los SVG oficiales para el `Image` ya utilizado por Android/iOS/web. El exportador aplica tamaño y color al contenedor de renderizado, sin editar los archivos SVG originales. Los 11 PNG suman **14.558 bytes**. GO mantiene su `tintColor`, el tamaño de cada icono y el acento de selección existentes.

## Alcance conservado

La sustitución alcanza Inicio, Explorar, Buscar y sus resultados, «Más categorías» y las tarjetas genéricas mediante el mismo componente `CategoryIcon`.

Los cinco archivos de componentes/pantallas revisados coinciden byte a byte con el estado anterior de esta intervención. No cambian contenedores, tamaños, posiciones, distribución, tipografía, nombres, categorías, filtros, navegación, colores ni fotografías. No se editan Hub, Rider, Control o el backend.

## Archivos de esta corrección

- `mobile/apps/clientes/lib/category-icons.ts`: referencias a los nombres oficiales de los recursos. Misma función de correspondencias, normalización y fallback.
- `mobile/apps/clientes/assets/category-icons/`: reemplazo de SVG/PNG personalizados por 11 iconos oficiales, licencia, manifiesto y README de procedencia.
- `docs/05-MARKETPLACE/CATEGORIAS-ICONOS-GO-2026-11-23.md`: marcado como antecedente sustituido para evitar atribuir los recursos actuales a dibujos propios.
- Este documento: corrección y evidencia.

Los cambios de la misión cromática y otras tareas que ya estaban en el árbol de trabajo se conservaron. No se atribuyen a esta corrección.

## Verificaciones

- **Procedencia:** los 11 SVG coinciden byte a byte con los archivos descargados del commit oficial; hashes SHA-256 verificados. El directorio contiene exactamente esos 11 SVG y sus 11 PNG, sin recursos personalizados anteriores.
- **Uniformidad:** se comprobaron retícula, grosor de trazo, extremos y uniones de los SVG oficiales antes de incorporarlos.
- **Componentes intactos:** hashes sin cambios en `CategoryIcon`, `home-ui`, `search-ui`, `discovery-ui` y `explorar`.
- **Seis escenarios de Expo web:** Inicio, Explorar, Buscar, resultados de comercios, resultados de productos y tienda/productos. Coinciden texto, tipografía y geometría de **454 elementos** antes/después; cero excepciones JavaScript.
- **Interacciones:** selección y filtrado de categorías en Inicio/Explorar y búsqueda por categoría en Buscar, correctos. Se comprueba que las imágenes proceden de recursos locales de 96 px.
- **Correspondencias:** las categorías, los alias con tildes y el fallback conservan el mismo significado; solo cambia el recurso gráfico.
- **Fotografías/ilustraciones ajenas a esta familia:** los 31 recursos originales conservan sus hashes.
- **TypeScript:** correcto en Clientes, Comercios y Repartidores.
- **Exportación final:** `expo export --platform all --max-workers 2`, correcta en web, Android e iOS; generó los bundles Hermes nativos. No equivale a un APK/IPA instalado.
- **Espacios/sintaxis:** `git diff --check` sin errores en el alcance.

Las capturas usan datos y autenticación sintéticos; no se conectan cuentas o servicios comerciales. La configuración temporal de Metro se retiró antes de la exportación final. No se instalaron dependencias, no se hicieron commits/push y no se publicaron resultados en Linear.

## Capturas y límites

Artefactos en:

`C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-lucide-categories-20261123/`

- `categorias-lucide.jpg`: implementación de Inicio, Explorar y Buscar.
- `comparativa-lucide.jpg`: anterior personalizado frente a Lucide oficial.
- `revision-lucide.html`: seis comparativas y estados de selección/búsqueda.
- `familia-lucide.png`: nombres y aspecto de los 11 iconos oficiales.
- `official-svg/`, `verification.json`, `verify.cjs`, `capture.cjs`, `before/` y `after/`: procedencia, verificaciones y capturas originales.
- `build-all.log`: exportación multiplataforma con la configuración final.

La comprobación visual se realizó en Expo web a 390 × 844. No se presenta como revisión visual en un dispositivo físico Android/iOS ni como medición de rendimiento de red real.
