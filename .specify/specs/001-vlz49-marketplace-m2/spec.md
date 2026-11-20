# Especificación: [1.2] Modelo marketplace base M2 (VLZ-49)

**Fuente de verdad:** Linear VLZ-49 · Proyecto: VELZIA Marketplace — App Android/iOS
**Estado:** In Progress · **Tamaño:** M · **Depende de:** [1.1] (M1)

## Resumen
Crear las tablas base del marketplace (`customers`, `customer_addresses`, `business_hours`), extender `restaurants` (+6 columnas) y `orders` (+9 columnas) solo con columnas nullable, y añadir el rol `operator` en `users`. Todo según `docs/05-MARKETPLACE/DISENO-DE-DATOS.md` (migración M2) y `ARRANQUE-M2.md`.

## Historias de usuario
- Como **cliente final** (actor nuevo del marketplace), quiero registrar mi cuenta y guardar direcciones, para poder pedir desde la app.
- Como **comercio SaaS existente**, quiero poder entrar al marketplace (opt-in) sin nueva suscripción, con mi vitrina apagada por defecto.
- Como **operador VELZIA**, quiero tener rol `operator` (`users.role`, `restaurant_id NULL`) para una futura consola de aprobación.
- Como **sistema**, quiero que los pedidos del canal marketplace se identifiquen (`channel='marketplace'`) sin romper los pedidos QR actuales.

## Criterios de aceptación (de VLZ-49)
1. Migraciones aditivas aplicadas en `migrations/versions/` (no prototipo aislado).
2. Tests de modelo para las tablas y columnas nuevas.
3. Ningún contrato actual del SaaS cambia (regla D6): smoke de app legacy verde en CI.

## Requisitos funcionales
- `customers`, `customer_addresses`, `business_hours` como tablas nuevas; dirección con `zone_id` nulo = cobertura extendida (nunca bloqueo).
- `restaurants` +6 columnas nullable; vitrina apagada por defecto (`false`/`none`).
- `orders` +9 columnas nullable, incl. `channel` y snapshot de dirección.
- Rol `operator` en `users` (texto, `restaurant_id` ya nullable).
- `commission_rule_id` en orders **aplazado** hasta crear `commission_rules` (M4) para disponer de FK.

## Estado 2026-11-06 (rama arena/e2a26c8e-orderfox)
- ✅ Migración M2 real (3a1b2c3d4e5f) + modelos + 12 tests pasando
- ✅ T4 índice idempotencia marketplace (6d4e5f6a7b8c) — conflicto resuelto
- ✅ T5 edge cases business_hours (5c3d4e5f6a7b) — weekday 0-6, 24h documentado
- ✅ T7 rol operator (4b2c3d4e5f6a) — restaurant_id NULL validado
- ⏳ Pendiente: verificación PostGIS/upgrade real en CI (T9/T10)

## No-goals
- No activar modelos en la app ni registrar clientes reales todavía.
- No implementar permisos del rol operator (llega con la consola, VLZ-54).
- No crear `commission_rules` (eso es M4).

## Referencias
- `docs/05-MARKETPLACE/DISENO-DE-DATOS.md` (bloque M2, decisiones D1–D6)
- `docs/05-MARKETPLACE/ARRANQUE-M2.md` (evidencia CI 40938053691)
- `scripts/marketplace/m2_draft_schema.py` (prototipo validado)
