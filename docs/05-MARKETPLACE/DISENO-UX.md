# Etapa D · Diseño UX/UI (la maqueta) — antes de programar pantallas

> **Control · 4 de diciembre de 2026:** Daniel aprobó las tarjetas de excepciones,
> cuerpo para abrir detalles y botones Aprobar/Rechazar dentro del recuadro.
> Ver [referencia, implementación y límites](CONTROL-EXCEPCIONES-2026-12-04.md).

> **Alta Hub MVP · 4 de diciembre de 2026:** manda la
> [decisión posterior de alta mínima y verificación automática](ALTA-HUB-MVP-2026-12-04.md).
> No se exigen copias de RUT ni certificado bancario en el alta general. Los casos
> favorables deberán activarse automáticamente y solo las excepciones pasan al
> operador. Truora está autorizado para preparación sin cargos, todavía no habilitado.
> Hub acepta el acuerdo explícitamente desde la sesión autenticada, sin segundo OTP.

> **Instrucción de Daniel · 3 de diciembre de 2026:** retirar el tema café de
> **Hub, Control y Rider** y presentar un reemplazo más moderno antes de implementar.
> **GO conserva su diseño vigente**; la web SaaS existente queda fuera del rediseño.
> Las menciones históricas de Warm-Dark/V dorada de este documento no obligan a
> conservar ese tema en estas tres superficies. **Daniel aprobó después la
> [referencia grafito/lima](propuesta-grafito-lima/README.md) para Hub, Control y Rider
> y autorizó implementarla**, dejando GO intacto. Sus capturas constituyen la
> referencia vigente de las vistas mostradas; no aprueban pantallas aún no propuestas.

> **Decisión actual:** domicilio gratis desde $40.000 en productos, inclusive; Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo, el cliente paga el domicilio completo. Sin cargo adicional obligatorio al comercio; el repartidor recibe íntegro lo ofrecido. Por debajo del umbral: zona de promesa $5.000 hasta 2 km + $700 por km adicional iniciado; cobertura extendida $6.500 hasta 2 km + $900 por km adicional iniciado. Mapa e integración y liquidación requieren validación. No reactivar tarifas históricas. Ver `TARIFAS-V1.md`.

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
electrónica desde su sesión y constancia descargable), panel de pedidos (aceptar/preparando/listo),
catálogo y horarios, conexión de su cuenta de Mercado Pago, sus reseñas y respuestas, su
plata: productos vendidos y comisión en dos líneas (comisión + domicilio del fondo logístico).

**App Repartidores** — onboarding digital (identidad, selfie, vehículo, aceptación
electrónica), ofertas con pago y ETA claros (aceptar/rechazar sin castigo), navegación por
Google Navigation SDK dentro de Velzia, triple llave (recogida, GPS en entrega, PIN/foto), sus ganancias y nivel, su
promedio y etiquetas **privados**.

**Consola del operador (web)** — aprobación de comercios/repartidores con motivo, casos
«observados», mesa de ayuda y reclamos con evidencia, tablero del piloto.

El primer inventario de recorridos y estados está en [MAPA-PANTALLAS.md](MAPA-PANTALLAS.md).
Es un mapa de trabajo, no reemplaza la maqueta ni la aprobación pantalla por pantalla.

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

## Método: apoyarse en los grandes (sin clonar)

El fundador no tiene por qué inventar — ni validar como experto en frontend — cómo va cada
elemento: eso ya lo probaron millones de usuarios. **La maqueta se construye sobre los
patrones UX públicos de los marketplaces maduros**, pantalla por pantalla, y cada pantalla
clave deja anotado qué patrón toma y qué adapta a Velzia.

