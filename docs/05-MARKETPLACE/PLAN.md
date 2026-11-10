# VELZIA Marketplace — App Android/iOS · Plan de arranque

> **Fuente:** *Dossier de Producto y Tecnología VELZIA* (Edición 1.0, 22-oct-2026, Google Drive):
> marketplace local multicategoría con apps móviles, sobre el backend Flask actual.
> **Gestión:** proyecto Linear **«VELZIA Marketplace — App Android/iOS»** (equipo VLZ).
> **Estado:** Fase 0 · Descubrimiento — auditoría y decisiones, sin código nuevo de producto todavía.
>
> **Decisión actual:** desde $40.000 en productos el domicilio es gratis y Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo de $40.000 el cliente paga el domicilio completo. No hay cobro adicional obligatorio al comercio; tarifas del cliente aprobadas en ambas zonas, mapa y liquidación por validar, sin restablecer tarifas históricas. No está implementado.

## Decisiones cerradas (2026-10-28)

| Tema | Decisión |
|---|---|
| Apps | **Monorepo Expo** (React Native + TypeScript): `apps/clientes`, `apps/comercios`, `apps/repartidores` + paquetes compartidos (api-client, UI, auth) |
| Backend | El Flask actual evoluciona a **API versionada**; PostgreSQL + PostGIS como fuente de verdad; Redis para ofertas efímeras y colas |
| Ciudad piloto | **Riosucio, Caldas** — metas del dossier: 20 comercios, 15 repartidores, primeros 200 pedidos en 60–90 días |
| Arranque | **Fase 0 primero**: auditar, decidir y dejar backlog fino antes de construir |
| Gestión | Proyecto nuevo en Linear (equipo VLZ), épicos por fase con cadena de bloqueos |
| Web vs. marketplace | **La web no la reemplaza el marketplace: se complementan.** La web/menú propio con su link y su marca es la **suscripción** de siempre (su «casa propia»); el marketplace es el «centro comercial»: **entrar no cobra mensualidad**, se paga la comisión v1 (12%/10%) **solo cuando se vende**. Vender un solo producto en el marketplace jamás exige suscripción; quien quiera su casa propia, toma la suscripción |
| Descubrimiento justo | **Sin preferidos secretos:** nadie compra posición con la suscripción ni por llegar primero. El orden usa disponibilidad, relevancia (categoría/marca), calificación verificada, precio total, domicilio y ETA; con **rotación de exposición para vendedores nuevos**, tope por tienda en la primera pantalla y filtros del cliente (marca, tienda, precio, abierto ahora). La publicidad pagada solo podrá existir post-piloto, etiquetada como «Publicidad» y separada del orden orgánico |
| Calificaciones (piloto) | **Doble calificación (decisión del fundador, corrige la anterior):** tras una entrega, el cliente califica **tienda y repartidor por separado** (1–5 cada uno, etiquetas rápidas y comentario opcional), estilo iFood adaptado; solo compra verificada y plazo de 7 días; cada quien ve y responde **solo lo suyo**: la tienda responde sus reseñas públicas y el repartidor ve su promedio/etiquetas propios, sin nota pública de perfil. Las notas jamás mezclan culpas (una mala entrega no ensucia a la tienda ni viceversa) y no cambian el pago de nadie (lo ofrecido es lo pagado); solo alimentan ranking de tiendas e indicadores de calidad con muestra mínima — sin reseñas suficientes, la tienda se muestra «Nuevo». Las reseñas por producto se evalúan post-piloto |
| Etapa de diseño (maqueta) | **Ninguna pantalla se programa sin prototipo aprobado (decisión del fundador):** antes de construir [1.7], [1.8] y [3.9] se recorre la **Etapa D — Diseño UX/UI** (mapa de pantallas, prototipo navegable de las 3 apps + consola del operador, sistema visual móvil, base de color en [PALETA-VELZIA-V1.md](PALETA-VELZIA-V1.md)) y el fundador la aprueba pantalla por pantalla. El prototipo aprobado es la «foto oficial» que el desarrollo copia (DISENO-UX.md). **Método honesto (fundador):** apoyarse en los patrones UX ya probados de iFood/Uber Eats/Mercado Libre —cómo va cada elemento ya lo validaron millones de usuarios— con identidad, textos y reglas propias de Velzia: patrón sí, clon jamás; no se inventa la rueda |

