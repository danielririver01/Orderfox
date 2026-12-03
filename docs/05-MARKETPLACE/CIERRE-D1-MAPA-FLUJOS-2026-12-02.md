# VLZ-81 / D.1 — cierre del mapa de pantallas y flujos

Revisión del 2 de diciembre de 2026. Alcance documental: recorridos del producto y visibilidad de datos por actor. No equivale a implementar las pantallas ni a aprobar el prototipo de D.2.

Fuente de verdad revisada: `MAPA-PANTALLAS.md`, sección de recorridos por actor, y estados comunes de carga, vacío, error, desconexión, revisión y permiso. Las decisiones visuales posteriores del propietario siguen prevaleciendo sobre referencias históricas.

| Superficie | Identificadores | Pantallas | Recorrido comprobado |
|---|---|---:|---|
| Cliente | C01–C14 | 14 | Acceso, descubrimiento, producto, carrito, dirección, confirmación, pago, seguimiento, ayuda y calificación. |
| Comercio | M01–M11 | 11 | Alta digital, revisión/aceptación, panel, catálogo, conexión de pago, pedidos, reseñas y ventas propias. |
| Repartidor | R01–R11 | 11 | Alta, acuerdo, disponibilidad, oferta, recogida, navegación interna, entrega, ganancias, nivel e incidencias. |
| Operador | O01–O06 | 6 | Acceso, panel, solicitudes, revisión, reclamos y tablero autorizado. |

Verificación estructural ejecutada sobre el Markdown real: 42 identificadores únicos, todas las salidas referencian identificadores existentes, ningún nodo sin salida y todas las pantallas de cada superficie alcanzables desde su entrada. Cada fila define su información monetaria y cada recorrido tiene regreso o salida apropiada; los estados comunes explican cómo reintentar o volver sin confirmar escrituras o cobros inciertos.

Revisión manual: cliente limitado a su pedido y total; comercio a ventas, cargos y reseñas de su negocio; repartidor a pago, bonos, promedio y datos propios, sin comisión ajena; operador a datos autorizados necesarios. La ayuda y las excepciones de entrega remiten al flujo correspondiente; no se presentan integraciones futuras como implementadas.

Se corrigió una contradicción histórica en R07, `DISENO-UX.md` y el backlog: la navegación del repartidor es interna mediante Google Navigation SDK, con voz y recálculo, conforme a `ARQUITECTURA-MOVIL.md` y VLZ-68 actuales. El cliente sigue usando únicamente mapa/pin de entrega; Google Routes del backend es una pieza distinta. No se modifica código ni se activa un proveedor.

D.1 puede cerrarse como mapa documental. La implementación, el prototipo, las aprobaciones visuales y las integraciones mantienen sus tareas y dependencias propias; este cierre no las da por terminadas.
