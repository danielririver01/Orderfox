# Estados de Carrito, Pedidos y Buscar · Velzia GO

Auditoría del código y de las referencias del 12 de noviembre. La dirección general fue aprobada. Las filas marcadas como **propuesta** describen ajustes sujetos a comparación visual en Android; el carrito vacío sigue su referencia aprobada. Las capturas de implementación son evidencia histórica, no nuevas aprobaciones.

En las tres pantallas se conservan el encabezado vigente con avatar, la navegación inferior, el ancho y los márgenes del contenido, Plus Jakarta Sans y el naranja para acciones. Los estados parciales ocupan el lugar del bloque afectado. En un vacío global, usar una tarjeta compacta con icono, título, explicación breve y una acción útil justo debajo del encabezado del módulo. Evitar alturas artificiales. Comunicar carga y error de forma accesible sin mover el foco ni depender del color.

## Carrito

Base: [diseño aprobado](referencias/carrito-premium-aprobada-2026-11-12.png) y [comparación existente](referencias/comparacion-carrito-2026-11-12.png).

| Estado | Qué existe | Diseño y comportamiento |
|---|---|---|
| Con productos | Comercio, lista editable, dirección, resumen, pago informativo y CTA. | **Conservar** el orden y los componentes aprobados. El domicilio, ETA y total final requieren una cotización vigente para ese carrito y dirección. |
| Vacío | Título y texto suelto en la implementación auditada. | **Conservar el diseño aprobado:** [ilustración central de la mujer empujando el carrito](referencias/carrito-vacio-ilustracion-aprobada.png), «Tu carrito está vacío», «Descubre productos y comercios que te encantarán» y CTA «Explorar comercios». Mantener jerarquía, espacios e identidad de la captura. «Ver recomendaciones» solo aparece con destino funcional validado. La [lámina de estilo](referencias/estilo-ilustraciones-estados-go.png) orienta futuras ilustraciones con personaje. Las otras piezas quedan sujetas a aprobación individual. |
| Sin dirección o sin ubicación válida | Selector existente. Sin coordenadas no hay cotización y el resumen puede mostrar el subtotal como total. | **Propuesta:** conservar productos y subtotal; marcar domicilio y total como pendientes en el resumen, sin ETA ni gratuidad confirmadas. Usar la fila de dirección para «Elegir dirección». Si una dirección carece de ubicación, explicarlo ahí y permitir elegir otra disponible. |
| Cotizando o confirmando | Bloqueo del CTA durante la consulta o el envío. | **Propuesta:** mostrar «Calculando domicilio…» en el resumen o «Confirmando pedido…» en el CTA correspondiente, conservando la composición y evitando envíos duplicados. |
| Sin conexión o sin disponibilidad | Aviso genérico de cotización y texto de error al confirmar. | **Propuesta:** conservar líneas y subtotal local. Mostrar el aviso junto al bloque afectado y «Reintentar» para cotizar. Si el servicio confirma que un producto no está disponible, identificar la línea y permitir ajustar el carrito. Si la confirmación quedó incierta, consultar el estado antes de repetir. |
| Sin sesión | La puerta de sesión protege la pantalla. | **Conservar** el acceso existente. Distinguir la necesidad de iniciar sesión de un carrito vacío. |
| Sin resultados o sin historial | No aplica. | El módulo muestra la selección actual y no consulta historial ni realiza búsquedas. |

## Pedidos

Base: [diseño aprobado](referencias/pedidos-premium-aprobada-2026-11-12.png), [estado sin pedidos](referencias/implementacion-pedidos-vacio-2026-11-12.png) y corrección de copy en el [mapa](MAPA-PANTALLAS.md).

| Estado | Qué existe | Diseño y comportamiento |
|---|---|---|
| Con actividad | Pestañas, tarjetas de pedidos activos e historial reciente cuando hay datos. | **Conservar** la composición aprobada y mostrar solo estados y datos confirmados. |
| Sin ningún pedido | Tarjeta ilustrada con el texto aprobado. | **Conservar** «Aún no tienes pedidos», «Descubre comercios y productos cerca de ti.» y «Explorar ahora». Solo tras confirmar que la cuenta no tiene pedidos. |
| Sin pedidos en curso, con historial | Aviso de texto y bloque «Historial reciente». | **Propuesta:** sustituir el aviso por una tarjeta compacta debajo de las pestañas. Mantener «Historial reciente» y su «Ver todo» como salida natural. |
| Sin historial, con pedidos activos | Aviso de texto en Historial. El código decide según los pedidos ya cargados. | **Propuesta:** tarjeta compacta «Aún no tienes pedidos en el historial» con «Ver pedidos en curso». Si quedan páginas, ofrecer continuar la consulta antes de afirmar que no hay historial. |
| Cargando o sin sesión | Avisos de carga e inicio de sesión y puerta de autenticación. | **Propuesta:** reservar debajo de las pestañas el espacio de la primera tarjeta durante la carga. Si caduca la sesión, ofrecer acceso a la autenticación existente. |
| Sin conexión o servicio no disponible | Un aviso sin acción. Si falla «Ver más pedidos», el aviso sustituye toda la lista. | **Propuesta:** tarjeta con «Reintentar» para el fallo inicial. Si falla una página adicional, mantener la lista cargada y poner el aviso y el reintento al final. No mostrar cero pedidos a partir de una consulta fallida. |
| Sin resultados | No aplica. | Las pestañas tienen vacíos propios; actualmente no hay búsqueda en el módulo. |

