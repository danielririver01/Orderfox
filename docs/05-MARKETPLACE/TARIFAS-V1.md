# Tarifas del piloto — decisión actual y antecedentes (VLZ-37)

> **Decisión actual de Daniel:** durante el lanzamiento, **desde $40.000 en productos el domicilio es gratis**: el cliente paga $0 de domicilio y Velzia cubre el 100% del pago ofrecido al repartidor. Para compras inferiores a $40.000, el cliente cubre el domicilio completo: en zona de promesa Daniel aprobó $5.000 hasta 2 km y $700 por cada kilómetro adicional iniciado. En cobertura extendida aprobó $6.500 hasta 2 km y $900 por cada kilómetro adicional iniciado. No se añade cobro obligatorio al comercio y el repartidor recibe íntegro lo ofrecido. El umbral no establece excepciones por categoría o distancia, ni se reactivan automáticamente tarifas históricas. Cobertura, mínimo y comisiones no cambian por defecto. Implementación, financiación y liquidación pendientes.

> Todos los montos en COP. El paquete del 2026-10-28 queda sujeto a las decisiones posteriores;
> la comisión v1 documentada continúa mientras no se confirme otra. Las `commission_rules` se
> versionarán: al confirmarse cada
> pedido, la regla aplicada queda congelada en el pedido y no cambia después.
>
> **Acceso al marketplace:** entrar **no cobra mensualidad**. La comisión por venta es el costo
> del canal: un vendedor que venda un solo producto (la crema de mano del ejemplo) no paga nada
> mientras no venda. La web/menú propio con link y marca sigue siendo la **suscripción** de
> siempre — es otro canal (su «casa propia»), opcional, y jamás requisito para vender aquí.

## 1. Las tarifas

**Comisión VELZIA** (la paga el comercio sobre el valor de los productos; invisible para cliente y repartidor). Daniel confirmó que para comenzar prefiere el **12%**, no el 15%, para comida y tiendas. No decidió cambiar el 10% documentado para supermercado.

| Categoría | Comisión v1 |
|---|---|
| Comida preparada | **12%** |
| Supermercado | **10%** (márgenes delgados: se entra con respeto) |
| Ropa, tiendas y demás | **12%** |
| Comercio negociado | Solo con aprobación del operador y registro del motivo |

**Domicilio al cliente durante el lanzamiento:** para compras desde **$40.000 en productos, inclusive**, el cliente paga **$0 de domicilio** y Velzia financia completamente el pago ofrecido al repartidor. Por debajo de $40.000, el cliente paga el domicilio completo. En **zona de promesa**: **$5.000 hasta 2 km, más $700 por cada kilómetro adicional iniciado**; por ejemplo, 2,5 km cuestan $5.700 y 3,2 km $6.400. Esta tarifa al cliente fue aprobada por Daniel; no reactiva las fórmulas históricas. En **cobertura extendida**, Daniel aprobó para el cliente **$6.500 hasta 2 km, más $900 por cada kilómetro adicional iniciado**; por ejemplo, 3,2 km cuestan $8.300. La zona extendida se determina por ubicación y no solo por superar 2 km; el mapa aún está por validar. El tratamiento de descuentos al calcular el umbral sigue pendiente. Sin cargo adicional obligatorio al comercio ni descuentos al repartidor.

**Antecedente, ya sustituido:** el cliente pagaba $4.500 por los primeros 2 km más $800 por km adicional iniciado; en cobertura extendida se agregaba 40% con mínimo $7.000. Estas cifras no deben presentarse ni cobrarse como tarifa vigente al cliente.

**Pago al repartidor** (lo fija la oferta y **lo ofrecido es lo pagado**: jamás se descuenta)

| Nivel | Fórmula |
|---|---|
| Zona de promesa | **$5.000 base** (incluye 2 km) + **$700 por km adicional** iniciado |
| Cobertura extendida | **$6.500 base** (incluye 2 km) + **$900 por km adicional** iniciado |
| Intento válido de entrega (no-show del cliente con protocolo cumplido) | **70% del pago ofrecido** |

**Otros**

- **Bolsa de incentivos** (misiones/rachas/niveles, VLZ-47): **10% de la comisión** de cada pedido.
- **Propinas — antecedente sujeto a revisión:** se había previsto habilitarlas en el MVP, 100% para el repartidor. Posteriormente Daniel pidió **retirar la propina de la pantalla de confirmación**, prefiriendo el pago acordado al repartidor. No mostrar ni cobrar propina en ese flujo; queda por aclarar si la decisión también elimina cualquier otra opción de propina en el producto. Esto no modifica el pago ofrecido al repartidor.
- **Cargo por servicio al cliente**: $0 en la v1 (sin cargo operativo adicional en esta propuesta).
- **Pedido mínimo de productos**: $10.000 (el comercio puede fijar uno mayor).
- Categorías reguladas: por fuera del piloto (línea roja legal).

