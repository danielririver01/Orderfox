# Backlog fino — Fases 1–5 (VLZ-45)

> **Alta Hub · decisión posterior del 4 de diciembre de 2026:** para 1.8/1.9 mandan
> las [decisiones de alta mínima](ALTA-HUB-MVP-2026-12-04.md): sin copia de RUT ni
> certificado bancario, una autenticación y aceptación explícita desde sesión;
> verificación automática real y operador para excepciones. Se sustituye la
> revisión manual universal histórica; Truora solo está autorizado para preparación
> sin cargos. Esta decisión no marca sus AC como implementados ni cambia GO.
> Los [requisitos, costes pendientes y orden de integración de Truora](TRUORA-REQUISITOS-COSTES-2026-12-04.md)
> quedan documentados para retomar sin contratar ni habilitar llamadas facturables.

> Convierte las decisiones de la Fase 0 en trabajo construible. Cada tarea vive como subtarea en
> Linear bajo su épico de fase, con el mismo código (`1.1`, `2.3`, `3.4`…) para cruzar documento ↔
> tablero sin traducción. Tamaños relativos: **S** (días), **M** (±1 semana), **L** (2+ semanas o riesgo
> externo). El orden dentro de cada fase es por **valor/riesgo**, no por gusto: primero lo que desbloquea
> a los demás.

## Reglas ya congeladas que este backlog NO re-discute

- **Sin custodia** (VLZ-41): el cliente paga directo al comercio (MP Connect, `marketplace_fee`);
  VELZIA paga al repartidor desde su comisión. El ledger solo registra.
- **Cobertura sin muro** (VLZ-46): el polígono es *zona de promesa* (tarifa/ETA firmes), nunca frontera
  de ventas. Fuera = cobertura extendida con precio/tiempo por ruta, mostrados antes de pagar.
- **El tiempo de viaje lo calcula un proveedor de rutas** (recomendado: Google Routes tras un
  adaptador propio); el repartidor navega dentro de Velzia con Google Navigation SDK, voz y recálculo, sin abrir Google Maps/Waze. Routes y Navigation son piezas distintas; Waze no calcula por API.
- **Triple llave de entrega**: recogida confirmada por el comercio (código/QR, paquete sellado) +
  GPS coherente solo durante la entrega + PIN del cliente al entregar. Nadie cobra por decir
  «entregué»: cobra por probarlo. El *no-show* no cierra el pedido: el paquete vuelve a la tienda
  (confirmado) o se deshecha con autorización de soporte y foto en la app.
- **Reclamos con película**: todo reclamo nace atado al pedido con la evidencia adjunta; paga el que
  falló (matriz en la tarea 2.6). El pago del repartidor de ese pedido se pausa mientras se revisa.
- **Ayuda sin botón de pánico**: la ayuda del cliente es contextual; un toque = un registro, toques
  repetidos se aplastan, ningún botón castiga a nadie — la evidencia decide.
- **Visibilidad por actor** y **lo ofrecido es lo pagado**: el repartidor jamás ve el % de comisión
  ni sufre descuentos sobre lo aceptado.
- **Incentivos sin castigo** (VLZ-47): prioridad de ofertas, misiones, rachas y niveles; rechazar
  ofertas es un derecho, jamás una sanción.

## Puertas de la Fase 0 que siguen abiertas (no bloquean este backlog, sí su fase)

| Puerta | Insumo | Bloquea |
|---|---|---|
| VLZ-37 Tarifas | ✅ Aprobadas por el fundador (TARIFAS-V1.md): comisión 12%/10%, domicilio por ruta, pago al repartidor, bolsa 10% | Solo queda confirmar la tarifa real de MP por comercio en [2.2] |
| VLZ-42 Cotizaciones | Google Maps Platform, Apple Developer, Expo/EAS, push | 1.5 (proveedor final) y 4.5 publicación |
| VLZ-46 Campo Riosucio | Método escritorio ✅: zona v0 por isocrona/huella urbana; la validación fina la hacen los actores del piloto y el mapa de calor | 4.1 y 4.2 |
| VLZ-38 Legal | Contrato comercios, acuerdo repartidores, términos/privacidad (paquete propio v1.0 ✅ + revisión puntual cuando haya caja) | 4.2 (firmas) — nunca el código |

---

## Etapa D · Diseño UX/UI — la maqueta (antes de las pantallas)

*Salida de la etapa: **prototipo navegable aprobado por el fundador** de las 3 apps + la consola del operador (DISENO-UX.md). Ninguna tarea de pantalla arranca sin esto.*

