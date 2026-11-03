# Revisión de diseños Stitch 4, 5 y 6

**Estado:** referencias compartidas por Daniel para revisión. No constituyen aprobación de pantallas, condiciones comerciales ni implementación. Se conservan HTML, captura y guía originales de cada ZIP en `referencias/disenos-stitch-4-5-6/`; se normalizó únicamente el espacio al final de líneas en las guías y en el HTML del ZIP 6. No se modificaron las pantallas existentes.

## 4 — Carrito para recoger

Fuente: [ZIP 4](https://drive.google.com/file/d/1-Y9BeoP4uGJDUG7ieqyGIv4KoxNmI_vt/view). El HTML es idéntico al del `carrito de compras.zip` revisado previamente; se conserva la captura de este ZIP por separado. Muestra carrito de Ramen House, selector de domicilio o recogida y resumen. Daniel ya decidió que el cliente pueda elegir ambas modalidades; no se aprobó todavía todo el diseño o su funcionamiento. El ejemplo muestra una tarifa de servicio que no debe interpretarse como un cobro aprobado. La dirección y precios son ficticios.

## 5 — Confirmar recogida / autorizar a otra persona

Fuente: [ZIP 5](https://drive.google.com/file/d/1oy8HfZu4y67pHOV7ojotD_J1OYiCBoTT/view). La captura muestra un panel para autorizar a otra persona y se corta después del comienzo del formulario: no permite evaluar visualmente los campos inferiores. En el HTML aparecen nombre, tipo y número de documento, teléfono, opción de guardar, documento original, QR y mensaje de PIN por SMS. **Decisión de Daniel:** el cliente podrá autorizar a otra persona para recoger su pedido. El comprador compartirá un código de recogida con esa persona y el comercio lo verificará al entregar. La dirección acordada es simplificarlo sin pedir cédula ni teléfono por defecto; no exigir QR o SMS solo porque aparecen en Stitch. La seguridad y los detalles de generación, entrega y validación del código siguen pendientes de diseño. Esta decisión no aprueba el formulario completo ni implica que la función esté implementada. El texto contiene datos ficticios de Bogotá, no reglas ni pedidos reales.

## 6 — Confirmar pedido y pago a domicilio

Fuente: [ZIP 6](https://drive.google.com/file/d/1DSJ8Pvozl6SyMSbuMJGXpLQcayMcmjFy/view). La captura muestra solo la parte superior; el HTML también contiene medios de pago, saldo «Velzia Pay Cash», propina, detalle de importes y opciones de factura. Son contenidos de la propuesta, no métodos disponibles ni funciones aprobadas. El ejemplo precarga una propina de $4.000; en la implementación debe respetarse la elección del cliente y la decisión previa de que el 100% de propinas vaya al repartidor; el valor predeterminado está pendiente de definir con Daniel.

**Puntos de discusión, sin modificar el diseño unilateralmente:**

- Ubicación, dirección, tiempos, marca de tarjeta y precios del ejemplo son ficticios. La ubicación de referencia del piloto es Riosucio. El domicilio depende de la cotización; $4.500 es base o ejemplo, no tarifa fija ni pago del repartidor.
- El cargo «tarifa operativa» no ha sido aprobado como cobro adicional. Cupones, métodos de pago, saldos y facturación requieren definición y validación antes de hacerse reales. Un saldo tipo billetera debe revisarse con el esquema sin custodia y con Mercado Pago; no se da por viable o descartado.
- El HTML contiene una promesa de «Garantía Velzia de Entrega Caliente»; Daniel ya había pedido retirar afirmaciones de garantía. No reintroducirla por estar en una captura nueva. Tampoco afirmar seguridad absoluta o tiempos sin sustento.
- El botón muestra una animación de éxito simulada: no demuestra pago ni pedido confirmado. La implementación solo deberá confirmar con respuesta real, gestionando estados pendientes o inciertos.
- En el cálculo de ejemplo del HTML: $105.000 + $4.900 + $3.200 − $12.000 + $4.000 = $105.100 con el saldo desactivado. Si se activa el saldo ficticio de $15.000, el ejemplo debe mostrar $90.100; son ejemplos, no tarifas aprobadas.

## Siguiente paso

Revisar con Daniel las propuestas pantalla por pantalla. El diseño completo del mapa/dirección y el estado del carrito para domicilio no aparecen como pantallas separadas en estos tres ZIP. Las fotos individuales enlazadas en el HTML no vienen dentro de los ZIP; no se sustituyeron. La captura 5 está parcialmente tapada y la 6 recortada, por lo que la información inferior se identificó en el HTML, no mediante una comparación visual completa.
