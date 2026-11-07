# Verificación del backend marketplace — 2026-11-07

- Head Alembic: `6d4e5f6a7b8c` (único, cadena válida)
- Suite marketplace (M1+M2+discovery VLZ-51+quote VLZ-55+guards): **verde**
- Suite completa en sandbox: 926 passed, 17 failed — todos por config de entorno
  faltante en el sandbox (Clerk/JWT issuer), no por cambios del marketplace.
- Endpoints listos para el api-client móvil: /api/v1/marketplace/{categories,stores,stores/<id>,search,delivery/quote,openapi.json}
