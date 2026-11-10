# Paleta Velzia v1 — blanco, negro y naranja

**Estado: propuesta lista para aprobación del fundador. Nada de esto está implementado en código todavía.**

Este documento cierra una contradicción que llevaba semanas: los documentos de diseño pedían dos direcciones visuales distintas al mismo tiempo. Aquí se resuelve con **una sola decisión** y se deja dicho, línea por línea, qué reemplaza a qué.

---

## 1. El problema que veníamos arrastrando

Había dos paletas vivas en la documentación, y ninguna estaba aprobada:

| Corriente | Dónde vive | Qué propone |
|---|---|---|
| **Warm-Dark + V dorada** | `DISENO-UX.md`, `BACKLOG.md` (D.3), `ARQUITECTURA-MOVIL.md`, `PLAN.md`, `MAPA-DE-BRECHAS.md` | Fondo oscuro `#14110c` con ámbar `#eebf4e` |
| **Claro + naranja** | `STITCH-RESEARCH-V2.md`, `DESIGN-MD-STITCH.md` (maqueta aprobada el 4 nov) | Canvas claro `#fbf8ff`, acento naranja `#f2460d`, Plus Jakarta Sans |

Y una tercera, que es la que se colaba sin que nadie la aprobara: **la paleta del menú digital / panel web** (`astro/src/styles/global.css`: base `#14110c`, acento `#eebf4e`). Esa paleta es correcta **para el menú QR y el panel de administración**, que ya están en producción con esa cara. No es la paleta del marketplace.

**Decisión del fundador (6 nov 2026):** la app es **blanca, negra y naranja**. La paleta del menú digital no se hereda.

Esto además coincide con lo que ya estaba escrito en `ESTUDIO-KITS-DISENO.md`: *«Daniel pidió expresamente no heredar los colores del dashboard.»* Ese requisito estaba en el repo desde el 29 de octubre y la corriente Warm-Dark lo contradecía.

---

## 2. Por qué blanco + negro + naranja (la evidencia, no el gusto)

De `ANALISIS-VISUAL-REFERENCIAS.md` (4 nov), medido sobre las apps reales:

- **5 de 6 referencias usan fondo blanco o casi blanco.** La única oscura (Swiggy) es la excepción declarada.
- **«La comida es el color»:** la interfaz es deliberadamente aburrida para que la foto del producto sea lo único saturado.
- **El acento aparece en 3–5 puntos por pantalla:** CTA, precio, estado activo, badge. Ni uno más.
- **La jerarquía se construye con tamaño y peso, casi nunca con color.** El color queda para el estado.
- **Uber Eats hace del negro su acento visual**; el color de marca va solo a estado y CTA. Es el modelo más cercano a lo que pediste.

Blanco, negro y naranja no es una paleta improvisada: es el patrón que sostiene el 80 % de las referencias, con un único acento cálido.

---

## 3. Los tokens (la lista corta y cerrada)

Regla de la casa: **si aparece un valor nuevo, casi siempre es un caso especial inventado.**

### 3.1 Neutros — el 90 % de la pantalla

| Token | Hex | Para qué | Contraste |
|---|---|---|---|
| `canvas` | `#FFFFFF` | Fondo base de toda la app | — |
| `surface` | `#F6F6F6` | Separar bloques y cards **sin sombra** | 1.08 vs canvas |
| `border` | `#E4E4E7` | Línea de 1 px cuando el aire no basta | 1.27 vs canvas |
| `ink` | `#171717` | Texto principal, títulos, **acento de jerarquía** | **17.9:1** |
| `ink-muted` | `#6B6B6B` | Metadata: ETA, rating, distancia | **5.33:1** |
| `ink-disabled` | `#A1A1AA` | Texto deshabilitado (no informativo) | 2.6:1 |

El negro `#171717` es el que manda la jerarquía. Los títulos no llevan naranja.

### 3.2 Naranja — un solo significado

