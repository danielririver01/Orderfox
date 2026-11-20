# Carrito de compras: referencia de Stitch

> **Decisión actual:** domicilio gratis desde $40.000 en productos, inclusive; Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo, el cliente paga el domicilio completo. Sin cargo adicional obligatorio al comercio; el repartidor recibe íntegro lo ofrecido. Por debajo del umbral: zona de promesa $5.000 hasta 2 km + $700 por km adicional iniciado; cobertura extendida $6.500 hasta 2 km + $900 por km adicional iniciado. Mapa e integración y liquidación requieren validación. No reactivar tarifas históricas. Ver `TARIFAS-V1.md`.

**Estado al 11 de noviembre de 2026.** Daniel aprobó el carrito simplificado con fotos cuadradas pequeñas. Velzia GO lo conecta a la cotización y confirmación de pedidos de domicilio en VLZ-57. La recogida queda visible como no disponible mientras se definen sus reglas por comercio.

## Referencia recibida

[Captura del carrito](referencias/carrito-stitch.png) y [proyecto de Stitch — recogida en local](https://stitch.withgoogle.com/projects/12169066038699855478?node-id=16587caba9b0492ba111f1b72e9cc6cc). Muestra un carrito de Ramen House con productos, opciones de entrega o recogida, instrucciones, cupón, resumen, medio de pago y botón de pedido. Los textos, importes en dólares y datos del ejemplo no son condiciones ni precios reales de Velzia.

Daniel indicó el archivo de Drive [carrito de compras.zip](https://drive.google.com/file/d/1To2AxwYZspcmwWWZwNsOL0M-1MMMFO5-/view). Se extrajeron el [HTML original](prototipo-stitch/carrito/stitch-original.html.txt), la [captura del ZIP](prototipo-stitch/carrito/stitch-referencia.png) y la [guía de diseño](prototipo-stitch/carrito/stitch-design.md). Corresponde al carrito con recogida seleccionada y precios de ejemplo en COP. La captura del ZIP muestra la parte superior de la pantalla; la captura compartida por Daniel permite consultar además la parte inferior.

El ZIP no incluye las dos fotografías de productos por separado: el HTML las enlaza a Google y su descarga falló en este entorno. No se ha comprobado su carga en el dispositivo de Daniel. Todavía no hay adaptación navegable ni comparación visual completa, ni una pantalla separada de domicilio en este paquete. No alterar pantallas ya aprobadas unilateralmente.

## Acuerdos previos aplicables y puntos por aclarar

- El carrito inicial corresponde a **un comercio por compra**. Los productos sencillos se agregan directamente; los que tienen opciones se configuran antes.
- Mostrar valores en pesos colombianos como ejemplos, sin presentar la captura en dólares como conversión real. El domicilio debe ser claro para el cliente cuando esté cotizado; el importe histórico de $4.500 no es la tarifa vigente ni el pago al repartidor.
- **Decisión de Daniel:** el cliente podrá elegir entre domicilio y recoger en el local. La pantalla muestra recogida seleccionada a modo de ejemplo; cómo operan disponibilidad, horarios y detalles por comercio queda por diseñar y validar, sin dar por aprobada la pantalla completa.
- La captura y el enlace muestran una tarifa de servicio: no asumir que crea un cobro adicional aprobado. Su tratamiento queda pendiente de aclaración con Daniel.
- Cupones, pago y datos mostrados en la captura son ilustrativos; no implican que el flujo, su liquidación o una tarjeta estén implementados. La pantalla de producto con opciones sigue pendiente de revisión.
