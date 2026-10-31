# Pantalla de comercio: Ramen House de Stitch

**Estado:** pantalla de comercio aprobada por Daniel el 30 de octubre de 2026. Se parte del HTML y la captura de Ramen House del paquete de Stitch y de la nueva captura ajustada que compartió después. El Inicio previamente aprobado se conserva y su tarjeta destacada de Ramen House abre esta pantalla.

## Base y adaptaciones

Se conservan la estructura de portada, tarjeta del comercio, indicadores, categorías horizontales, cuatro productos y barra flotante del carrito. La nueva captura de Daniel simplifica la cabecera (sin logo, con el texto «Merchant Storefront»), retira las etiquetas sobre la portada y elimina el bloque bajo el horario. Se aplicaron esos cambios, sin reintroducir la afirmación de garantía ni Velzia Prime. Se representan valores ficticios en pesos colombianos, sin pretender que sean precios ni conversiones reales; el domicilio se mantiene como ejemplo, no como cálculo. La barra de subtotal continúa oculta hasta agregar un producto, según la corrección previa de Daniel, aunque su captura muestre dos productos de ejemplo.

Las cinco fotografías de la portada y productos conservan sus enlaces originales. No se pudieron cargar desde el entorno de prueba y el ZIP proporcionado no contiene las imágenes por separado. Tampoco se ha verificado su carga en el teléfono de Daniel, así que la comparación visual completa permanece pendiente. La captura fuente, el HTML de referencia (con espacios finales normalizados) y la nueva captura `stitch-comercio-ajustado-referencia.png` se conservan en `prototipo-stitch/comercio/`.

## Etiquetas en las tarjetas

Daniel pidió quitar las etiquetas «Top 1», «Especialidad» y «Picante» para no complicar la creación de productos; se retiró también «Entrante», que cumple el mismo papel visual. La maqueta mantiene nombre, descripción, precio y foto, sin esos rótulos. Si es relevante, el comerciante podría indicar que un producto es picante en su descripción; no se ha definido un sistema adicional de etiquetas ni campos obligatorios para la app real. La sección «Popular» sigue la regla acordada más abajo y no depende de una etiqueta introducida por el comerciante.

## Alcance de la maqueta

- Volver al Inicio; seleccionar categorías (Ramen muestra tres productos y las categorías sin ejemplos muestran estado vacío); marcar favorito solo durante la vista.
- Agregar productos al carrito de ejemplo, ver su subtotal y vaciarlo. A solicitud de Daniel, la barra permanece oculta mientras el carrito está vacío y aparece al agregar el primer producto; vuelve a ocultarse al vaciarlo. El mismo carrito ficticio queda en la sesión al volver al Inicio; no incluye domicilio. En este ejemplo, Shoyu Ramen abre la pantalla de opciones y los demás productos se agregan directamente; esto no afirma cuáles opciones existirán en comercios reales.
- No hay checkout, pedidos, pagos, cupones reales, persistencia de cuenta ni datos reales. Las opciones de compartir y el perfil de la cabecera siguen sin recorrido. Las etiquetas de estado, calificación, distancia, tiempo y horario son ejemplos y no se consultan de una tienda real.

La aprobación corresponde a la pantalla de comercio de la maqueta, no a pantallas posteriores ni a una aplicación real. Las fotografías siguen pendientes de comprobación técnica y las funciones simuladas no constituyen una implementación de producto.

## Compartir comercio

Daniel pidió que compartir no obligue a copiar un enlace. Se propone abrir las opciones de compartir del dispositivo para que el cliente elija una aplicación y envíe el comercio directamente; el menú del sistema podría incluir «copiar enlace» como opción secundaria. El botón de la maqueta aún no está conectado y los enlaces de comercio para la aplicación real quedan por implementar.

## Popular en la aplicación real

Daniel aprobó esta regla para la aplicación real:

- Mostrar los productos más pedidos de **cada comercio** durante los últimos **30 días**.
- Contar pedidos **completados**, excluyendo los cancelados, y actualizar el orden **una vez al día**.
- Si un comercio no tiene suficientes pedidos, mostrar su menú normal, sin presentarlo falsamente como popular.
- No mostrar la identidad de los compradores; ningún pago por posición ni suscripción decide el orden de «Popular».

Quedan por definir el umbral de pedidos suficientes y la métrica exacta para ordenar los productos (por ejemplo, número de pedidos que los incluyen o unidades vendidas). En la maqueta actual el orden es fijo; la función real aún no está implementada.
