# [1.2] Preparación M2 — clientes, direcciones y horarios (VLZ-49)

**Estado: prototipo aislado, no migración de producto ni tarea terminada.** Depende
de M1 y no cambia la aplicación, sus modelos ni la cadena activa de migraciones.

**Evidencia del 2026-10-29:** [CI 40938053691](https://github.com/danielririver01/Orderfox/actions/runs/40938053691)
aprobó «Exercise isolated M2 draft on synthetic PostgreSQL» en el commit
`6359028394056263673f257c8925f6bdbe0b6918` y la suite del PR. Las primeras corridas
rechazaron el prototipo porque una columna espacial del comercio se hizo obligatoria
por compartir una instancia de tipo con la dirección; se corrigió usando tipos separados
y se añadió una prueba de regresión. El ensayo es sintético y no equivale a una
migración de producto ni a haber terminado [1.2].

## En cristiano

La siguiente pieza prepara un espacio para clientes, sus direcciones y los horarios de
los comercios. También reserva campos para que un comercio pueda elegir entrar al
marketplace y para identificar, más adelante, pedidos de ese canal. Los pedidos y
comercios existentes deben seguir funcionando como antes.

Como la primera pieza aún está en revisión, construimos una **maqueta técnica** en un
laboratorio: `scripts/marketplace/m2_draft_schema.py`. No se activa al actualizar la
aplicación; no registra clientes reales, no habilita tiendas y no cambia permisos.

## Qué se ensaya

- `customers`, `customer_addresses` y `business_hours` como tablas nuevas. Una
  dirección puede tener zona nula: eso representa cobertura extendida, no bloqueo.
- Campos adicionales *nullable* en `restaurants` y `orders`. La vitrina parte apagada
  (`false` / `none`), sin depender de la suscripción web.
- Coordenadas PostGIS de la dirección y tienda, y límites de horarios por día.
- Índice parcial de idempotencia por cliente para checkout marketplace; el índice
  legado por tienda permanece. Este ensayo solo prueba integridad de base, no el
  checkout ni la recuperación de respuestas perdidas.
- Un fallo transaccional inducido, aplicación y reversión en base desechable, lectura
  del pedido ficticio y smoke de la app anterior con el prototipo aplicado y revertido.

El ejercicio copia una base **creada por el CI con datos ficticios** a otra base vacía
local y usa `scripts/marketplace/test_m2_draft_postgis.py`. Exige CI de GitHub,
activación explícita, URLs exactas sin opciones y destino vacío. El prototipo valida el
mismo destino antes de cada operación; son defensas contra errores, no un sandbox
contra manipulación deliberada. **Nunca usar con datos reales.**

## Decisiones técnicas y límites por resolver antes de implementarlo de verdad

1. **No se cambió la ruta de Alembic.** El head sigue siendo M1. Convertir la maqueta
   en migración real exige una revisión propia, modelos coherentes, pruebas y plan de
   regreso actualizado para sus columnas y datos nuevos. No copiar el downgrade de
   este laboratorio a producción: eliminaría información nueva.
2. El documento de datos llama «+9» a la extensión de pedidos, pero enumera **10**
   campos. El prototipo ensaya nueve; `commission_rule_id` queda pendiente hasta que
   exista `commission_rules` y pueda declararse una FK real. No se crean reglas ni
   se congela dinero en esta tarea de prueba.
3. `users.role` ya es texto y permite almacenar `operator`, pero **almacenar un rol no
   concede autorización**. No se creó ni habilitó un operador, no se cambió el login ni
   los permisos. Su aislamiento y permisos explícitos requieren implementación y pruebas
   de seguridad antes de usarlo.
4. Ya existe una restricción única `(restaurant_id, idempotency_key)` para pedidos
   legados. La nueva por `(customer_id, idempotency_key)` se suma a ella: las dos se
   deben cumplir. Antes del checkout real se debe probar el comportamiento de claves
   entre usuarios/tiendas y acordar su generación; una clave nula no deduplica.
5. El prototipo admite una franja por comercio y día (como el diseño actual); queda
   pendiente especificar horarios que cruzan medianoche, cierres especiales y zona
   horaria antes de afirmar que calcula «abierto ahora» correctamente.
6. La geografía y las reglas de base se prueban en PostgreSQL/PostGIS, no en SQLite.
   No se prueban rutas, seguridad de API, privacidad entre actores, actualizaciones de
   versiones instaladas, pantalla alguna ni operaciones externas.
7. La prueba de la app anterior es un smoke de lectura y salud con datos inventados;
   no garantiza todos sus flujos ni compatibilidad con la versión realmente instalada.

Los criterios finales de [1.2] en [BACKLOG.md](BACKLOG.md) siguen pendientes. M1 sigue
su propio plan de seguridad en [PLAN-REGRESO-M1.md](PLAN-REGRESO-M1.md).

## Addendum 2026-11-06 — M2 promovido a migración real (rama arena/e2a26c8e-orderfox)

- `migrations/versions/3a1b2c3d4e5f_marketplace_m2.py`: tablas nuevas + columnas nullable (head tras M1).
- `4b2c3d4e5f6a`: rol `operator` (check constraint + validadores de modelo, restaurant_id NULL).
- `5c3d4e5f6a7b`: check `weekday BETWEEN 0 AND 6` en business_hours; opens==closes = 24h documentado.
- `6d4e5f6a7b8c`: índice parcial `uq_orders_marketplace_idempotency` (customer_id, idempotency_key) WHERE channel='marketplace' — resuelve el conflicto de índices de idempotencia sin tocar el constraint QR legacy.
- Tests en `tests/test_marketplace_m2.py`: 12/12 pasan en local (SQLite); verificación PostGIS pendiente en CI.
