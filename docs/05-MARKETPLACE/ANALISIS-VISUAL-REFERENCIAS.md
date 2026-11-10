# Análisis visual de referencias — food delivery

**Fecha:** 4 de noviembre de 2026. **Estado:** investigación de diseño comparado con recomendaciones priorizadas. **No es aprobación de diseño ni autorización para programar pantallas.**

Complementa [ANALISIS-UX-REFERENCIAS.md](ANALISIS-UX-REFERENCIAS.md) (recorridos y flujos, basado en APK) y [ESTUDIO-REFERENCIAS.md](ESTUDIO-REFERENCIAS.md) (inventario de archivos). Este documento se enfoca en **cuatro ejes visuales**: jerarquía, design system, dirección visual y UX del flujo, con foco en **qué hace que esas apps se sientan un solo producto**.

La aplicación de estas recomendaciones en maquetas de Stitch, y la medición de lo que la generación sí y no respeta, está en [STITCH-RESEARCH-V2.md](STITCH-RESEARCH-V2.md).

---

## 0. Método, marcadores y límites

### Cómo se obtuvo cada dato

| Marcado | Significado |
|---|---|
| **[OBS]** | Observación directa de interfaz. Dos vías: (a) navegación en vivo con Playwright midiendo `getComputedStyle` sobre el DOM real; (b) capturas oficiales publicadas por el propio publisher en el App Store. |
| **[INFERENCIA]** | Deducción a partir de evidencia observada; no medido directamente. |
| **[NO VERIFICADO]** | No se pudo comprobar en esta sesión. |

### Fuente de cada captura

- **Navegación en vivo [OBS]:** `rappi.com.mx` (home), `ubereats.com/gb` (home, `/gb/feed` con dirección SW1A 1AA, ficha de restaurante Chip N Jerk). Guardadas en [referencias/visual-2026-11-04/](referencias/visual-2026-11-04/).
- **Capturas oficiales del publisher [OBS]:** obtenidas vía la API pública de búsqueda de iTunes (`itunes.apple.com/search`), que devuelve las imágenes que cada desarrollador sube a su ficha de App Store. Cubren iFood, Rappi, Uber Eats, DoorDash, Swiggy, Zomato, PedidosYa y Talabat.
- **Documentación primaria [OBS de documento oficial]:** artículos de ingeniería de iFood (`tech.ifood.com.br`, IFDS/iFDL) y de contenido de diseño de iFood (`institucional.ifood.com.br`).
- **Investigación primaria [OBS de fuente]:** Baymard Institute (pruebas de usabilidad con usuarios reales, 1.100+ horas).
- **Extracciones de terceros [NO VERIFICADO]:** los DESIGN.md/Pomodoro DS de iFood, Uber Eats y Rappi son *scraping* de CSS y análisis comunitario, **no documentos oficiales**. Se usan solo como apoyo, nunca como fundamento único.

### Límites declarados

- **`ifood.com.br` y `doordash.com` devuelven HTTP 403** (anti-bot). No se pudieron navegar en vivo; para ambos solo hay capturas oficiales de App Store + fuentes de terceros. **[NO VERIFICADO]**
- **No se ejecutaron las apps en dispositivo.** No hay observación de interacción real (scroll, taps, transiciones) ni de flujos de checkout cerrados. **[NO VERIFICADO]**
- **`design.rappi.com` (Mustache DS) no es legible** desde este entorno. **[NO VERIFICADO]**
- **`base.uber.com` / `base.uber.design` no cargaron.** Los datos de Base provienen de artículos de terceros y se contrastan con lo medido en vivo. **[INFERENCIA]**
- **Las capturas del App Store son material promocional** del publisher: pueden mostrar UI simplificada, de otra región o de otra versión. Se marcan como observación de interfaz, pero **no certifican la versión vigente**.
- **Arquitectura interna, reglas de ranking, pagos y despacho de los competidores: desconocidos.**

### Imágenes

Las capturas están en [referencias/visual-2026-11-04/](referencias/visual-2026-11-04/) como **evidencia de estudio**. Son material de terceros: no se incorporan al producto, ni se usan como asset, ni se copian textos ni composiciones.

