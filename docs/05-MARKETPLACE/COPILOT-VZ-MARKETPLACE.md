# Copilot VZ — comprar mejor y vender mejor

> **Decisión actual:** domicilio gratis desde $40.000 en productos, inclusive; Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo, el cliente paga el domicilio completo. Sin cargo adicional obligatorio al comercio; el repartidor recibe íntegro lo ofrecido. Por debajo del umbral: zona de promesa $5.000 hasta 2 km + $700 por km adicional iniciado; cobertura extendida $6.500 hasta 2 km + $900 por km adicional iniciado. Mapa e integración y liquidación requieren validación. No reactivar tarifas históricas. Ver `TARIFAS-V1.md`.

**Estado:** Daniel aprobó y dio por cerrada la definición de las capacidades de Copilot VZ para compradores descritas aquí. Es una decisión de producto, no una funcionalidad implementada ni una autorización para contratar o generar gasto. Daniel eligió DeepSeek para el uso cotidiano y GPT-6.1 Sol de OpenAI para tareas complejas, con pruebas de calidad y consumo pendientes, con un presupuesto orientativo; esto no activa ninguna integración. Las propuestas para comerciantes y repartidores, la ejecución y los detalles técnicos siguen pendientes de diseño e implementación. La propuesta anterior marcada como «idea para discusión» fue retirada por Daniel y no es la base de este documento.

## La película

Una persona abre Velzia y puede decir lo que necesita, por ejemplo: «Tengo $35.000 y quiero preparar almuerzo para tres». Copilot VZ la ayuda a buscar opciones entre los comercios disponibles, entender precios, comparar y organizar una propuesta de compra. El cliente sigue viendo qué productos y comercio eligió y qué va a pagar.

Al otro lado, un comerciante puede pedir ayuda para redactar una descripción, entender sus ventas, consultar información de inventario o conocer el estado de sus pedidos. El asistente usa información autorizada de ese negocio, no información privada de otros comercios.

**Nombre acordado:** usar Copilot VZ también en el marketplace, dando continuidad al asistente existente para comercios. Es una misma identidad dentro de Velzia, con capacidades y permisos distintos para compradores y comerciantes; el nombre compartido no implica que la integración ya exista ni que se compartan sus conversaciones.

**Copilot VZ es parte de Velzia, no un chatbot decorativo ni una aplicación independiente.** Se plantea para restaurantes, supermercados, tiendas y farmacias, con herramientas y datos adecuados a cada contexto.

## Visión indicada por Daniel

### Compradores

- Búsqueda conversacional en lenguaje natural.
- Recomendaciones personalizadas.
- Listas de compras.
- Construcción de propuestas de carrito y ayuda para comprar.

### Capacidades del comprador: aprobadas por Daniel

Daniel aprobó las capacidades conversadas y dio por cerrada la definición de la IA del comprador. Son funcionalidades futuras, no implementadas:

1. **Recomendaciones inteligentes:** aprender de compras y preferencias para sugerir productos, restaurantes y establecimientos relevantes, incluyendo negocios nuevos y respetando el descubrimiento justo. Cuando no hay historial, mostrar opciones relevantes sin fingir que se conocen los gustos. El cliente podrá corregir sus preferencias.
2. **Búsqueda inteligente:** entender frases como «algo económico para desayunar» sin exigir un nombre exacto; consultar el catálogo real y mostrar producto, comercio y precio. Si se necesita conocer el presupuesto, Copilot puede preguntarlo. No inventar precios ni disponibilidad; el costo de domicilio se aclara cuando pueda calcularse.
3. **Listas de compra inteligentes:** ante «necesito mercado para una semana», ayudar a organizar una lista por categorías y encontrar productos disponibles; el cliente puede revisarla, modificarla y elegir qué agregar.

**Secuencia de comercios:** Daniel quiere diseñar y desarrollar primero el flujo con **un comercio por compra** y más adelante ampliarlo a múltiples comercios. Esto no significa que el marketplace solo pueda tener un comercio: se pueden descubrir y comparar distintos establecimientos. No se presenta un checkout multicomercio como ya resuelto; la experiencia de domicilio, pagos y pedidos de varios comercios se diseñará después.

**Para la implementación, no decisiones reabiertas:** falta concretar la captura y controles de preferencias, el uso y protección de datos, cantidades y sustitutos de las listas, orden de entrega, límites operativos y fechas. Ninguno de esos detalles cambia la aprobación de la visión del comprador.

