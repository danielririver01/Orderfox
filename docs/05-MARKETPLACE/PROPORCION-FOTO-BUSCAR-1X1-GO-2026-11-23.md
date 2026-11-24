# Buscar — foto 1:1 en resultados de producto (Velzia GO)

Decisión del propietario del 23 de noviembre de 2026: aplicar **1:1 solo en las tarjetas de resultado de producto de Buscar** y **conservar 4:3 en los carruseles de producto** existentes. Sustituye a la propuesta general de 1:1 para todas las tarjetas evaluada en `media/comparacion-proporcion-foto-4x3-vs-1x1-go.png`.

## Alcance aplicado

| Superficie | Proporción | Estado |
|---|---|---|
| Buscar → resultados de producto (cuadrícula) | **1:1** | Aplicado |
| Buscar → Productos destacados en cuadrícula (sin consulta o «Ver más») | **1:1** | Aplicado (misma tarjeta de resultado) |
| Buscar → carrusel Productos destacados | 4:3 | Sin cambios |
| Explorar → Ideas para pedir | 4:3 | Sin cambios |
| Explorar → Más para explorar | 4:3 | Sin cambios |

No se modifican navegación, jerarquía, tipografía, espaciados, precios, datos ni backend. El ancho de tarjeta (48.5 %), el radio de 16 px, el badge del comercio y la posición del precio bajo la foto se conservan.

## Implementación

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/components/product-photo-frame.tsx` | El marco compartido acepta `aspectRatio?: number` con valor predeterminado `4 / 3`. El estilo base deja de fijar la proporción. |
| `mobile/apps/clientes/components/search-ui.tsx` | `ProductResultCard` pasa `aspectRatio={1}`. `FeaturedRail` sigue usando el valor predeterminado. |

El ajuste vive en el punto único de proporción del marco, de modo que los carruseles y Explorar no requieren cambios y quedan protegidos ante futuras variantes.

## Evidencia

- `media/aplicado-tarjeta-producto-buscar-1x1-go.png` — Buscar, pestaña Productos, 390 × 844 dp.
- `media/aplicado-ideas-para-pedir-4x3-go.png` — Explorar, «Ideas para pedir», misma corrida.
- `media/comparacion-proporcion-foto-4x3-vs-1x1-go.png` — comparación previa que originó la decisión.

Medidas reales de la tarjeta en Buscar a 390 dp: ancho 173.6 dp, foto 173.6 × 173.6 dp (antes 173.6 × 130.2).

## Verificación ejecutada

- `npm run typecheck` en `mobile/` (clientes, comercios, repartidores): sin errores.
- Captura real de la implementación con Expo web y datos de demostración del seed: la tarjeta de Buscar mide 265.6 dp de alto (1:1) y «Ideas para pedir» 296 dp (4:3), confirmando que solo cambió la superficie solicitada.
- Revisión visual: la foto se recorta con `cover`, sin deformación; el badge del comercio permanece dentro del marco.

## Límites

- Verificado en Expo web/Chromium a 390 × 844 dp, no en dispositivo físico ni en Hub/Rider/Control.
- Las fotografías de la evidencia son las de demostración del seed, no contenido de producción.
- El árbol de trabajo contiene cambios de misiones anteriores sin commitear; este documento solo registra la decisión de proporción.
