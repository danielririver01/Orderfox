# Zona Riosucio — método v0 desde el escritorio (VLZ-46)

> El fundador lo dijo sin vueltas: vive en Riosucio pero no conoce el pueblo calle a calle.
> Conclusión de diseño: **la zona no puede depender de la memoria de una persona**. Este documento
> define cómo se construye desde datos, cómo la valida la gente que sí camina el pueblo y cómo
> aprende sola. Como la cobertura es **sin muro** (PLAN.md, principio en DISENO-DE-DATOS.md), un error
> de dibujo no cuesta una venta perdida: cuesta, a lo sumo, una promesa de tiempo por ajustar.

## 1. Zona de promesa v0 — se dibuja con datos, no con recuerdos

En la tarea [4.1] (BACKLOG.md), con herramientas de mapas (Google Maps / OpenStreetMap):

1. **Tomar la huella urbana**: el área construida continua de la cabecera de Riosucio según el mapa
   satelital y la capa de edificaciones. Donde termina lo construido continuo, termina la v0.
2. **Anclas de cordura** (puntos que cualquier mapa conoce): parque principal como centro de
   referencia, hospital, terminal, alcaldía, colegios y la zona comercial. Si un punto ancla queda
   fuera del dibujo, el dibujo está mal.
3. **Regla de tiempo, no de distancia**: entra en promesa lo que esté a **≤ ~12 minutos en moto
   desde el centro** según rutas reales (isocrona por calles, no círculo). Los corredores viales
   con construcción continua entran aunque se alejen un poco más.
4. **Simplificar sin miedo**: un polígono de pocos vértices, fácil de explicar y de corregir. La
   precisión fina la pone la cotización por ruta de cada pedido, no el polígono.

Nada de esto requiere saber cómo se llama cada barrio: lo dicen la foto satelital y los tiempos.

## 2. Validación con la gente que sí conoce el pueblo

El conocimiento local no se pide al fundador: **llega solo con el reclutamiento** ([4.2]).

- A los primeros comercios y repartidores se les comparte el mapa (enlace de Google My Maps) con
  tres preguntas: ¿qué zona entregarías con tarifa normal sin pensarlo?, ¿cuál debería costar más?,
  ¿cuál evitarías de noche?
- Los repartidores —sobre todo quien ya haga domicilios en el pueblo— son la autoridad en atajos,
  calles bravas y vueltas largas. Sus correcciones se aplican y quedan registradas como v0.1, v0.2…
- Con 3 a 5 opiniones coincidentes basta para el piloto. Nadie necesita «saberse el pueblo»:
  el pueblo se corrige a sí mismo.

## 3. La zona aprende (mapa de calor)

- Cada pedido real deja su punto en el tablero del piloto ([4.4]): dónde se pide, cuánto tardó,
  cuánto costó.
- Revisión semanal simple: un sector de cobertura extendida que pide seguido y llega bien
  **asciende a zona de promesa**; un rincón de la promesa que sistemáticamente llega tarde
  **baja a extendida** mientras se entiende por qué.
- En 60–90 días, la zona «verdadera» la dibujaron los pedidos, no una reunión.

## 4. Mientras tanto, la extendida cubre todo

Hasta que la v0 exista, y para todo lo que quede fuera de ella, rigen las reglas de cobertura
extendida ya decididas: domicilio y tiempo calculados por ruta y mostrados antes de pagar, oferta
mejor pagada al repartidor y venta solo si alguien acepta. **El piloto puede operar aunque el
polígono sea imperfecto**; esa es la gracia de que no sea un muro.

## 5. Qué queda para [4.1] (trabajo de datos, no del fundador)

- Dibujar la v0 con los pasos de la sección 1 y cargarla en `delivery_zones`.
- Pasar el circuito de validación de la sección 2 durante el reclutamiento.
- Dejar la isocrona y los tiempos de referencia versionados junto al polígono.

Aporte opcional del fundador (5 minutos, si quiere): nombres de 2–3 personas que vivan del pueblo
en la calle —el domiciliario conocido, un comercio ancla— para invitarlas primero al circuito de
validación. Si ni eso, el reclutamiento mismo los trae.
