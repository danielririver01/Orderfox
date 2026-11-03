# Tarifas v1 del piloto — APROBADAS (VLZ-37)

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

**Domicilio al cliente** (por ruta real, calculado por [1.5]; se ve completo antes de pagar)

| Nivel | Fórmula |
|---|---|
| Zona de promesa | **$4.500 base** (incluye 2 km) + **$800 por km adicional** iniciado |
| Cobertura extendida | La de promesa **+40%**, con mínimo **$7.000** |

**Pago al repartidor** (lo fija la oferta y **lo ofrecido es lo pagado**: jamás se descuenta)

| Nivel | Fórmula |
|---|---|
| Zona de promesa | **$5.000 base** (incluye 2 km) + **$700 por km adicional** iniciado |
| Cobertura extendida | **$6.500 base** (incluye 2 km) + **$900 por km adicional** iniciado |
| Intento válido de entrega (no-show del cliente con protocolo cumplido) | **70% del pago ofrecido** |

**Otros**

- **Bolsa de incentivos** (misiones/rachas/niveles, VLZ-47): **10% de la comisión** de cada pedido.
- **Propinas — antecedente sujeto a revisión:** se había previsto habilitarlas en el MVP, 100% para el repartidor. Posteriormente Daniel pidió **retirar la propina de la pantalla de confirmación**, prefiriendo el pago acordado al repartidor. No mostrar ni cobrar propina en ese flujo; queda por aclarar si la decisión también elimina cualquier otra opción de propina en el producto. Esto no modifica el pago ofrecido al repartidor.
- **Cargo por servicio al cliente**: $0 en la v1 (sin fricción extra; VELZIA gana en comisión+domicilio).
- **Pedido mínimo de productos**: $10.000 (el comercio puede fijar uno mayor).
- Categorías reguladas: por fuera del piloto (línea roja legal).

## 2. La corrección que hace cuadrar el circuito

El domicilio que paga el cliente **no es ingreso del comercio**: es el fondo logístico de VELZIA.
En el pago de Mercado Pago viaja dentro del mismo `marketplace_fee`, en dos líneas visibles para el
comercio en su panel: **comisión** y **domicilio**. VELZIA paga al repartidor desde ese ingreso
logístico (comisión + domicilio). Por eso el circuito cuadra incluso en pedidos pequeños, sin que el
repartidor jamás vea el % y sin que el comercio se quede con plata del domicilio.

## 3. Simulaciones peso a peso

**A · Pedido tipo promesa** — productos de comida $100.000, ruta 1,5 km
Cliente paga 100.000 + 4.500 = **104.500** → el comercio recibe 104.500 − *tarifa MP* − 16.500
(= 88.000 − tarifa MP). VELZIA: comisión 12.000 + domicilio 4.500 = **16.500**; paga repartidor
**5.000**; separa bolsa **1.200**; le quedan **10.300** antes de infraestructura y soporte.

**B · Pedido mediano promesa** — productos $40.000, ruta 3,2 km (2 km adicionales iniciados)
Cliente paga 40.000 + 6.100 = **46.100**. VELZIA: 4.800 + 6.100 = **10.900**; repartidor **6.400**;
bolsa **480**; quedan **4.020**.

**C · Pedido pequeño de supermercado** — productos $20.000, ruta 1 km
Cliente paga 20.000 + 4.500 = **24.500**. VELZIA: 2.000 + 4.500 = **6.500**; repartidor **5.000**;
bolsa **200**; quedan **1.300**. (Con comisión 12% quedarían 1.660: el circuito no se rompe.)

**D · Cobertura extendida** — productos $60.000, ruta 6 km (4 km adicionales)
Cliente paga 60.000 + 10.800 = **70.800**. VELZIA: 7.200 + 10.800 = **18.000**; repartidor **10.100**;
bolsa **720**; quedan **7.180**.

*La **tarifa de Mercado Pago** la asume el comercio sobre su venta (su % real se confirma al conectar
su cuenta en la tarea [2.2]; si MP cobra sobre el total incluido el domicilio, la diferencia es menor
y se valida ahí, sin cambiar estas tarifas).*

## 4. Proyección del piloto (200 pedidos)

Supuestos declarados: ticket medio de productos $45.000, comisión media mezclada 11,5%, domicilio
medio $5.500, pago medio al repartidor $5.600.

| Concepto | Por pedido | ×200 pedidos |
|---|---:|---:|
| Ventas de los comercios | 45.000 | 9.000.000 |
| Entra a VELZIA (comisión + domicilio) | 10.675 | 2.135.000 |
| Pago a repartidores | −5.600 | −1.120.000 |
| Bolsa de incentivos | −518 | −103.500 |
| **Margen logístico bruto** | **4.557** | **911.500** |
| Infraestructura del piloto (VLZ-42, escenario recomendado) | — | −328.000 |
| **Resultado antes del tiempo de operación/soporte** | — | **≈ 583.500** |

Lectura honesta: el piloto **no es una mina de oro; es una máquina de aprender que se paga sola** si
se cumplen los 200 pedidos. La plata de verdad llega con volumen, donde la infraestructura por pedido
tiende a ~COP 140 (VLZ-42).

## 5. Reglas de uso

- Estas tarifas viven en datos (`commission_rules` versionadas + tarifas de zona), nunca en código:
  cambiarlas mañana no exige publicar la app, y cada pedido conserva la suya.
- Cualquier cambio se anuncia a los comercios con mínimo 15 días y aplica solo a pedidos futuros.
- Lo que VLZ-37 deja abierto a propósito: la tarifa exacta de MP por comercio (se confirma en [2.2])
  y el ajuste fino con datos reales tras las primeras semanas ([4.4]).
