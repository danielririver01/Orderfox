# VLZ-54 — checklist de alta y revisión manual

- [x] T1. Decisión: revisión humana universal durante el inicio del piloto; publicación gradual solo como evolución futura.
- [x] T2. Endpoint autenticado owner-only para enviar/editar una solicitud (estado pending).
- [x] T3. Validar dirección, pin, categorías y horarios antes de mutar datos.
- [x] T4. Guardar ubicación, categorías, horarios y evento de solicitud en transacción.
- [x] T5. Modelo + migración de auditoría (actor/acción/motivo/fecha).
- [x] T6. Cola operator-only y endpoints de aprobación/rechazo con motivo obligatorio.
- [x] T7. Tests de autorización, pending, aprobar, rechazar, motivo y reenvío.
- [ ] T8. Validar migración y endpoints contra PostgreSQL/PostGIS real.
- [ ] T9. UI en app Comercios y consola/flujo de operador.
- [ ] T10. Reportes/alertas de moderación; revisar publicación gradual cuando haya métricas de volumen.