## Plan de 90 días — propuesta de validación económica

Daniel decidió que durante el lanzamiento el domicilio sea gratis desde $40.000 en productos, inclusive, con el 100% del pago al repartidor a cargo de Velzia. Por debajo de $40.000 el cliente paga el domicilio completo, sin cargo adicional obligatorio al comercio. Pidió un plan de 90 días y revisión semanal. Daniel confirmó 12% para comida/tiendas y descartó el 15% para comenzar; no se cambió el 10% de supermercado. Daniel aprobó para el cliente, por debajo del umbral y en zona de promesa, $5.000 hasta 2 km y $700 por kilómetro adicional iniciado; distancia de ruta por calles del comercio a la dirección del cliente, con cotización y total antes de confirmar y pagar. Cambios de dirección antes de confirmar requieren recalcular. En cobertura extendida aprobó $6.500 hasta 2 km y $900 por kilómetro adicional iniciado. La definición del mapa y la integración siguen pendientes. Requieren confirmación un mínimo de $20.000 (hoy $10.000) y cualquier restricción de cobertura; no aplicarlos por asumirlos. La meta es que cada pedido contribuya al negocio, pero ningún escenario garantiza cero pérdidas ni representa pedidos reales. La tienda web sigue siendo opcional y el marketplace es multirrubro.

**Días 1–30 — validación:** como escenario, comenzar con 3–5 restaurantes de Riosucio y concentrar la operación inicial en el casco urbano; medir disponibilidad, preparación, entregas, repetición de compra y costo de cada ruta. Esto no elimina por sí solo la cobertura extendida ni redefine el piloto anterior de 20 comercios y 15 repartidores. Preparar la cotización aprobada al cliente en ambas zonas, validar el mapa y la liquidación de los domicilios antes de cualquier cobro real; el comercio no paga un cargo adicional obligatorio. No asumir que la ausencia de salario fijo resuelve obligaciones laborales; validar el esquema jurídico y operativo. Mantener **lo ofrecido es lo pagado** al repartidor.

**Días 31–60 — crecimiento controlado:** ampliar comercios y categorías de acuerdo con la demanda y capacidad; medir repetición, tiempos y costos reales. Aplicar la decisión de domicilio gratis desde $40.000 en productos cuando esté implementada: cliente $0 de domicilio y Velzia cubre el pago ofrecido al repartidor, sin cargo adicional obligatorio al comercio. Validar financiación y márgenes sin añadir excepciones no aprobadas.

**Días 61–90 — consolidación:** evaluar mezcla de pedidos, cobertura y estabilidad operativa; estudiar mejoras de rutas y condiciones voluntarias sin descontar una oferta aceptada. Decidir con Daniel si ampliar el piloto o probar promociones adicionales. No condicionar acceso a suscripción ni vender posición orgánica.

**Revisión semanal con Daniel:** número de pedidos pagados/completados y cancelados; comercios y repartidores activos; clientes nuevos/recurrentes; ticket y distancias; ingreso por comisión y aportes autorizados por actor; pago íntegro al repartidor e incentivos; costo logístico, promociones, devoluciones, costos de pago y soporte; contribución por pedido y resultado del conjunto. Medir entregas reales, incidentes y experiencia. Identificar datos que faltan y revisar hipótesis; no hay seguimiento automático, acceso a datos reales ni reuniones programadas por este plan.

### Antecedente: ejemplo del modelo compartido anterior

**Histórico:** Daniel cambió el modelo; por debajo de $40.000 el cliente ahora paga el domicilio completo. No utilizar los aportes compartidos siguientes como tarifas actuales.

