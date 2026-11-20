# Stitch — Velzia Marketplace v2 (research-driven)

**Fecha:** 4 de noviembre de 2026. **Estado:** generación de maquetas para revisión. **No es aprobación de diseño ni autorización para programar.**

Complementa [ANALISIS-VISUAL-REFERENCIAS.md](ANALISIS-VISUAL-REFERENCIAS.md) (el research de 4 ejes que alimenta este design system) y respeta las decisiones de [DECISION-INICIO-STITCH.md](DECISION-INICIO-STITCH.md).

---

## 1. Qué se creó

| Recurso | ID |
|---|---|
| Proyecto Stitch | `projects/15705309489682678635` — "Velzia Marketplace — Research v2 (2026-11-04)" |
| Design system | `assets/15911882407062488441` — "Velzia Marketplace — Research v2" |
| Fuente canónica del design system | [DESIGN-MD-STITCH.md](DESIGN-MD-STITCH.md) |

**Tema:** continuidad con el proyecto Stitch aprobado (`projects/12169066038699855478`): canvas claro `#fbf8ff`, acento naranja `#f2460d`, Plus Jakarta Sans, `ROUND_EIGHT`, modo LIGHT. Encima se codificaron las reglas estructurales del research.

**Decisiones tomadas por Daniel (2026-11-04):** tema = continuidad con Stitch actual · ubicación = proyecto nuevo · alcance = las 6 pantallas.

---

## 2. Las 6 pantallas

| # | Título | Device | Screen ID | Tamaño | Estado |
|---|---|---|---|---|---|
| 1 | Velzia — Inicio Riosucio | MOBILE | `d567af1966a6465682ee7f5a90b5648d` | 780×3156 | COMPLETE |
| 2 | Velzia — Asadero & Fogón Riosuceño | MOBILE | `ebf2665267b14ebe96cad8023bdf4bb6` | 780×3526 | COMPLETE |
| 3 | Velzia — Carrito y Checkout Riosucio | MOBILE | `01f5f35966d1413caf94bb02100a7ea3` | 780×3246 | COMPLETE |
| 4 | Velzia — Explorar | MOBILE | `e136d401c5744beca8837fa2e66784cf` | 780×4638 | COMPLETE |
| 5 | Velzia Aliados — Panel de Pedidos | DESKTOP | `c858b07dae4c48a5a2a61b2892010cd6` | 2560×2048 | COMPLETE |
| 6 | Velzia Repartidores — Panel de Ofertas | MOBILE | `1dbb69c2b653412a85d5c000f2dc08a8` | 780×2086 | COMPLETE |

Las 4 pantallas de cliente comparten el mismo chrome: dirección única `Cra. 15 #18-20, Riosucio` + chevron, entrada HOTS (diamante), carrito con badge, y navegación inferior de exactamente 5 ítems (Inicio · Explorar · Pedidos · Buscar · Perfil).

**Pantallas 5 y 6 (panel de comercio y panel de repartidor) no tienen respaldo en el research visual** — el estudio cubrió apps de comida del lado del consumidor. Se diseñaron de forma conservadora con los mismos tokens. **[NO VERIFICADO]**

---

## 3. Verificación sobre el HTML generado

Se descargó el HTML de las 6 pantallas y se midió programáticamente (no a ojo). Esto es lo que **sí** se cumple y lo que **no**.

### 3.1 Lo que sí se cumple

| Regla | Resultado |
|---|---|
| Sin "envío gratis" incondicional | **0 casos** en las 6 pantallas. Todo "gratis" va seguido de "desde $ …" ✓ |
| Copy en español, pesos colombianos, Riosucio | **6/6** ✓ |
| Plus Jakarta Sans | **6/6** ✓ |
| Navegación inferior de 5 ítems (pantallas de cliente) | **4/4** ✓ |
| "Pedir de nuevo" + "Volver a pedir" en el Inicio | presente ✓ |
| Sin fuga de texto en inglés visible | ninguna (las coincidencias `home`, `search`, `cart` son nombres de clases CSS, no texto) ✓ |

