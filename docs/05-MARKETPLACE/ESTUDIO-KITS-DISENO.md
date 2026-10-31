# Estudio de kits de diseño para Velzia

**Estado:** investigación de vistas públicas y propuesta de dirección; no hay pantallas aprobadas ni archivos originales de los kits en el repositorio. Corte: 29 de octubre de 2026.

## En cristiano

La comparación confirma algo que Daniel ya había detectado: **una carta bonita no es lo mismo que un marketplace**. Una carta ayuda a elegir productos de un negocio; el inicio de Velzia debe ayudar a decidir qué comprar y en cuál comercio, y después llevar al cliente por un pedido claro.

El aprendizaje práctico es combinar tres cosas, sin copiar una plantilla:

1. **Una entrada compacta de marketplace**, con dirección, búsqueda y categorías visibles, como la referencia de iFood que Daniel compartió.
2. **Un producto y carrito bien resueltos**, con opciones, cantidad y precio claro, como se aprecia en vistas de Kupa.
3. **Recorridos de mercado y estados alternos**, no solo comida: categorías, productos y filtros; carrito, confirmación y error, como se aprecian en las vistas públicas de Online Groceries.

El acabado visual debe ser profesional, de app independiente y con identidad propia. Daniel pidió expresamente **no heredar los colores del dashboard**. Ninguna paleta concreta queda aprobada por este documento.

## 1. Alcance honesto y fuentes

Las observaciones visuales de este bloque son **lectura de imágenes públicas**; las fichas comerciales también sirven para conocer lo que dicen sus autores. No hay acceso a los archivos editables de Kupa ni Yumway y no se ha recorrido ningún prototipo interactivo de esos kits. Una imagen no permite verificar qué pasa al pulsar un botón, si las capas están bien construidas o si hay implementaciones reales.