## Buscar

Base: [diseño aprobado](referencias/buscar-premium-aprobada-2026-11-12.png), [inicio](referencias/implementacion-buscar-inicio-2026-11-12.png) y [sin resultados](referencias/implementacion-buscar-sin-resultados-2026-11-12.png).

| Estado | Qué existe | Diseño y comportamiento |
|---|---|---|
| Sin consulta, con o sin historial local | Buscador, recientes si hay términos, categorías y destacados en cuadrícula si hay datos. | **Conservar** la composición. Sin recientes, las categorías ocupan el siguiente lugar natural, sin hueco ni aviso de historial vacío. |
| Con resultados | Título con consulta, recuento, pestañas y tarjetas. Destacados en carrusel, salvo expansión. | **Conservar** la jerarquía y las tarjetas aprobadas. El recuento corresponde a la consulta que acaba de terminar. |
| Sin resultados en ambas pestañas | Aviso de texto con el término, recuento cero y destacados en cuadrícula si existen. | **Propuesta:** conservar ese orden. En el bloque de resultados, usar una tarjeta compacta con el término y una acción «Editar búsqueda» que devuelva el foco al campo. Mantener descubrimiento disponible debajo. |
| Sin resultados en una pestaña | Aviso específico dentro de la pestaña vacía. | **Propuesta:** mantener pestañas y recuento. Mostrar un estado compacto en la pestaña vacía y ofrecer cambiar a la otra cuando tenga resultados. |
| Cargando | Aviso «Buscando…». | **Propuesta:** mantener el buscador editable y mostrar progreso dentro del bloque de resultados, sin anunciar cero mientras llega la respuesta. |
| Sin conexión o fallo de búsqueda | Aviso sin reintento. El fallo de categorías tiene aviso propio y el de destacados queda oculto. | **Propuesta:** mantener el término y mostrar «Reintentar» en el bloque afectado. Conservar categorías, destacados y recientes disponibles. Si fallan los bloques iniciales y no hay nada que mostrar, usar una sola tarjeta de disponibilidad debajo del buscador. |
| Catálogo inicial vacío | Categorías y destacados se omiten cuando llegan vacíos. | **Propuesta:** si ambas consultas terminan correctamente sin datos, conservar el buscador y mostrar una tarjeta «No hay contenido para explorar por ahora». Si solo falta un bloque, el bloque disponible ocupa su lugar natural. |

La documentación se contrastó con las ramas de render y capturas archivadas. Antes de cerrar cada módulo, capturar en Android los estados aplicables y verificar las transiciones. Casos prioritarios: vaciar Carrito, perder conexión al cotizar, cambiar la dirección, consultar una cuenta sin pedidos, fallar la paginación con pedidos visibles, buscar sin coincidencias en una o ambas pestañas y reintentar sin perder la consulta. Revisar también nombres largos, foco, legibilidad y navegación inferior.

Evidencia de esta ronda: [Buscar sin resultados en Android](referencias/implementacion-buscar-sin-resultados-estados.png) y [comparación](referencias/comparacion-buscar-estados-android.png). La tarjeta con «Editar búsqueda» queda entre categorías y destacados, sin ocultarlos. [Pedidos con actividad en Android](referencias/implementacion-pedidos-estados-android.png) y [comparación](referencias/comparacion-pedidos-estados-android.png) documentan el regreso al diseño principal con los pedidos de la cuenta local. [Carrito vacío actual](referencias/carrito-vacio-android-antes-del-ajuste.png) documenta el punto de partida; es una captura anterior a la integración de la ilustración. Los estados de error y los vacíos parciales aún requieren pruebas visuales específicas.

## Recursos de ilustración aprobados para Velzia GO

La [lámina oficial de la familia](referencias/familia-ilustraciones-estados-go-aprobada.png) es la referencia de estilo. Los recursos de la app se entregan por separado, con transparencia, sin texto, marcos ni logotipos V dentro de los objetos.

| Uso | Disponibilidad |
|---|---|
| Carrito vacío | [PNG individual aprobado](referencias/carrito-vacio-ilustracion-aprobada.png), 1254 × 1254 con transparencia. Ya integrado mediante `EmptyState`. |
| Pedidos vacíos | Bolsa con productos aprobada e integrada en `EmptyOrders` únicamente en el vacío global. [Captura Android con listado vacío de prueba](referencias/pedidos-vacio-android-ilustrado.png). |
| Buscar sin resultados | Lupa sobre caja vacía aprobada e integrada únicamente para cero coincidencias en todo el resultado. [Captura Android con consulta real](referencias/buscar-vacio-android-ilustrado.png). |
| Favoritos, Notificaciones y Métodos de pago | Corazón, campana y tarjeta bancaria aprobados, pendientes de integración. Los iconos de Perfil son accesos y estas funciones figuran como «Próximamente». |
| Direcciones vacías | Pin sobre mapa integrado en el selector compartido cuando la cuenta está lista y la consulta devuelve cero direcciones. [Captura Android con lista vacía de prueba](referencias/direcciones-vacias-android-ilustrado.png). |
| Sin conexión | Símbolo de conexión interrumpida aprobado, pendiente de integración. Reservarlo para un estado general de desconexión cuando corresponda; los fallos parciales conservan su aviso compacto. |