## 2. Pago y financiación del domicilio

En compras inferiores a $40.000, el cliente paga el domicilio completo con la tarifa aprobada para la zona correspondiente; desde $40.000 en productos, el cliente paga $0 de domicilio y Velzia cubre el 100% del pago ofrecido al repartidor. El comercio no paga un cargo adicional obligatorio. La tarifa del cliente en cobertura extendida está aprobada; su clasificación geográfica e integración siguen por validar. Velzia debe garantizar al repartidor el importe íntegro ofrecido: el repartidor no financia el domicilio ni recibe descuentos. La liquidación, el momento del pago, el manejo de fondos y el mecanismo de financiación deben verificarse con Mercado Pago Connect antes de implementar; no se asume custodia ni integración real. Daniel confirmó 12% en comida/tiendas para el lanzamiento, rechazando aumentar al 15%; sigue documentado 10% en supermercado. Su referencia anterior al «12% al cobro al domiciliario» queda por aclarar sin descontar al repartidor.

### Cotización antes de confirmar

Daniel aprobó la propuesta de calcular la distancia de la ruta por calles desde el comercio hasta la dirección confirmada del cliente, consultar un servicio de mapas e informar el valor del domicilio y el total **antes de confirmar y pagar**. Si cambia la dirección antes de confirmar, volver a cotizar y mostrar el nuevo total. Daniel pidió que, **al realizar el pedido, se guarden la distancia calculada y la tarifa cotizada** junto al pedido: conservar la distancia estimada por carretera sin sustituirla por los kilómetros redondeados para cobro, la tarifa aplicada y el importe mostrado al cliente. Al confirmarse el pedido queda congelada la cotización, sin añadir $700 después de la salida del repartidor ni sustituirla por la ruta que él tome. Dirección manual y confirmación siguen disponibles; no se obliga a usar GPS. Si la ruta no se puede calcular, no inventar distancia ni tarifa: el manejo específico está pendiente. Integración de mapas, cotización, confirmación y pagos aún no están implementados ni verificados para el marketplace.

Ejemplos orientativos de zona de promesa: productos $39.300 y ruta 2,5 km → domicilio $5.700 y total $45.000; el total mayor de $40.000 **no** activa la gratuidad porque los productos están por debajo del umbral. Productos $45.000 → domicilio $0 y total $45.000. En cobertura extendida, productos $30.000 y ruta 3,2 km → domicilio $8.300 y total $38.300; para productos desde $40.000 el domicilio es gratis también en cobertura extendida. El tratamiento de descuentos al calcular el umbral sigue pendiente.

## 3. Antecedente: simulaciones del costo compartido — ya no es regla vigente

**Histórico:** estos ejemplos suponen que Velzia aportaba por debajo de $40.000; Daniel cambió esa regla y ahora el cliente paga el domicilio completo por debajo del umbral. No usar estos ejemplos como tarifa actual.

Pedido de comida $30.000 y ruta de hasta 2 km: el repartidor recibe **$5.000**. Ejemplo de reparto hipotético, no tarifa aprobada: $4.000 aporta el cliente y $1.000 aporta Velzia desde su comisión; el comercio no paga otra tarifa. Con comisión documentada de 12% ($3.600) y reserva de incentivos del repartidor del 10% de la comisión ($360), a Velzia le quedan **$2.240 antes de infraestructura y otros costos**. La suma $4.000 + $1.000 financia el reparto completo y no debe restarse otra vez el pago completo al calcular el remanente.

Si se añade la asignación ilustrativa de infraestructura de $1.640 por pedido del piloto de 200 pedidos en 90 días, quedarían $600 con 12%, antes de recompensas del cliente, costos de pago, soporte, impuestos y otros costos: no es utilidad final ni garantía de cero pérdidas. La decisión actual asigna al cliente el domicilio completo por debajo de $40.000 y define las tarifas de zona de promesa y extendida. El ejemplo de Daniel de repartidor $3.500 no reemplaza el pago base documentado de $5.000.

### Prueba histórica de aporte en todos los domicilios (ya no es regla vigente)

