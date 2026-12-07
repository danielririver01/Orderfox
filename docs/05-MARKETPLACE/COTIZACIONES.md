# Cotizaciones del piloto — mapas, push, tiendas, nube y mensajería (VLZ-42)

> **Revisión técnica · 2026-12-04:** se conserva la decisión Essentials sin tráfico.
> Se corrigió localmente el adaptador: solicitaba `TRAFFIC_AWARE` (SKU Pro) y ahora
> solicita `TRAFFIC_UNAWARE`. No se desplegó ni se hicieron llamadas reales por esta
> corrección. Daniel autorizó por separado un estudio aislado de 50 rutas de moto
> (Enterprise); ya se ejecutó, sin cambiar a moto la cotización del producto ni
> desplegar producción. Ver [alcance y resultado](datos/estudio-riosucio/README.md).
> Las estimaciones de franquicias de este documento no acreditan el saldo de la cuenta.

> Números con fuente oficial, consultados el 2026-10-28. Precios en USD (lista pública); conversión
> de referencia **US$1 ≈ COP 4.000** (verificar TRM al pagar). Los topes gratuitos y precios se
> revisan contra la página del proveedor al contratar: esto es presupuesto, no factura.

## Supuestos de volumen (piloto Riosucio)

- **200 pedidos pagados en 60–90 días**, ~200 clientes, ≤1.000 usuarios activos/mes (MAU).
- Por pedido: ~6 cálculos de ruta (cotizar varias tiendas + checkout + recálculo) ≈ **1.200 rutas**.
- Geocodificación: ~2 por cliente (dirección guardada) ≈ 400; autocompletado de direcciones ≈ 600.
- El mapa dentro de la app usa el **Maps SDK nativo** (no mapas web).

## 1. Mapas y rutas — el cálculo del tiempo de viaje

| SKU Google (Essentials) | Tope gratis/mes | Después | Uso piloto | Costo piloto |
|---|---|---|---|---|
| Routes: Compute Routes | 10.000 | US$5 /1.000 | ~1.200 | **US$0** |
| Geocoding | 10.000 | US$5 /1.000 | ~400 | **US$0** |
| Places Autocomplete | 10.000 | US$2,83 /1.000 | ~600 | **US$0** |
| Maps SDK (móvil nativo) | **Ilimitado** | — | mapa en las 3 apps | **US$0** |

Fuente: lista oficial de precios de Google Maps Platform (developers.google.com/maps/billing-and-pricing/pricing).

**Alternativas, juzgadas:**
- **Mapbox**: Directions gratis hasta 100.000 rutas/mes y luego US$2/1.000 — más barato en escala,
  pero su cobertura y calidad de direcciones en municipios colombianos es menor que la de Google.
  Como en el piloto **ambos cuestan US$0**, gana la calidad («lo barato sale caro»: un ETA mentiroso
  cuesta reclamos, no centavos). Queda como plan B detrás del adaptador de la tarea [1.5].
- **OSM + OSRM (auto-hospedado)**: licencia US$0, pero pagas servidor, mantenimiento y pierdes
  tráfico en vivo. Es el paracaídas si algún día la factura de rutas duele, no la primera opción.

**Decisión recomendada:** Google **Essentials** tras el adaptador propio de [1.5] (el SKU *Pro* con
tráfico cuesta el doble: US$10/1.000 — no se compra hasta que los datos digan que el tráfico aporta).

**¿Y cuando crezca?** (mismo cálculo, ~6 rutas por pedido)
- 2.000 pedidos/mes → ~US$10–25/mes en rutas. 10.000 pedidos/mes → ~US$350/mes ≈ **COP 140 por
  pedido**. La infraestructura de mapas no manda en la tarifa ni de lejos.

## 2. Push y Expo/EAS

| Concepto | Precio | Nota |
|---|---|---|
| Expo Push Service | **US$0** (límite 600 notif./s por proyecto) | El push es aviso; la verdad es el servidor |
| EAS plan **Free** | US$0 — 15 builds Android + 15 iOS/mes, cola baja; EAS Update hasta 1K MAU | Suficiente para desarrollar |
| EAS **Starter** | **US$19/mes** + US$45 de crédito en builds, cola prioritaria, Update hasta 3K MAU | Recomendado desde el lanzamiento |
| EAS Production | US$199/mes | Innecesario hasta ≫50K MAU — no se compra |

Fuente: expo.dev/pricing y docs.expo.dev/push-notifications/faq.

## 3. Tiendas

| Tienda | Precio | Cuándo |
|---|---|---|
| Google Play Console | **US$25 una sola vez** (~COP 100.000) | Al publicar el piloto (Android primero) |
| Apple Developer | **US$99/año** (~COP 396.000) | Solo cuando salga iOS (tarea [5.2]) |

Fuentes: developer.apple.com/programs y ayuda de Play Console (vía prensa oficial de tarifas).

## 4. Nube, dominio y monitoreo

- **Oracle Cloud actual: US$0 incremental.** El backend del SaaS ya vive ahí; el marketplace monta
  Postgres+PostGIS y Redis sobre la misma casa (ver `AUDITORIA-BACKEND.md`). PostGIS licencia US$0.
- Dominio `velzia.shop` ya existe; SSL de Let's Encrypt, US$0.
- Fotos de evidencia (entregas): almacenamiento de objetos, centavos al mes en el piloto.
- Monitoreo/alertas (lo pide el runbook del piloto): arrancar con capa gratuita (Sentry/UptimeRobot)
  y una reserva de contingencia de **US$10/mes**. Nada de esto bloquea.

## 5. Mensajería de soporte (WhatsApp)

El MVP **no paga WhatsApp**: el soporte vive en la app (`support_requests`, tarea [2.6]) más push
gratis. Si mañana se automatiza WhatsApp Business Platform en Colombia, Meta cobra por mensaje de
plantilla según categoría (utility ≈ US$0,0008–0,003; marketing US$0,0125) más la suscripción del
proveedor (BSP): con 200 pedidos serían **< US$10/mes**. Decisión: piloto con el WhatsApp manual del
operador (US$0), automatizar post-piloto.

> Fuera de esta tabla a propósito: la **tarifa de Mercado Pago** la paga el comercio sobre su venta
> y entra en la simulación de tarifas de **VLZ-37**, no en el costo de plataforma.

## 6. La cuenta del piloto (90 días, Android)

| Escenario | Cuentas | Total USD | ≈ COP | Por pedido (÷200) |
|---|---|---|---|---|
| **Frugal** | Play US$25 + todo lo demás US$0 | **US$25** | ~100.000 | **~COP 500** |
| **Recomendado** | + EAS Starter ×3 meses (US$57) | **US$82** | ~328.000 | **~COP 1.640** |
| Con iOS año 1 | + Apple US$99 | US$181 | ~724.000 | ~COP 3.620* |

\* La anualidad de Apple se amortiza sobre todo el año, no sobre los 200 pedidos: el costo real por
pedido baja apenas haya volumen. El **costo variable por pedido dentro del piloto es US$0** (topes
gratuitos): todo lo anterior es costo fijo.

## Conclusión para VLZ-37 (tarifas)

La infraestructura añade entre **COP 500 y 1.700 por pedido** en el piloto y tiende a ~COP 140 a
escala: es ruido frente a las variables que sí mandan — comisión, domicilio cobrado al cliente, pago
al repartidor y bolsa de incentivos. **Las tarifas se fijan por la economía del pedido, no por la
factura de Google.** Con este documento, la aceptación de VLZ-42 queda cumplida: el costo por pedido
entregado es conocido antes de fijar tarifas.
