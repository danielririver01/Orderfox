# Mapa de pantallas y recorridos — Velzia (D.1)

**Estado: mapa de trabajo, no maqueta visual ni pantalla programada.** Sirve para
planear el prototipo y detectar huecos antes de dibujar. Las pantallas reales de las
apps y la consola requieren aprobación de sus referencias visuales antes de programarse. Daniel
aprobó en bloque la serie nueva y los ajustes recomendados; esta aprobación no implementa las pantallas
ni autoriza cambiar reglas de negocio ajenas al acuerdo. Los nombres y números de ejemplo no son datos reales.

## Nueva serie de diseños del cliente — revisión inicial

Daniel decidió reiniciar la dirección visual y compartió diez ZIP el 4 de noviembre. Las capturas y los HTML (solo espacios finales normalizados) se conservan en `referencias/disenos-nuevos-2026-11-04/`; los diez ZIP comparten una guía idéntica, guardada una sola vez. Se revisaron las capturas y el contenido, no se probaron interacciones ni datos reales. Las imágenes y nombres son de ejemplo. El código exportado no equivale a implementación móvil. Daniel aprobó Inicio, Explorar y Buscar como referencias visuales y luego aprobó en bloque las siete restantes con los ajustes recomendados. Las diez son bases de referencia, no funcionalidades implementadas ni adaptaciones ya hechas; [VLZ-103](https://linear.app/jhoan-rivera/issue/VLZ-103/cliente-revisar-y-programar-la-nueva-serie-de-disenos-de-velzia) recoge el trabajo futuro. No se debe asumir que todo texto de ejemplo constituye una regla aprobada.

| ZIP | Contenido observado | Archivo local |
|---|---|---|
| [Inicio multicategoría](https://drive.google.com/file/d/18b3MAEL3ISAOlApXJWzNBG5PMvrUdD_c/view) | Inicio con categorías, volver a pedir y productos de distintos rubros. | `inicio/` |
| [Explorar multicategoría](https://drive.google.com/file/d/1qzJWVT0SOFN2apF1xwVR6NW9XbmQxUvr/view) | Categorías, destacados y comercios. | `explorar/` |
| [Resultados de búsqueda](https://drive.google.com/file/d/1XPpMJ5eQ-C7i7vrzblpS_ecZAzIXkq5j/view) | Resultados por productos, tiendas y marcas. | `buscar/` |
| [perfil.zip](https://drive.google.com/file/d/103U7yDuzVOk0vPyr9yfyWpn4b6ytKMep/view) | Contiene **Ayuda y soporte**, no la pantalla de perfil. | `perfil/` |
| [Chat de soporte](https://drive.google.com/file/d/16wyPOmn8Cl67fvt2r5PRz0sRwMPLCNGE/view) | Conversación de ejemplo sobre un artículo faltante. | `soporte/` |
| [Método de pago](https://drive.google.com/file/d/1Cfuw2nGBus5rrsV1J_YfeNnV2IOclo7Q/view) | Opciones de pago y desglose de ejemplo. | `pagos/` |
| [Seguimiento en vivo](https://drive.google.com/file/d/14O4tnxK5ZWrWRKtce4lN3iF18MIW86_b/view) | Mapa, estados, ejemplo de anonimato y asistencia crítica. | `seguimiento/` |
| [Pedido entregado y calificación](https://drive.google.com/file/d/19b95jfI1ROZmll9v2eLOBezBlDROQYBI/view) | Entrega, reseña al comercio y reporte de problemas. | `calificacion/` |
| [Recompensas y descuentos](https://drive.google.com/file/d/1KfqALE2uTkKUfJHIHNU-5n_VeUGKWsUm/view) | Puntos, rachas y premios propuestos. | `recompensas/` |
| [Historial de pedidos](https://drive.google.com/file/d/1snWd_XMwSaoHjIC9D1FV5TDzXr9PcUNt/view) | Pedido en curso e historial. | `historial/` |

**Primer bloque — Inicio, Explorar y Buscar: aprobadas individualmente como referencias visuales por Daniel el 5 de noviembre de 2026.** Se revisaron las capturas originales, no las interacciones. Inicio reúne volver a pedir, categorías, marcas, ofertas y tiendas destacadas; Explorar agrupa categorías y tiendas por rubro; Buscar muestra resultados de productos, tiendas y marcas con filtros. Son referencias visuales, no catálogos reales. Aparecen importes de envío de ejemplo (como $3.000) y en Explorar un umbral de gratuidad distinto del aprobado; no trasladarlos como reglas. La aprobación no convierte datos ficticios en reales ni implementa funciones. No se ha alterado ninguna captura; evaluar acceso a Copilot VZ sin dar por aprobada una ubicación visual.

**Segundo bloque — Pago, seguimiento y pedido entregado/calificación: aprobadas como base con ajustes recomendados por Daniel el 5 de noviembre de 2026.** Capturas revisadas, no sus interacciones. Corregir el total y aplicar gratuidad desde $40.000 en productos; Mercado Pago elegido y medios específicos por verificar. En seguimiento, ayuda sin esperar cuatro horas y sin botón «Confirmar pedido» cuando ya se confirmó. En entrega, añadir calificación separada y privada del repartidor y retirar «Confirmar pedido» tras la entrega. Estos ajustes se registran para el trabajo futuro, no están hechos ni implican pago, rastreo o calificaciones reales.

**Tercer bloque — Ayuda, chat de soporte, recompensas e historial: aprobadas como base en bloque con recomendaciones.** Capturas revisadas; no se probaron interacciones. Recomendaciones para el desarrollo: ayuda sin espera de cuatro horas y con caso registrado; chat solo con disponibilidad y respuestas reales, sin prometer tiempos, reembolsos, saldo Velzia o entregas express ficticias; recompensas con 1 punto por $1.000 en productos de pedidos entregados y 100 puntos por $1.000 de descuento financiado por Velzia, sin tratar rachas, vencimientos o premios de la imagen como reglas aprobadas; historial con estados, totales y comprobantes reales. No mostrar «Confirmar pedido» en soporte, chat o recompensas fuera del checkout. Preservar la referencia visual y aplicar ajustes sin inventar reglas ni capacidades; las capturas originales no fueron modificadas.

**Decisiones y cuestiones para conversar:**

- Daniel confirmó que se podrá pedir ayuda **sin esperar cuatro horas** y aprobó que cada caso quede registrado para seguimiento. La condición de un solo uso, los canales y el procedimiento de atención aún requieren definición; el registro no está implementado y no se ha implementado ningún servicio de emergencia. La anonimización y la restricción de contacto con repartidor también necesitan definición; el HTML contiene contenido no necesariamente visible en la captura.
- Daniel eligió Mercado Pago para el flujo de pago. Los medios concretos habilitados se deben verificar con el proveedor; no se aprobó dar por válidos comprobantes o pagos manuales mostrados en la imagen. En el ejemplo, $68.700 + $3.000 = $71.700, pero el total central dice $74.700 y el cambio de $25.300 para $100.000 sigue ese otro total. No usar datos ficticios. El saldo Velzia mencionado en soporte no implica aprobación de cartera.
- Daniel quiere **puntos, niveles y premios en la primera versión** y aprobó: por cada $1.000 en productos de pedidos entregados, **1 punto**; **100 puntos se canjean por $1.000 de descuento** en una compra futura. Velzia financia el descuento, sin cargarlo al comercio ni al repartidor. Las cifras de las capturas y las demás condiciones específicas, incluidos redondeo, tratamiento de descuentos, devoluciones, rachas, niveles y vigencia, siguen por definir; validar sostenibilidad y liquidación. No está implementado.
- Daniel decidió domicilio gratis **desde $40.000 en productos**, inclusive: el cliente paga $0 de domicilio y Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo de $40.000, el cliente paga el domicilio completo; no hay cobro adicional obligatorio al comercio. El repartidor recibe el monto ofrecido sin descuentos. Por debajo del umbral, Daniel aprobó en zona de promesa $5.000 hasta 2 km más $700 por kilómetro adicional iniciado, y en cobertura extendida $6.500 hasta 2 km más $900 por kilómetro adicional iniciado; distancia por ruta desde comercio a dirección confirmada, mostrando domicilio y total antes de confirmar/pagar. Cambio de dirección previo a confirmar recalcula; al realizar el pedido se guardan distancia estimada y tarifa aplicada, y la cotización confirmada no aumenta por la salida del repartidor. El mapa, integración, promociones, liquidación y sostenibilidad siguen pendientes; ver `TARIFAS-V1.md`. Daniel confirmó el 12% para comida/tiendas al comenzar y descartó el 15%; el 10% documentado para supermercado no cambia automáticamente.
- Las capturas muestran tarifas de ejemplo y garantías, tiempos, identidad verificada, saldos o reembolsos como hechos; no son datos ni capacidades reales. La gratuidad desde $40.000 es una decisión de producto, no una capacidad ya implementada.
- Aparece un botón fijo «Confirmar pedido» en seguimiento, soporte y entrega ya completada; Daniel aprobó retirarlo de estados posteriores a la confirmación. La captura de calificación muestra solo reseña al comercio; aprobó añadir la calificación separada del repartidor, privada y sin afectar su pago. Ajustes aún pendientes de implementar.
- Las referencias visuales anteriores no deben asumirse vigentes frente al reinicio. No se han borrado; precisar con Daniel cuáles reemplazar y si el alcance incluye sus ZIP de Drive, en especial las pantallas que no tengan sustituto nuevo. Los acuerdos de negocio no cambian automáticamente por el reinicio visual.

## Cómo leerlo

Cada código identifica una **pantalla o estado de diseño**, no una URL ni una promesa
de que ya exista. Las flechas describen recorridos esperados; atrás siempre vuelve al
paso anterior sin confirmar una acción. No todo se construye en Fase 1: pedidos
pagados, entrega y reputación se muestran aquí como partes futuras del recorrido.

- **C**: cliente. **M**: comercio. **R**: repartidor. **O**: operador.
- **$** significa qué dinero corresponde mostrar en esa pantalla. «Ninguno» no oculta
  dinero propio que sea relevante para una decisión: significa que el paso no lo usa.
- El operador solo accede a la información necesaria para su función autorizada. Los
  comercios y repartidores nunca acceden al dinero o la calificación privada ajenos.
- El mapa **no decide** cómo se implementarán cancelaciones, reintentos, validaciones
  de identidad o conciliación; se muestran estados y pendientes sin prometer automatismos.

## Estados que acompañan a cada pantalla

| Situación | Comportamiento de diseño |
|---|---|
| Cargando | Indicar que se está consultando; conservar el contexto y evitar que un segundo toque duplique una acción. |
| Vacío | Explicar qué falta y ofrecer un paso útil: explorar, agregar, actualizar o volver. |
| Error | Explicar en lenguaje sencillo; permitir reintentar o volver sin afirmar que se guardó o cobró algo. Si el resultado de una operación es incierto, consultar su estado antes de repetirla. |
| Sin conexión | Mostrar que no hay conexión; no presentar datos viejos como confirmados ni inventar estados. Mantener lo que sea seguro en pantalla y ofrecer reintentar. |
| Pendiente o revisión | Explicar qué está pendiente y cómo consultar el resultado; no prometer un plazo de aprobación sin definirlo. |
| Permiso o acceso no disponible | Explicar para qué sirve y dar una salida apropiada; el detalle se valida en el prototipo y en cada integración. |

## Cliente — descubrir, comprar y recibir

| ID | Pantalla / estado | Siguiente o salida | $ que ve el cliente |
|---|---|---|---|
| C01 | Bienvenida y acceso | C02 o C03; volver a bienvenida | Ninguno |
| C02 | Registro / ingreso | C03; error de acceso → reintentar o C01 | Ninguno |
| C03 | Inicio y categorías | C04, C05, C08 o C12 | Precios públicos si se muestran |
| C04 | Búsqueda, filtros y orden | C05; sin resultados → cambiar filtros o C03 | Precios públicos y, cuando se conozca, total/ETA |
| C05 | Tienda, menú y reseñas públicas | C06, C07, C08 o C04/C03 | Precio de productos y costo/ETA mostrables |
| C06 | Detalle de producto y opciones | Agregar → C07; cancelar → C05 | Precio del producto y opciones |
| C07 | Carrito de **una tienda** | C08 o C09; cambiar de tienda pide confirmar vaciar; volver a C05 | Productos, domicilio cuando esté cotizado y total conocido |
| C08 | Dirección y pin ajustable | Confirmar → C07/C09; sin dirección → agregar; fuera de zona → cotización extendida, no bloqueo por geografía | Cotización y ETA cuando existan |
| C09 | Resumen y confirmación | Pago futuro → C10; cambiar dirección → C08; volver → C07 | Productos, domicilio, cargos aplicables y total **antes de pagar** |
| C10 | Pago / resultado pendiente o confirmado | Confirmado → C11; pendiente/incierto → consultar estado; fallo → C09 sin afirmar cobro | Solo su total y estado propio |
| C11 | Seguimiento del pedido | C13, C14 tras entrega, C12; atención/retorno/reembolso según estado confirmado | Solo total propio y datos de su pedido |
| C12 | Mis pedidos y detalle | C11 o C03 | Totales e historial propios |
| C13 | Ayuda contextual | Consultar/registrar caso → C11; repetir toque no crea otro caso | Solo información relevante de su caso |
| C14 | Calificar tienda y repartidor por separado | Enviar una o ambas → C11; omitir → C11; solo compra verificada y dentro de 7 días | Ninguno |

**Recorrido:** C01 → C02 → C03 → C04 → C05 → C06 → C07 → C08 → C09 → C10 → C11
→ C14. C10–C14 pertenecen a capacidades posteriores al primer recorrido simulado.
La tienda recibe sus reseñas públicas; la calificación del repartidor es privada.
No se diseñan reseñas como si ya existiera el mecanismo de verificación.

## Comercio — entrar, vender y atender

| ID | Pantalla / estado | Siguiente o salida | $ que ve el comercio |
|---|---|---|---|
| M01 | Acceso y elección de canal | M02 o M05; marketplace sin suscripción obligatoria | Ninguno |
| M02 | Datos de negocio, dirección y categorías | M03; guardar/volver según capacidad verificada | Ninguno |
| M03 | Documentos, selfie y validación digital | M04; observado → ver motivo y corregir; error → reintentar seguro | Ninguno |
| M04 | Documento, aceptación electrónica y constancia | Aceptar con OTP → estado pendiente/revisión → M05 cuando corresponda; volver → M03 | Condiciones propias de su acuerdo |
| M05 | Panel y estado de activación | M06, M08, M09, M10 o M11; pendiente/observado muestra motivo | Resumen propio si existe |
| M06 | Pedidos: nuevos, preparando y listos | M07; lista vacía → M05 | Total y desglose de sus pedidos |
| M07 | Detalle y acciones del pedido | Aceptar/rechazar/preparar/listo según estado → M06; error incierto → consultar estado | Productos, comisión y cargos propios aplicables; sin cargo adicional obligatorio de domicilio |
| M08 | Catálogo y horarios | Guardar → M05; error → conservar contexto | Precios propios de productos |
| M09 | Conexión de Mercado Pago | Conectar/consultar estado → M05; desconexión explica efecto en cobros nuevos | Estado y condiciones propias; sin fondos de otros |
| M10 | Reseñas públicas de su tienda | Responder o pedir moderación con motivo → M10; volver → M05 | Ninguno; **nunca** nota privada del repartidor |
| M11 | Ventas y desglose propio | Detalle → M07; volver → M05 | Sus ventas, tarifa MP y comisión en líneas visibles; sin cargo adicional obligatorio de domicilio |

**Recorrido:** M01 → M02 → M03 → M04 → M05 → M08/M09 → M06 → M07; M10 y M11
son caminos desde el panel. La verificación documental y los cobros requieren
integraciones y políticas posteriores; el mapa no afirma que ya estén implementados.
La suscripción web es opcional y no compra posición en el marketplace.

## Repartidor — activarse, recibir oferta y entregar

| ID | Pantalla / estado | Siguiente o salida | $ que ve el repartidor |
|---|---|---|---|
| R01 | Acceso / registro | R02; volver | Ninguno |
| R02 | Identidad, documentos, selfie, vehículo y cuenta propia | R03; observado → motivo/corrección; pendiente → consultar | Ninguno |
| R03 | Acuerdo, aceptación electrónica y constancia | Aceptar con OTP → revisión → R04 cuando corresponda; volver → R02 | Condiciones propias de su acuerdo |
| R04 | Disponibilidad y estado de cuenta | Activarse/desactivarse voluntariamente; R05, R09, R10 | Resumen propio si existe |
| R05 | Oferta vigente | Aceptar → R06 si servidor confirma; rechazar/vencer → R04, sin castigo por rechazo | **Pago ofrecido**, distancia/tiempo y bonos propios aplicables; nunca comisión del comercio |
| R06 | Recogida y confirmación del comercio | Confirmada → R07; incidencia → R11; volver a oferta/estado | Pago propio congelado al asignar |
| R07 | Navegación a entrega activa | Abrir navegación externa → regresar a R07; llegada → R08; incidencia → R11 | Pago propio y datos necesarios de entrega |
| R08 | Entrega con PIN/foto y estado | Confirmada por servidor → R09/R04; no-show/retorno → R11 | Pago propio; lo ofrecido es lo pagado |
| R09 | Ganancias y detalle | Detalle → R04; vacío → R04 | **Solo** pagos, propinas y bonos propios; nunca porcentaje de comisión |
| R10 | Nivel, misiones y calificación privada | Detalle → R04 | Bonos propios si corresponden; promedio/etiquetas privados |
| R11 | Ayuda / incidencia de entrega | Registrar/consultar → R06/R07/R08 según estado; no-show sigue protocolo validado | Solo información propia necesaria |

**Recorrido:** R01 → R02 → R03 → R04 → R05 → R06 → R07 → R08 → R09. La entrega
exige confirmación de recogida, ubicación solo durante entrega activa y evidencia de
entrega; los detalles de fallos de GPS/PIN se diseñan y verifican antes de programar.
La nota del repartidor nunca afecta su pago.

## Operador — revisar, ayudar y supervisar

| ID | Pantalla / estado | Siguiente o salida | $ visible |
|---|---|---|---|
| O01 | Acceso autorizado | O02; acceso rechazado → O01 | Ninguno |
| O02 | Resumen operativo | O03, O05, O06; sin datos → explicar y volver | Indicadores internos solo según permiso |
| O03 | Solicitudes de comercio/repartidor | O04; vacío → O02 | Ninguno salvo requisito justificado |
| O04 | Revisión de solicitud y evidencia | Aprobar/rechazar/observar con motivo → O03; resultado incierto → consultar | Solo lo necesario y autorizado; sin exponer secretos |
| O05 | Reclamos y evidencia | Caso → registrar decisión y volver a O05/O02 | Datos financieros necesarios para el caso, con permiso |
| O06 | Tablero del piloto | Detalle autorizado → O05/O02 | Indicadores internos agregados y acceso por rol |

**Recorrido:** O01 → O02 → O03 → O04 → O03; o bien O02 → O05/O06 → O02. El
rol de operador, los permisos, la auditoría y el tratamiento de datos sensibles aún
deben diseñarse e implementarse; una etiqueta de rol por sí sola no da acceso.

## Revisión de salidas y pasos siguientes

- Cada superficie tiene entrada, camino principal, regreso y salida de error/pendiente.
  Los estados comunes también aplican a las tablas anteriores.
- Los flujos de pago y entrega son el mapa del producto completo, **no evidencia de
  que ya existan en la Fase 1**. La Fase 1 apunta a compra simulada y panel de tienda.
- Pendientes de prototipo: mostrar visualmente los estados, contenido completo, foco y
  accesibilidad; confirmar retornos desde proveedores; detallar cambios de estado,
  políticas de cancelación/reembolso, excepciones de verificación y conexión deficiente.
- Siguiente paso D.2: convertir este mapa en maqueta navegable con identidad Velzia y
  datos ficticios de Riosucio. Daniel aprobó en bloque las diez referencias nuevas del
  cliente con ajustes recomendados, no un prototipo navegable ya construido ni las demás
  superficies. Sus ajustes y el resto de recorridos siguen pendientes.