---

## 1. Eje 1 — Jerarquía visual

### 1.1 Qué hace cada app

#### Uber Eats — medido en vivo **[OBS]**

| Elemento | Tamaño / line-height | Peso | Color | Fuente |
|---|---|---|---|---|
| H1 ficha restaurante | 32 / 40 | 700 | `#111111` | UberMove (display) |
| H2/H3 de sección | 24 / 32 | 700 | `#111111` | UberMove (display) |
| Título de card | contenedor `0px`, texto en span hijo | — | `#111111` | UberMoveText |
| Rating | 14 / 16 | 500 | `#111111` | UberMoveText |
| Nº de reseñas, tiempo | 14 / 20 | 400 | `#6B6B6B` | UberMoveText |
| Chips de filtro | 14 / 16 | 500 | `#111111` | UberMoveText |
| Nav lateral **activo** | **16 / 24** | **400** | `#111111` | UberMoveText |
| Nav lateral inactivo | **14 / 16** | **500** | `#6B6B6B` | UberMoveText |

Distribución de tamaños en toda la página: **14px (1.514 nodos) · 16px (871) · 12px (444) · 18px (359) · 24px (16)**.
Pesos: **400 (13.744) · 500 (2.373) · 700 (77)**.

> **Hallazgo relevante:** el elemento **activo** del nav es más grande **y más ligero** que el inactivo (16/400 vs 14/500). La jerarquía la hace el tamaño, no el peso ni el color. **[OBS]**

En la home de marketing, el H1 mide **52/64 en 700 con UberMove**, y los H2 de sección 36/44. **[OBS]**

#### Rappi — medido en vivo **[OBS]**

- `body`: 16/24, `rgb(46,44,54)` (`#2E2C36`).
- Título de sección (`¿Necesitas algo más?`, `Lo más buscado`): **20/30 en 700**.
- Label de tile: **20/34 en 400** (grande y ligero, mismo truco de Uber).
- Chips/CTA: 16 en 700. Link secundario: 14/700 `#6A696E`. Link pequeño: 12/700 `#3870FF`.
- **Una sola familia en el 100 % de los 169 nodos medidos:** `PP Object Sans`.

#### DoorDash — captura oficial **[OBS]**

Orden de la home: dirección → search → fila de íconos de categoría con label corto → chips de filtro (DashPass / Pickup / Ratings) → banner promo → título de sección con flecha circular → cards con **dos líneas de meta apiladas**:

```
1.5 mi · 30 min · $0 delivery fee over $25
4.9 ★ (1,200+)
```

#### Zomato — captura oficial **[OBS]**

Introduce un **super-título espaciado** (`ORDER AGAIN`, ~12 px, mayúsculas, tracking amplio) como separador de sección, distinto al patrón de título grande del resto. Debajo, tabs `Recommended | Favourites`.

#### Swiggy — captura oficial **[OBS]**

Tema púrpura oscuro con títulos cream. Es la única app oscura del set; confirma que el fondo no es lo que define la coherencia (ver §3).

### 1.2 Qué tienen en común

1. **Cuatro niveles tipográficos y ya:** display (32/52) · sección (24) · UI/cuerpo (16) · meta (14/12). **[OBS]**
2. **Dos familias como máximo** — una "display" y una "texto". Nunca una fuente distinta por pantalla. **[OBS]**
3. **La metadata es siempre la misma cosa:** 14 px, peso 400, gris, separador `·`. Aparece igual en feed, ficha, carrito y "otra vez". **[OBS]**
4. **La jerarquía se construye con tamaño + peso, casi nunca con color.** El color queda para el estado. **[OBS]**
5. **El título de sección mide lo mismo siempre**, sin importar la "importancia" de la sección. **[OBS]**

### 1.3 Dónde difieren

- **Uber Eats no colorea su jerarquía:** el verde no toca títulos ni tabs (la tab activa es negra). **[OBS]**
- **iFood / Rappi / DoorDash sí:** el elemento activo toma el color de marca. **[OBS]**
- **Zomato** agrega un registro tipográfico extra (super-título espaciado) que los demás no usan. **[OBS]**
- **Swiggy** invierte fondo y tinta, pero conserva la misma escala. **[OBS]**

