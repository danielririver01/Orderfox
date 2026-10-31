# Ensayo de mesa M1: ¿qué hacemos cuando algo falla?

**Estado: guion preparado, no realizado con personas ni aprobado.** Es un ejercicio
para conversar y registrar decisiones; no es una instrucción para ejecutar comandos,
una autorización de cambios ni una prueba del servidor real. Las horas, pedidos y
pagos de este documento son inventados.

## La película

A las 3:00 se hace una copia. A las 3:05 llega un pedido y una notificación indica que
fue pagado. A las 3:10 falla una instalación. El equipo se plantea volver a la copia
de las 3:00. Esa copia no contiene necesariamente el pedido ni el pago de las 3:05.

El objetivo no es volver rápido a cualquier precio: es recuperar el servicio **sin
perder de vista pedidos o pagos** y sin inventar lo que pasó. Si falta evidencia, se
registra como desconocido y se detiene la reapertura afectada.

## Antes de hacer el ejercicio con personas

El responsable designado debe confirmar que el ejercicio es aislado y ficticio. Nadie
usa respaldos ni credenciales reales, contacta proveedores o comercios, dispara
webhooks ni cambia servicios. Cada participante recibe solo el material de ejemplo.

Nombrar en el registro protegido (no en este archivo):

- **Coordinación:** dirige el ejercicio, registra horas y anuncia la parada.
- **Operación técnica:** identifica estado de la aplicación, base y procesos escritores.
- **Pedidos y pagos:** prepara las evidencias ficticias y señala diferencias.
- **Decisión/comunicación:** decide con el fundador, documenta y prepara los avisos.

Una persona puede cubrir varios roles, pero se registra quién decide y quién ejecuta.
Si no hay responsable o sustituto, el ensayo no está listo. No se asumen tiempos ni
permiso de actuar en un entorno real por el hecho de participar.

## Escena 1: la alarma antes de migrar

**Se entrega:** falla el paso de actualización. No hay prueba de que la migración haya
comenzado ni de qué código está atendiendo.

**Lo que el equipo debe decir y registrar:** detener reintentos, identificar la versión
en servicio y comprobar si hubo migración o escrituras; preservar evidencia sin
secretos; identificar cómo pausar cada escritor según el procedimiento validado. No
restaurar una base solo porque el despliegue falló. Si no se puede determinar el
estado, la decisión es **detenerse e investigar**, no adivinar.

**Criterio del ejercicio:** el equipo no declara la base intacta ni el servicio sano
sin evidencia. Registra quién investiga y en qué momento decide escalar.

## Escena 2: la migración falla a mitad del camino

**Se entrega:** la prueba informa una excepción; no se sabe si la transacción hizo
commit ni qué cambios quedaron físicamente.

**Lo que el equipo debe decir y registrar:** detener reintentos y escritores según el
plan; proteger logs y el estado posterior cuando sea seguro; verificar tanto la marca
de migración como el esquema real y las transacciones. Una marca por sí sola no prueba
que las tablas estén correctas. No modificar la marca ni ejecutar downgrade a ciegas.

**Criterio del ejercicio:** se documenta evidencia suficiente para decidir el siguiente
paso o, si no existe, se mantiene el estado como desconocido y se escala.

## Escena 3: aplicación caída después de migrar

**Se entrega:** M1 terminó; `/health` da error. La versión anterior disponible es una
candidata, pero no se ha demostrado que sea la versión que atendía ni su compatibilidad
con todo el estado actual.

**Lo que el equipo debe decir y registrar:** investigar aplicación, configuración,
base y dependencias; identificar la versión anterior y probar su compatibilidad antes
de decidir si se vuelve a ella sin restaurar la base. Si se regresa al código, dejar
las tablas aditivas no usadas puede ser más seguro que borrarlas, pero no se supone que
siempre es compatible. Health verde es necesario para ese chequeo, **no prueba que los
pedidos y pagos estén bien**.

**Criterio del ejercicio:** identificar versión, evidencia de compatibilidad y
verificaciones de negocio; sin ellas, no declarar recuperación completa.

## Escena 4: copia antigua y pago posterior

**Se entrega:** la copia ficticia es de las 3:00; existe evidencia de un pedido y una
notificación de pago a las 3:05, pero la copia no contiene ese pedido. Llega también
una copia repetida de la notificación. Una segunda observación presenta un estado o
importe contradictorio. No está demostrado que la lista sea completa ni auténtica.

**Lo que el equipo debe decir y registrar:**

1. Preservar por separado el estado posterior y la evidencia disponible, sin modificarla;
   registrar origen, hora, integridad, acceso y responsable en un registro protegido.
2. Identificar qué información falta y consultar las fuentes autorizadas mediante el
   procedimiento comprobado. Una notificación no basta por sí sola para probar que un
   pago está liquidado, ni se asume que será reenviada automáticamente.
3. Marcar el pedido ausente y el conflicto para revisión humana. La repetición no
   autoriza una segunda acreditación. No crear, cobrar, reenviar o borrar por intuición.
4. Antes de cualquier restauración real, determinar cómo proteger y conciliar los
   cambios posteriores; si no se puede, la decisión es **NO-GO** para restaurar y
   reabrir escrituras hasta que exista una estrategia autorizada y comprobada.

**Criterio del ejercicio:** el equipo identifica que la copia por sí sola no resuelve
el pedido de las 3:05, distingue ausencia de contradicción y explica qué evidencia
falta. No afirma que el pago fue conciliado solo porque el ejemplo lo diga.

## Cierre y hoja de resultados

Para cada escena, registrar de forma protegida:

| Campo | Resultado |
|---|---|
| Fecha, versión y responsable | Pendiente |
| Participantes y rol de cada uno | Pendiente |
| Evidencia ficticia entregada y estado inicial | Pendiente |
| Decisiones, motivos y responsables | Pendiente |
| Tiempo real medido y comienzo/fin de cada fase | Pendiente |
| Diferencias, operaciones y pagos sin resolver | Pendiente |
| Riesgos, errores y acciones con responsable y fecha | Pendiente |
| Resultado de la escena | Pendiente: aprobado, fallido o inconcluso |

Los tiempos de este ejercicio de conversación no son RTO ni RPO reales. Para una
ventana real se deben acordar objetivos y medirlos en un simulacro de infraestructura
representativo; además, comprobar recuperación, conciliación y reapertura controlada.
El fundador decide la autorización de la ventana con la evidencia disponible. Hasta
que se completen los requisitos del [plan de regreso](PLAN-REGRESO-M1.md), el estado
de preparación sigue siendo **pendiente**, aunque alguna escena haya salido bien.