| Token | Hex | Para qué | Contraste |
|---|---|---|---|
| `accent` | `#F2460D` | Relleno del CTA principal, badge del carrito, tab activa, **precio de oferta** | 3.71:1 vs blanco |
| `accent-pressed` | `#D93A08` | Estado pulsado del mismo CTA | 4.61:1 |
| `accent-ink` | `#171717` | Texto **sobre** el naranja | **4.83:1** |
| `accent-text` | `#C2410C` | Naranja **como texto** sobre blanco (enlaces de acción) | **5.18:1** |
| `accent-subtle` | `#FFF1EA` | Fondo suave de badge o aviso informativo | — |

**El detalle que evita un error caro:** `#F2460D` sobre blanco da **3.71:1** y no cumple AA para texto normal. Por eso:

- El naranja **nunca** se usa como texto corrido sobre blanco.
- Para texto naranja sobre blanco se usa `accent-text` `#C2410C` (5.18:1). ✅
- Sobre relleno naranja, el texto va en **negro** `accent-ink` (4.83:1). ✅
- Blanco sobre naranja (3.71:1) solo se admite en texto grande (≥ 18.66 px bold o ≥ 24 px). Fuera de eso, no.

### 3.3 Semánticos — nunca son el acento

| Token | Hex | Significado | Contraste |
|---|---|---|---|
| `success` | `#097337` | «Entregado», «abierto ahora», ahorro confirmado | 5.97:1 |
| `warning` | `#B45309` | «Cierra pronto», dato por confirmar | 5.02:1 |
| `danger` | `#BA1A1A` | Error, cancelado, acción destructiva | 6.46:1 |
| `rating` | `#F59E0B` | **Solo la estrella**; nunca texto sobre este tono | 2.15:1 → insuficiente para texto |

Estrella y rating van **monocromos** (tinta única), como en todas las referencias. Nada de arcoíris de estrellas.

**Cero ambigüedad de roles:** el diagnóstico del 4 de noviembre encontró que `--primary` y `--warning` compartían el mismo ámbar `#eebf4e`. Aquí no se repite: el naranja del CTA y el ámbar de la estrella son tokens distintos y no se intercambian.

### 3.4 Radios, pesos y sombra

| Token | Valor | Nota |
|---|---|---|
| `radius-control` | `8px` | Inputs, chips, botones secundarios |
| `radius-card` | `12px` | Cards de tienda y producto |
| `radius-sheet` | `16px` | Hojas inferiores (bottom sheet) |
| `radius-pill` | `999px` | Solo tabs y badges |
| Pesos | `400 · 500 · 700` | Tres. No hay cuarto. |
| Sombra | `0 4px 16px rgba(0,0,0,0.10)` | Máximo, y solo en elementos flotantes (carrito sticky, sheet). **Preferir `surface` + `border` antes que sombra.** |
| Grid | `4px` | Todo espaciado es múltiplo de 4. |

**Prohibido:** sombras de más de 0.16 de opacidad. Las referencias midieron un máximo de 0.16; el tema oscuro actual usa `0 25px 50px rgba(0,0,0,0.55)`.

### 3.5 Tipografía

Escala de **cuatro tokens y ya** (patrón medido en las referencias):

| Token | Tamaño / peso | Uso |
|---|---|---|
| `type-display` | 32 / 700 | Título de pantalla |
| `type-section` | 24 / 700 | Título de sección — **idéntico en todas las secciones** |
| `type-ui` | 16 / 400–500 | Cuerpo, título de card, chips |
| `type-meta` | 14 / 400 | ETA, rating, distancia, precio secundario |

Familia propuesta: **Plus Jakarta Sans** (una sola, ya aprobada en la maqueta Stitch del 4 nov). Pendiente de tu visto bueno; si prefieres otra, solo cambia esta línea y el resto del sistema sigue igual.

**Regla:** la metadata siempre es la misma cosa — 14 px, 400, `ink-muted`, separador `·`. Igual en feed, ficha, carrito y «pedir otra vez».

---

