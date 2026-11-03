---
name: Velzia Dynamic Commerce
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
  primary-fixed: '#ffdbd1'
  primary-fixed-dim: '#ffb5a0'
  on-primary-fixed: '#3b0900'
  on-primary-fixed-variant: '#872000'
  secondary-fixed: '#e5e2e1'
  secondary-fixed-dim: '#c8c6c5'
  on-secondary-fixed: '#1c1b1b'
  on-secondary-fixed-variant: '#474746'
  tertiary-fixed: '#7ffc97'
  tertiary-fixed-dim: '#62df7d'
  on-tertiary-fixed: '#002109'
  on-tertiary-fixed-variant: '#005320'
  background: '#fbf8ff'
  on-background: '#1a1b22'
  surface-variant: '#e3e1ec'
typography:
  headline-xl:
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

## Brand & Style

This design system expresses a high-end, rapid-utility multi-category marketplace bridging culinary dining, daily groceries, boutique retail, and urgent pharmaceutical delivery. The interface combines the functional rigor of modern Android (Material 3 ergonomic guidelines, standard 48dp minimum interactive targets) with the editorial refinement of premium European delivery platforms.

The emotional tone balances confidence, instant clarity, and appetite appeal:
- **Tone:** Pristine, immediate, structured, and friction-free.
- **Visual Language:** Crisp white canvas layers, tactile neutral containers (`#F4F4F5`), and surgical deployments of high-chroma orange (`#F2460D`) to direct eye movement toward conversion funnels without visual exhaustion.
- **Platform Integrity:** Optimized for mobile-first thumb zones, using bottom sheets, sticky contextual bars, smooth horizontal rail navigation, and structural card elevations.

## Colors

The palette establishes an ultra-clean foundation allowing photography and merchant brand imagery to take center stage, punctuated by a bold signature accent.

### Color Tokens & Application
- **Primary Accent (`#F2460D`):** Reserved exclusively for high-intent interactive drivers—primary order buttons, floating cart alerts, active segment indicators, and interactive stepper increases. It must never be diluted on large passive surface fills.
- **Text Primary / Carbon Black (`#171717`):** Applied to headlines, merchant titles, product titles, prices, and high-emphasis labels to maintain crisp, legible contrast.
- **Text Secondary / Muted Zinc (`#71717A`):** Used for dish descriptions, delivery ETAs, category subtitles, inactive icons, and metadata counters.
- **Surface Canvas (`#FFFFFF`):** Base screen background, active card layers, and bottom sheet containers.
- **Surface Subdued / Neutral Container (`#F4F4F5`):** Inactive category chip pills, item image placeholders, structural dividers, and secondary counter buttons.
- **Border / Subtle Boundary (`#E4E4E7`):** Hairline strokes (1px) for card delimiters, modal headers, and input states.
- **Semantic Success (`#16A34A`):** Pharmacy operational tags, complimentary delivery vouchers, eco-packaging indicators, and order completion indicators.
- **Semantic Rating (`#F59E0B`):** Star ratings, badge highlights, and premier merchant indicators.

## Typography

This system specifies **Plus Jakarta Sans** across all typographic tiers. Its modern geometric curves provide welcoming warmth, while its tall x-height and open apertures deliver rapid legibility at small sizes during movement or fast scanning.

- **Headlines:** Dense and authoritative with slightly tightened tracking (`-0.01em` to `-0.02em`) to anchor store fronts, section divisions, and sheet headings.
- **Numbers & Monetary Metrics:** Rendered in `price-lg` and `price-md` leveraging bold tabular numeric balance to ensure alignment across line items and order totals.
- **Subtexts & Body:** Controlled heights avoid line crowding when rendering multi-line ingredient or prescription disclaimers.

## Layout & Spacing

The layout model is optimized around mobile ergonomics, using a fluid viewport system governed by 4dp/8dp incremental logic.

### Form Factors & Grids
- **Mobile (Base viewport &lt; 600dp):** Fluid single-column arrangement with `margin: 1rem` (16dp) outer gutters. Content spans full width or horizontal overflow scroll for chips, category rails, and promotions.
- **Tablet & Large Screens (&ge; 600dp):** Constrained layout width with a maximum container of 960dp, utilizing a multi-column card matrix (2 columns for menu items, 3 to 4 for category rails) with `gutter: 1rem`.

