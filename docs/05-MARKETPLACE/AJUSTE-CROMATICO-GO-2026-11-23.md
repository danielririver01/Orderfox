# Velzia GO — ajuste cromático integral

**23 de noviembre de 2026.** Implementación de la jerarquía cromática solicitada expresamente por Daniel en esta misión. Esta autorización cambia los colores de GO; no sustituye la composición de sus referencias aprobadas ni autoriza rediseñar otras superficies.

## Alcance y fuentes

Se inspeccionaron todas las rutas y componentes existentes de `mobile/apps/clientes`, la arquitectura móvil, `MAPA-PANTALLAS.md`, `DISENO-UX.md`, `DESIGN-MD-STITCH.md`, `ESTUDIO-VISUAL-PREMIUM.md` y el análisis de referencias. Las composiciones vigentes del 12–13 de noviembre conservan su estructura. La nueva instrucción del propietario prevalece sobre la aplicación anterior del naranja a botones y enlaces.

La revisión comprende Inicio, Explorar, Buscar y sus resultados de comercios/productos, tienda y productos, Carrito, Pedidos e historial, Perfil y edición, direcciones, Ayuda, estados vacíos/error/carga y actualización obligatoria. Favoritos mantiene su fila existente y estado «Próximamente»: no se creó una pantalla o función nueva.

## Roles exclusivos de GO

`mobile/apps/clientes/lib/colors.ts` centraliza la paleta y los tintes de categorías. La paleta compartida Warm-Dark no cambia.

| Uso | Color |
|---|---|
| Fondo cálido | `#FAF9F6` |
| Superficie de tarjeta | `#FFFFFF` |
| Texto principal | `#20201E` |
| Texto secundario | `#686861` |
| Acción principal / texto | `#292927` / `#FFFFFF` |
| Controles secundarios / texto | `#F0EFEB` / `#343431` |
| Marca y pequeños indicadores | `#F2460D` |
| Texto de selección | `#B83B13` |
| Fondo de selección sutil | `#FFF3EC` |
| Éxito / error / advertencia | `#196B38` / `#B42318` / `#89560A` |

Se neutralizan los fondos anaranjados de botones secundarios, iniciales/fotos ausentes, iconos operativos y contadores del carrito. Las acciones principales pasan a carbón. La selección mantiene anillos, puntos y pequeños acentos naranjas, con un tono más oscuro para texto pequeño. Las estrellas usan un ámbar legible. El banner conserva fotografía y composición; el velo y los textos de la acción se vuelven neutros. No se cambia la opacidad ni la geometría de las sombras.

Los recursos de splash, avatar, ilustraciones de vacíos e iconos ilustrados conservan sus colores integrados en la imagen, conforme a la prohibición de modificar ilustraciones/fotografías. No se les aplicó una desaturación global.