**Seguimiento en Linear:** [VLZ-86: búsqueda](https://linear.app/jhoan-rivera/issue/VLZ-86/copilot-vz-comprador-busqueda-inteligente-en-catalogo-real), [VLZ-89: recomendaciones](https://linear.app/jhoan-rivera/issue/VLZ-89/copilot-vz-comprador-recomendaciones-inteligentes), [VLZ-88: listas](https://linear.app/jhoan-rivera/issue/VLZ-88/copilot-vz-comprador-listas-de-compra-inteligentes), [VLZ-99: pantallas y acceso en Inicio](https://linear.app/jhoan-rivera/issue/VLZ-99/copilot-vz-comprador-integrar-pantallas-aprobadas-y-acceso-en-inicio), [VLZ-100: propuesta y selección de carrito](https://linear.app/jhoan-rivera/issue/VLZ-100/copilot-vz-comprador-propuesta-y-seleccion-de-carrito), [VLZ-101: multicomercio futuro](https://linear.app/jhoan-rivera/issue/VLZ-101/copilot-vz-comprador-evolucion-futura-del-flujo-multicomercio) y [VLZ-87: comprobar la ayuda en la vista de Daniel](https://linear.app/jhoan-rivera/issue/VLZ-87/comprobar-boton-de-ayuda-de-copilot-vz-en-la-vista-de-daniel). Están pendientes; aprobar la visión no significa terminar su implementación.

### Comerciantes: propuestas de Daniel

Daniel quiere que Copilot VZ ayude a administrar el negocio, no solo a vender. Pidió conservar sus cuatro propuestas, sin añadir las opciones adicionales que se le plantearon sobre destinatarios del asistente de pedidos:

1. **Generador de productos:** a partir de una descripción como «Hamburguesa doble con queso, tocineta y salsa de la casa», generar una descripción comercial clara y atractiva.
2. **Analista de ventas:** analizar los datos reales del negocio para explicar tendencias, productos destacados y cambios en las ventas; por ejemplo, responder «¿Qué productos vendí más esta semana?».
3. **Asistente de inventario:** detectar productos con existencias bajas y ayudar a identificar patrones de agotamiento, utilizando los registros disponibles.
4. **Asistente de pedidos:** ayudar a responder preguntas frecuentes sobre pedidos, horarios, productos y entregas, consultando la información real del establecimiento.

Estas capacidades todavía no están implementadas para el marketplace y no se ha aprobado su diseño visual ni su orden de entrega. Como antecedente técnico, [`MAPA-DE-BRECHAS.md`](MAPA-DE-BRECHAS.md) dejaba el stock por cantidades fuera del MVP anterior; se deberá revisar ese antecedente al desarrollar la capacidad solicitada, sin descartarla ni asumir que ya existe.

**Tareas en Linear:** [VLZ-90: descripciones](https://linear.app/jhoan-rivera/issue/VLZ-90/copilot-vz-comercios-generar-descripciones-de-productos), [VLZ-91: ventas](https://linear.app/jhoan-rivera/issue/VLZ-91/copilot-vz-comercios-analista-de-ventas-del-negocio), [VLZ-92: inventario](https://linear.app/jhoan-rivera/issue/VLZ-92/copilot-vz-comercios-asistencia-de-inventario) y [VLZ-94: pedidos](https://linear.app/jhoan-rivera/issue/VLZ-94/copilot-vz-comercios-asistencia-con-pedidos-y-preguntas-frecuentes).

**Seguridad y alcance común:** Copilot consulta solo la información autorizada de cada actor y negocio mediante el backend. La entrada al marketplace no debe exigir una suscripción web; el presupuesto orientativo de IA se describe abajo y las condiciones específicas de uso aún no se han definido. La elección de proveedores no implica contratar, activar cobros ni modificar pedidos automáticamente.

**Punto de partida técnico:** el Copilot del SaaS ya contiene consultas para ventas, catálogo y productos de restaurantes. Por ejemplo, la consulta rápida `top_products` de `app/services/insights/data_quick.py` ordena por ingresos y su ruta rápida usa 30 días: no equivale sin más a «más unidades esta semana». Se debe revisar y adaptar al marketplace, sus períodos y permisos antes de reutilizarlo. `stock_critico` se menciona en el encabezado de `event_engine.py`, pero eso por sí solo no demuestra que exista detección de stock funcional en el marketplace.

### Repartidores: propuesta de Daniel

Daniel plantea estas capacidades para el repartidor:

1. Recomendar rutas según las entregas asignadas.
2. Resumir las instrucciones del cliente.
3. Ayudar a resolver incidencias durante una entrega.
4. Dar al repartidor un resumen de sus ganancias y actividad.

Es una propuesta de funcionalidades futuras: no existe una experiencia visual aprobada ni una integración implementada para repartidores. Debe respetar las decisiones existentes: cada repartidor ve únicamente sus datos y su dinero, «lo ofrecido es lo pagado», las propinas son 100% suyas y el GPS requiere permiso y se usa durante la entrega. Las recomendaciones, instrucciones y cifras deben partir de información real y autorizada.

**Tareas en Linear:** [VLZ-95: rutas](https://linear.app/jhoan-rivera/issue/VLZ-95/copilot-vz-repartidores-recomendar-rutas-para-entregas-asignadas), [VLZ-96: instrucciones](https://linear.app/jhoan-rivera/issue/VLZ-96/copilot-vz-repartidores-resumir-instrucciones-del-cliente), [VLZ-98: incidencias](https://linear.app/jhoan-rivera/issue/VLZ-98/copilot-vz-repartidores-asistencia-con-incidencias-durante-la-entrega) y [VLZ-97: ganancias y actividad](https://linear.app/jhoan-rivera/issue/VLZ-97/copilot-vz-repartidores-resumen-de-ganancias-y-actividad).

### Primera versión funcional propuesta por Daniel

El comprador busca en lenguaje natural, la IA consulta el catálogo real, presenta productos con precios y establecimientos y puede preparar una propuesta de carrito. El comerciante puede generar descripciones y consultar un resumen de sus ventas. No se deben inventar disponibilidad, precios ni resultados financieros.

El plan de construcción planteado es: **1)** infraestructura común, **2)** asistente comprador, **3)** asistente comerciante, **4)** personalización y optimización. Para la experiencia visual se empieza por el comprador; la primera versión planteada también incluye funciones para comercios. El orden concreto de entrega y los criterios de aceptación se terminarán de acordar con Daniel.

