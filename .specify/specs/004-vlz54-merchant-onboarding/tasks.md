# VLZ-54 — checklist backend de publicación gradual

- [x] T1. Decisión: auto-publicar al pasar validaciones mínimas; revisión humana solo por alerta/reporte.
- [x] T2. Endpoint autenticado owner-only (no acepta restaurant_id del cliente).
- [x] T3. Validar dirección, pin, categorías y business_hours antes de mutar.
- [x] T4. Guardar ubicación PostGIS y reemplazar categorías/horarios de manera transaccional/idempotente.
- [x] T5. Documentar operación en OpenAPI y cubrir con tests.
- [ ] T6. Alertas/reportes y flujo de intervención humana con actor, motivo y resultado auditables.
- [ ] T7. UI de alta en app de comercios (bloque móvil, no backend).
- [ ] T8. Validar endpoint con PostgreSQL/PostGIS real.