El widget web de acceso recibe únicamente variables de color mediante `appearance`; no se cambian autenticación, navegación, tipografía ni dimensiones. Se consultó la [documentación oficial de variables de apariencia de Clerk](https://clerk.com/docs/nextjs/guides/customizing-clerk/appearance-prop/variables).

## Separación respecto a Hub, Rider y Control

No se editan sus aplicaciones ni estilos. `AppVersionGate`, compartido, admite una apariencia opcional que **solo GO suministra**. Sus estilos por defecto permanecen intactos. Una comprobación de renderizado compara la versión anterior y la actual sin esa opción, con y sin enlace de tienda: ambas coinciden. El mecanismo de consulta de versión y sus decisiones no cambian.

## Verificación

- **TypeScript:** `npm run typecheck` desde `mobile/`, correcto en Clientes, Comercios y Repartidores.
- **Exportación web de producción:** correcta, con configuración final sin alias de pruebas.
- **Exportación multiplataforma:** `expo export --platform all --max-workers 2`, correcta para web, Android e iOS. Generó los bundles nativos Hermes; no equivale a un APK/IPA instalado ni a una revisión visual nativa.
- **Comparación visual automatizada:** 27 escenarios antes/después en Chromium con Expo web a **390 × 844**, español de Colombia, misma cuenta sintética, respuestas API, fotografías y fuentes.
- **Comparación geométrica:** textos, fuentes y rectángulos de los elementos hoja coinciden en los 27 escenarios. Se excluyen únicamente los círculos giratorios del indicador de carga, cuya fase animada produjo una diferencia de 0,1 px; no se modificaron su tamaño o animación.
- **Comparación del código:** 34 archivos existentes conservan la estructura ejecutable no cromática, normalizando imports, tipos y expresiones explícitas de color/apariencia. No se alteraron eventos, reglas, llamadas API, etiquetas ni medidas de layout.
- **Recursos gráficos:** los hashes SHA-256 de los 31 archivos de assets de GO coinciden con el estado previo.
- **Contraste:** 15 pares de texto/fondo comprobados con luminancia relativa sRGB superan **4,5:1**. Botón principal **14,58:1**; texto secundario sobre neutro **4,88:1**; texto de selección sobre su fondo **5,25:1**. No se presenta como auditoría WCAG completa.
- **Interacciones recorridas:** búsqueda y cambio de pestañas, selección de extra y agregado al carrito, historial, edición de perfil, apertura de direcciones y validación negativa del formulario de ayuda. Incluye el CTA deshabilitado mientras se cotiza, sin cambiar su lógica ni su opacidad existente.
- **Sintaxis/espacios:** TypeScript y `git diff --check` de los archivos de la misión, sin errores.

No se ejecutó la suite Python: no se modificaron backend, reglas de negocio, datos ni contratos. No se instalaron dependencias.

## Capturas y evidencia

Los artefactos se encuentran en:

`C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-color-20261123/`

- `revision-cromatica.html`: revisión agrupada, antes/después, con capturas originales.
- `01-descubrimiento.jpg`: Inicio, Explorar, Buscar, resultados y tienda.
- `02-compra.jpg`: producto seleccionado, carrito con datos/vacío/carga y tienda cerrada.
- `03-cuenta-pedidos.jpg`: pedidos activos/historial/vacío, perfil, edición y direcciones.
- `04-estados.jpg`: ayuda, validación negativa, búsqueda vacía/error, errores de contenido, carga, direcciones vacías y actualización.
- `before/`, `after/`: **31 capturas por versión** (27 escenarios y cuatro posiciones inferiores de contenido desplazable), con registros JSON de geometría/texto y cero excepciones JavaScript en las corridas finales.
- `verification.json`, `verify.cjs`, `verify-gate.cjs`: comprobaciones de contraste, recursos, geometría y apariencia compartida por defecto.
- `capture.cjs`, `clerk-fixture.tsx`: montaje sintético de capturas, conservado fuera del producto.
- `build.log`: exportación web final. `build-all.log`: verificación multiplataforma.

No se enviaron estos resultados ni información interna a Linear. No se hicieron commits, push ni despliegues.

## Archivos modificados

| Archivo | Cambio cromático |
|---|---|
| `mobile/apps/clientes/lib/colors.ts` (nuevo) | Roles GO, tintes y variables de apariencia de acceso web |
| `mobile/apps/clientes/app/_layout.tsx` | Apariencia GO del aviso de actualización |
| `mobile/apps/clientes/app/explorar.tsx` | Fondos neutros, control de agregar y velo del modal |
| `mobile/apps/clientes/app/perfil.tsx` | Fondo, tarjetas, iniciales, textos y separadores |
| `mobile/apps/clientes/app/ayuda/[orderId].tsx` | Error y confirmación semánticos |
| `mobile/apps/clientes/components/discovery-ui.tsx` | Reexporta la paleta GO, navegación y contador |
| `mobile/apps/clientes/components/home-ui.tsx` | Banner, secundarios, iniciales y superficies |
| `mobile/apps/clientes/components/home-header.tsx` | Contador neutro |
| `mobile/apps/clientes/components/cart-ui.tsx` | CTA carbón, secundarios neutros y semántica de éxito |
| `mobile/apps/clientes/components/orders-ui.tsx` | CTA, progreso, historial y selección |
| `mobile/apps/clientes/components/search-ui.tsx` | Tintes, foco, resultados y vacíos |
| `mobile/apps/clientes/components/order-ui.tsx` | Acción principal compartida dentro de GO |
| `mobile/apps/clientes/components/empty-state.tsx` | CTA de vacíos |
| `mobile/apps/clientes/components/section-state.tsx` | Reintentos neutros |
| `mobile/apps/clientes/components/address-sheet.tsx` | Velo centralizado |
| `mobile/apps/clientes/components/customer-sign-in.web.tsx` | Variables cromáticas de acceso |
| `mobile/packages/ui/src/app-version-gate.tsx` | Apariencia opcional, sin alterar los valores por defecto |
| Este documento | Alcance, evidencia y límites |

Las pantallas que no necesitan edición directa heredan el ajuste de los componentes y roles comunes de GO. Ningún archivo modificado supera 500 líneas. Los dos archivos mayores son `discovery-ui.tsx` y `search-ui.tsx`; no se hizo un refactor de pantallas.

## Incidencias y límites pendientes

- La validación visual corresponde a **Expo web**. No se declara verificación en dispositivo físico Android/iOS, lector de pantalla nativo o build EAS instalable.
- No se conectaron cuentas reales a Clerk. El proveedor externo y la API se simularon únicamente en el montaje de capturas; no se certifica visualmente el widget externo real de acceso ni el teclado/OTP nativo.
- No se conectó el frontend a producción ni se probaron operaciones comerciales reales. Los comercios/productos se identifican como demo y la cuenta es sintética.
- La configuración temporal de Metro usada para las capturas fue eliminada y el servidor de QA se detuvo antes de exportar la versión final.
- Las advertencias de consola observadas en Expo web se refieren a React DevTools y opciones `NO_COLOR`/`FORCE_COLOR`; no son excepciones JavaScript de las pantallas.
- No se resolvieron incidencias de otras misiones ni se alteró el árbol de trabajo preexistente fuera de estos archivos.
