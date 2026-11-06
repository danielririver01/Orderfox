# Velzia / Orderfox Constitution

## Core Principles

### I. Compatibilidad primero con el SaaS activo (regla D6)
Toda migración del marketplace es **aditiva y nullable**: ningún contrato actual del SaaS (restaurante por QR) puede romperse. Migración antes que el código que la usa; el backend viejo ignora lo nuevo.

### II. El dinero no queda en el aire
Cada monto (venta, comisión, domicilio, pago al repartidor, reembolso) tiene tabla, actor y momento en el libro mayor (`ledger_entries`). Nada se borra: los reembolsos son contra-asientos con `reversal_of`. La comisión se congela en el pedido al confirmar.

### III. Las reglas de negocio viven versionadas, nunca se editan
`commission_rules` y tarifas son inmutables una vez vigentes: cambiar = fila nueva con `version+1`. El pasado no se reescribe.

### IV. Cobertura sin muro
Ninguna dirección se rechaza por geografía: fuera de zona de promesa se clasifica como cobertura extendida. La app nunca bloquea la compra por ubicación.

### V. Test-First y evidencia CI
Todo cambio de esquema se prueba en PostgreSQL sintético en CI antes de merge; tests de modelo obligatorios; smoke de los contratos legacy del SaaS en cada corrida.

### VI. Seguridad y privacidad
Credenciales solo vía variables de entorno; Clerk para auth; datos de clientes protegidos; webhooks de pago con deduplicación idempotente.

## Technology Stack
- Backend: Python 3.12+, Flask, SQLAlchemy, Alembic, PostgreSQL (+PostGIS en producción)
- Migraciones en `migrations/versions/`, prototipos aislados en `scripts/marketplace/`
- CI: GitHub Actions; despliegue automático a Oracle Cloud vía `deploy/`

## Development Workflow
1. Spec primero (`.specify/specs/`), plan, tareas, recién implementación.
2. Cada feature marketplace parte de su issue Linear (VLZ-xx) como fuente de verdad de aceptación.
3. Documentación de evidencia en `docs/05-MARKETPLACE/` con enlaces a corridas CI.

## Governance
Esta constitución prevalece sobre prácticas informales. Las decisiones de negocio (tarifas, comisiones, umbrales) solo cambian por aprobación explícita de Daniel registrada en Linear; el agente no las inventa.

**Version**: 1.0.0 | **Ratified**: 2026-11-06 | **Last Amended**: 2026-11-06