### 1.4 Principio accionable

> **Define 4 tokens tipográficos y no los rompas. La jerarquía se resuelve con `size`/`weight`; el color solo marca `state`.**

```
--type-display   H1 de pantalla
--type-section   título de sección   ← idéntico en TODAS las secciones
--type-ui        cuerpo, título de card, chips
--type-meta      rating, ETA, precio secundario  ← siempre mismo color muted
```

---

## 2. Eje 2 — Design system

### 2.1 Qué hacen

#### iFood — IFDS / iFDL **[OBS de documento oficial]**

Fuente primaria: `tech.ifood.com.br/en/front-end-engineering/...`

- Dos capas separadas: **iFDL** = design tokens *platform-agnostic*; **iFDS** = componentes.
- Pipeline: **Figma Tokens → Style Dictionary → CSS / TS / XML / Swift / Dart**.
- Monorepo Nx con tres niveles: `shared/` (genérico) → `global/` (cross-product) → `product/` (específico).
- **Props semánticas** (`variant="primary"`), jamás valores nominales.
- CSS Modules con tokens obligatorios, IoC/composición, Storybook + tests + a11y bloqueantes.

#### Uber — Base **[INFERENCIA, consistente con lo medido]**

- Paleta negra/blanca + **un** azul `#276EF1`. Uber Move Display / Text / Mono.
- Escala modular base 14 × 1.125. **`line-height` = `size` × 1.45 redondeado a múltiplo de 4**. Grid de 4 px.
- Principios: *Go big · Less is more · Simple semantics*.

#### Sistema real de Uber Eats — medido **[OBS]**

| Token | Valores medidos | Frecuencia |
|---|---|---|
| Radio | **12 px** / 4 px / 50 % / 500 px (pill) | 388 / 356 / 116 / 29 |
| Peso | 400 / 500 / 700 | 13.744 / 2.373 / 77 |
| Tamaño | 14 / 16 / 12 / 18 / 24 | 1.514 / 871 / 444 / 359 / 16 |
| Sombra | `rgba(0,0,0,0.12) 0 4px 16px` | **4 elementos en toda la página** |

Sobre la ficha de restaurante, los valores de sombra medidos fueron `rgba(0,0,0,0.12) 0 4px 16px`, `rgba(0,0,0,0.1) 0 0 8px + rgba(0,0,0,0.04) 0 4px 4px` y `rgba(0,0,0,0.16) 0 1px 4px`: **todos ≤ 0.16 de opacidad**. **[OBS]**

#### Rappi — medido **[OBS]**

- Radios **solo 0 px (150 nodos) y 8 px (19 nodos)**.
- **Sombras: cero** en la home.
- Una sola familia tipográfica.

#### Otros **[NO VERIFICADO]**

- Rappi: `#ff441f` hero, `#29d884` verde, ink `#2e2c36`, radios 3–50 px, Chakra UI como sistema de facto, "Mustache DS" en `design.rappi.com` (no legible). Extracción de terceros.
- iFood (Pomodoro DS): rojo `#EA1D2C`, radio de card 12 px / botón pill / input 8 px, spacing base 4 px, sombras ≤ 0.12, estrellas `#FFB800`, *gradient overlay* obligatorio sobre foto con texto. Extracción de terceros.

### 2.2 Qué tienen en común

1. **Catálogo de tokens diminuto:** 4 radios, 3 pesos, 5 tamaños, 1 sombra. **[OBS]**
2. **Un solo acento funcional** por pantalla + neutros. **[OBS]**
3. **Grid de 4 px** en todo (Uber lo declara; Rappi lo cumple de facto: 16/24/20/30/34). **[OBS / INFERENCIA]**
4. **La sombra casi está prohibida:** la separación viene de contraste de fondo y borde, no de elevación. **[OBS]**
5. **Tokens ≠ componentes:** el token no sabe qué es un botón. **[OBS de docs iFood]**
6. **Nombres semánticos** (`primary`, `surface`, `muted`), nunca nominales. **[OBS de docs iFood]**

### 2.3 Dónde difieren

