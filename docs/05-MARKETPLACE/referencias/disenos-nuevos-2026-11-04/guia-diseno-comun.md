# Velzia Marketplace — design system v2

Derived from the comparative study of iFood, Rappi, Uber Eats, DoorDash, Swiggy and Zomato (ANALISIS-VISUAL-REFERENCIAS.md) plus approved Velzia prototype decisions (DECISION-INICIO-STITCH.md). It continues the existing identity — light canvas, Plus Jakarta Sans, high-chroma orange accent — and adds the structural rules that make a multi-screen product read as one product.

**Hard rule:** the interface never competes with the food photography. Neutral canvas + one accent with a fixed meaning.

## Language and content
- **All UI copy in Spanish (Colombia), tuteo.** Headlines, labels, buttons, empty states.
- Location: **Riosucio, Caldas**. Currency: **Colombian pesos** ($ 18.900).
- **Never invent** free shipping, guarantees, subscription badges, discounts, ratings, delivery times or metrics. Example values must look plausible and local.

## 1. What makes this one product
1. Closed token catalogue: only the radii, type levels, weights and colours below.
2. Identical chrome (top bar + bottom nav) on every consumer screen.
3. Identical section pattern: title + optional trailing action + rail of the same card.
4. One canonical merchant card reused in feed, search, "Pedir de nuevo" and favourites.
5. Accent with a fixed role: orange means "act here", max 5 appearances per screen, never a large fill.
6. Sustained hierarchy: section titles always headline-lg (24/32/700).
7. States are variants, not new styles.
8. Uniform metadata: rating, ETA and fee always body-md muted with " · " separator.
9. Tokens live apart from components.
10. Neutral + one accent; the colour on screen is the food.

## 2. Colour
- accent #f2460d reserved for high-intent actions only: primary order CTA, active segment, stepper plus, cart badge, active tab marker. Never large surfaces, never body text.
- ink #171717 headlines, titles, prices. muted #71717a descriptions, ETA, counts, inactive icons — the only metadata colour.
- border #e4e4e7 hairlines only. success #16a34a positive states. warning #b45309 warnings — **must not be the accent orange**. rating #f59e0b star glyphs only.
- Surfaces: #ffffff cards over #fbf8ff canvas; #f4f4f5 neutral chips.

## 3. Typography — four levels
| Role | Token | Value |
|---|---|---|
| Screen title | display-lg | 32/40 · 800 |
| Section title | headline-lg | 24/32 · 700 |
| Card title / body | headline-sm · body-lg | 18/24 · 600 · 16/24 · 400 |
| Metadata | body-md | 14/20 · 400 · muted |

- Every section title on every screen uses headline-lg. No exceptions.
- Metadata always body-md muted separated by ·: "4,8 ★ · (120+) · 25-35 min · $ 3.000".
- Hierarchy from size and weight, never from colour. Coloured text marks state.
- Weights 400/600/700/800 only. Prices use price-lg/price-md, tabular numerals.

## 4. Layout
4px grid (xs 4 · sm 8 · md 12 · lg 16 · xl 24), 16px gutters, mobile base 390x844, targets >= 48dp.

Fixed six-block order:
1 top chrome (single address reference · HOTS · cart badge) 2 category rail 3 filter chips 4 one labelled promotion banner 5 repeating sections 6 sticky cart bar (only with items) + bottom navigation.

Approved chrome:
- Top bar: **one** delivery address with chevron, HOTS entry (diamond icon), cart with count badge. **No visible search field on the home screen.**
- Bottom navigation exactly five items: Inicio · Explorar · Pedidos · Buscar · Perfil. Active = ink with accent dot/weight change, inactive = muted; the bar itself never turns orange.
- Address opens a selector: Casa, Trabajo, "Agregar dirección", "Usar ubicación actual".
- Home scrolls continuously; back-to-top appears after scrolling, above the bottom nav.