| Código | Tarea | Tamaño | Depende de | Aceptación verificable |
|---|---|---|---|---|
| D.1 | **Mapa de pantallas y flujos**: inventario por superficie (Clientes, Comercios, Repartidores, consola) y recorridos completos (comprar, vender, repartir, operar) con estados vacío/cargando/error/sin conexión | M | — | Cada recorrido se puede seguir papel en mano de punta a punta sin callejones sin salida; cada pantalla dice qué plata se ve (y cuál jamás) |
| D.2 | **Prototipo navegable**: maqueta clicable de las cuatro superficies con textos reales en español/COP y datos de ejemplo de Riosucio, construida sobre **patrones UX probados de iFood/Uber Eats/Mercado Libre** adaptados a Velzia (método en DISENO-UX.md: patrón sí, clon jamás) | L | D.1 | El fundador lo recorre completo y lo **aprueba pantalla por pantalla** (o pide correcciones y se itera); quedan grabados sus vistos buenos como «foto oficial»; cada pantalla clave anota su patrón de referencia y qué se cambió para Velzia/Riosucio |
| D.3 | **Sistema visual móvil Warm-Dark**: tokens (color/tipo/espaciado), componentes reutilizables (tarjetas, oferta, estados de pedido, botones) basados en los patrones familiares de los marketplaces grandes, con iconografía y la V dorada | M | D.2 | El paquete `ui` del monorepo puede construirse desde estos tokens sin inventar estilos; ninguna pantalla aprobada necesita un componente fuera del sistema; alguien que viene de iFood/Rappi entiende cada pantalla sin manual |

## Fase 1 · Núcleo comercial (épico VLZ-32)

*Salida de la fase: **compra simulada** de punta a punta (sin pago real) y panel de tienda funcional.*

| Código | Tarea | Tamaño | Depende de | Aceptación verificable |
|---|---|---|---|---|
| 1.1 | **Paso 0 PostGIS + migración M1**: verificar extensiones en el Postgres de Oracle (con backup), `GeoAlchemy2`, `delivery_zones`, categorías marketplace + puente, `push_devices` | M | — | `flask db upgrade/downgrade` limpio en BD espejo; la suite del SaaS pasa; cero tablas vivas tocadas |
| 1.2 | **Modelo marketplace base (M2)**: `customers`, `customer_addresses`, `business_hours`; `restaurants` +6 y `orders` +9 *nullable*; rol `operator` en `users` | M | 1.1 | Migraciones aditivas aplicadas; tests de modelo; ningún contrato actual cambia (D6) |
| 1.3 | **Identidad de actores**: `mobile_sync` extendido emite JWT para cliente; registro de cliente; la app de comercios reutiliza `users` | M | 1.2 | Login de cliente devuelve JWT y lo guarda en SecureStore; token inválido → 401; el dashboard web sigue intacto |
| 1.4 | **API v1 de descubrimiento**: categorías, tiendas (abierto ahora, zona de promesa), detalle de tienda y productos, búsqueda, con **ranking justo**: disponibilidad, relevancia (categoría/marca), calificación verificada **de la tienda** (solo reseñas 1–5 sobre pedidos entregados, tras muestra mínima; la nota del repartidor jamás toca el orden de tiendas), precio total, domicilio y ETA, **rotación de exposición para vendedores nuevos** y tope de posiciones por tienda en la primera pantalla; la suscripción web NO influye en el orden | M | 1.2 | OpenAPI publicado; filtro por categoría; tienda cerrada se marca; `api-client` tipado consume sin errores de tipos; dos tiendas de la misma categoría salen ordenadas solo por los criterios justos — una tienda nueva rota hasta aparecer en primera pantalla; tienda sin reseñas suficientes se muestra «Nuevo» |
| 1.5 | **Cotización de entrega por ruta**: adaptador de proveedor de rutas (Google Routes), domicilio = base + km + recargo extendida, ETA con colchón; clasifica promesa vs. extendida | M | 1.1, 1.4 | Cotizar no crea pedido; fuera de la zona de promesa devuelve **extendida** con precio/tiempo (nunca rechazo geográfico); respuesta cacheada por ruta |
| 1.6 | **Monorepo `mobile/`**: 3 apps Expo Router + paquetes `api-client`/`ui`/`auth`/`config`; EAS dev; versión mínima desde backend | M | 1.3, 1.4 | Apps Clientes y Comercios corren en Android real; ninguna app importa de otra; actualización forzada amable funciona |
| 1.7 | **App Clientes (lectura)**: home por categorías, tiendas, tienda+menú, direcciones con pin ajustable, **filtros por marca, tienda, precio y abierto ahora**, y orden a elección del cliente (relevancia justa, menor precio total, entrega más rápida, mejor calificadas). **Tras la entrega** puede calificar **tienda y repartidor por separado** (1–5 + etiquetas rápidas + comentario opcional en cada una, solo compra verificada y dentro de 7 días; puede calificar una sola o ninguna); los comentarios de la tienda son públicos y moderados, los del repartidor son **privados** (los ven él y VELZIA, sin perfil público) | L | 1.4, 1.6, D.2 | Un cliente descubre una tienda y arma el carrito en dispositivo real; el pin define la cotización; buscando una categoría con dos tiendas compitiendo, ambas aparecen y el cliente puede filtrar por marca/precio sin que ninguna pague por salir primero; un pedido entregado genera una sola oportunidad de reseña doble y una nota baja de entrega no altera la nota de la tienda (ni al revés); nadie reseña sin compra entregada |
| 1.8 | **App Comercios + consola operador**: alta marketplace (opt-in, dirección+pin, categorías, horarios), aprobación con motivo, ver y **responder las reseñas de SU tienda** y pedir moderación con motivo (jamás ve la nota del repartidor: visibilidad por actor) | M | 1.2, 1.6, D.2 | Un comercio SaaS existente activa su vitrina **sin suscripción nueva** y un comercio nuevo puede vender **solo en el marketplace sin tomar la suscripción de la web** (la suscripción es el canal propio, opcional, nunca requisito); el operador aprueba/rechaza y el motivo queda registrado; toda reseña pública de su tienda puede recibir una respuesta del comercio y ninguna se borra sin moderación registrada; la nota de entrega de sus pedidos no aparece en su consola |
| 1.9 | **Onboarding digital tipo iFood/DiDi (sin vueltas de papel)**: todo dentro de la app — el actor (comercio o repartidor) completa sus datos, sube sus documentos, se hace la selfie de verificación y lee y acepta su documento v1.0 en pantalla («Acepto y activo mi cuenta», con código OTP); el sistema guarda el paquete de evidencia (quién, cuándo, desde qué dispositivo, qué versión/hash aceptó, documentos y resultado de la validación). La plataforma valida automáticamente (lectura de documentos, nombres que coinciden, selfie contra documento, vigencias) y activa o deja «observado» con el motivo; solo las excepciones pasan a revisión del operador. El **PDF diligenciado es la constancia descargable** del actor (puede estampar su firma dibujada al aceptar), pero nadie tiene que imprimir, firmar, escanear ni subir nada. El alta en el marketplace **no exige suscripción web**: la comisión por venta es el costo del canal (TARIFAS-V1); la suscripción solo se ofrece como canal propio opcional | M | 1.2, 1.3 | 300 altas se procesan sin una sola visita ni un solo papel; cada activación conserva su paquete de evidencia completo; con datos o documentos que no coinciden, no hay activación |