| Fuente | Qué se examinó | Qué permite afirmar |
|---|---|---|
| [Kupa — UI8](https://ui8.net/tok0-design/products/kupa---food-delivery-app-ui-kit) y [Toko Design en Dribbble](https://dribbble.com/tokodesign) | Ficha, y tres imágenes promocionales atribuidas al creador que muestran inicio, menú, detalle de producto, carrito y otras pantallas en miniatura. | La ficha anuncia más de 80 pantallas, componentes y temas claro/oscuro. Es una afirmación del vendedor; no se inspeccionaron las 80 pantallas ni su archivo. |
| [Yumway — Envato](https://elements.envato.com/yumway-food-delivery-pickup-marketplace-app-JZ3MZ3U) | Ficha y portada promocional pública de baja resolución. | La portada anuncia 10 pantallas. La ficha ofrece formatos FIG, Sketch y XD; indica que es solo diseño y que las fotos de la vista previa no vienen incluidas. No se abrió el archivo. |
| [UI8, etiqueta food](https://ui8.net/tags/food) | Listado público de productos. | Es un catálogo de múltiples kits, no un tercer diseño único ni un flujo completo. |
| [Groc — Kitstack en UI8](https://ui8.net/kitstack/products/groc--grocery-shopping-mobile-app-ui-kit) | Ficha comercial, no se logró una muestra visual identificada de manera fiable para este kit. | El vendedor anuncia 45+ pantallas de mercado. No atribuirle a este Groc las imágenes de otros kits con nombres parecidos. |
| [Online Groceries / Nectar — UI Store Design](https://www.uistore.design/items/online-groceries-free-app-ui-kit-for-figma/) | La imagen pública de conjunto enlazada desde su ficha. La ficha la presenta como recurso gratuito de Figma. | Permite observar pantallas de categoría, producto, filtros, carrito y resultado en una muestra estática. No es Kupa, Yumway ni Groc. |
| Referencia visual iFood aportada por Daniel | Imagen promocional que incluye una pantalla con cuadrícula compacta de categorías. | Evidencia de la estructura que Daniel señaló como profesional; no prueba que esa sea la interfaz actual o la experiencia completa de iFood. |

La búsqueda de imágenes también devolvió otros kits con nombres parecidos. Se descartaron para no atribuir pantallas al producto equivocado. Las imágenes de terceros no se copiaron a la app ni al repositorio.

### REA: prueba realizada, no promesa

Se instaló temporalmente REA 6.8.0 y se probó `inspect-artifact` sobre las vistas públicas WebP de Kupa y Online Groceries y la portada JPEG de Yumway. En los tres casos REA respondió **`unsupported_target` / `unsupported binary format`**. Por tanto, **REA no analizó el diseño de esas imágenes**; la comparación de este documento es visual y documental. Tampoco se analizaron archivos FIG/Sketch/XD, porque no se cuenta con ellos ni se ha probado su compatibilidad en este entorno.

No se necesita comprar un kit para estudiar sus vistas públicas. Antes de reutilizar archivos, componentes, tipografías o imágenes de un kit hay que revisar su licencia y obtener acceso legítimo; ninguna compra o suscripción se ha realizado.

## 2. Análisis por referencia

### Kupa: buen detalle de producto, pero no demuestra marketplace multinegocio

**Observado en las muestras del creador:**

- La pantalla titulada Home coloca búsqueda arriba, un bloque de dirección de entrega, una promoción y una fila de platos. La navegación inferior separa Home, Menu, Cart y Profile.
- La vista Menu usa buscador, categorías en fila horizontal y productos en dos columnas; cada producto combina imagen, nombre y precio.
- En una vista de producto se ven foto grande, nombre, controles de cantidad, una sección de salsa, adicionales y botón inferior con importe.
- En una imagen de conjunto se alcanzan a distinguir carrito y resumen/confirmación, pero no todas las etiquetas se leen bien en las miniaturas.

**Lectura para Velzia:** Kupa es útil para estudiar **dentro de un negocio**: el menú, cómo presentar un producto y cómo mantener clara la acción de agregar. Las vistas revisadas priorizan platos; **no demuestran** un inicio multivertical ni cómo se comparan varias tiendas. Sería un error repetirlas como pantalla principal de todo Velzia.

**No se traslada automáticamente:** promociones y orden de «destacados» sin explicación; direcciones, monedas o políticas del ejemplo; fotos, marca o componentes del kit.

### Yumway: referencia de marketplace de comida, limitada por la muestra

**Observado en la portada:** composición móvil compacta, cabecera de búsqueda, tarjetas con fotos de platos y secciones para explorar; también se alcanzan a ver otras pantallas con detalle y un mapa. La miniatura no permite leer todos los campos ni confirmar el orden de navegación. La ficha describe un kit de comida y recogida y confirma que no incluye backend.

**Lectura para Velzia:** ayuda a evaluar densidad, ritmo de tarjetas, jerarquía y presentación visual de un marketplace de comida. No demuestra una solución para productos de farmacia, mercado o tienda de barrio ni para las otras apps de Velzia. La portada usa una oferta fuerte: **no se debe copiar** como promesa de descuento ni convertirla en prioridad pagada.

### Online Groceries / Nectar: útiles las categorías, filtros y estados

**Observado en la imagen pública de conjunto:**

- Inicio con búsqueda, una pieza visual y módulos con productos; catálogo con tarjetas de fotografía, nombre, precio y botón de agregar.
- Pantalla de categorías con mosaico de tipos de producto; pantalla de filtros con opciones agrupadas.
- Carrito con filas, cantidad editable y un paso de checkout presentado como panel inferior.
- Hay ejemplos de confirmación y de error. La imagen también muestra selección de ubicación, pero no revela cómo se valida una dirección real.

**Lectura para Velzia:** es un complemento visual útil para que mercado no sea un restaurante disfrazado: tipos de producto, unidades, cantidades y filtros deben poder leerse bien. La muestra parece enfocarse en una tienda/catálogo de supermercado; **no demuestra un marketplace multicomercio** ni disponibilidad real.

**No se traslada automáticamente:** su selección de zonas como bloqueo, su sistema de favoritos/promociones, sus textos ni su identidad visual. En Velzia la cobertura extendida se cotiza honestamente y no bloquea por geografía.

### El inicio que Daniel señaló en iFood

En la referencia aportada se ven categorías como entradas compactas en una cuadrícula, antes de la pieza promocional y de la lista de tiendas. Esa organización explica mejor **«primero escoge qué clase de compra quieres»** que la propuesta anterior de Velzia. La referencia es una imagen promocional y no permite deducir el comportamiento real de cada botón.

**Aplicación a Velzia:** conservar la claridad y jerarquía general, pero no copiar logotipos, iconos, textos, estructura exacta de la campaña o marca. No inventar descuentos, patrocinios, clubes ni urgencia.

## 3. Recorrido propuesto: una ciudad, no un menú

Esta sección es **una propuesta para diseñar y revisar**, no una descripción de una app ya implementada.

| Paso | Pregunta de la persona | Pantalla propuesta | Evidencia principal y adaptación |
|---|---|---|---|
| **C03 · Inicio** | ¿Qué puedo comprar y dónde recibirlo? | Ubicación arriba; búsqueda de productos o comercios; categorías compactas en cuadrícula; después comercios y navegación inferior. | La imagen aportada de iFood muestra categorías antes de tiendas. Kupa y Nectar muestran búsqueda y módulos de exploración. Velzia debe mostrar varias clases de comercio, no solo platos. |
| **C04 · Categoría / búsqueda** | ¿Qué opciones hay? | Al entrar en Mercado, Comida u otra categoría: título, filtros, comercios disponibles y, cuando aporte valor, productos. Buscar debe encontrar tanto tienda como producto e indicar a qué tienda pertenece cada resultado. | Kupa muestra categorías de menú; Nectar muestra categorías y filtros de productos. La unión con resultados multitienda es propuesta propia. |
| **C05 · Comercio** | ¿Qué ofrece este negocio? | Cabecera con nombre, disponibilidad, tiempo y domicilio cuando se conozcan; menú o catálogo por secciones. El catálogo de mercado admite unidades y variantes apropiadas. | La cuadrícula de productos de Kupa y Nectar sirve dentro de una tienda; las condiciones operativas de Velzia se diseñan aparte. |
| **C06 · Producto** | ¿Qué estoy agregando y cuánto cuesta? | Foto opcional; nombre, descripción y precio; opciones obligatorias/opcionales con costo; cantidad y botón con total actualizado. | Kupa muestra cantidad, salsas, adicionales y CTA de precio. En mercado incluir unidad/peso cuando corresponda: propuesta a validar. |
| **C07 · Carrito** | ¿Qué llevo y de qué tienda? | Una tienda por pedido; editar cantidades y opciones; mostrar subtotal y domicilio cotizado cuando se conozca. Antes de cambiar de tienda, pedir confirmación. | Nectar muestra cantidades y checkout; Velzia aplica su regla de una tienda. |
| **C08–C09 · Dirección / resumen** | ¿Dónde llega y cuánto pago? | Dirección editable y pin; explicar cotización de zona de promesa o extendida; antes de confirmar, desglose y total. La maqueta debe decir «simular». | Kupa muestra un bloque de dirección; Nectar muestra resumen. La cobertura y el dinero de Velzia son reglas propias, no se deducen de los kits. |
| **C10–C14 · Después** | ¿Qué pasó y dónde pido ayuda? | Diseñar estados de resultado, seguimiento, ayuda y doble calificación como capacidades posteriores. | Nectar muestra confirmación y fallo en una imagen; la lógica real, seguimiento y reputación requieren diseño e implementación separados. |

## 4. Guion concreto del inicio para la próxima propuesta

**Objetivo:** que en pocos segundos se entienda que Velzia reúne distintos comercios de la ciudad. La pantalla no debe parecer el menú digital de un restaurante.

1. **Arriba:** dirección de entrega visible y editable, con nombre o marca discreta. Si la dirección no está confirmada, no mostrarla como real.
2. **Búsqueda:** un campo reconocible para tienda o producto; al buscar, separar resultados de productos y comercios con nombre del negocio.
3. **Categorías principales:** una cuadrícula compacta y legible, sin obligar a deslizar para ver las entradas principales. Comida, Mercado y Tiendas son ejemplos; las demás categorías dependen de la oferta validada. Cada ícono debe identificar su tipo y conservar el mismo estilo visual.
4. **Bloque editorial opcional:** puede comunicar el comercio local, pero no debe desplazar categorías y tiendas fuera de la primera vista ni fingir promociones. Su presencia y tamaño están pendientes de revisión visual.
5. **Comercios:** imágenes pertinentes y tarjetas con nombre, tipo, disponibilidad, calificación verificada si existe, ETA y domicilio cuando estén disponibles. Comercio nuevo: «Nuevo», no estrellas inventadas. Mostrar variedad de sectores sin vender posiciones ocultas.
6. **Navegación:** Inicio, Buscar, Pedidos y Cuenta; carrito accesible cuando contenga productos. Su presencia visual exacta se validará al dibujar.
7. **Tono visual:** claridad, buen contraste, tipografía legible, espaciado preciso y fotografía útil. No repetir automáticamente el dashboard oscuro y dorado, ni usar iconos infantiles incoherentes. Identidad y paleta finales están por explorar con Daniel.

### Estados que un diseño profesional debe mostrar

- **Dirección pendiente:** solicitarla sin fingir una ubicación real.
- **Sin resultados:** explicar y ofrecer limpiar búsqueda o filtros.
- **Comercio cerrado o producto agotado:** estado visible y acción coherente.
- **Carrito de otra tienda:** confirmar antes de reemplazar, nunca borrar sin aviso.
- **Datos pendientes / sin conexión:** distinguir estimación vieja de dato confirmado.
- **Resultado incierto:** consultar el estado antes de intentar de nuevo; no asegurar un cobro o pedido.

Los detalles de estos estados no están resueltos solo por haber visto una imagen de un kit.

## 5. Reglas que el diseño no puede contradecir

- Descubrimiento por disponibilidad, relevancia, calificación verificada, precio total y ETA; rotación para nuevos. Suscripción no compra posición. Publicidad solo después del piloto y etiquetada.
- Mercado Pago Connect: cliente paga al comercio; comisión y domicilio según reglas acordadas. No dibujar un pago real en la compra simulada.
- Una tienda por pedido; total claro antes de confirmar. Zona extendida sin muro geográfico, con tarifa y ETA honestas.
- Calificaciones de tienda y repartidor separadas; la de repartidor es privada y nunca afecta su pago.
- Cada actor ve su propio dinero; el repartidor no ve el porcentaje de comisión de la tienda. Lo ofrecido es lo pagado, sin castigo por rechazos.
- Fase 1 busca recorrido simulado de compra y panel de tienda. Pago, seguimiento y operación reales no quedan implementados por una maqueta.

## 6. Límites y siguiente entrega

El siguiente diseño debe mostrar primero **una sola pantalla de inicio** con el guion anterior y, después de revisión, sus estados y recorridos. No se necesita decidir ahora colores finales ni aprobar la aplicación completa. Comercio y repartidor necesitan referencias específicas propias: estos kits no prueban sus pantallas operativas.

Pendiente para ampliar este análisis: inspección de las vistas oficiales a mayor resolución, disponibilidad y licencia de los archivos fuente, e interacción real cuando exista acceso. REA no descifró los formatos de imagen y no se ha validado para los archivos de diseño originales. La cantidad de pantallas que anuncia un vendedor no es evidencia de que ya se hayan examinado.
