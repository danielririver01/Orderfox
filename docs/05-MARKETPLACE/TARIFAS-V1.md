# Tarifas del piloto — decisión actual y antecedentes (VLZ-37)

> **Actualización del 4 de noviembre de 2026:** Daniel decidió que **todos los domicilios son gratis para el cliente y Velzia asume el costo completo del repartidor**. Esto sustituye el cobro de domicilio al cliente aprobado el 28 de octubre, incluidas sus fórmulas para zona de promesa y cobertura extendida. El repartidor sigue recibiendo lo ofrecido, sin descuentos. Las demás condiciones de cobertura y de compra no cambian automáticamente por esta decisión. La implementación y su viabilidad financiera y operativa están pendientes.

> Todos los montos en COP. **Aprobadas por el fundador el 2026-10-28** (paquete v1 tal como se
> propuso). Estas tarifas son la **versión 1** de las `commission_rules`: al confirmarse cada
> pedido, la regla aplicada queda congelada en el pedido y no cambia después.
>
> **Acceso al marketplace:** entrar **no cobra mensualidad**. La comisión por venta es el costo
> del canal: un vendedor que venda un solo producto (la crema de mano del ejemplo) no paga nada
> mientras no venda. La web/menú propio con link y marca sigue siendo la **suscripción** de
> siempre — es otro canal (su «casa propia»), opcional, y jamás requisito para vender aquí.

## 1. Las tarifas

**Comisión VELZIA** (la paga el comercio sobre el valor de los productos; invisible para cliente y repartidor)

| Categoría | Comisión v1 |
|---|---|
| Comida preparada | **12%** |
| Supermercado | **10%** (márgenes delgados: se entra con respeto) |
| Ropa, tiendas y demás | **12%** |
| Comercio negociado | Solo con aprobación del operador y registro del motivo |

**Domicilio al cliente: $0 en todos los pedidos.** Velzia asume el costo completo del repartidor. No es una promoción condicionada ni un cargo recuperado como domicilio en el total del cliente. Esto no modifica automáticamente otras políticas o condiciones existentes.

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

El cliente paga **$0 de domicilio**. Velzia paga íntegramente al repartidor el importe ofrecido para la ruta: el repartidor no financia el domicilio ni recibe descuentos. La comisión al comercio y el pago mediante Mercado Pago Connect siguen siendo la dirección documentada, pero no se presupone que la comisión cubra siempre ese costo. La liquidación, el momento del pago, el manejo de fondos y el mecanismo de financiación de Velzia deben verificarse con Mercado Pago y validarse antes de implementación; no se asume custodia ni que exista integración real. La referencia de Daniel a «12% al cobro al domiciliario» queda por aclarar; no cambiar ni reinterpretar la comisión de comercio sin confirmación.

## 3. Simulaciones actualizadas — antes de otros costos

Ejemplos orientativos con las comisiones y pagos de la tabla anterior y la bolsa de incentivos del repartidor del 10% de la comisión. No incluyen impuestos, tarifas de Mercado Pago, recompensas del cliente, cancelaciones ni otros costos. No establecen que el servicio ya esté disponible ni garantizan rentabilidad.

| Pedido y ruta | Productos | Comisión | Cliente paga domicilio | Repartidor | Bolsa | Resultado previo a otros costos |
|---|---:|---:|---:|---:|---:|---:|
| Comida, 1,5 km | $100.000 | $12.000 | $0 | $5.000 | $1.200 | $5.800 |
| Comida, 3,2 km | $40.000 | $4.800 | $0 | $6.400 | $480 | **−$2.080** |
| Supermercado, 1 km | $20.000 | $2.000 | $0 | $5.000 | $200 | **−$3.200** |
| Comida, extendida 6 km | $60.000 | $7.200 | $0 | $10.100 | $720 | **−$3.620** |

Las estimaciones anteriores que incluían un pago de domicilio del cliente son históricas y ya no sirven para proyectar ingresos.

## 4. Proyección orientativa del piloto (200 pedidos)

Con los mismos supuestos anteriores de $45.000 en productos, comisión media 11,5% y pago medio $5.600 al repartidor, pero **sin cobro de domicilio al cliente**:

| Concepto | Por pedido | ×200 pedidos |
|---|---:|---:|
| Comisión de Velzia | $5.175 | $1.035.000 |
| Pago a repartidores | −$5.600 | −$1.120.000 |
| Bolsa de incentivos del repartidor (10% de comisión) | −$517,50 | −$103.500 |
| **Resultado antes de infraestructura y otros costos** | **−$942,50** | **−$188.500** |
| Infraestructura de referencia del piloto | — | −$328.000 |
| **Resultado antes de soporte y demás costos** | — | **−$516.500** |

Son supuestos, no mediciones ni una garantía de pérdida para cada pedido. Falta presupuestar recompensas del cliente, impuestos, costos de pago, soporte, distancias, cancelaciones y la fuente para financiar el déficit; no se debe repetir la conclusión anterior de que el piloto se paga solo. Con esos supuestos es necesario revisar la sostenibilidad sin modificar unilateralmente la decisión de domicilio gratis ni el pago ofrecido.

## 5. Escenarios de pedidos y distancias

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

En estas hipótesis, 100 pedidos de comida de $30.000 y 100 de $100.000 (todos hasta 2 km) suman **$76.000** después de esos conceptos y antes de otros costos; 100 de $45.000 y 100 de $70.000 suman **−$86.000**. No son una previsión de mezcla real. El umbral matemático orientativo por pedido, bajo estos mismos supuestos y antes de los costos omitidos, es cerca de $61.482 en comida hasta 2 km, $74.445 en comida a 3,2 km y $73.778 en supermercado hasta 2 km. **No son mínimos de pedido propuestos ni garantizan ganancia**: un resultado positivo puede desaparecer al sumar los costos faltantes. Mantener el domicilio gratis en todos los pedidos y el pago ofrecido al repartidor; cualquier cambio a otras reglas comerciales requiere aprobación de Daniel.

## 6. Reglas de uso

- Estas tarifas viven en datos (`commission_rules` versionadas + tarifas de zona), nunca en código:
  cambiarlas mañana no exige publicar la app, y cada pedido conserva la suya.
- Cualquier cambio se anuncia a los comercios con mínimo 15 días y aplica solo a pedidos futuros.
- Lo que VLZ-37 deja abierto a propósito: la tarifa exacta de MP por comercio (se confirma en [2.2])
  y el ajuste fino con datos reales tras las primeras semanas ([4.4]).