## 5. Elevation — max 0.16 opacity
L0 canvas #fbf8ff no shadow · L1 cards: 1px border + 0 2px 8px rgba(23,23,23,0.04) · L2 floating panels/sheets: 0 8px 24px rgba(23,23,23,0.08) · L3 sticky cart bar and bottom sheets: 0 16px 36px -4px rgba(23,23,23,0.16). Separation comes from surface contrast and hairlines first.

## 6. Shapes — closed catalogue
Cards 16px · banners and sheets 24px · inputs and controls 8px · thumbnails 12px · chips, badges, buttons and cart bar pill (9999px) · 4px only for hairline tags. **No other radius exists.**

## 7. Components
**Canonical merchant card** — media 4:3 with 12px radius and **one badge maximum** (promo · "#1 más pedido" · "Nuevo"); title headline-sm ink one line; **single meta line** rating · count · ETA in body-md muted; **second line for fee transparency** when relevant (Envío $ 3.000, or "Envío gratis desde $ 25.000" — never an unconditional free-shipping claim); heart outline on the right; no box border, separated by whitespace.

**Section header** — headline-lg title left, optional "Ver todo" label-md ink, optional circular prev/next right, space-md to the rail.

**"Pedir de nuevo"** — first section of the home feed when order history exists; same card plus a compact line ("Hace 3 días · 2 ítems · $ 32.400", body-md muted) and a "Volver a pedir" pill. Section does not exist without history.

**Category rail** — icon/photo tile + label-md below; selected state = surface-container fill or accent underline, never a second accent colour.

**Filter chips** — pill, 36dp; unselected #f4f4f5 fill with muted text; selected ink fill with white text.

**Store menu index** — sticky list of menu sections; active = surface-container fill with ink text, synced with scroll.

**Store header** — 16:9 hero with floating back/favourite; overlapping card with store name (headline-lg), one meta cluster (rating · categories · ETA · address) in body-lg/body-md, an "Shop info" pill, and an in-store search field.

**Cart row** — thumb 12px, name + modifiers, price price-md, **quantity stepper always visible**; "Editar" modifies options in place — removing an item is never the default way to change it.

**Price breakdown (mandatory before confirm)** — Subtotal · Domicilio · Descuento (only if real) · Total, each body-lg, total price-lg, internally consistent. **No charge may appear for the first time at payment.**

**Guest checkout** — visible "Continuar como invitado" beside "Iniciar sesión"; account creation offered after the order.

**Sticky cart bar** — pill inset 16px, Level 3: count · "Ver carrito" · subtotal. Only when the cart has items.

## 8. Screen-specific rules
- **Home feed**: six-block order; "Pedir de nuevo" first when history exists; every section identical in title size and card anatomy; continuous scroll + back-to-top.
- **Store**: hero → store header → delivery/pick-up segment → sticky menu index → sections of menu rows (name, one-line description, price, thumb, + button).
- **Cart / checkout**: editable rows → price breakdown → fulfilment choice → "Continuar" CTA; total always visible in the sticky footer.
- **Explorar / búsqueda**: the search field is the hero of this screen (it lives here, not in the home chrome), then recent searches, category chips, filter chips, vertical list of canonical cards.
- **Merchant panel (desktop, no reference research)**: conservative use of the same tokens; data density over decoration, tabular numbers, neutral surfaces, accent only on the primary action of each view.
- **Courier panel (mobile, no reference research)**: offer card must show payout, distance, ETA and destination before accept/reject; same tokens, no new accent.

## 9. Motion
Reveal opacity 0→1 + translateY(12px→0), 400ms ease-out, 60ms cascade max 4 items · press scale 0.98 on primary buttons 150ms · sheets rise 240ms with 40% backdrop · respect prefers-reduced-motion.

## 10. Accessibility
Contrast >= 4.5:1 body, >= 3:1 large text/icons · accent with white text only at >= 15px/600, otherwise ink on accent · focus ring 2px accent + 2px offset · targets >= 44px (steppers and chips >= 48px) · ratings always carry a numeric value · descriptive alt text on every photo.
