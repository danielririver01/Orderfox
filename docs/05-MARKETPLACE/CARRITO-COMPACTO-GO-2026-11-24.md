# Misión 02 — carrito compacto en la tienda de Velzia GO

24 de noviembre de 2026. Alcance autorizado: una barra fija de carrito en el detalle del comercio, sin rediseñar el catálogo ni modificar otras vistas.

## Implementación

La tienda ya tenía un footer fuera del `ScrollView` para una confirmación temporal de 4,2 segundos. Se reutiliza ese espacio para una barra persistente que sustituye la confirmación. No se añade una superposición absoluta: el footer reserva altura y reduce el área desplazable, de modo que los últimos productos pueden seguir alcanzándose.

La barra aparece solo si `CartProvider` contiene unidades del comercio indicado por la ruta. Lee el mismo contexto, sin crear estado de carrito adicional. Muestra suma de unidades y subtotal calculado mediante `lineUnitPrice`, cantidades y `money`, incluyendo los extras seleccionados. No incluye ni inventa domicilio, impuestos o cargos: la cotización y el checkout permanecen en el carrito existente.

Toda la barra abre `/carrito`. Los cambios de ese carrito actualizan el contexto compartido y el resumen, incluida su desaparición al eliminar la última unidad. No hay temporizador que oculte el resumen mientras haya productos. Se conservan las restricciones existentes: límite de 99 unidades por línea, comercio cerrado y confirmación antes de reemplazar un carrito de otro comercio.

Diseño: fondo carbón aprobado, texto blanco, radio 18 dp, mínimo 60 dp de alto y Plus Jakarta Sans. Usa el pictograma oficial Lucide `shopping-basket.png` ya instalado, tintado en blanco; no se dibuja un icono ni se instala una biblioteca. El enlace tiene nombre accesible con unidades/subtotal y actualización anunciable. La barra queda encima de la navegación existente; las áreas seguras laterales e inferior siguen gestionadas por `OrderScreen` y `BottomNavigation`.

## Archivos

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/components/store-cart-bar.tsx` | Componente nuevo: presentación del estado existente y enlace al carrito. |
| `mobile/apps/clientes/app/tienda/[storeId].tsx` | Integra el componente en el footer; retira la confirmación temporal y su callback visual. |
| `tests/browser/go_store_cart_bar.cjs` | Pruebas de interacción, persistencia del resumen, restricciones y tamaños móviles. |
| Este documento | Resultado, capturas y límites. |

De los 108 archivos existentes de GO registrados antes del cambio, solo se modifica la ruta de tienda; los otros 107 permanecen idénticos. El componente es nuevo. `lib/cart.tsx`, `OrderScreen`, Inicio, Explorar, Buscar, Rider, Hub, backend, APIs, imágenes y dependencias permanecen intactos. No se hicieron commits ni push ni se avanzó a otras misiones.

## Escenarios comprobados

| Escenario | Resultado observado |
|---|---|
| Carrito vacío | No se dibuja la barra. |
| Primera unidad con extra de $2.000 sobre producto de $24.000 | 1 unidad, subtotal $26.000. |
| Dos unidades anteriores y otra línea de $18.000 | 3 unidades, subtotal $70.000; sigue visible tras 4,5 segundos. |
| Aumentar desde el carrito existente | 4 unidades, $96.000 al volver a la tienda mediante su navegación. |
| Disminuir y eliminar una línea | 2 unidades, $52.000. |
| Eliminar la última unidad | El carrito queda vacío y la barra desaparece al volver sin reiniciar la app. |
| Visitar otro comercio y conservar el carrito anterior | Barra oculta; el comercio del carrito persistido no cambia. |
| Confirmar «Vaciar y agregar» en el otro comercio | Barra visible para ese comercio, 1 unidad y $10.000; se verifica el identificador persistido. |
| 320 × 568, 390 × 844 y 768 × 1024 | Barra estable al desplazar; último botón del catálogo queda por encima; sin desbordamiento horizontal. |
| Límite existente de 99 unidades | Se mantiene en 99, con subtotal $2.574.000 incluyendo extra. |
| Comercio cerrado con carrito previo | No permite agregar; conserva acceso al carrito existente y su resumen. |

## Ejecución real

- Test previo: después de agregar una unidad con extra, no existía la barra persistente requerida. El contrato falló esperando `store-cart-bar`; captura anterior y `contracts-red.log` conservados.
- Ejecución final: **12 grupos aprobados**, salida 0 y cero errores JavaScript registrados. Se ejercitan `CartProvider`, navegación y controles reales de cantidad; no se simula la lógica del carrito.
- `npm run typecheck` en `mobile/`: aprobado para clientes, comercios y repartidores.
- Exportación final de producción web, Android e iOS con `expo export --platform all --max-workers 2`: salida 0, tras retirar el alias temporal de identidad. Evidencia: `build-all.log` y `export-all/`. No sustituye una comprobación en dispositivo físico.
- `node --check tests/browser/go_store_cart_bar.cjs` y `git diff --check` sobre los archivos de esta misión.

Expo conserva pantallas previas ocultas en su pila. El primer recorrido de ida/vuelta detectó dos nodos del resumen; se corrigió el selector de la prueba para comprobar el enlace accesible de la pantalla visible. No se modificó producción por ese detalle del arnés.

## Capturas

- [Revisión consolidada, ocho capturas y antes/después](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-cart-compact-20261124/revision-carrito.html).
- [Tienda con tres unidades y subtotal de $70.000](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-cart-compact-20261124/03-multiple.png).
- [Pantalla pequeña: último producto accesible](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-cart-compact-20261124/store-320.png).

Los datos e identidad de las capturas son sintéticos, no ofertas ni cuentas reales. En la misma carpeta se conservan registros, contratos JSON y verificación de alcance por hashes.

## Entorno y limitaciones

Chromium con emulación táctil y Expo QA local 8087; API interceptada local 5999. Se usa un sustituto de identidad externo exclusivamente para las pruebas, permitiendo ejercitar el carrito autenticado sin cuentas comerciales. `EXPO_NO_DOTENV=1` y `EXPO_OFFLINE=1`; destinos externos bloqueados salvo las fotografías públicas existentes de Unsplash, almacenadas en caché. No se levantan backend ni bases de datos ni se generan pedidos o pagos.

El archivo temporal de Metro para la identidad sintética se retiró y el servidor QA se detuvo al finalizar. Para repetir, iniciar ese entorno QA con `clerk-fixture.tsx` conservado en la carpeta de artefactos y ejecutar `node tests/browser/go_store_cart_bar.cjs`, con `PLAYWRIGHT_MODULE`, `CHROMIUM_PATH` y `GO_VISUAL_ARTIFACTS` apuntando a la instalación local existente. El arnés no se incorporó a CI ni instala herramientas.

No se verificó en dispositivos Android/iOS físicos ni con lector de pantalla real; las áreas seguras se preservan por composición, con validación física pendiente. No se ejecutó la suite Python porque no se modificó backend. Los importes se derivan del estado vigente del carrito; la validación de precios y cotización del servidor sigue en el flujo existente de compra.
