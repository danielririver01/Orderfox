# Producto con opciones: maqueta de Stitch

**Estado:** preparada para revisión de Daniel; no aprobada. El Inicio y la pantalla de comercio fueron aprobados por separado; esa aprobación no incluye esta pantalla ni una implementación real.

## Recorrido acordado

Daniel aprobó que la personalización aparezca **solo cuando el producto tenga opciones que elegir**. Un producto sencillo puede agregarse directamente con «+», sin obligar al cliente a pasar por la personalización. Que un cliente pueda consultar detalles sin personalizar queda como posibilidad futura, no está definido ni implementado para todos los productos. Las opciones de comida de este ejemplo no se imponen a una farmacia, supermercado ni a otros productos.

En la maqueta, el título o el botón de Shoyu Ramen abre la pantalla de opciones del paquete Stitch; los otros tres productos siguen con agregado directo de ejemplo. Es una demostración local, no un catálogo configurable ni una afirmación de que los comercios reales vendan estos productos o tengan estas opciones.

## Adaptación para revisión

Se guardaron el HTML, la captura y la guía exportados en `prototipo-stitch/producto/`. La pantalla conserva la estructura original de ficha, tamaño, adicionales, nivel de picante, notas y barra inferior. Los precios son ejemplos en COP, sin una conversión monetaria real. Los adicionales pagos empiezan **sin marcar**, para no incorporar cargos sin que el cliente los elija; el tamaño regular viene seleccionado. Se mantiene el máximo de tres extras indicado por Stitch. La barra calcula un subtotal de ejemplo según tamaño, extras y cantidad; no incluye domicilio.

El texto junto a las notas aclara que son de ejemplo y no se envían al comercio. Al agregar, las opciones elegidas y las notas se guardan únicamente en el carrito ficticio de la sesión y pueden revisarse y vaciarse. No se envían al comercio, no generan pedidos ni pagos, y no existe validación de alergias o incompatibilidades. Si no se puede guardar la sesión se muestra un error, sin afirmar que se agregó. La pantalla no define los campos o requisitos finales del formulario del comerciante.

El logotipo y la foto conservan las URL originales de Stitch y no cargaron durante las pruebas en este entorno. No se han sustituido ni se ha confirmado su carga en el dispositivo de Daniel; la fidelidad visual completa sigue pendiente. El botón de compartir no está conectado.
