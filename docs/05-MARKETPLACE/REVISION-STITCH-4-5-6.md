# Revisión de diseños Stitch 4, 5 y 6

**Estado:** referencias compartidas por Daniel para revisión. No constituyen aprobación de pantallas, condiciones comerciales ni implementación. Se conservan referencias de los ZIP 4 y 6 en `referencias/disenos-stitch-4-5-6/`. El diseño 5 fue reemplazado por la nueva confirmación de recogida a petición de Daniel. Los recursos de texto archivados tienen normalizado únicamente el espacio al final de líneas. No se modificaron las pantallas existentes.

## 4 — Carrito para recoger

Fuente: [ZIP 4](https://drive.google.com/file/d/1-Y9BeoP4uGJDUG7ieqyGIv4KoxNmI_vt/view). El HTML es idéntico al del `carrito de compras.zip` revisado previamente; se conserva la captura de este ZIP por separado. Muestra carrito de Ramen House, selector de domicilio o recogida y resumen. Daniel ya decidió que el cliente pueda elegir ambas modalidades; no se aprobó todavía todo el diseño o su funcionamiento. El ejemplo muestra una tarifa de servicio que no debe interpretarse como un cobro aprobado. La dirección y precios son ficticios.

## 5 — Confirmar recogida / autorizar a otra persona

**Reemplazado a petición de Daniel:** el antiguo diseño 5 se retiró de las referencias locales del proyecto. A petición posterior de Daniel, el ZIP anterior en Google Drive se movió a la papelera; la nueva versión se conservó. La referencia nueva viene de [Confirmacion_recogida.zip](https://drive.google.com/file/d/1fapfH4Aow6I8bKw6zrXRWHGDmQOZ9VzH/view), con [HTML](referencias/confirmacion-recogida/codigo-original.html.txt) y [guía](referencias/confirmacion-recogida/guia-diseno.md) archivados.

**Decisión de Daniel:** el cliente podrá autorizar a otra persona para recoger su pedido. El comprador comparte un código con ella y el comercio lo verifica al entregar, sin pedir cédula ni teléfono por defecto. El HTML nuevo presenta un código, botón de compartir, WhatsApp opcional y nombre opcional; no incluye campos obligatorios de cédula, teléfono, QR o SMS. La seguridad y los detalles reales de generación y validación del código siguen pendientes de diseño; no hay función implementada.

**Limitación de revisión:** la captura incluida en este ZIP es idéntica byte a byte a la del diseño 5 anterior y muestra el formulario antiguo, no el HTML nuevo. No sirve para aprobar visualmente la nueva versión. Se revisó el contenido del HTML, no se verificó su apariencia ni las acciones de compartir en el teléfono. El HTML muestra un código `VZ-4892` y también un PIN `4892`; conviene aclarar para evitar que parezcan dos claves distintas. Muestra números de pedido distintos (`VZ-8492` y `VZ-8942`) y ubicación de ejemplo en Bogotá; no son datos reales. El botón de copiar afirma éxito sin comprobar el resultado: corregir ese comportamiento al implementar, sin cambiar la referencia original.


## 6 — Confirmar pedido y pago a domicilio

Fuente: [ZIP 6](https://drive.google.com/file/d/1DSJ8Pvozl6SyMSbuMJGXpLQcayMcmjFy/view). La captura muestra solo la parte superior; el HTML también contiene medios de pago, saldo «Velzia Pay Cash», propina, detalle de importes y opciones de factura. Es una referencia anterior, no una pantalla final aprobada ni una funcionalidad implementada.

**Decisión para rediseñar la pantalla 6:** Daniel aceptó la propuesta de revisión de compra: mostrar el comercio, productos, cantidades y opciones editables; distinguir domicilio con dirección confirmada y costo calculado de recogida con ubicación del comercio y, si aplica, código de recogida para otra persona; mostrar antes de pagar los importes aplicables y el total. Usar Mercado Pago como proveedor previsto, con medios concretos sujetos a validación. El domicilio no se cobra en recogida. En domicilio, la propina es voluntaria y comienza en $0; el cliente puede elegir otro importe y el 100% va al repartidor. El cupón se refleja cuando corresponda. Por ahora no se agrega tarifa operativa al cliente ni cartera o saldo Velzia Pay a esta propuesta; eso no descarta estudiar una cartera más adelante. No afirmar que una compra o pago está confirmado sin confirmación real. Esta decisión no aprueba aún un rediseño visual concreto ni activa funciones.

**Puntos de discusión, sin modificar el diseño unilateralmente:**

- Ubicación, dirección, tiempos, marca de tarjeta y precios del ejemplo son ficticios. La ubicación de referencia del piloto es Riosucio. El domicilio depende de la cotización; $4.500 es base o ejemplo, no tarifa fija ni pago del repartidor.
- La tarifa operativa adicional y la cartera no forman parte de la propuesta actual. Cupones, medios concretos y facturación requieren validación antes de hacerse reales; una eventual billetera futura debe revisarse con el esquema sin custodia y con Mercado Pago.
- El HTML contiene una promesa de «Garantía Velzia de Entrega Caliente»; Daniel ya había pedido retirar afirmaciones de garantía. No reintroducirla por estar en una captura nueva. Tampoco afirmar seguridad absoluta o tiempos sin sustento.
- El botón muestra una animación de éxito simulada: no demuestra pago ni pedido confirmado. La implementación solo deberá confirmar con respuesta real, gestionando estados pendientes o inciertos.
- En el cálculo de ejemplo del HTML: $105.000 + $4.900 + $3.200 − $12.000 + $4.000 = $105.100 con el saldo desactivado. Si se activa el saldo ficticio de $15.000, el ejemplo debe mostrar $90.100; son ejemplos, no tarifas aprobadas.

## Siguiente paso

Revisar con Daniel las propuestas pantalla por pantalla. El diseño completo del mapa/dirección y el estado del carrito para domicilio no aparecen como pantallas separadas en estos tres ZIP. Las fotos individuales enlazadas en el HTML no vienen dentro de los ZIP; no se sustituyeron. La captura del nuevo ZIP 5 corresponde a la versión antigua y la 6 está recortada; la información adicional se identificó en el HTML, no mediante una comparación visual completa.