| Referencia | Qué tomamos como patrón (el «cómo va») | Qué jamás tomamos |
|---|---|---|
| **iFood** | Página de tienda y menú, reseñas tienda/entrega por separado, onboarding de comercios y repartidores, estados del pedido | Su marca, colores, textos, íconos ni fotos |
| **Uber Eats** | Checkout con totales claros, seguimiento en vivo con mapa y ETA, tarjeta de oferta al repartidor (pago/tiempo/distancia) | Su identidad visual ni sus textos |
| **Mercado Libre** | Tarjetas de producto, filtros y facetas (marca/precio), reputación y respuestas del vendedor, confianza en el checkout | Su identidad, su termómetro ni sus contenidos |
| **Rappi / DiDi** (apoyo) | Ofertas y ganancias del repartidor, misiones y niveles | Su marca y sus reglas de negocio |

Reglas del método:

- **Patrón ≠ clon:** tomamos la *costumbre* (dónde va el botón, cómo se lee un seguimiento,
  cómo se filtra) porque el usuario ya la trae aprendida; el diseño final es Velzia:
  Warm-Dark, V dorada, textos propios en español de Colombia, fotos y contenidos nuestros.
- **No todo patrón sirve:** si un patrón choca con una ley de Velzia, se adapta o se
  descarta (ej.: nada de «preferidos» pagos que rompan el descubrimiento justo; la
  visibilidad de la plata es por actor, no como la muestre otro).
- **El fundador aprueba recorriendo, no diseñando:** su trabajo es caminar el prototipo
  como cliente/comercio/repartidor de Riosucio y decir «esto se entiende / esto no».

## Validación y puerta de salida

**Ajuste aprobado por Daniel (2 de diciembre de 2026):** la revisión se separa por
aplicación. GO continúa con sus diseños vigentes aprobados y presenta las pantallas
nuevas en una revisión consolidada. Hub, Rider y Control mantienen sus revisiones
propias; su aprobación pendiente no bloquea GO. Esto sustituye la dependencia
global de D.2 descrita en el procedimiento original de abajo, sin aprobar diseños
nuevos ni dar por implementadas funciones ausentes.

1. El fundador recorre el prototipo y aprueba o pide correcciones (como con el login y la
   landing); se itera hasta su visto bueno.
2. Con el prototipo aprobado, las tareas de pantalla pueden arrancar:
   **[1.7], [1.8] y [3.9] dependen de D.2**.
3. Si al construir aparece un hueco de diseño, se dibuja primero en el prototipo y luego se
   programa — nunca al revés.

## Estados alternativos de Velzia GO

Una pantalla solo puede darse por terminada visual y funcionalmente cuando su módulo haya definido, documentado y verificado los estados que le correspondan. Esta regla aplica a Carrito, Pedidos, Buscar, Favoritos y los demás módulos de Velzia GO.

| Estado | Cuándo aparece |
|---|---|
| Con datos | El módulo tiene contenido disponible para la persona. |
| Vacío | La consulta terminó correctamente y la colección está vacía, como un carrito sin productos. |
| Sin resultados | Una búsqueda o un filtro terminó correctamente y no encontró coincidencias. |
| Sin historial | La persona aún no tiene actividad previa en el módulo, como pedidos anteriores. |
| Sin conexión o sin disponibilidad | La consulta no se puede completar o el servicio o contenido no está disponible. Mostrar la causa cuando se conozca y una acción útil si existe. |

La ficha de diseño de cada módulo debe identificar los estados aplicables y, para cada uno, registrar su condición de entrada, referencia visual, textos, acciones disponibles y cómo se verificó. Se mantienen los estados de carga y error definidos en el mapa. Una consulta fallida no se presenta como vacío ni como búsqueda sin resultados.

Cada estado debe conservar la calidad visual premium aprobada para GO. La composición debe dar contexto, tener una jerarquía clara y ofrecer un siguiente paso cuando corresponda. Evitar mensajes provisionales aislados y grandes espacios sin propósito. Revisar la implementación de cada estado aplicable frente a su referencia antes de cerrar el módulo.

## Lo que esta etapa NO es

- No reabre decisiones de negocio (tarifas, comisión, legal, zona: ya cerradas en Fase 0).
- No es código: ningún componente programado cuenta como entregable de esta etapa.
- No incluye la marca de lanzamiento ni piezas publicitarias (eso vive en la Fase 4).
