---
name: Velzia Marketplace — Research-Driven
colors:
  surface: '#fbf8ff'
  surface-dim: '#dad9e3'
  surface-bright: '#fbf8ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f4f2fd'
  surface-container: '#eeedf7'
  surface-container-high: '#e8e7f1'
  surface-container-highest: '#e3e1ec'
  on-surface: '#1a1b22'
  on-surface-variant: '#5c4038'
  inverse-surface: '#2f3038'
  inverse-on-surface: '#f1effa'
  outline: '#916f67'
  outline-variant: '#e5beb3'
  surface-tint: '#b12d00'
  primary: '#ad2c00'
  on-primary: '#ffffff'
  primary-container: '#d83900'
  on-primary-container: '#fffbff'
  inverse-primary: '#ffb5a0'
  secondary: '#5f5e5e'
  on-secondary: '#ffffff'
  secondary-container: '#e2dfde'
  on-secondary-container: '#636262'
  tertiary: '#006b2c'
  on-tertiary: '#ffffff'
  tertiary-container: '#00873a'
  on-tertiary-container: '#f7fff2'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  background: '#fbf8ff'
  on-background: '#1a1b22'
  surface-variant: '#e3e1ec'
  accent: '#f2460d'
  ink: '#171717'
  muted: '#71717a'
  border: '#e4e4e7'
  success: '#16a34a'
  warning: '#b45309'
  rating: '#f59e0b'
typography:
  display-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 32px
    fontWeight: '800'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 20px
    fontWeight: '700'
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.005em
  body-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
    letterSpacing: 0em
  body-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: 0em
  body-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0.01em
  label-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 15px
    fontWeight: '700'
    lineHeight: 20px
    letterSpacing: 0.005em
  label-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 13px
    fontWeight: '600'
    lineHeight: 18px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.02em
  price-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 18px
    fontWeight: '800'
    lineHeight: 24px
    letterSpacing: -0.01em
  price-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 15px
    fontWeight: '700'
    lineHeight: 20px
    letterSpacing: 0em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1rem
  margin: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

# Velzia Marketplace — design system v2

Design system for the Velzia marketplace consumer app, derived from a comparative study of iFood, Rappi, Uber Eats, DoorDash, Swiggy and Zomato (see `ANALISIS-VISUAL-REFERENCIAS.md`) plus the approved Velzia prototype decisions (`DECISION-INICIO-STITCH.md`). It continues the existing Velzia visual identity — light canvas, Plus Jakarta Sans, high-chroma orange accent — and adds the structural rules that make a multi-screen product read as one product.

**Hard rule for every screen:** the interface never competes with the food photography. Neutral canvas + one accent with a fixed meaning.

## Language and content

- **All UI copy in Spanish (Colombia), tuteo.** Headlines, labels, buttons, empty states: Spanish. Design tokens and comments may stay in English.
- Location context: **Riosucio, Caldas**. Currency: **Colombian pesos** (`$ 18.900`).
- **Never invent:** free shipping, money-back guarantees, subscription badges, discounts, ratings, delivery times, order counts or any metric. Example values are placeholders and must look plausible and local.
- ETA and fees shown only when the flow actually has them.

## 1. What makes this one product

Ten rules, applied without exception across all screens:

1. **Closed token catalogue.** Only the radii, type levels, weights and colours defined below. No new values to solve a special case.
2. **Identical chrome.** Same top bar and same bottom navigation on every consumer screen.
3. **Identical section pattern.** Every content section = section title + optional trailing action + horizontal or vertical rail of the same card.
4. **One canonical merchant card**, reused in feed, search, "Pedir de nuevo" and favourites.
5. **Accent with a fixed role.** Orange means "act here". Three to five appearances per screen, never a large background fill.
6. **Sustained hierarchy.** Section titles always `headline-lg`. Never bigger because a section feels more important.
7. **States are variants, not new styles.** Selected, disabled, loading and error are variants of the same component.
8. **Uniform metadata.** Rating, ETA and fee always render with `body-md` / `muted` and the `·` separator.
9. **Tokens live apart from components.** A component consumes a token; it does not redefine it.
10. **Neutral + one accent.** The colour on screen is the food.

## 2. Colour

