# Misión 03 — personalización de productos de Velzia GO

24 de noviembre de 2026. Implementación de la experiencia soportada por el contrato existente, sin rediseñar el catálogo, modificar backend ni crear otro sistema de adicionales.

## Contrato inspeccionado y pendientes

El menú de `marketplace_discovery_service.get_store_detail` expone descripción, fotografía y una lista plana `modifiers` con `id`, `name` y `price`; únicamente devuelve modificadores activos. El tipo `MarketplaceProduct` del cliente y el esquema Product de `api_marketplace.py` representan ese mismo contrato. El modelo `Modifier` tiene producto, comercio, nombre, precio extra y estado activo: no define grupos ni obligatoriedad.

El validador de `marketplace_cart_service.py` permite `modifier_ids=[]`, rechaza duplicados y comprueba que cada adicional esté activo y pertenezca al producto. Valora producto más adicionales, multiplicado por cantidad. Los límites vigentes son 99 unidades por selección y 50 selecciones por carrito.

**Pendiente por contrato inexistente:** grupos definidos por el comercio, opciones obligatorias, selección única y mínimos/máximos por grupo. No se crean campos, reglas, opciones ficticias ni ejemplos obligatorios que aparenten estar soportados. Para implementarlos hacen falta un contrato aprobado, persistencia y validación de servidor consistentes. No se modificó backend para resolver ese pendiente.

La presentación actual agrupa la lista real en **Adicionales · Opcionales**. Es un grupo visual, no un nuevo modelo de adicionales. Elegir ninguno o varios es válido según la validación actual.

## Experiencia implementada

- Producto simple: conserva el botón Agregar y el flujo directo existente.
- Producto con adicionales: muestra Personalizar en el catálogo; sus controles ya no saturan la lista del comercio.
- Detalle modal: fotografía protagonista con respaldo si falta, nombre, descripción cuando existe, precio base, adicionales y cantidad. Cerrar descarta el borrador sin modificar el carrito.
- Precio dinámico: se reutiliza `lineUnitPrice`; el botón inferior fijo muestra cantidad en su nombre accesible y precio total. Las casillas admiten activación/desactivación y estado accesible.
- Cantidad: mínimo 1, con máximo disponible de la selección, descontando las unidades ya presentes en el carrito. Se impide agregar otra selección cuando se alcanza el límite vigente de 50.
- Confirmación: valida disponibilidad, estado del carrito, pertenencia de los identificadores al producto, ausencia de duplicados y cantidad antes de agregar. El servidor conserva sus validaciones finales, sin cambios.
- Comercio distinto: se conserva la confirmación explícita de vaciar y agregar; Conservar carrito no modifica el pedido anterior.
- Integración: se añade la cantidad elegida en una sola actualización de `CartProvider`, con los identificadores reales de los adicionales. Selecciones iguales se combinan; distintas se mantienen separadas.
- El carrito compacto aprobado permanece intacto y refleja inmediatamente el resultado al regresar al catálogo.

Se mantienen Plus Jakarta Sans, superficies neutras, controles carbón y área segura del dispositivo. El footer del detalle queda fuera del scroll, con área segura inferior propia; sus controles no tapan los últimos adicionales. No se añade navegación general dentro del modal ni se modifica la de la tienda.