## Fase 2 · Pedido y pago (épico VLZ-31)

*Salida de la fase: **pedido pagado reproducible y conciliable** en sandbox.*

| Código | Tarea | Tamaño | Depende de | Aceptación verificable |
|---|---|---|---|---|
| 2.1 | **Carrito de una tienda + checkout**: totales del servidor, `idempotency_key`, cotización final de entrega | M | 1.5, 1.7 | Cambiar de tienda exige vaciar el carrito; reintentar el checkout no duplica el pedido; el total se ve completo antes de pagar (Ley 1480) |
| 2.2 | **MP Connect**: OAuth del comercio, estado de conexión, renovación de tokens (llaves jamás en el teléfono) | M | 1.8 | Comercio conecta su MP en sandbox; sin conexión no vende en línea; desconexión bloquea nuevos cobros, no los viejos |
| 2.3 | **Cobro con `marketplace_fee` congelado**: preferencia de pago al comercio, `commission_rules` versionadas, snapshot en el pedido | L | 2.2, VLZ-37* | El ejemplo A de TARIFAS-V1 (productos $100.000, ruta promesa 1,5 km) cuadra peso a peso (flujo de `DISENO-DE-DATOS.md`); subir la tarifa no altera pedidos anteriores |
| 2.4 | **Webhooks MP + ledger**: `payments`, `payment_events`, `ledger_entries` inmutable (corrección = contra-asiento) | M | 2.3 | Webhook duplicado = no-op; un solo pago aprobado por pedido; todo peso trazable pedido → pago → asientos |
| 2.5 | **Ciclo de vida lado comercio**: aceptar/rechazar, preparando, listo; estados auditados en `OrderEvent`; timeout de aceptación | M | 2.4 | El cliente ve estados reales; si el comercio no acepta a tiempo, se dispara reembolso automático |
| 2.6 | **Cancelaciones, reembolsos y reclamos**: matriz por momento y culpable (comercio/repartidor/cliente/plataforma), `support_requests` atado al pedido con la evidencia | M | 2.4 | Reembolso MP según matriz; el reclamo abre con ruta, horas, fotos y códigos adjuntos; apelar es posible con evidencia |
| 2.7 | **Apps: pedidos en vivo**: Comercios recibe con push/sonido y gestiona; Clientes paga y confirma | M | 2.5, 1.6 | Pago sandbox de punta a punta en dispositivos reales; el push es aviso, la verdad es el servidor |