- **`accent #f2460d` — reserved for high-intent actions only:** primary order CTA, active segment indicator, quantity stepper plus, cart badge, active tab marker. Never on large passive surfaces, never on body text, never on decorative shapes.
- **`ink #171717`** headlines, merchant and product titles, prices, high-emphasis labels.
- **`muted #71717a`** descriptions, ETA, ratings count, category subtitles, inactive icons. **This is the only metadata colour.**
- **`border #e4e4e7`** 1px hairlines only.
- **`success #16a34a`** positive states: fee waived, order confirmed, open store.
- **`warning #b45309`** warnings and expiring states. **Must not be the accent orange** — two meanings never share one colour.
- **`rating #f59e0b`** star glyphs only, and only in ratings (monochrome ratings elsewhere).
- Surfaces: `#ffffff` cards over `#fbf8ff` canvas; `#f4f4f5` for neutral chips and placeholders.

**Accent budget per screen: max 5 orange elements.** Exceeding it means something should be neutral.

## 3. Typography — four levels, and only four

The scale above is a catalogue. **Each screen role maps to exactly one level:**

| Role | Token | Value |
|---|---|---|
| Screen title | `display-lg` | 32 / 40 · 800 |
| Section title | `headline-lg` | 24 / 32 · 700 |
| Card title, control, body | `headline-sm` / `body-lg` | 18 / 24 · 600 · 16 / 24 · 400 |
| Metadata | `body-md` | 14 / 20 · 400 · `muted` |

Hard rules:

- **Every section title on every screen uses `headline-lg`.** No exceptions for "important" sections.
- **Metadata is always `body-md` `muted`**, separated by `·`. Example: `4,8 ★ · (120+) · 25-35 min · $ 3.000`.
- **Hierarchy comes from size and weight, not colour.** Coloured text marks state, never rank.
- **Weights in use: 400, 600, 700, 800.** No decorative weights, no italics for emphasis.
- Prices use `price-lg` / `price-md` with tabular numerals.

## 4. Layout and spacing

- 4px grid (`space-xs` 4 · `space-sm` 8 · `space-md` 12 · `space-lg` 16 · `space-xl` 24). Gutters 16px.
- Mobile base viewport 390×844. Interactive targets ≥ 48×48dp.

### Screen order (fixed, six blocks)

```
1 top chrome      address (single reference) · HOTS · cart badge
2 discovery       category rail  (or category tiles)
3 filters         horizontal chips
4 promotion       one banner, labelled as example
5 content         repeating sections: headline-lg + rail
6 bottom chrome   sticky cart bar (only when cart has items) + bottom navigation
```

### Approved chrome

- **Top bar:** a **single** delivery address reference with chevron, the **HOTS** entry (diamond icon) and the **cart** with count badge. No visible search field in the home screen.
- **Bottom navigation, exactly five items:** Inicio · Explorar · Pedidos · Buscar · Perfil. Active item `ink`, inactive `muted`, accent dot or weight change for the active state — not a colour change of the whole bar.
- The address control opens a selector with saved addresses (Casa, Trabajo), "Agregar dirección" and "Usar ubicación actual".
- Home scrolls continuously; a back-to-top control appears after scrolling and sits above the bottom navigation.

## 5. Elevation — three levels, low opacity

- **Level 0 — canvas:** `#fbf8ff`, no shadow.
- **Level 1 — cards:** 1px `border` + `0 2px 8px rgba(23,23,23,0.04)`.
- **Level 2 — floating panels and sheets:** `0 8px 24px rgba(23,23,23,0.08)`.
- **Level 3 — sticky cart bar and bottom sheets:** `0 16px 36px -4px rgba(23,23,23,0.16)`.

**No shadow exceeds 0.16 opacity.** Separation comes from surface contrast and hairlines first; shadow only lifts genuinely floating elements.

## 6. Shapes — closed catalogue, four roles

| Role | Token | Value |
|---|---|---|
| Cards, banners, sheets | `lg` / `xl` | 16px (card) · 24px (banner/sheet) |
| Inputs, thumbnails, checkboxes | `DEFAULT` / `md` | 8px (control) · 12px (thumb) |
| Chips, badges, buttons, cart bar | `full` | pill |
| Hairline tags, progress ticks only | `sm` | 4px |

**No other radius values exist.** Buttons and chips are always pills; cards are always 16px.

## 7. Components

### Canonical merchant card (single component, four contexts)

