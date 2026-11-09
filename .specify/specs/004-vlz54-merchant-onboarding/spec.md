# VLZ-54 — Alta de comercio y revisión manual inicial

## Decisión de producto vigente
Al inicio del piloto cada comercio queda pendiente y una persona del equipo lo revisa antes de publicar. Si el volumen crece, se puede migrar a publicación gradual con revisión humana solo por alertas/reportes; no activar esa automatización por ahora.

## Alcance backend
- Endpoint autenticado para que un dueño envíe/actualice solicitud: dirección + pin, categorías marketplace y horarios.
- Validar el payload completo antes de cambiar datos; guardar ubicación, categorías y horarios en una transacción.
- La solicitud queda `pending` y no es visible para discovery hasta decisión del operador.
- Cola operator-only con solicitudes pendientes.
- Aprobar/rechazar requiere rol `operator`, decisión válida y motivo; registrar actor, acción, motivo y fecha.
- Rechazo mantiene la tienda oculta y permite corregir/re-enviar; aprobación habilita publicación.
- Sin nueva suscripción; no aceptar `restaurant_id` del cliente.

## Aceptación
- Sin JWT válido o con actor no dueño: no modifica datos.
- Datos incompletos/inválidos o categoría inexistente: 400 y rollback.
- Alta válida: 202, estado pending y evento submitted; no visible en listado público.
- Operador únicamente puede listar la cola y decidir sobre solicitudes pendientes.
- Rechazo exige motivo y no publica; aprobación publica; ambas acciones quedan auditadas.
- Reenvío reemplaza configuración idempotentemente y registra resubmitted tras rechazo.