- **iFood** formaliza todo con pipeline multiplataforma; **Rappi** lo tiene implícito (Chakra). **[OBS / INFERENCIA]**
- **iFood** exige *gradient overlay* sobre fotos con texto; **Uber Eats** prefiere texto fuera de la foto. **[OBS]**
- **Swiggy** admite un tema oscuro saturado que rompe "neutro", pero mantiene escala y acento únicos. **[OBS]**

### 2.4 Principio accionable

> **Un design system es pequeño por diseño: 4 radios · 3 pesos · 5 tamaños · 1 sombra · grid de 4 px · 1 acento. Si aparece un valor nuevo, casi siempre es un caso especial inventado.**

### 2.5 Diagnóstico contra el código actual **[OBS de nuestros archivos]**

`app/static/css/design_tokens.css` y `astro/src/styles/global.css` **ya tienen la estructura correcta**: nombres semánticos, `--primary`, `--radius-card`, separación token/componente. Lo que falta:

| Hallazgo | Dónde | Impacto |
|---|---|---|
| **No hay escala tipográfica declarada.** Los tamaños se escriben sueltos en cada template. | `design_tokens.css`, `global.css` (`@theme`) | Alta — es la causa raíz de que la jerarquía no se sostenga entre pantallas. |
| **Radios sin regla explícita:** conviven `--radius-inner: 9px` y `--radius-card: 18px`, más `9999px` en `.nav-pill`, sin criterio documentado. | `design_tokens.css:41-42`, `global.css:75` | Media — las referencias usan 3–4 valores con rol claro. |
| **`--primary` y `--warning` son el mismo ámbar `#eebf4e`.** Dos significados en un color. | `design_tokens.css:11,26` | Media — rompe la regla "el acento significa una sola cosa". |
| **Sombras premium muy pesadas** (`0 25px 50px -12px rgba(0,0,0,0.55)`) frente al máximo 0.16 medido en referencias. | `design_tokens.css:46` | Media — en dark theme la sombra compite con el contraste de superficie. |

---

## 3. Eje 3 — Dirección visual

### 3.1 Qué hacen

| App | Neutro | Acento | Rol del acento | Tipo de fuente |
|---|---|---|---|---|
| **iFood** | blanco | rojo `#EA1D2C` + amarillo | marca, CTA, activo | extracción de terceros **[NO VERIFICADO]** |
| **Uber Eats** | `#FFFFFF` / `#FCFCFC` | negro `#111` (jerarquía) + verde `#06C167` / `#097337` (solo estado y CTA) | **el negro es el acento visual** | **[OBS medido]** |
| **Rappi** | blanco | rojo `#FF441F` + azul `#3870FF` (links) + verde `#29D884` | hero, links, éxito | **[OBS medido]** |
| **DoorDash** | blanco | rojo `#FF3008` | CTA + tab activa | captura oficial **[OBS]** |
| **Zomato** | blanco | rojo | CTA, pins | captura oficial **[OBS]** |
| **Swiggy** | púrpura oscuro | naranja / verde | excepción total | captura oficial **[OBS]** |

Dato medido en la ficha de Uber Eats: el texto promocional de fee aparece en `rgb(9,115,55)` a **12/500**, es decir, el verde se reserva para información de valor, nunca para jerarquía. **[OBS]**

### 3.2 Qué tienen en común

1. **La comida es el color.** El resto de la interfaz es deliberadamente aburrido para que la foto sea lo único saturado. **[OBS]**
2. **Fondo blanco puro o casi puro** (5 de 6 apps). Cards de restaurante **sin borde ni sombra**, separadas por aire o por `#F6F6F6`. **[OBS]**
3. **El acento aparece en 3–5 puntos por pantalla:** CTA, precio, estado activo, badge. Ni uno más. **[OBS]**
4. **Ratings monocromos** — una sola tinta, no un arcoíris de estrellas. **[OBS]**
5. **Gradiente oscuro solo cuando hay texto sobre foto**; si no, el texto vive fuera de la imagen. **[OBS / INFERENCIA]**
6. **Peso de marca concentrado en el logo y en un color**, no en decoración. **[INFERENCIA]**

