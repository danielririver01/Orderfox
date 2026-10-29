# VELZIA Marketplace — App Android/iOS · Plan de arranque

> **Fuente:** *Dossier de Producto y Tecnología VELZIA* (Edición 1.0, 22-oct-2026, Google Drive):
> marketplace local multicategoría con apps móviles, sobre el backend Flask actual.
> **Gestión:** proyecto Linear **«VELZIA Marketplace — App Android/iOS»** (equipo VLZ).
> **Estado:** Fase 0 · Descubrimiento — auditoría y decisiones, sin código nuevo de producto todavía.

## Decisiones cerradas (2026-10-28)

| Tema | Decisión |
|---|---|
| Apps | **Monorepo Expo** (React Native + TypeScript): `apps/clientes`, `apps/comercios`, `apps/repartidores` + paquetes compartidos (api-client, UI Warm-Dark, auth) |
| Backend | El Flask actual evoluciona a **API versionada**; PostgreSQL + PostGIS como fuente de verdad; Redis para ofertas efímeras y colas |
| Ciudad piloto | **Riosucio, Caldas** — metas del dossier: 20 comercios, 15 repartidores, primeros 200 pedidos en 60–90 días |
| Arranque | **Fase 0 primero**: auditar, decidir y dejar backlog fino antes de construir |
| Gestión | Proyecto nuevo en Linear (equipo VLZ), épicos por fase con cadena de bloqueos |
| Web vs. marketplace | **La web no la reemplaza el marketplace: se complementan.** La web/menú propio con su link y su marca es la **suscripción** de siempre (su «casa propia»); el marketplace es el «centro comercial»: **entrar no cobra mensualidad**, se paga la comisión v1 (12%/10%) **solo cuando se vende**. Vender un solo producto en el marketplace jamás exige suscripción; quien quiera su casa propia, toma la suscripción |
| Descubrimiento justo | **Sin preferidos secretos:** nadie compra posición con la suscripción ni por llegar primero. El orden usa disponibilidad, relevancia (categoría/marca), calificación verificada, precio total, domicilio y ETA; con **rotación de exposición para vendedores nuevos**, tope por tienda en la primera pantalla y filtros del cliente (marca, tienda, precio, abierto ahora). La publicidad pagada solo podrá existir post-piloto, etiquetada como «Publicidad» y separada del orden orgánico |
| Calificaciones (piloto) | **Doble calificación (decisión del fundador, corrige la anterior):** tras una entrega, el cliente califica **tienda y repartidor por separado** (1–5 cada uno, etiquetas rápidas y comentario opcional), estilo iFood adaptado; solo compra verificada y plazo de 7 días; cada quien ve y responde **solo lo suyo**: la tienda responde sus reseñas públicas y el repartidor ve su promedio/etiquetas propios, sin nota pública de perfil. Las notas jamás mezclan culpas (una mala entrega no ensucia a la tienda ni viceversa) y no cambian el pago de nadie (lo ofrecido es lo pagado); solo alimentan ranking de tiendas e indicadores de calidad con muestra mínima — sin reseñas suficientes, la tienda se muestra «Nuevo». Las reseñas por producto se evalúan post-piloto |
| Etapa de diseño (maqueta) | **Ninguna pantalla se programa sin prototipo aprobado (decisión del fundador):** antes de construir [1.7], [1.8] y [3.9] se recorre la **Etapa D — Diseño UX/UI** (mapa de pantallas, prototipo navegable de las 3 apps + consola del operador, sistema visual Warm-Dark móvil) y el fundador la aprueba pantalla por pantalla. El prototipo aprobado es la «foto oficial» que el desarrollo copia (DISENO-UX.md). **Método honesto (fundador):** apoyarse en los patrones UX ya probados de iFood/Uber Eats/Mercado Libre —cómo va cada elemento ya lo validaron millones de usuarios— con identidad, textos y reglas propias de Velzia: patrón sí, clon jamás; no se inventa la rueda |

## Auditoría exprés contra el repo (detalle fino: [AUDITORIA-BACKEND.md](AUDITORIA-BACKEND.md) — VLZ-39 ✅)

**Reutilizable:** Flask modular (`api_orders`, `api_products`, `api_public`, `api_webhooks`…),
pagos Mercado Pago + webhooks, menú Astro por restaurante, auth Clerk, Copilot VZ,
panel del comercio Warm-Dark (productos/pedidos/caja).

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
| [TARIFAS-V1.md](TARIFAS-V1.md) | Tarifas v1 aprobadas: comisión 12%/10%, domicilio por ruta, pago al repartidor, bolsa 10% + simulaciones y proyección de 200 pedidos | VLZ-37 ✅ |
| [DISENO-UX.md](DISENO-UX.md) | Etapa D: mapa de pantallas, prototipo navegable (3 apps + consola) y sistema visual Warm-Dark móvil; ninguna pantalla se programa sin su aprobación | Etapa D (D.1–D.3) |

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

Comisiones y tarifas v1: **aprobadas por el fundador** (VLZ-37 ✅, TARIFAS-V1.md: 12% comida/tiendas,
10% supermercado; domicilio por ruta; al repartidor le paga VELZIA desde su ingreso logístico
(comisión + domicilio cobrando vía `marketplace_fee`) · pasarela: **decidido — Mercado Pago Connect**,
dinero directo a la cuenta del comercio (VLZ-41 ✅; la tarifa exacta de MP por comercio se confirma al
conectar su cuenta) · paquete legal de arranque v1.0 autogestionado (VLZ-38 ✅) · zona de promesa de
Riosucio y cobertura extendida sin muro (VLZ-46 ✅) · cotizaciones de mapas/push/tiendas/nube (VLZ-42 ✅).

## Cómo se trabaja esto

1. Una tarea a la vez desde Linear; la Fase 0 cierra con decisiones **escritas**, no verbales.
2. Nada llega a `main` sin PR desde la rama de sesión.
3. **La Etapa D (diseño) va antes que las pantallas**: [1.7], [1.8] y [3.9] no arrancan sin el
   prototipo aprobado por el fundador (DISENO-UX.md).
4. La demo que define el MVP (checklist en VLZ-45):
   cliente → pago de prueba → comercio → repartidor → entrega → comisión → liquidación.