## Archivos

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/components/product-customization.tsx` | Nuevo detalle modal, selección, cantidad, validación y CTA fijo. |
| `mobile/apps/clientes/app/tienda/[storeId].tsx` | Abre el detalle de personalizables y retira casillas en línea; conserva agregado directo y carrito compacto. |
| `mobile/apps/clientes/lib/cart.tsx` | Añade cantidad opcional a la operación existente `add`, con valor predeterminado 1; centraliza la clave canónica. No cambia reglas ni formato de solicitudes. |
| `tests/browser/go_product_customization.cjs` | Contratos y capturas de la personalización. |
| `tests/browser/go_store_cart_bar.cjs` | Adapta las interacciones de regresión al detalle nuevo, conservando los resultados esperados del carrito compacto. |
| Este documento | Alcance, resultados y capacidades pendientes. |

La comparación de hashes registra solo la ruta de tienda y `lib/cart.tsx` modificados entre los 109 archivos existentes examinados de GO; los otros 107 permanecen idénticos. El componente de detalle es nuevo. No se modifican Inicio, Explorar, Buscar, Carrito, el componente de carrito compacto, APIs, modelos, otras aplicaciones, imágenes, fuentes ni dependencias. Sin commits, push ni misiones posteriores.

## Validación real

- Test previo: el catálogo tenía dos casillas en línea, frente a las cero requeridas por el nuevo flujo (`2 !== 0`). Evidencia: `contracts-red.log`.
- Personalización: **13 grupos aprobados**, salida 0 y cero errores JavaScript registrados. Comprueban producto simple, apertura de detalle, descripción, precio base y adicionales, incremento de cantidad, cálculo dinámico, varios adicionales y deselección, conservación de identificadores/cantidad en el carrito real, combinación de selecciones iguales, separación de distintas, selección opcional vacía, cancelación, límites 99/50, reemplazo de comercio confirmado y fotografía ausente.
- Responsive: dentro de esos grupos se verifican 320 × 568, 390 × 844 y 768 × 1024, con footer fijo, últimos adicionales accesibles y sin desbordamiento horizontal.
- Regresión del carrito compacto: **12 grupos aprobados**, salida 0 y cero errores JavaScript registrados. Mantienen los importes y cantidades de la misión anterior mediante el flujo de personalización vigente, incluidos eliminación, vaciado, navegación, cambio de comercio, límites y tienda cerrada.
- `npm run typecheck` desde `mobile/`: aprobado en clientes, comercios y repartidores.
- Exportación final de producción web, Android e iOS: `expo export --platform all --max-workers 2`, salida 0, una vez retirado el alias de identidad de QA. Evidencia: `build-all.log` y `export-all/` en la carpeta de artefactos. Compilar no equivale a validar en dispositivo físico.
- `node --check` en ambos archivos de pruebas y `git diff --check` sobre los archivos de esta misión.

No se declara probado un grupo obligatorio o un límite por grupo: no existe en el contrato actual. La propiedad de los modificadores y la cantidad en el carrito se comprueban desde su persistencia real en `sessionStorage`, además del precio presentado; no se sustituyen las funciones del carrito por mocks.

## Capturas y entorno

- [Revisión consolidada del catálogo, detalle y estados](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-product-customization-20261124/revision-personalizacion.html).
- [Detalle: Queso, dos unidades, total $52.000](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-product-customization-20261124/detail-options-quantity.png).
- [Catálogo con personalización aplicada y carrito compacto](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-product-customization-20261124/catalog-customized-cart.png).

Capturas reales de Expo web, con productos, adicionales e identidad identificados como sintéticos. Se utilizan únicamente para verificar el contrato; no son ofertas comerciales. El arnés intercepta la API en 5999 y usa Expo QA en 8087, `EXPO_NO_DOTENV=1` y `EXPO_OFFLINE=1`. Solo se permiten fuera de localhost las imágenes públicas existentes de Unsplash, conservadas en caché. No se usan cuentas comerciales, bases de datos, pedidos ni pagos reales.

Se conserva en la carpeta de artefactos la fixture de identidad usada exclusivamente para QA. El alias temporal de Metro se retiró y el servidor se detuvo al terminar. Para repetir, iniciar ese QA con la fixture y ejecutar `node tests/browser/go_product_customization.cjs` y `node tests/browser/go_store_cart_bar.cjs`, configurando `PLAYWRIGHT_MODULE`, `CHROMIUM_PATH` y `GO_VISUAL_ARTIFACTS` de la instalación local existente. No se instalan herramientas.

Pendientes de validación física: Android/iOS, áreas seguras reales y lector de pantalla. No se ejecuta la suite Python porque no hay cambios de backend. La cotización y validación final de precios/stock siguen en el flujo de compra existente; la interfaz del carrito no se rediseña ni se añaden allí controles para editar personalizaciones en esta misión.