Para una compra de comida de $30.000 y ruta hasta 2 km, el repartidor recibe $5.000. Si Velzia aporta hipotéticamente $1.000 desde la comisión, el cliente pagaría $4.000; no hay otro cargo obligatorio al comercio. Con comisión de 12% ($3.600) y reserva de incentivos del 10% de comisión ($360), quedan **$2.240** antes de infraestructura y otros costos. El 15% fue descartado para el lanzamiento y el monto del aporte es una simulación, no una decisión aprobada. El pago de $3.500 del ejemplo compartido no cambia el mínimo documentado al repartidor. Ver cálculos y salvedades en `TARIFAS-V1.md`.

La proyección compartida de 150, 360 y 600 pedidos suma **1.110 pedidos** en 90 días, frente a la meta anterior de 200; no es un pronóstico. La simulación previa de $1.500 de aporte comercial adicional ya no corresponde a la decisión: no utilizar su resultado. Con gratuidad desde $40.000, una compra de comida por $40.000, comisión 12% ($4.800), repartidor $5.000 y bolsa $480 arroja **−$680 antes de infraestructura y otros costos** en ese ejemplo hipotético; evaluar cómo financiarlo sin cambiar la decisión unilateralmente. Ni estos ejemplos ni la meta de cero pérdidas garantizan resultados.

## Auditoría exprés contra el repo (detalle fino: [AUDITORIA-BACKEND.md](AUDITORIA-BACKEND.md) — VLZ-39 ✅)

**Reutilizable:** Flask modular (`api_orders`, `api_products`, `api_public`, `api_webhooks`…),
pagos Mercado Pago + webhooks, menú Astro por restaurante, auth Clerk, Copilot VZ,
panel del comercio (productos/pedidos/caja), que conserva la paleta del menú digital.

**Brechas (detalle fino: [MAPA-DE-BRECHAS.md](MAPA-DE-BRECHAS.md) — VLZ-40 ✅):** el modelo actual es *1 restaurante = 1 tenant*. El marketplace
invierte el centro: el **cliente final** descubre muchas tiendas. No existen hoy: cuentas de
cliente final, descubrimiento/búsqueda multitienda, cobertura geográfica (PostGIS), red de
repartidores y despacho, libro de comisiones/liquidaciones multiactor, push ni apps móviles.

## Documentos de la Fase 0

| Documento | Contenido | Tarea |
|---|---|---|
| [AUDITORIA-BACKEND.md](AUDITORIA-BACKEND.md) | Qué sirve, se adapta o se construye del Flask actual | VLZ-39 ✅ |
| [MAPA-DE-BRECHAS.md](MAPA-DE-BRECHAS.md) | Las 12 brechas con decisión (extender vs. construir) | VLZ-40 ✅ |
| [DISENO-DE-DATOS.md](DISENO-DE-DATOS.md) | DER, entidades, integridad y plan de migraciones M1–M6 | VLZ-43 ✅ |
| [ARRANQUE-M1.md](ARRANQUE-M1.md) | Implementación inicial M1 y controles pendientes antes de producción | VLZ-48 en progreso |
| [RUTA-MIGRACION-M1.md](RUTA-MIGRACION-M1.md) | Ruta real de Alembic y controles previos al despliegue | VLZ-48 en progreso |
| [PLAN-REGRESO-M1.md](PLAN-REGRESO-M1.md) | Plan de recuperación, decisiones y simulacro seguro previo a producción | VLZ-48 en progreso |
| [ARQUITECTURA-MOVIL.md](ARQUITECTURA-MOVIL.md) | Monorepo Expo: 3 apps, paquetes compartidos, auth, push, publicación | VLZ-44 ✅ |
| [BACKLOG.md](BACKLOG.md) | Backlog fino Fases 1–5: tareas con aceptación, dependencias, tamaños y demo de cierre del MVP | VLZ-45 ✅ |
| [COTIZACIONES.md](COTIZACIONES.md) | Costos del piloto: mapas (Google gana, US$0 en piloto), Expo/EAS, tiendas, nube y WhatsApp; costo por pedido | VLZ-42 ✅ |
| [LEGAL/](LEGAL/) | Paquete legal de arranque v1.0 firmable (comercios, repartidores, clientes, privacidad, devoluciones) + registro interno de riesgo | VLZ-38 ✅ |
| [ZONA-RIOSUCIO.md](ZONA-RIOSUCIO.md) | Zona de promesa v0 desde datos (isocrona/huella urbana), validación con actores del piloto y mapa de calor — sin depender del fundador | VLZ-46 ✅ |
| [TARIFAS-V1.md](TARIFAS-V1.md) | Comisiones, domicilio compartido en lanzamiento, pago al repartidor y simulaciones; importe, financiación y liquidación por validar | VLZ-37 / VLZ-104 |
| [DISENO-UX.md](DISENO-UX.md) | Etapa D: mapa de pantallas, prototipo navegable (3 apps + consola) y sistema visual móvil; ninguna pantalla se programa sin su aprobación | Etapa D (D.1–D.3) |
| [PALETA-VELZIA-V1.md](PALETA-VELZIA-V1.md) | Decisión de color del marketplace: blanco, negro y naranja; cierra la contradicción Warm-Dark vs. Stitch | Pendiente de aprobación |

