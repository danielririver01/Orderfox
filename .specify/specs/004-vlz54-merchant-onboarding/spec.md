# VLZ-54 — Alta de comercio y publicación gradual (backend)

## Decisión de producto
El comercio completa el alta y publica automáticamente cuando los datos mínimos pasan validación. No se exige aprobación manual universal. Alertas/reportes y pausar/despublicar con intervención humana quedan como flujo de excepciones.

## Alcance de esta primera entrega backend
- Endpoint autenticado para que el dueño solicite/actualice alta: dirección, pin, categorías marketplace y horarios.
- Validación de coordenadas, categorías existentes y horarios.
- Si todo es válido: `marketplace_enabled=true`, `marketplace_status='approved'` (publicada) sin cambiar plan/suscripción.
- El endpoint opera solo sobre el restaurante del dueño autenticado, no acepta `restaurant_id` del cliente.
- No implementa aún bandeja de alertas/reportes ni auditoría de moderación manual.

## Aceptación
- Sin token/actor no dueño: no modifica datos.
- Payload incompleto/inválido: 400 y sin cambios parciales.
- Éxito: tienda visible en discovery, pin guardado, relaciones/horarios reemplazados en transacción.
- Reenvío idempotente: reemplaza configuración del mismo comercio, sin duplicar categorías/horarios.