### Touch & Reachability Standards
- Interactive targets (add buttons, filters, quantity selectors) strictly adhere to an accessibility floor of 48x48dp.
- Vital flows (Cart trigger, customization checkout CTA) live in persistent bottom viewports within the ergonomic reach of the thumb.
- Scrolling feeds use sticky section headers that affix immediately beneath top search bars to maintain context during deep product catalogs.

## Elevation & Depth

Visual hierarchy leverages crisp structural outlines combined with delicate, warm-tinted ambient drop shadows to prevent muddy gray overlapping.

### Elevation Levels
- **Level 0 (Flat / Canvas):** `#FFFFFF` or `#F4F4F5`. Zero shadow. Used for flat page bases, unselected chips, and neutral layout segment backgrounds.
- **Level 1 (Subtle Stack / Cards):** Hairline border `1px solid #E4E4E7` combined with an ambient blur: `0px 2px 8px rgba(23, 23, 23, 0.04)`. Applied to standard menu item cards, store profile badges, and horizontal gallery cards.
- **Level 2 (Hover / Elevated Panels):** `0px 8px 24px rgba(23, 23, 23, 0.08)`. Applied to category chips when active, floating merchant meta-cards, and search sheets.
- **Level 3 (Overlay / Floating Actions & Bottom Sheets):** `0px 16px 36px -4px rgba(23, 23, 23, 0.16)`. Applied to the sticky bottom Cart Bar, modal overlay sheets, and full-screen category drawers.
- **Scaffold Blur Effect:** Sticky top app bars and the floating cart backdrop integrate a modern CSS backdrop blur (`backdrop-filter: blur(16px); background: rgba(255, 255, 255, 0.85)`), allowing vibrant content colors to bleed softly beneath structural chrome.

## Shapes

The system implements a refined curved geometry (`roundedness: 2`), applying distinct boundary shapes according to component scale:

- **Full Pill (`9999px`):** Used for navigation chips, stepper pills, badge indicators, and floating cart containers to convey seamless, organic tactile targets.
- **Container Radius (`16px` to `24px`):** Used for product card previews, merchant banner wrappers, and modal panels, creating modern visual framing.
- **Standard Radius (`8px` to `12px`):** Used for mini thumbnails, selection controls (checkboxes), and text input fields.

## Components

### Buttons
- **Primary Button:** Height 48dp, solid `#F2460D` background, `#FFFFFF` text (`label-lg`), `rounded-full` or `rounded-xl`. Active state features a smooth 0.98 scale transition.
- **Secondary / Ghost Button:** Height 48dp, `#F4F4F5` background, `#171717` text, no border.
- **Quantity Stepper:** Pill shape (`9999px`), light gray fill `#F4F4F5`, containing circular tap zones for minus/plus icons with centered bold numeric indicators.

### Chips & Horizontal Tabs
- **Category Tabs:** Pill shape, padding `8px 16px`, height 36dp. Unselected: `#F4F4F5` fill, `#71717A` text (`label-md`). Selected: `#171717` fill with `#FFFFFF` text, or `#F2460D` underline accent when functioning as sticky tabs.

### Menu Item Card
- **Layout:** Horizontal split layout inside a rounded card (`16px`). Left side contains Item Title (`headline-sm`), description (`body-sm`, max 2 lines, `#71717A`), and Price (`price-md`). Right side features a 96x96dp rounded image (`12px`) with an absolute-positioned floating "+" button (36x36dp, `#FFFFFF` surface with `#171717` glyph, elevated at Level 1).

### Restaurant & Store Header
- **Structure:** Immersive 16:9 banner image overlayed with back/favorite floating action buttons. Beneath the image, an overlapping floating white card (`rounded-2xl`, Level 2 elevation) contains the Store Name (`headline-lg`), meta cluster (Rating `#F59E0B` icon + score, ETA "20-30 min", Delivery fee), and category badges.

### Floating Cart Bar
- **Positioning:** Persistent fixed floating bottom bar, inset 16dp from sides and bottom. Height 56dp, pill-shaped (`9999px`), solid `#171717` or `#F2460D` background, Level 3 elevation. Contains item counter pill on the left, "View Cart" in the center (`label-lg`, white), and subtotal on the right.

### Product Customization Bottom Sheet
- **Structure:** Slides up from bottom over a 40% black backdrop. Features top drag handle (32x4dp `#E4E4E7`), sticky product header, scrollable options list with radio/checkbox groups, and a sticky bottom footer containing the quantity stepper and "Add to Order" primary action button.