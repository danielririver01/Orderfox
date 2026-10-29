# Etapa D · Diseño UX/UI (la maqueta) — antes de programar pantallas

> **Decisión del fundador (2026-10-28):** ninguna pantalla del marketplace se programa sin
> maqueta aprobada. El planteamiento de negocio/técnica ya cerró (Fase 0); esta etapa es el
> *storyboard* de la película: dibuja cómo se ve y cómo se mueve cada pantalla antes de
> escribir el código que la construye.

## Objetivo

Un prototipo navegable y aprobado por el fundador de las **cuatro superficies** del
marketplace, más el sistema visual común. Ese prototipo es la «foto oficial»: las tareas de
pantalla ([1.7], [1.8], [3.9] y la consola del operador) se construyen copiándolo, no
inventando sobre la marcha.

## Superficies y pantallas mínimas

**App Clientes** — registro/login, home por categorías, búsqueda y filtros (marca, tienda,
precio, abierto ahora), página de tienda con reseñas, producto, carrito de una tienda,
checkout con totales antes de pagar (productos + domicilio + total), dirección con pin
ajustable, seguimiento en vivo, ayuda por estado, doble calificación al entregar.

**App Comercios** — onboarding digital tipo iFood (datos, documentos, selfie, aceptación
electrónica con OTP y constancia descargable), panel de pedidos (aceptar/preparando/listo),
catálogo y horarios, conexión de su cuenta de Mercado Pago, sus reseñas y respuestas, su
plata: productos vendidos y comisión en dos líneas (comisión + domicilio del fondo logístico).

**App Repartidores** — onboarding digital (identidad, selfie, vehículo, aceptación
electrónica), ofertas con pago y ETA claros (aceptar/rechazar sin castigo), navegación por
deep link, triple llave (recogida, GPS en entrega, PIN/foto), sus ganancias y nivel, su
promedio y etiquetas **privados**.

**Consola del operador (web)** — aprobación de comercios/repartidores con motivo, casos
«observados», mesa de ayuda y reclamos con evidencia, tablero del piloto.

## Entregables

| # | Entregable | Qué contiene |
|---|---|---|
| D.1 | **Mapa de pantallas y flujos** | Inventario de pantallas por superficie y los recorridos completos (comprar, vender, repartir, operar), con estados: vacío, cargando, error, sin conexión |
| D.2 | **Prototipo navegable** | La maqueta clicable de las cuatro superficies, recorrida de punta a punta sin callejones sin salida; el fundador la aprueba pantalla por pantalla |
| D.3 | **Sistema visual móvil Warm-Dark** | Tokens (colores, tipografía, espaciados), componentes reutilizables (botones, tarjetas de tienda/producto, oferta, estados de pedido), iconografía y tono de textos en COP/español de Colombia |

## Reglas de diseño (ley de la casa)

- Identidad Velzia: Warm-Dark y la **V dorada**; el robot chef jubilado no vuelve.
- Cada actor ve el 100% de **su** plata y el 0% de la ajena — eso también se diseña
  (qué número aparece en cada pantalla está definido aquí, no en el código).
- Textos claros para gente real de Riosucio: precios completos antes de pagar, nada de
  tecnicismos ni sorpresas en el checkout.
- Mobile-first, usable con una mano y con conexión mala: acciones principales grandes,
  estados de pedido siempre visibles.
- Los modelos de los grandes (iFood/DiDi) son referencia pública de flujos; el diseño,
  los textos y la identidad son propios.

## Validación y puerta de salida

1. El fundador recorre el prototipo y aprueba o pide correcciones (como con el login y la
   landing); se itera hasta su visto bueno.
2. Con el prototipo aprobado, las tareas de pantalla pueden arrancar:
   **[1.7], [1.8] y [3.9] dependen de D.2**.
3. Si al construir aparece un hueco de diseño, se dibuja primero en el prototipo y luego se
   programa — nunca al revés.

## Lo que esta etapa NO es

- No reabre decisiones de negocio (tarifas, comisión, legal, zona: ya cerradas en Fase 0).
- No es código: ningún componente programado cuenta como entregable de esta etapa.
- No incluye la marca de lanzamiento ni piezas publicitarias (eso vive en la Fase 4).
