# Mapa de pantallas y recorridos — Velzia (D.1)

**Estado: mapa de trabajo, no maqueta visual ni pantalla programada.** Sirve para
planear el prototipo y detectar huecos antes de dibujar. Las pantallas reales de las
apps y la consola no se programan hasta que Daniel apruebe su maqueta pantalla por
pantalla. Los nombres y números de ejemplo no son datos de personas reales.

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
| M07 | Detalle y acciones del pedido | Aceptar/rechazar/preparar/listo según estado → M06; error incierto → consultar estado | Productos, comisión y domicilio en líneas separadas cuando apliquen |
| M08 | Catálogo y horarios | Guardar → M05; error → conservar contexto | Precios propios de productos |
| M09 | Conexión de Mercado Pago | Conectar/consultar estado → M05; desconexión explica efecto en cobros nuevos | Estado y condiciones propias; sin fondos de otros |
| M10 | Reseñas públicas de su tienda | Responder o pedir moderación con motivo → M10; volver → M05 | Ninguno; **nunca** nota privada del repartidor |
| M11 | Ventas y desglose propio | Detalle → M07; volver → M05 | Sus ventas, tarifa MP, comisión y domicilio en líneas visibles |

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
- Siguiente paso D.2: convertir este mapa en maqueta navegable con identidad Velzia,
  datos ficticios de Riosucio y revisión de Daniel pantalla por pantalla. Hasta esa
  aprobación no se programan las pantallas del producto.