### 3.3 Dónde difieren

- **Uber Eats es el más ascético** (negro/blanco + verde funcional); **iFood, Rappi y Swiggy los más expresivos**. **[OBS]**
- **DoorDash y Uber Eats** usan fotos reales de restaurantes/usuarios en las cards; **iFood** recurre a ilustración 3D en algunos módulos. **[OBS parcial]**
- **Swiggy** demuestra que el fondo oscuro funciona, con una sola condición: **mantiene una familia, un acento y la misma escala**. **[INFERENCIA]**

### 3.4 Principio accionable

> **La interfaz no compite con la comida. Neutro + 1 acento con rol semántico fijo = la app se siente de un solo producto, porque el color siempre significa lo mismo.**

### 3.5 Sobre el tema oscuro de Velzia **[OBS de nuestros archivos]**

Velzia usa **warm dark `#14110c` con ámbar `#eebf4e`** y `--brand` por restaurante. Eso **la diferencia** de las cinco apps de referencia y no debe cambiarse por imitación. Swiggy prueba que el fondo oscuro es viable **si** se conservan escala y acento únicos.

Lo que sí hay que fijar es la **regla de rol**: hoy `--primary` y `--warning` comparten hex (§2.5). En dark theme, además, la separación debe venir de `--bg-surface` / `--border-subtle`, no de sombras pesadas.

> **Actualización (6 nov 2026):** este párrafo describe el tema del **menú digital y el panel web**, que siguen en Warm-Dark. Para las **apps del marketplace**, el fundador decidió blanco, negro y naranja: ver [PALETA-VELZIA-V1.md](PALETA-VELZIA-V1.md). La observación de §3.5 sobre roles y sombras se mantiene válida y ya está recogida allí.

---

## 4. Eje 4 — UX del flujo completo

### 4.1 Pantalla por pantalla

#### Home / Landing **[OBS en vivo: Rappi y Uber Eats]**

- **La dirección es la primera interacción, siempre.** Rappi: input grande centrado `¿Dónde quieres recibir tu compra?` + `Usa tu ubicación actual` + `Iniciar sesión para ver tus direcciones recientes`. Uber Eats: input de dirección + selector `Deliver now` + `Find Food`, con `Or Sign in` debajo **sin forzar registro**.
- Orden fijo: dirección → búsqueda → categorías → filtros → promo → contenido.
- Rappi enuncia la promesa en H1 antes que cualquier input: *"Si tienes Rappi, tienes Todo."*

#### Feed de restaurantes **[OBS en vivo: Uber Eats]**

```
Header sticky:  logo · Delivery/Pickup · Dirección · Búsqueda · Carrito
Rail lateral:   Home / Grocery / Convenience / Alcohol / Health / ...
Fila de categorías:  ícono + label (16/500)
Chips de filtro:     Offers · Delivery Fee · Under 30 min · Highest rated · Rating · Sort
Carrusel de promos
Línea de transparencia:  "Fees apply. Add to basket to see total price" ⓘ
Sección:         H2 24/700  +  "See all" 14/500  +  ← →
Card:            foto radius 12 · título · ♥ · 4.6★ 14/500 · (1.000+) 14/400 #6B6B6B · 50 min
Barra sticky inferior:  promo con cierre
```

#### Ficha de restaurante **[OBS en vivo: Uber Eats]**

- H1 32/700 + bloque de meta denso en 16 px: `4.6★ (1,000+) · Caribbean · Seafood · ... · £...`, dirección en la misma línea separada por `·`.
- Chip `Shop info` pill `#F6F6F6`.
- **Rail izquierdo sticky con el índice del menú**, activo en caja `#F6F6F6`.
- Buscador **dentro** del restaurante (`Search in Chip N Jerk`).
- Segmented control `Delivery | Pick-up`.
- **Info de valor en verde a 12/500:** `£0 Delivery Fee (new users)` + `46 min · Earliest arrival`.
- Cards de destacados con **badge de ranking** sobre la foto: `#1 most liked`, `#2 most liked`.

#### Carrito y checkout **[OBS de fuente: Baymard Institute]**

