# Iconos oficiales Lucide — categorías de Velzia GO

Los dibujos personalizados de la intervención anterior fueron sustituidos por recursos de la biblioteca [Lucide](https://lucide.dev). **No se diseñaron ni retocaron los trazos.**

- Versión: **1.78.0**. Commit oficial: `e00b2b26350fe4dfb6f5273aa366f94974430903`.
- Retícula SVG de 24 × 24, trazo oficial uniforme de **2 px**, extremos y uniones redondeados.
- Los 11 `.svg` son copias byte a byte de `lucide-icons/lucide`, fijadas al commit anterior. `lucide-manifest.json` conserva nombre oficial, URL y SHA-256 de cada fuente.
- `LICENSE-LUCIDE` conserva las licencias y atribuciones del repositorio oficial.
- Los `.png` transparentes de 96 × 96 son exportaciones técnicas de esos SVG para el componente `Image` de React Native. A 32 dp ofrecen resolución 3×; no requieren un renderizador SVG ni una dependencia nueva.
- La exportación solo establece tamaño y color en el contenedor HTML; no modifica paths, geometría, proporciones ni grosor de trazo. `CategoryIcon` mantiene tamaños y colores GO con `tintColor`.
- No incluyen caritas, emojis ni dibujos propios. No afectan iconos de Hub, Rider o Control.

| Uso en GO | Nombre oficial Lucide |
|---|---|
| Todo / Más categorías | `layout-grid` |
| Restaurantes | `utensils` |
| Supermercados | `shopping-basket` |
| Café / cafeterías | `coffee` |
| Postres / repostería | `cake-slice` |
| Hamburguesas | `hamburger` |
| Pizza | `pizza` |
| Saludable | `leaf` |
| Cocina mexicana | `cooking-pot` |
| Cocina colombiana | `soup` |
| Otras categorías | `store` |

No se agregan categorías ni se alteran sus filtros. El montaje y las capturas de la revisión están en los artefactos locales de `go-lucide-categories-20261123`.
