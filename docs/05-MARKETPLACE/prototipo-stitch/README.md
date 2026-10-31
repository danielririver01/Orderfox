# Inicio de Stitch: maqueta en revisión

Base separada de la maqueta anterior, creada a partir del paquete de Inicio compartido por Daniel. Daniel aprobó la dirección del Inicio con la flecha para volver arriba; se conserva la composición de Stitch y se incorporan los ajustes solicitados por él. La comparación completa con las fotos originales sigue pendiente. **Datos, comercios, promociones, precios y tiempos son ejemplos; no hay pedidos, pagos ni descuentos reales.**

## Ajustes solicitados

- Una referencia de entrega seleccionable entre Casa y Trabajo ficticios; agregar dirección y usar ubicación actual son opciones de muestra aún no implementadas. No solicita ubicación ni calcula proximidad.
- La lupa de la navegación inferior abre una búsqueda local de muestra; Perfil también está en la barra inferior. En la cabecera, un diamante abre una presentación de HOTS, prevista para cupones comprables, sin pagos reales. «Ver más» es la quinta tarjeta de la fila y abre una lista de categorías de muestra.
- Banner sin Prime ni envío gratuito; importe de domicilio de ejemplo en COP; la dependencia de la distancia se documenta internamente. Se eliminaron la garantía y referencias a Barcelona y euros.
- El Inicio ofrece una flecha para volver arriba y carga más tarjetas ficticias al desplazarse; repite los ejemplos para simular continuidad; no hay datos reales ni ranking. En navegadores sin detección automática hay un botón para cargar más.
- La selección de dirección es solo en memoria y no cambia el catálogo. Los demás controles originales no están conectados a recorridos reales. Son pantallas de revisión, no una aplicación completa.

## Pantalla del comercio

`comercio/` adapta el HTML original de Ramen House y la nueva captura que compartió Daniel (`stitch-comercio-ajustado-referencia.png`). Se accede desde su tarjeta destacada; volver regresa a Inicio. Conserva la portada, ficha, categorías, productos y barra del carrito. La cabecera simplificada, la portada sin etiquetas y la ficha sin el bloque inferior siguen la nueva captura; no hay Prime ni garantía y los precios son ficticios en COP. Las cinco fotos siguen enlazadas a las fuentes originales y no cargan en este entorno. Daniel aprobó esta pantalla como maqueta; otras pantallas siguen pendientes de revisión.

La selección rápida de productos y el carrito son **simulaciones de sesión** compartidas entre Inicio y comercio: empiezan vacíos y permiten vaciarse. La barra aparece desde el primer producto, muestra el subtotal sin domicilio y vuelve a ocultarse al vaciar el carrito. La personalización de Shoyu Ramen es solo un ejemplo; no hay checkout ni pedidos/pagos reales. Las categorías sin productos de ejemplo muestran un estado vacío. Compartir y otros controles no están conectados. `cart-demo.js` contiene solo el carrito ficticio; pruebas de comercio: `node comercio/test-fidelidad.cjs` y `comercio/test-comercio.cjs` con Playwright y el servidor.

## Pantalla de producto con opciones

Daniel acordó que la personalización aparezca solo cuando un producto tenga opciones; los productos sencillos pueden agregarse directamente. `producto/` reproduce el ejemplo de Shoyu Ramen de Stitch y está pendiente de revisión: tamaño, extras opcionales, picante y notas son datos ficticios de ese producto, no campos impuestos a otros comercios. Los extras pagos comienzan desmarcados para que no se añadan cargos sin selección. El subtotal y el carrito son de sesión; no se envían notas ni pedidos reales y no hay validación de alergias. La foto y el logo del HTML original no cargan en este entorno; no se sustituyeron. Ver `PANTALLA-PRODUCTO-STITCH.md` para alcance y límites.

## Archivos y limitaciones

- `stitch-original.html.txt`, `stitch-captura.png` y `stitch-design.md`: exportación inicial conservada para comparar. `stitch-inicio-ajustado-referencia.png` es la captura posterior compartida por Daniel. `index.html` contiene la adaptación actual.
- `stitch.css`: utilidades Tailwind 3.4.17 compiladas con la configuración original. `tailwind.css` y `tailwind.config.cjs` permiten regenerarlas. `adaptacion.css` contiene las fuentes locales y ajustes puntuales; la fuente Tinos es una aproximación a la letra con serifas que aparece en la captura (el HTML exportado declara Plus Jakarta Sans); `maqueta.js`, las interacciones simuladas; `feed.js`, la carga progresiva ficticia; `scroll-top.js`, la flecha para volver arriba.
- Las siete fotos conservan las URL originales. En este entorno fallan al cargarse; el ZIP incluye una captura, **no las fotografías individuales**. No se sustituyeron por otras. El resultado no puede validarse visualmente hasta disponer de las imágenes originales y comparar la tipografía contra la captura. El navegador del usuario podría cargar esas URL, pero no se ha verificado.

Para servir la carpeta junto con sus recursos compartidos, ejecutar desde `docs/05-MARKETPLACE`: `python3 -m http.server` y abrir `/prototipo-stitch/`. Para regenerar el CSS con una instalación temporal de Tailwind 3.4.17: `tailwindcss -c tailwind.config.cjs -i tailwind.css -o stitch.css --minify`. Prueba de contenido: `node test-original.cjs`.