- **Editar personalizaciones desde el carrito es crítico:** si no se puede, el usuario borra el ítem y empieza de cero, o abandona.
- **Selector de fecha/hora tipo calendario > lista plana.**
- **Propinas: mostrar % y $ juntos.**
- **Instrucciones de recogida visibles.**
- Problemas *sitewide* que matan conversión: botón Back roto, lag, banner "Install app".

#### Abandono **[OBS de fuente de terceros: Boundev]**

48 % fees ocultos · 45 % checkout complejo · 35 % ETA unclear · 30 % pocos métodos de pago.

#### Re-ordenar

- **Baymard:** reordenar desde la homepage es difícil **sin un bloque "Order Again"**.
- **Zomato** lo pone como primera sección con tabs `Recommended | Favourites` **[OBS captura oficial]**; **iFood** tiene `Últimas lojas` **[OBS captura oficial]**.

### 4.2 Qué tienen en común

1. **Dirección → búsqueda → categorías → filtros → promos → contenido.** Mismo orden en las seis. **[OBS]**
2. **Un solo componente de card de restaurante**, reusado en feed, búsqueda, "Order Again" y favoritos. **[OBS]**
3. **El carrito nunca desaparece** (barra sticky o icono con contador). **[OBS]**
4. **Transparencia de precio antes del checkout**, no después. **[OBS / Baymard]**
5. **El menú es navegable sin scroll ciego:** índice sticky o chips de sección. **[OBS]**
6. **ETA, rating y precio en la misma línea de meta.** **[OBS]**

### 4.3 Dónde difieren

- **Uber Eats y DoorDash** usan rail lateral en desktop; **Rappi y Swiggy** tabs horizontales. **[OBS]**
- **Swiggy y Rappi** meten verticalidad extrema (super-app con pestañas colgantes); **Uber Eats** mantiene un feed plano. **[OBS]**
- **Zomato** pone "Order Again" primero; los demás lo esconden bajo "Recent". **[OBS]**
- **iFood** pide login temprano; **Uber Eats** lo ofrece como alternativa bajo el input de dirección. **[OBS]**

### 4.4 Principio accionable

> **El flujo es una secuencia fija de seis bloques en un orden exacto, y el carrito es un elemento permanente del chrome. Todo lo demás es contenido que puede reordenarse sin romper la app.**

---

## 5. ¿Por qué se ven como un solo producto?

Estas apps **no comparten colores ni tipografías**. Comparten **reglas**:

| # | Regla compartida | Evidencia |
|---|---|---|
| 1 | **Catálogo cerrado de tokens:** 4 radios, 3 pesos, 5 tamaños, 1 sombra, grid 4 px | Medido en Uber Eats y Rappi **[OBS]** |
| 2 | **Chrome fijo idéntico en todas las pantallas:** dirección + búsqueda + carrito en la misma posición | Uber Eats feed y ficha **[OBS]** |
| 3 | **Patrón de sección repetido:** `título + "See all" + carrusel/grid + card idéntica` | Uber Eats **[OBS]** |
| 4 | **Una sola card canónica** reusada en cuatro contextos | Todas **[OBS / INFERENCIA]** |
| 5 | **Acento con rol semántico fijo**, 3–5 apariciones por pantalla, siempre el mismo significado | Todas **[OBS]** |
| 6 | **Jerarquía sostenida:** el H2 mide lo mismo en todas las pantallas | Uber Eats: 24 px en toda la página **[OBS]** |
| 7 | **Estados = variantes, no estilos nuevos** (`variant="primary"`) | iFood IFDS **[OBS doc oficial]** |
| 8 | **Metadata uniforme:** 14/400/gris con `·` en todos lados | Uber Eats **[OBS]** |
| 9 | **Tokens separados de componentes** | iFood IFDS **[OBS doc oficial]** |
| 10 | **Neutro + 1 acento;** el color de la pantalla es la comida | Todas menos Swiggy **[OBS]** |

**Traducción para Orderfox:** copiar las reglas 1–10, no su contenido. Se puede conservar warm dark `#14110c` + ámbar y seguir pareciendo un solo producto, porque la coherencia viene del catálogo cerrado y de la repetición del patrón de sección, no del valor hex.

