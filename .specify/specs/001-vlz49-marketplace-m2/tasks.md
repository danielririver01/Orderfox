# Tareas: VLZ-49 — Modelo marketplace base M2

- [x] T1. Crear migración Alembic M2 con `customers`, `customer_addresses`, `business_hours`
- [x] T2. Migración aditiva `restaurants` +6 columnas nullable (opt-in vitrina apagada por defecto)
- [x] T3. Migración aditiva `orders` +9 columnas nullable (`channel`, snapshot dirección, etc.)
- [x] T4. Resolver conflicto de índices de idempotencia noted en ARRANQUE-M2
- [x] T5. Definir edge cases de `business_hours` (24h, cerraduras, zona horaria)
- [x] T6. Modelos SQLAlchemy con tipos espaciales en instancias separadas (regresión GeoAlchemy2)
- [x] T7. Validación de rol `operator` a nivel de modelo (`restaurant_id NULL`)
- [x] T8. Tests de modelo para tablas/columnas nuevas
- [ ] T9. Smoke de contratos legacy del SaaS (regla D6) en CI
- [ ] T10. Verificar upgrade/downgrade limpio en PostgreSQL de prueba
- [x] T11. Documentar evidencia CI en `docs/05-MARKETPLACE/` y comentar en Linear VLZ-49