\* Tarifas v1 ya aprobadas por el fundador en VLZ-37 (TARIFAS-V1.md); la tarifa exacta de MP de cada comercio se confirma al conectar su cuenta en [2.2], sin cambiar estas tarifas.

> **Prueba de pago sandbox pendiente (10 dic 2026):** el AC de [2.3]/[2.4] con el
> proveedor real no está cumplido. El checkout hospedado falló tras crear la
> preferencia correctamente; se identificó la mezcla de las dos formas de probar
> Mercado Pago y se aplicaron cambios **no verificados contra MP**. La prueba está
> pausada por decisión del propietario. Ver
> [MP-TEST-USUARIOS-PENDIENTE-2026-12-10.md](MP-TEST-USUARIOS-PENDIENTE-2026-12-10.md).

## Fase 3 · Despacho (épico VLZ-34)

*Salida de la fase: **entrega de punta a punta en pruebas**, con concurrencia y baja conectividad superadas.
La tarea 3.1 (incentivos) ya existe como VLZ-47.*

| Código | Tarea | Tamaño | Depende de | Aceptación verificable |
|---|---|---|---|---|
| 3.2 | **Alta y verificación digital del repartidor**: identidad, selfie, vehículo/placa, cuenta de pago a su nombre; acuerdo firmado y validado en la plataforma (tarea 1.9); activarse/desactivarse voluntario | M | 1.3, 1.9 | Repartidor verificado 100% remoto queda activo; cuenta de terceros rechazada; nadie recibe ofertas estando inactivo |
| 3.3 | **Motor de ofertas**: nace al «listo», vence en el servidor, **aceptación atómica** (UPDATE condicional), prioridad por nivel sin castigar el rechazo | L | 2.5, 3.2 | Dos repartidores aceptando a la vez → gana uno solo (prueba de concurrencia); la oferta vencida no se puede aceptar ni con la app abierta |
| 3.4 | **Triple llave**: recogida confirmada por el comercio, GPS solo en entrega activa (`courier_locations`, purga 30 días), PIN del cliente, foto en la app | L | 3.3 | Sin confirmación de recogida no inicia el viaje; sin PIN no se cierra; el GPS fuera de entrega no se captura |
| 3.5 | **Protocolo no-show y retorno**: geocerca de llegada + permanencia, llamadas/chat en la app, espera, retorno confirmado por la tienda o desecho autorizado | M | 3.4 | «No apareció» exige presencia probada en el pin; el paquete siempre vuelve o se deshecha con foto; el repartidor que cumple cobra el intento |
| 3.6 | **Ayuda del cliente sin pánico**: estados contextuales, un toque = un registro (idempotente), tracking en vivo | M | 3.4 | Tocar 50 veces genera 1 evento; «no ha llegado» con el repartidor en ruta solo informa la ETA; nadie es sancionado por un toque |
| 3.7 | **Pago al repartidor**: `courier_payouts` desde el fee, ventana de revisión para perfiles nuevos, pausa por reclamo abierto | M | 3.4, 2.4 | Lo ofrecido = lo pagado, siempre; el desglose que ve el repartidor es solo **su** plata (nunca el %) |
| 3.8 | **Anomalías y evidencia**: viajes imposibles, saltos de GPS, patrones de colusión; paquete de evidencia exportable para contracargos | M | 3.4 | Un «entregado en 1 minuto» cruzando el pueblo levanta alerta con la película completa; cero sanciones automáticas: revisa un humano |
| 3.9 | **App Repartidores**: ofertas con pago/ETA claros, navegación interna de Google con voz y recálculo, ganancias y nivel propios. Ve **su propio promedio y etiquetas** de los clientes (privado, sin perfil público) junto a sus métricas operativas (`courier_stats`: completadas, tiempos, incidentes verificados); su nota jamás cambia su pago (lo ofrecido es lo pagado) y solo pesa como indicador de calidad con muestra mínima | L | 3.3, 1.6, D.2 | Aceptar → navegar dentro de Velzia → entregar con PIN en dispositivo real; la app no muestra ni un peso ajeno; el repartidor ve solo su plata, su promedio propio y sus métricas, jamás la nota de la tienda ni el % de comisión de nadie |