Para explorar la sostenibilidad **en pedidos por debajo de $40.000**, suponer una ruta de hasta 2 km con pago al repartidor de $5.000, aporte de cliente $4.500 y aporte de Velzia $500 por domicilio, sin aportes comerciales adicionales. La bolsa del repartidor sigue siendo 10% de comisión, y se asigna la estimación de $328.000 de infraestructura de 90 días entre 200 pedidos ($1.640 por pedido); no duplicar ese costo. Sin promociones adicionales:

| Compra | Comisión | Bolsa del repartidor | Aporte de Velzia | Infraestructura asignada | Resultado antes de otros costos |
|---|---:|---:|---:|---:|---:|
| Comida $30.000 (12%) | $3.600 | $360 | $500 | $1.640 | $1.100 |
| Supermercado $30.000 (10%) | $3.000 | $300 | $500 | $1.640 | $560 |
| Supermercado $10.000 (10%) | $1.000 | $100 | $500 | $1.640 | **−$1.240** |

La asignación de infraestructura es una referencia, no un costo variable medido. Resultados positivos no son utilidad final; faltan soporte, recompensas del cliente, impuestos, pagos, cancelaciones y otros gastos. Ninguno de los montos ni $500 de aporte fijo se aprueba con esta simulación. La última fila muestra el riesgo con pedido pequeño, no autoriza elevar el mínimo o rechazar pedidos. Validar costos, aporte y alternativas con Daniel antes de implementar.

### Ejemplo de operación mensual con la regla actual (simulación)

Para un repartidor, suponer 26 días trabajados, todos los domicilios cortos pagados a $5.000, sin extras, y 3, 5 o 10 entregas por día: recibiría respectivamente $390.000, $650.000 o $1.300.000 **brutos** en el mes. No son su ganancia neta: faltan combustible, mantenimiento, impuestos y otros gastos; los días, la demanda, las rutas y el pago real pueden variar. Sin datos de gasto no puede calcularse su ganancia real.

Para mostrar que la economía de Velzia se evalúa en conjunto, un caso hipotético de 10 pedidos diarios de comida, cinco de $30.000 y cinco de $40.000, con repartidor $5.000 por entrega, 12% de comisión y bolsa del 10% de comisión: los cinco pedidos menores generan $16.200 diarios después de bolsa y financiación del domicilio por el cliente; los cinco de $40.000 generan −$3.400 diarios después de bolsa y pago del repartidor financiado por Velzia. Resultado conjunto **$12.800 diarios**, o **$332.800 en 26 días**, antes de infraestructura, soporte, impuestos, recompensas del cliente, pagos y demás gastos. No volver a restar la totalidad del pago al repartidor en el resultado de Velzia: ya está considerado mediante lo pagado por el cliente o por Velzia. No es pronóstico ni garantía de utilidad. La proyección de 200 pedidos y $328.000 de infraestructura en 90 días no debe extrapolarse sin revisar escala.

## 4. Antecedentes: simulaciones de domicilio gratis universal

**Histórico:** estas simulaciones fueron realizadas antes de la decisión de cobrar una parte al cliente; no describen las reglas actuales.

Ejemplos orientativos con las comisiones y pagos de la tabla anterior y la bolsa de incentivos del repartidor del 10% de la comisión. No incluyen impuestos, tarifas de Mercado Pago, recompensas del cliente, cancelaciones ni otros costos. No establecen que el servicio ya esté disponible ni garantizan rentabilidad.

| Pedido y ruta | Productos | Comisión | Cliente paga domicilio | Repartidor | Bolsa | Resultado previo a otros costos |
|---|---:|---:|---:|---:|---:|---:|
| Comida, 1,5 km | $100.000 | $12.000 | $0 | $5.000 | $1.200 | $5.800 |
| Comida, 3,2 km | $40.000 | $4.800 | $0 | $6.400 | $480 | **−$2.080** |
| Supermercado, 1 km | $20.000 | $2.000 | $0 | $5.000 | $200 | **−$3.200** |
| Comida, extendida 6 km | $60.000 | $7.200 | $0 | $10.100 | $720 | **−$3.620** |

Estos ejemplos suponían domicilio gratis universal; no deben usarse como proyección actual de ingresos sin recalcular el cobro y cualquier subsidio aplicable.

## 5. Antecedente: proyección con domicilio gratis (200 pedidos)

Con los mismos supuestos anteriores de $45.000 en productos, comisión media 11,5% y pago medio $5.600 al repartidor, pero **sin cobro de domicilio al cliente**:

| Concepto | Por pedido | ×200 pedidos |
|---|---:|---:|
| Comisión de Velzia | $5.175 | $1.035.000 |
| Pago a repartidores | −$5.600 | −$1.120.000 |
| Bolsa de incentivos del repartidor (10% de comisión) | −$517,50 | −$103.500 |
| **Resultado antes de infraestructura y otros costos** | **−$942,50** | **−$188.500** |
| Infraestructura de referencia del piloto | — | −$328.000 |
| **Resultado antes de soporte y demás costos** | — | **−$516.500** |

Son supuestos, no mediciones ni una garantía de pérdida para cada pedido. Falta presupuestar recompensas del cliente, impuestos, costos de pago, soporte, distancias, cancelaciones y la fuente para financiar el déficit; no se debe repetir la conclusión anterior de que el piloto se paga solo. La decisión posterior sustituye la gratuidad universal durante el lanzamiento; el pago ofrecido al repartidor permanece íntegro.

## 6. Antecedente: escenarios con domicilio gratis universal

Daniel pidió probar varios escenarios para evaluar si el domicilio gratis puede generar ganancias. Son **simulaciones, no mediciones ni reglas nuevas**. Se supone: 200 pedidos con infraestructura total $328.000 (asignación ilustrativa de $1.640 por pedido); domicilio al cliente $0; comisión de 12% en comida y 10% en supermercado; pago de $5.000 para una ruta de hasta 2 km y $6.400 para 3,2 km en zona promesa; bolsa del repartidor del 10% de la comisión. El resultado es comisión menos repartidor, bolsa e infraestructura asignada. **No incluye** soporte, devoluciones, impuestos, costos de pago que correspondan a Velzia, recompensas del cliente ni otros costos. La bolsa es del repartidor y no representa los premios del cliente; estos últimos siguen pendientes de definición. No atribuir el costo de Mercado Pago a un actor hasta verificarlo. Los costos reales pueden variar.

| Categoría | Compra de productos | Ruta | Comisión | Pago repartidor | Bolsa | Infraestructura asignada | Resultado antes de otros costos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Comida | $30.000 | hasta 2 km | $3.600 | $5.000 | $360 | $1.640 | **−$3.400** |
| Comida | $45.000 | hasta 2 km | $5.400 | $5.000 | $540 | $1.640 | **−$1.780** |
| Comida | $70.000 | hasta 2 km | $8.400 | $5.000 | $840 | $1.640 | $920 |
| Comida | $100.000 | hasta 2 km | $12.000 | $5.000 | $1.200 | $1.640 | $4.160 |
| Comida | $45.000 | 3,2 km | $5.400 | $6.400 | $540 | $1.640 | **−$3.180** |
| Comida | $70.000 | 3,2 km | $8.400 | $6.400 | $840 | $1.640 | **−$480** |
| Supermercado | $45.000 | hasta 2 km | $4.500 | $5.000 | $450 | $1.640 | **−$2.590** |
| Supermercado | $70.000 | hasta 2 km | $7.000 | $5.000 | $700 | $1.640 | **−$340** |
| Supermercado | $100.000 | hasta 2 km | $10.000 | $5.000 | $1.000 | $1.640 | $2.360 |

En estas hipótesis, 100 pedidos de comida de $30.000 y 100 de $100.000 (todos hasta 2 km) suman **$76.000** después de esos conceptos y antes de otros costos; 100 de $45.000 y 100 de $70.000 suman **−$86.000**. No son una previsión de mezcla real. El umbral matemático orientativo por pedido, bajo estos mismos supuestos y antes de los costos omitidos, es cerca de $61.482 en comida hasta 2 km, $74.445 en comida a 3,2 km y $73.778 en supermercado hasta 2 km. **No son mínimos de pedido propuestos ni garantizan ganancia**: un resultado positivo puede desaparecer al sumar los costos faltantes. La gratuidad universal ya fue sustituida durante el lanzamiento; mantener íntegro el pago ofrecido al repartidor y no cambiar otras reglas comerciales sin aprobación de Daniel.

## 7. Reglas de uso

- Estas tarifas viven en datos (`commission_rules` versionadas + tarifas de zona), nunca en código:
  cambiarlas mañana no exige publicar la app, y cada pedido conserva la suya.
- Cualquier cambio se anuncia a los comercios con mínimo 15 días y aplica solo a pedidos futuros.
- Lo que VLZ-37 deja abierto a propósito: la tarifa exacta de MP por comercio (se confirma en [2.2])
  y el ajuste fino con datos reales tras las primeras semanas ([4.4]).