### 3.2 Lo que NO se cumple — el catálogo de tokens se abrió

Esta es la finding importante: **la generación no respeta el catálogo cerrado**, que era justamente el hallazgo P0 del research.

| Regla del design system | Realidad medida | Pantalla peor |
|---|---|---|
| **~4 niveles tipográficos** | **9 a 12 tamaños distintos por pantalla** (10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 24, 26, 28) | Explorar: **12** |
| **4 roles de radio** | 3 a **6 radios distintos** (8, 12, 16, 20, 24, 32, 9999) | Panel comercio: **6** |
| **Máx. 5 elementos naranja** | 4 a **8** apariciones de `#f2460d` | Ficha y panel comercio: **8** |
| **Sombra máx. 0.16 opacidad** | hasta **0.30** | Ficha: 0.30 · Inicio: 0.24 |
| **Pesos 400/600/700/800** | aparece también **500** | 4 de 6 pantallas |

**Interpretación:** el research decía que la coherencia entre pantallas no viene del valor hex sino del catálogo cerrado. Este experimento lo confirma desde el otro lado — aunque se le pida al modelo un catálogo cerrado en el prompt, **el catálogo se diluye**. Es la misma causa raíz que el P0 de `design_tokens.css`: sin una capa que *fuerce* los valores, la jerarquía se degrada.

**Lección accionable:** Stitch sirve para validar composición, flujo y copy. **No sirve como fuente de tokens** — la escala tipográfica y los radios deben salir de `design_tokens.css` (P0-1 y P0-2 de `ANALISIS-VISUAL-REFERENCIAS.md`) y la maqueta debe medirse contra ella, no al revés.

---

## 4. Límites de esta entrega

- **No se pudieron exportar las capturas a disco.** Las URLs de descarga de Stitch devuelven **HTTP 401** desde el shell, y el MCP `download_file` solo devuelve base64 por contexto (no hay herramienta de escritura a disco en el catálogo). **Las 6 imágenes se ven desde la UI de Stitch.** **[NO VERIFICADO visualmente]**
- **La verificación de §3 es sobre el HTML, no sobre el render.** Un tamaño declarado en una clase puede no traducirse al layout final. **[NO VERIFICADO visualmente]**
- **Los paneles 5 y 6 no tienen research de respaldo.** **[NO VERIFICADO]**
- **No hay interacción ni navegación:** son pantallas estáticas. Scroll, sticky, transiciones y estados (vacío, carga, error) no existen. **[NO VERIFICADO]**
- **Los valores de precio, rating, ETA y cantidad de resultados son inventados como placeholder.** No representan datos reales del negocio.

---

## 5. Estado del repo

Archivos nuevos (sin commit):

- `docs/05-MARKETPLACE/ANALISIS-VISUAL-REFERENCIAS.md` — el research de 4 ejes
- `docs/05-MARKETPLACE/DESIGN-MD-STITCH.md` — design system canónico
- `docs/05-MARKETPLACE/STITCH-RESEARCH-V2.md` — este documento
- `docs/05-MARKETPLACE/referencias/visual-2026-11-04/` — 19 imágenes de evidencia

Modificado (1 línea de cross-link):

- `docs/05-MARKETPLACE/ANALISIS-UX-REFERENCIAS.md`

**No se modificó ningún archivo fuente del producto.**

---

## 6. Siguiente paso sugerido

1. Revisar las 6 pantallas en la UI de Stitch y marcar qué composición gusta.
2. Ejecutar los **P0** del research en el código (escala tipográfica, catálogo de radios, separar `--primary`/`--warning`) — son los que hacen que el producto real cumpla lo que la maqueta no logra sostener.
3. Si alguna pantalla conviene, regenerarla con `edit_screens` afinando el prompt, o bien aceptarla y traducirla a Astro/Flask con los tokens del código.