- Media: 4:3 photo, `md` 12px radius, **one badge maximum** overlaid (promo · "#1 más pedido" · "Nuevo").
- Title: `headline-sm` `ink`, one line, ellipsis.
- **Meta line: exactly one line** — rating · rating count · ETA, in `body-md` `muted`.
- **Fee transparency: a second line when relevant** — `Envío $ 3.000` or `Envío gratis desde $ 25.000`, in `body-sm` `success` when favourable, `muted` otherwise. Never claim free shipping without a condition.
- Heart/favourite on the right, `ink` outline, no colour fill.
- **No border box around the card:** separation by whitespace between cards inside a section rail.

### Section header (the repeating unit)

`headline-lg` title on the left, optional trailing action (`Ver todo` in `label-md` `ink`), optional prev/next circular buttons on the right. Vertical gap to the rail: `space-md`.

### "Pedir de nuevo" block

First section of the home feed when the user has order history. Same section header, same canonical card, plus a compact one-line order summary (`Hace 3 días · 2 ítems · $ 32.400` in `body-md` `muted`) and a `Volver a pedir` pill action. When there is no history this section does not exist.

### Category rail and tiles

Icon or photo tile + `label-md` label underneath. Selected state: `surface-container` fill or accent underline — **never a second accent colour**.

### Filter chips

Pill, `space-sm` vertical / `space-md` horizontal padding, 36dp tall. Unselected: `#f4f4f5` fill, `muted` text. Selected: `ink` fill, white text.

### Store page menu index

Sticky left/top index of menu sections (`Destacados`, `Bowls`, `Bebidas`…). Active section: `surface-container` fill with `ink` text. Scroll position and active section stay in sync.

### Store header

16:9 hero photo with floating back and favourite buttons; overlapping card below with store name (`headline-lg`), the **single meta cluster** (rating · categories · ETA · address) in `body-lg`/`body-md`, an `Shop info` pill, and an in-store search field.

### Cart row with inline editing

Thumbnail (`md` 12px), name + modifiers (`body-lg` + `body-sm` `muted`), price (`price-md`). **Quantity stepper always visible on the row** (pill, `#f4f4f5`). A "Editar" affordance modifies options **in place** — removing an item is never the default way to change it.

### Price breakdown (mandatory before confirm)

`Subtotal`, `Domicilio`, `Descuento` (only if real), `Total` — each row `body-lg`, total in `price-lg`. Values are example placeholders and must be consistent within the screen. **No charge may appear for the first time at payment.**

### Guest checkout

Before payment: identity captured as optional. A visible `Continuar como invitado` path sits beside `Iniciar sesión`; account creation is offered after the order, not as a gate.

### Sticky cart bar

Pill, inset 16px, Level 3 elevation. Left: item count. Centre: `Ver carrito` (`label-lg`). Right: subtotal (`price-md`). Present only when the cart has items; never blocks the last visible row.

## 8. Screen-specific rules

- **Home feed:** six-block order; "Pedir de nuevo" first when history exists; every subsequent section identical in title size and card anatomy; continuous scroll with back-to-top.
- **Store:** hero → store header → delivery/pick-up segment → sticky menu index → sections of menu rows. Menu row: name, one-line description, price, thumb, `+` button.
- **Cart / checkout:** editable rows → price breakdown → fulfilment choice → `Continuar` CTA. Total always visible in the sticky footer.
- **Explorar / búsqueda:** search field is the hero of this screen (it lives here, not in the home chrome), followed by recent searches, category chips, filter chips and a vertical list of canonical cards.
- **Merchant panel (desktop, no reference research):** conservative use of the same tokens. Data density over decoration, tabular numbers, neutral surfaces, accent only on the primary action of each view.
- **Courier panel (mobile, no reference research):** offer card must show payout, distance, ETA and destination before accept/reject. Same tokens, same type levels, no new accent.

## 9. Motion

- Reveal: `opacity 0→1` + `translateY(12px→0)`, 400ms, ease-out; 60ms cascade, max 4 items.
- Press feedback: scale 0.98 on primary buttons, 150ms.
- Sheets: rise 240ms with 40% backdrop.
- **Respect `prefers-reduced-motion`.** No infinite decorative animation.

## 10. Accessibility

- Contrast ≥ 4.5:1 body text, ≥ 3:1 large text and icons.
- Accent `#f2460d` is used with white text only at ≥ 15px/600; otherwise `ink` on accent.
- Visible focus ring: 2px accent with 2px offset.
- Targets ≥ 44px; steppers and chips ≥ 48px.
- Star ratings always carry a numeric value; colour is never the only signal for state.
- Every photo has descriptive alt text.
