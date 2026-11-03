# Revisión de diseños Stitch 4, 5 y 6

**Estado:** referencias compartidas por Daniel para revisión. No constituyen aprobación de pantallas, condiciones comerciales ni implementación. Se conserva la referencia del ZIP 4 en `referencias/disenos-stitch-4-5-6/`. Los diseños 5 y 6 fueron reemplazados por las nuevas confirmaciones de recogida y de pedido a petición de Daniel. Los recursos de texto archivados tienen normalizado únicamente el espacio al final de líneas. No se modificaron las pantallas existentes.

## 4 — Carrito para recoger

Fuente: [ZIP 4](https://drive.google.com/file/d/1-Y9BeoP4uGJDUG7ieqyGIv4KoxNmI_vt/view). El HTML es idéntico al del `carrito de compras.zip` revisado previamente; se conserva la captura de este ZIP por separado. Muestra carrito de Ramen House, selector de domicilio o recogida y resumen. Daniel ya decidió que el cliente pueda elegir ambas modalidades; no se aprobó todavía todo el diseño o su funcionamiento. El ejemplo muestra una tarifa de servicio que no debe interpretarse como un cobro aprobado. La dirección y precios son ficticios.

## 5 — Confirmar recogida / autorizar a otra persona

**Reemplazado a petición de Daniel:** el antiguo diseño 5 se retiró de las referencias locales del proyecto. A petición posterior de Daniel, el ZIP anterior en Google Drive se movió a la papelera; la nueva versión se conservó. La referencia nueva viene de [Confirmacion_recogida.zip](https://drive.google.com/file/d/1fapfH4Aow6I8bKw6zrXRWHGDmQOZ9VzH/view), con [HTML](referencias/confirmacion-recogida/codigo-original.html.txt) y [guía](referencias/confirmacion-recogida/guia-diseno.md) archivados.

**Decisión de Daniel:** el cliente podrá autorizar a otra persona para recoger su pedido. El comprador comparte un código con ella y el comercio lo verifica al entregar, sin pedir cédula ni teléfono por defecto. El HTML nuevo presenta un código, botón de compartir, WhatsApp opcional y nombre opcional; no incluye campos obligatorios de cédula, teléfono, QR o SMS. La seguridad y los detalles reales de generación y validación del código siguen pendientes de diseño; no hay función implementada.

**Limitación de revisión:** la captura incluida en este ZIP es idéntica byte a byte a la del diseño 5 anterior y muestra el formulario antiguo, no el HTML nuevo. No sirve para aprobar visualmente la nueva versión. Se revisó el contenido del HTML, no se verificó su apariencia ni las acciones de compartir en el teléfono. El HTML muestra un código `VZ-4892` y también un PIN `4892`; conviene aclarar para evitar que parezcan dos claves distintas. Muestra números de pedido distintos (`VZ-8492` y `VZ-8942`) y ubicación de ejemplo en Bogotá; no son datos reales. El botón de copiar afirma éxito sin comprobar el resultado: corregir ese comportamiento al implementar, sin cambiar la referencia original.


## 6 — Confirmar pedido: versión nueva

Daniel compartió [confirmar_pedido.zip](https://drive.google.com/file/d/1M4-fEtZR5eQI_Y-paq0HyeLjMfEdRjCW/view). Se retiró la referencia local anterior y el ZIP 6 anterior se movió a la papelera de Drive a petición de Daniel. Se conservan el [HTML nuevo](referencias/confirmar-pedido/codigo-original.html.txt), la [captura nueva](referencias/confirmar-pedido/captura-original.png) y la [guía](referencias/confirmar-pedido/guia-diseno.md); en los textos se normalizaron espacios finales. Es una maqueta, no una implementación ni aprobación visual final.

**Acuerdos de Daniel:** revisión de comercio y productos editables; domicilio con dirección confirmada y costo calculado o recogida en local; Mercado Pago previsto con medios concretos por validar; **sin propina en la pantalla de confirmación**, por decisión posterior de Daniel, que reemplaza la propuesta anterior de propina voluntaria; sin tarifa operativa adicional ni cartera en la propuesta actual; no afirmar confirmación sin respuesta real. El domicilio no se cobra si se recoge.

**Revisión visual y del HTML exportado:**

- La captura nueva muestra Riosucio, selección de modalidad, productos, Mercado Pago y desglose; no presenta una cartera ni tarifa operativa como cargos visibles. El ejemplo suma $52.000 + $3.500 − $5.000 + $0 = $50.500. Es ficticio: $3.500 no es una tarifa aprobada y es inferior a la base de $4.500 acordada para el piloto; no usarlo como cotización real.
- La captura y el HTML muestran una línea de propina de $0. **Daniel pidió retirarla de la pantalla**, no añadir un selector. La propuesta anterior de propina voluntaria deja de aplicarse a esta pantalla. El HTML menciona tarjetas, PSE y efectivo vía Mercado Pago, pero esos medios concretos siguen pendientes de validación: no prometerlos por aparecer en una maqueta.
- El HTML contiene dos bloques de JavaScript con declaraciones incompatibles de `currentTip`. Al ejecutar ambos bloques en un mismo contexto, el segundo falla con `SyntaxError: Identifier 'currentTip' has already been declared`; allí se define el cambio de modalidad, por lo que no se puede dar por funcionando. Hay código antiguo de tarifa/saldo y una animación que presenta un pedido como confirmado sin confirmación real. No ejecutar ni reutilizar el export como pago real. No se hicieron pruebas de extremo a extremo ni en el dispositivo de Daniel.
- El estado de recogida que figura en el HTML muestra un código y «Verificado» de ejemplo. No afirmar que un código o pedido está verificado sin comprobarlo. Las referencias «tiempo real», impuestos incluidos y datos de comercio requieren datos y validación reales antes de presentarse como hechos.

El rediseño necesita revisión de Daniel, retiro de la línea de propina, corrección del ejemplo de domicilio y validación de modalidades, importes y resultados. La cartera puede estudiarse más adelante; no se descartó para siempre.

## Siguiente paso

Revisar con Daniel las propuestas pantalla por pantalla. El diseño completo del mapa/dirección y el estado del carrito para domicilio no aparecen como pantallas separadas en los ZIP revisados. Las fotos individuales enlazadas en el HTML no vienen dentro de los ZIP; no se sustituyeron. La captura del nuevo ZIP 5 corresponde a la versión antigua; la nueva captura de la pantalla 6 se revisó visualmente, pero no sustituye pruebas de interacción reales.