## Una infraestructura, permisos distintos

```text
Experiencia comprador ── herramientas de compra ──┐
                                                   ├─ Copilot VZ / backend ─ servicios autorizados
Experiencia comercio ── herramientas de gestión ──┘                    └─ catálogo, pedidos, ventas…
```

La IA no tiene acceso libre a la base de datos: utiliza herramientas controladas por el backend y con permisos según el usuario y establecimiento. Los precios, disponibilidad, pedidos y resultados financieros deben proceder de los sistemas autorizados; el modelo no sustituye esas fuentes. La app y el asistente pueden proponer acciones, pero el backend valida las operaciones y sus importes. **Tarea de infraestructura común:** [VLZ-93](https://linear.app/jhoan-rivera/issue/VLZ-93/copilot-vz-infraestructura-comun-y-permisos-por-actor).

Esto debe convivir con decisiones vigentes: descubrimiento justo sin posiciones compradas por suscripción, separación de información entre actores, pago directo al comercio mediante Mercado Pago y domicilio claro para el cliente. **El diseño móvil actual contempla un carrito de una sola tienda.** Comparar comercios sí es parte de la visión; cómo convertir una propuesta de varias tiendas en pedidos, domicilios y pagos separados está por diseñar, no se debe presentar como ya resuelto.

## Proveedor, modelos y presupuesto — decisión de Daniel

Daniel decidió cambiar **GPT-5.6 Terra por DeepSeek** como proveedor para el uso cotidiano de los tres actores y usar **GPT-6.1 Sol de OpenAI** para tareas complejas. Se validará con pruebas qué casos justifican su costo, sin usarlo por defecto para todas las solicitudes. Son dos proveedores, por lo que habrá que revisar acceso, facturación, privacidad y controles para ambos. No se ha activado ninguna integración o gasto. El modelo específico de DeepSeek aún requiere confirmación de Daniel; se recomienda evaluar **DeepSeek-V4.1 Flash**, identificador de API `deepseek-flash`, para el uso habitual. No se ha probado con las necesidades reales del marketplace. Seguimiento: [VLZ-102](https://linear.app/jhoan-rivera/issue/VLZ-102/copilot-vz-validar-deepseek-gpt-61-sol-y-consumo).

**Precios de referencia de API de texto, consultados el 3 de noviembre de 2026**, por cada millón de tokens:

| Modelo | Entrada sin caché | Salida |
| --- | ---: | ---: |
| [DeepSeek Flash](https://api-docs.deepseek.com/quick_start/pricing/) — horario económico / pico | US$0,15 / US$0,30 | US$0,60 / US$1,20 |
| [GPT-5.6 Terra, opción anterior](https://developers.openai.com/api/docs/models/gpt-5.6-terra) | US$2 | US$12 |
| [GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol) | US$2 | US$10 |

DeepSeek cobra por franjas UTC: pico de lunes a viernes 01:00–04:00 y 06:00–10:00, excluyendo festivos chinos; los demás horarios son económicos. Las tarifas pueden cambiar. En GPT-6.1 Sol, los contextos de más de 272.000 tokens y los modos rápidos tienen recargos; la caché y el procesamiento regional también tienen condiciones específicas. Caché, contexto grande, herramientas, impuestos y conversión pueden alterar el gasto; hay cargos aparte por ciertos servicios de búsqueda y lectura. Verificar precios y disponibilidad en las cuentas antes de usar.

**Ejemplo aritmético, no proyección:** 1.000 consultas con 2.000 tokens de entrada sin caché y 500 tokens de salida facturables cada una costarían aproximadamente US$0,60–1,20 en DeepSeek Flash, US$10 en Terra o US$9 en GPT-6.1 Sol. Sin herramientas, impuestos ni otros cargos; la salida incluye los tokens de razonamiento facturables. El volumen y la longitud reales todavía no se han medido; no se puede garantizar que alcance el presupuesto.

**Antecedente de modelos:** la propuesta previa de GPT-5 mini fue reemplazada por Terra tras el aviso de retirada de mini; ahora Daniel prefiere DeepSeek como principal. No implica implementar los cambios en el SaaS existente ni habilitar automáticamente Sol.

### Comparación y decisión para tareas complejas

El 3 de noviembre de 2026 Daniel propuso comparar Argon, Claude Opus 5.5, «Fabiole», Astra y Sol. «Fabiole» podría referirse a Claude Fable 5.1, pero falta confirmar. **Daniel eligió GPT-6.1 Sol para tareas complejas y DeepSeek para el uso cotidiano;** los demás modelos son antecedentes de comparación, no selecciones activas. El modelo concreto de DeepSeek sigue por confirmar y no se han activado servicios o gastos.

Precios estándar de texto de referencia por millón de tokens de entrada sin caché / salida, consultados ese día:

| Candidato | Proveedor | USD entrada / salida | Fuente |
| --- | --- | --- | --- |
| Gemini 4 Argon | Google | 2 / 10 hasta el 30 de noviembre; 4 / 20 desde el 1 de diciembre de 2026 | [Google](https://ai.google.dev/gemini-api/docs/pricing) |
| Claude Opus 5.5 | Anthropic | 4 / 20 | [Anthropic](https://docs.anthropic.com/en/docs/about-claude/pricing) |
| Claude Fable 5.1, posible «Fabiole» | Anthropic | 10 / 50 | [Anthropic](https://platform.claude.com/docs/en/models/fable-5-1/overview) |
| GPT-6 Astra | OpenAI | 10 / 50 | [OpenAI](https://developers.openai.com/api/docs/models/gpt-6-astra) |
| GPT-6.1 Sol, elegido | OpenAI | 2 / 10 | [OpenAI](https://developers.openai.com/api/docs/models/gpt-6.1-sol) |
| GPT-5.6 Sol, opción previa | OpenAI | 4 / 20; promocional al menos hasta el 21 de noviembre | [OpenAI](https://developers.openai.com/api/docs/models/gpt-5.6-sol) |

Los precios pueden cambiar; tokens de razonamiento, herramientas, caché, modalidades y contextos largos afectan el costo real. La disponibilidad concreta de cada cuenta no ha sido probada. **Validación pendiente:** evaluar GPT-6.1 Sol con tareas reales anonimizadas, precisión, permisos, latencia y costo total; compararlo con otro candidato si se considera útil, sin reabrir por eso la elección de Daniel ni afirmar una superioridad que no se ha probado. No usar todos los modelos simultáneamente ni contratar servicios por incluirlos en la comparación. El backend mantiene los cálculos y datos autorizados como fuente de verdad. Seguimiento: [VLZ-102](https://linear.app/jhoan-rivera/issue/VLZ-102/copilot-vz-validar-deepseek-gpt-61-sol-y-consumo).

### Presupuesto de planificación

Para lanzamiento pequeño Daniel plantea **US$10–20/mes en total para ambos proveedores**, aproximadamente **$40.000–$80.000 COP** usando una conversión estimada de US$1 ≈ $4.000 COP, no una tasa garantizada. Distribución orientativa: **50% clientes, 35% comercios y 15% repartidores**; no son cuotas rígidas.

| Etapa | Presupuesto de IA orientativo |
| --- | --- |
| Desarrollo y pruebas | US$5–10/mes |
| Lanzamiento pequeño | US$10–20/mes |
| Más usuarios y actividad | US$30–60/mes |
| Crecimiento | Según consumo real |

Son previsiones, no tarifas fijas ni garantía de cobertura; el gasto depende del volumen de consultas, texto y contexto procesados, modelos y herramientas. No se ha aprobado cargar créditos ni activar gasto. Responsables, umbrales y aprobación de cambios de presupuesto aún deben concretarse.

### Control del consumo por diseñar

1. Limitar mensajes por usuario según su actividad, sin fijar todavía una cuota concreta.
2. Enviar solo el contexto necesario y no todo el historial en cada consulta, protegiendo datos privados.
3. Consultar precios, inventario y pedidos directamente desde el backend autorizado; no usar al modelo como fuente de verdad.
4. Reservar la IA para donde aporte valor; las operaciones simples no requieren una llamada al modelo.
5. Medir consumo y gasto por modelo y actor, establecer alertas y controles de gasto. Verificar las capacidades y retrasos reales del proveedor: una alerta o presupuesto informativo no equivale a un corte garantizado. Diseñar además una protección en el backend, con margen para solicitudes en curso, y una experiencia clara cuando se alcance el límite o falle la IA; no afirmar que evita cualquier sobregasto hasta probarlo.

La configuración efectiva de límites, privacidad, medición y evaluación sigue pendiente y no está implementada. La selección de modelos y presupuesto no cambia las decisiones aprobadas sobre las pantallas ni los permisos.

## Punto de partida del repositorio

El panel existente contiene un **Copilot VZ** para comercios: `app/services/insights/llm_service.py` implementa llamadas de chat a DeepSeek y telemetría asociada a restaurantes; `conversation_service.py` contiene operaciones de conversaciones asociadas a usuarios. Esto es evidencia de componentes existentes, **no** de que el asistente del marketplace, sus herramientas de catálogo o sus permisos ya estén construidos. Hay que evaluar qué se puede reutilizar y qué debe desarrollarse; la nueva elección de proveedores para marketplace no cambia ni integra por sí sola el servicio existente. La configuración por defecto del SaaS usa `deepseek-v4-flash`; según la documentación de DeepSeek, ese alias es legado y ahora se sirve con V4.1 Flash. Antes de reutilizar, verificar compatibilidad y comportamiento sin asumir que marketplace ya está integrado.

## Experiencia visual: próxima conversación

Daniel quiere comenzar por la experiencia del comprador, con identidad propia pero reconocible dentro de Velzia, **antes de programar el producto**. El Inicio y la pantalla de comercio de Stitch están aprobados; no se cambian de manera unilateral. La pantalla de producto de Stitch continúa pendiente de revisión. Daniel aprobó como maquetas la conversación de Copilot VZ y la pantalla de recomendación.

**Acceso acordado:** Daniel quiere un acceso propio y visible a Copilot VZ en Inicio. Su apariencia, ubicación exacta y convivencia con «Buscar» siguen por definir; elegir este acceso no aprueba cambios concretos al Inicio de Stitch. También falta acordar cómo se presentan las recomendaciones y propuestas de carrito y cómo se vuelve a la compra normal. Las maquetas son simulaciones con ejemplos y se revisan pantalla por pantalla.

### Referencia compartida por Daniel

Daniel compartió [`referencias/copilot-vz-comprador.png`](referencias/copilot-vz-comprador.png) como ejemplo de cómo podría verse el asistente comprador. Presenta tres ideas: una entrada con sugerencias, una recomendación con motivos y una conversación con productos. Es una **referencia para conversar**, no una aprobación de estas pantallas, colores, productos ni distribución para Velzia.

Al estudiar su adaptación, se propone mantener la identidad de Velzia, claridad de productos, comercios y precios en COP, y presentar la información real disponible sin inventarla. A solicitud de Daniel se creó una maqueta independiente en [`prototipo-copilot-vz/`](prototipo-copilot-vz/README.md), con una [captura de la conversación](prototipo-copilot-vz/propuesta-conversacion.png). Daniel aprobó esta pantalla y pidió continuar. Es una simulación con comercios y precios ficticios y fotos de ejemplo de una maqueta anterior; no consulta IA ni catálogo. No se ha modificado la maqueta de Inicio.

Daniel pidió un signo **?** en la cabecera, en lugar de la estrella, para que quien no conozca Copilot VZ pueda entender cómo usarlo y resolver sus dudas. La maqueta incluye una [ayuda](prototipo-copilot-vz/propuesta-ayuda.png) con explicaciones y ejemplos de preguntas, incluida una sobre cómo hacer un pedido. Daniel aprobó la pantalla pero reportó que el botón no le funcionó; las pruebas automatizadas pasaron, pero queda pendiente comprobar el acceso y la interacción desde su dispositivo. Responder dudas de compra con información real es una capacidad prevista por diseñar; en esta maqueta no hay respuestas reales.

### Siguiente pantalla: recomendación

Después de aprobar la conversación, Daniel aprobó también la [pantalla de recomendación](prototipo-copilot-vz/recomendacion/propuesta-recomendacion.png): le gustó que se muestre la imagen y subrayó la importancia del precio. La imagen actual es del plato de ejemplo y se muestra el nombre del comercio; no es una foto de la fachada o del negocio. Si debe añadirse una imagen específica del comercio y dónde ubicarla queda por aclarar. La pantalla es independiente y no enlaza todavía con la conversación. Los datos y la foto son ejemplos, no hay catálogo ni recomendaciones reales, y «Ver producto» solo muestra un aviso de simulación.

**Acción al seleccionar — decisión cerrada:** Daniel eligió la opción A y no quiere el recorrido adicional propuesto: seleccionar un producto sencillo desde Copilot VZ debe agregarlo al carrito, sin obligar a visitar el comercio ni pasar por una pantalla adicional. Cuando un producto tenga opciones, se eligen antes de agregarlo, de acuerdo con la decisión previa para productos con opciones. La experiencia cuando ya hay un carrito de otro comercio sigue por definir, pues el diseño actual contempla una tienda por carrito. Las pantallas se mantienen como están; aún no están conectadas ni implementan esta acción.

## Asuntos por acordar, no restricciones impuestas

1. **Entrada y recorrido:** ubicación exacta y apariencia del acceso visible en Inicio, primera pantalla y relación con la búsqueda existente.
2. **Primera entrega:** qué acciones del comprador y del comercio deben funcionar primero y cuáles solo se muestran en maqueta.
3. **Propuestas y confirmaciones:** cómo el usuario revisa y autoriza cambios al carrito y la compra; cómo se comunican opciones, importes y disponibilidad.
4. **Personalización:** qué preferencias o historial se utilizan, con qué controles para el usuario y sin alterar el descubrimiento justo.
5. **Costos y modelos:** validar la propuesta `deepseek-flash` con Daniel, probar calidad y consumo de DeepSeek y Sol, y concretar límites operativos y responsables de aprobar gastos. Las cifras de abajo son planificación, no una tarifa ni activación de gasto.
6. **Privacidad y seguridad:** datos que se envían al proveedor, tratamiento de conversaciones y datos sensibles, autorización por actor/comercio y mecanismos para evitar respuestas inventadas o acciones no autorizadas.
7. **Operación y calidad:** cómo se mide utilidad, exactitud, latencia y costo; qué experiencia se ofrece ante errores o falta de información.
8. **Multicomercio:** diseño de listas, carritos, domicilios y pagos cuando la propuesta involucre más de un establecimiento.

Estos puntos se discuten y registran con Daniel; no convierten en decisión la propuesta retirada. No se modifica una pantalla aprobada ni se programa la IA real por el solo hecho de crear este documento.