## Fase 4 · Piloto Riosucio (épico VLZ-35)

*Salida de la fase: **piloto operando con usuarios reales** — meta: 200 pedidos pagados en 60–90 días.*

| Código | Tarea | Tamaño | Depende de | Aceptación verificable |
|---|---|---|---|---|
| 4.1 | **Carga operativa Riosucio**: zona de promesa v1 + reglas de extendida (VLZ-46) y tarifas finales (VLZ-37) en datos | S | 1.1, VLZ-46, VLZ-37 | La zona y las tarifas viven en BD (no en código); cambiarlas no exige publicar app |
| 4.2 | **Reclutamiento y activación**: 20 comercios y 15 repartidores verificados de forma digital (tarea 1.9); acuerdos firmados y validados en la plataforma (VLZ-38) | L | 4.1, 1.8, 3.2, VLZ-38 | Lista con estado por actor: invitado → documentos validados → activo; nadie opera sin acuerdo firmado y validado; cero visitas |
| 4.3 | **Mesa de ayuda y playbooks**: no-show, reclamos, incidentes Sev 1/2/3, horarios de operación y canales | M | 2.6, 3.5 | Cada playbook tiene dueño y tiempos de respuesta; un reclamo real se resuelve siguiendo el papel |
| 4.4 | **Tablero del piloto**: pedidos, aceptación de ofertas, tiempos vs. promesa, reclamos, economía por pedido | M | 2.4, 3.7 | Revisión semanal con números; cada pedido muestra si dejó o costó plata |
| 4.5 | **Ensayo general y go/no-go**: demo MVP completa con pedidos reales controlados (ver checklist) | M | 4.2, 4.3, VLZ-42 | La checklist pasa entera en Riosucio; si algo falla, no hay lanzamiento «a ver qué pasa» |

### ✅ Demo de cierre del MVP (la definición de «terminado»)

1. Cliente real se registra, pone su dirección con pin y arma un pedido de una tienda.
2. Cotización por ruta: ve productos + domicilio + total **antes de pagar** (zona promesa y extendida).
3. Paga con MP de prueba → el dinero cae en la cuenta del comercio con el `marketplace_fee` correcto.
4. El comercio acepta, prepara y marca «listo»; nace la oferta y **un solo** repartidor la gana.
5. Recogida confirmada con código; el cliente sigue el pedido en vivo.
6. Entrega cerrada con el PIN del cliente; el repartidor ve **su** pago, ni un peso ajeno.
7. El libro mayor cuadra peso a peso: comercio, comisión, pago al repartidor, bolsa de incentivos.
8. Un reclamo de mentiras se resuelve con la película (GPS, horas, fotos) en menos de 24 h.

## Fase 5 · Escalado (épico VLZ-36)

*Salida de la fase: **segunda ciudad lanzada con el playbook**, sin reescribir el sistema.*

| Código | Tarea | Tamaño | Depende de | Aceptación verificable |
|---|---|---|---|---|
| 5.1 | **Multi-ciudad**: zonas de promesa y tarifas por ciudad, playbook de apertura | M | 4.5 | Abrir ciudad = cargar datos y reclutar, cero código nuevo |
| 5.2 | **iOS y tiendas completas**: cuenta Apple, revisión, OTA responsable | M | VLZ-42 | App iOS publicada; versión mínima protege de apps viejas |
| 5.3 | **Optimización**: asignación por cercanía/tiempo real, precios por demanda, rutas con aprendizaje de tiempos locales y ajuste del ranking justo con datos reales | L | 4.4 | Los ETA de Riosucio mejoran con datos propios vs. el día 1 (medible en el tablero); el ranking aprende de ventas y reclamos sin perder neutralidad: nadie compra posición y la rotación mínima de vendedores nuevos se mantiene |
| 5.4 | **Antifraude y soporte avanzados**: reglas automáticas, respuestas asistidas, reputación de clientes | M | 3.8, 4.3 | Los patrones repetidos se detectan solos; el humano solo ve los casos con plata en juego |

## Cómo se arranca (primera tajada construible)

`1.1 → 1.2 → 1.3 → 1.4 → 1.5` deja el **esqueleto caminando**: datos, identidad, catálogo y
cotización por ruta, todo demostrable sin tocar un peso real. La Fase 0 quedó cerrada el 2026-10-28
(10/10, épico VLZ-33), así que la Fase 1 puede empezar ya; lo único que corre en paralelo es la
confirmación de la tarifa real de MP por comercio (tarea [2.2]).