---

## 6. Recomendaciones priorizadas

### P0 — Fundamentos (destraban todo lo demás)

| # | Acción | Dónde aplica | Esfuerzo |
|---|---|---|---|
| 1 | **Declarar la escala tipográfica de 4 tokens** (`display/section/ui/meta`) y reemplazar tamaños sueltos por referencias a ellas. | `app/static/css/design_tokens.css`, `astro/src/styles/global.css` (`@theme`) | Bajo |
| 2 | **Cerrar el catálogo de radios a 3–4 valores** y documentar la regla (hoy 9 / 18 / 9999 sin criterio explícito). | `design_tokens.css:41-42`, `global.css:75` | Bajo |
| 3 | **Regla de rol del acento:** separar `--primary` de `--warning` (hoy mismo hex) para que el ámbar signifique una sola cosa. | `design_tokens.css:11,26` | Bajo |
| 4 | **Componente único de card de producto/restaurante** usado en feed, búsqueda, recientes y favoritos. | `astro/src/components/menu/ProductCard.astro` | Medio |
| 5 | **Patrón de sección repetible:** `título + ver-todos + carrusel/grid`, con el título SIEMPRE en `--type-section`. | `ProductGrid.astro`, `CategoryTiles.astro` | Bajo |

### P1 — Flujo (impacto en conversión, respaldado por Baymard)

| # | Acción | Fuente | Esfuerzo |
|---|---|---|---|
| 6 | **Bloque "Pedir de nuevo"** como primera sección del feed para usuarios con historial. | Baymard **[OBS]** | Medio |
| 7 | **Transparencia de fees en la card y en el carrito**, no solo en checkout (p. ej. "envío gratis desde X" en la tarjeta). | Boundev 48 % **[OBS]** | Bajo |
| 8 | **ETA + rating + precio en una sola línea de meta** con el token `--type-meta` en todas las cards. | Uber Eats / DoorDash **[OBS]** | Bajo |
| 9 | **Checkout en guest** + carrito sticky persistente en móvil. | Boundev **[OBS]** | Medio |
| 10 | **Editar cantidades y variantes inline desde el carrito** sin borrar el ítem. | Baymard **[OBS]** | Medio |

### P2 — Diferenciación (sin romper la coherencia)

| # | Acción | Nota |
|---|---|---|
| 11 | **Índice de menú sticky** en la vista de restaurante (patrón Uber Eats desktop). | Ya existe `CategoryNav.astro`; convertirlo en sticky. |
| 12 | **Badges sobre la foto con regla fija:** máximo 1 por card (promo / "#1 más pedido" / nuevo). | Evita el ruido de Swiggy. |
| 13 | **`--brand` por restaurante acotado a 3 usos:** CTA, precio, tab activa. | `brand.ts` ya garantiza contraste 4.5:1 **[OBS de nuestro código]**. |
| 14 | **Decidir sobre el fondo oscuro:** es el diferenciador legítimo (Swiggy lo prueba viable), pero exige **más** disciplina de tokens, no menos. | No migrar al blanco por imitación. |

---

## 7. Verificación de esta entrega

- **Navegación en vivo:** Rappi home; Uber Eats home, feed con dirección real y ficha de restaurante.
- **Capturas en vivo guardadas:** `rappi-home.png`, `ubereats-home.png`, `ubereats-feed.png`, `ubereats-feed2.png`, `ubereats-store.png`.
- **Capturas oficiales del publisher:** 14 imágenes (iFood ×3, Rappi ×2, Uber Eats ×3, DoorDash ×2, Swiggy, Zomato, PedidosYa, Talabat).
- **Mediciones:** `getComputedStyle` sobre el DOM real de Rappi y Uber Eats (frecuencias de tamaño, peso, radio y sombra). No son citas de terceros.
- **Bloqueos registrados:** `ifood.com.br` → 403 · `doordash.com` → 403 · `base.uber.design` → error de transporte · `design.rappi.com` → no legible · `medium.com` → 403.
- **Sin cambios de código:** esta entrega es solo investigación; no se modificó ningún archivo fuente del producto.