## 4. Cómo se comporta el naranja (las 5 reglas)

1. **Máximo 5 apariciones por pantalla.** Si hay una sexta, sobra una.
2. **Nunca en superficies grandes pasivas.** Ni cabeceras enteras, ni banners de fondo naranja.
3. **Nunca como texto de cuerpo.** Solo en CTA, precio de oferta, badge y tab activa.
4. **Nunca para jerarquía.** El título no es naranja; es negro y más grande.
5. **Nunca decorativo.** Si el naranja no comunica una acción o un estado, no va.

---

## 5. Qué pasa con las cosas viejas

| Antes | Ahora | Dónde queda claro |
|---|---|---|
| Warm-Dark `#14110c` en la app | `canvas #FFFFFF` | Este documento, §3.1 |
| Ámbar `#eebf4e` como acento de la app | `accent #F2460D` | §3.2 |
| «V dorada» en la iconografía | **Pendiente de decisión** | §6 |
| `--primary` y `--warning` con el mismo hex | Separados: `accent` vs `warning` | §3.3 |
| Sombra `0 25px 50px rgba(0,0,0,0.55)` | Máx. `0 4px 16px rgba(0,0,0,0.10)` | §3.4 |
| Paleta del menú digital (`global.css`, `#14110c` + `#eebf4e`) | **Se queda intacta** — es otra superficie, ya en producción | §1 |

**El menú QR y el panel web no se tocan.** Su paleta es legítima para ellos. Lo que se separa es la identidad del marketplace de la del producto de carta digital.

---

## 6. Lo que este documento NO decide

Para no repetir el error de dar por aprobado lo que nadie aprobó:

- **El logo.** Si el acento es naranja, una «V dorada» introduce un segundo color de marca. Hay que decidir: V naranja, V negra o V dorada como excepción del logo. **No lo decido yo.**
- **Las pantallas.** Ninguna se programa antes del prototipo aprobado (decisión ya vigente en `PLAN.md`).
- **El modo oscuro.** No existe en v1. La app es clara.
- **La tipografía definitiva.** Propuesta: Plus Jakarta Sans. Sujeta a tu aprobación.
- **Los colores por comercio** (`--brand` por restaurante del menú digital). Fuera del alcance del marketplace en v1.

---

## 7. Orden de implementación (cuando lo apruebes)

1. Aprobar este documento → se marca como decisión en `BACKLOG.md` y se corrigen las menciones contradictorias.
2. Crear `docs/05-MARKETPLACE/referencias/paleta-v1/` con la tira de muestras para revisión visual.
3. Recién entonces: tokens en el paquete `ui` del monorepo móvil (hoy es una caja neutra sin estilos, a propósito).
4. Recién entonces: tokens en la web del marketplace, si esa superficie los necesita.

**Nada de esto se implementa antes de tu «aprobado».**

---

## Anexo — contrastes calculados

Fórmula WCAG 2.1 aplicada a cada par. `AA` = 4.5:1 texto normal, `AA grande` = 3:1 texto ≥ 24 px.

| Par | Ratio | Cumple |
|---|---|---|
| `ink` sobre `canvas` | 17.93:1 | AA ✅ |
| `ink-muted` sobre `canvas` | 5.33:1 | AA ✅ |
| `ink-muted` sobre `surface` | 4.93:1 | AA ✅ |
| `accent-ink` sobre `accent` | 4.83:1 | AA ✅ |
| `accent-text` sobre `canvas` | 5.18:1 | AA ✅ |
| `accent` sobre `canvas` | 3.71:1 | Solo gráfico / texto grande ⚠️ |
| blanco sobre `accent` | 3.71:1 | Solo texto grande ⚠️ |
| `success` sobre `canvas` | 5.97:1 | AA ✅ |
| `warning` sobre `canvas` | 5.02:1 | AA ✅ |
| `danger` sobre `canvas` | 6.46:1 | AA ✅ |
| `rating` sobre `canvas` | 2.15:1 | Solo ícono, nunca texto ❌ |