## Índice de tareas (Linear, equipo VLZ)

| Issue | Contenido |
|---|---|
| VLZ-33 | **Fase 0 · Descubrimiento** (épico, prioridad alta) |
| VLZ-39 → VLZ-46, VLZ-37, VLZ-38, VLZ-42 a VLZ-45 | Subtareas F0.1–F0.10 (ver épico VLZ-33; F0.5 legal es *urgente*) |
| VLZ-32 | **Fase 1 · Núcleo comercial** — compra simulada y panel de tienda |
| VLZ-31 | **Fase 2 · Pedido y pago** — pedido pagado conciliable |
| VLZ-34 | **Fase 3 · Despacho** — entrega punta a punta en pruebas |
| VLZ-35 | **Fase 4 · Piloto Riosucio** — publicación en tiendas y operación |
| VLZ-36 | **Fase 5 · Escalado** — replicar por ciudad con KPIs |

Cadena de dependencias: F0 → F1 → F2 → F3 → F4 → F5 (relaciones *blocks* en Linear).

## Reglas del modelo (del dossier, no negociables sin rediseñar)

- Comisión por comercio/categoría **versionada y congelada al confirmar la compra**;
  carrito de **una sola tienda por pedido**.
- Repartidores independientes verificados: conexión voluntaria, ofertas con vencimiento,
  **aceptación atómica**. GPS solo con permiso explícito y captura mínima.
- VELZIA no compra inventario; el comercio responde por catálogo, disponibilidad y preparación.
- Sin categorías reguladas sin validación jurídica. Flujos tipo iFood solo como referencia
  pública: código e identidad propios.

## Detalles por pulir (viven en la Fase 0)

Comisiones v1: 12% comida/tiendas y 10% supermercado (VLZ-37); durante el lanzamiento el cliente
aporta al domicilio, sin cargo adicional obligatorio al comercio, y el repartidor recibe íntegra su oferta.
La financiación y liquidación de este nuevo esquema
requieren validación (VLZ-104); no se asume que `marketplace_fee` ya financie la entrega · pasarela:
**decidido — Mercado Pago Connect**, dinero directo a la cuenta del comercio (VLZ-41 ✅; la tarifa exacta de MP por comercio se confirma al
conectar su cuenta) · paquete legal de arranque v1.0 autogestionado (VLZ-38 ✅) · zona de promesa de
Riosucio y cobertura extendida sin muro (VLZ-46 ✅) · cotizaciones de mapas/push/tiendas/nube (VLZ-42 ✅).

## Cómo se trabaja esto

1. Una tarea a la vez desde Linear; la Fase 0 cierra con decisiones **escritas**, no verbales.
2. Nada llega a `main` sin PR desde la rama de sesión.
3. **La Etapa D (diseño) va antes que las pantallas**: [1.7], [1.8] y [3.9] no arrancan sin el
   prototipo aprobado por el fundador (DISENO-UX.md).
4. La demo que define el MVP (checklist en VLZ-45):
   cliente → pago de prueba → comercio → repartidor → entrega → comisión → liquidación.
