# Velzia: análisis de referencias y propuesta de diseño

**Corte:** 29 de octubre de 2026. **Estado:** informe de investigación parcial y recomendaciones; no es una maqueta aprobada ni autorización para programar pantallas del producto.

## La película, en cristiano

Una persona abre Velzia y entiende tres cosas sin pensar demasiado: **dónde recibirá su pedido, qué puede comprar y cuánto le costará**. Escoge una tienda, ve su menú, personaliza un producto y revisa el pedido antes de confirmar. Si algo pasa después, no tiene que adivinar: ve el estado y encuentra ayuda. Al otro lado, el comercio sabe qué debe preparar y el repartidor conoce su propia oferta antes de decidir.

La lección útil de las referencias no es pintar otra app de amarillo: es que cada pantalla responde una pregunta y deja clara la siguiente acción. Para Riosucio proponemos esa claridad con identidad Velzia, sin copiar pantallas, imágenes, textos ni código.

**Resultado de este bloque:** hay una propuesta concreta para cliente y criterios para comercio y repartidor. **Todavía no hay un análisis completo de las cuatro apps ejecutándose**: se examinaron archivos en reposo y una muestra limitada de material visual público. No se puede afirmar que todos los patrones observados sigan vigentes en todas las versiones o regiones.

## 1. Qué se investigó y qué significa

### Los archivos recibidos

Los cuatro APK declararon estos identificadores y versiones al leer sus manifiestos. Los tres que llegaron comprimidos se reconstruyeron y sus hashes coincidieron con los originales de Drive.

| Archivo | Paquete declarado | Versión declarada | Precaución |
|---|---|---|---|
| iFood | `br.com.brainweb.ifood` | 10.146.0 | Distinto del primer archivo colombiano recibido; no se observó en ejecución. |
| Rappi | `com.grability.rappi` | 8.41.20261021-90044 | No se observó en ejecución. |
| Uber Eats | `com.ubercab.eats` | 6.346.10005 | No se observó en ejecución. |
| DiDi | `com.didiglobal.passenger` | 7.7.4 | Identificado como app de pasajeros, no como DiDi Repartidor. No se comprobó qué servicios ofrece en la región. |

En los cuatro, el manifiesto incluye `com.android.vending.splits.required=true`; son archivos que **declaran requerir componentes divididos**. No se ha verificado si los componentes complementarios están disponibles ni si estos APK funcionarían aislados en un dispositivo. Los identificadores y hashes confirman lo que contienen los archivos recibidos y su correspondencia con Drive, **no certifican procedencia ni autenticidad**.

### Herramientas y límites

- **REA 6.8.0:** inventario estático de los cuatro APK, inspección estructural de firmas para los tres comprimidos e identificación del payload Flutter AOT que busca la herramienta. Androguard leyó manifiestos; también se contó el contenido ZIP, sin ejecutar las aplicaciones. Los archivos originales y sus extracciones no se guardan en el repositorio.
- REA **no verificó criptográficamente las firmas**. No encontró el payload Flutter AOT buscado en los archivos examinados; al faltar componentes divididos, eso **no demuestra que toda la app use o no Flutter**.
- En los APK base se encontraron archivos de metadatos de AndroidX Compose en iFood, Rappi y Uber Eats. Eso indica que esos archivos de metadatos están presentes, **no demuestra que toda la interfaz esté hecha con Compose** ni cómo se organiza el código.
- El análisis Android profundo con REA **no se ejecutó**: falta `jadx-headless-mcp` 0.7.1. Se preparó un JDK aislado, pero la descarga del proveedor redirige a un host no accesible desde este entorno. No se ha decompilado ni seguido código de funciones de estas apps mediante REA.
- No había dispositivo/emulador Android disponible. No se instalaron APK ni se observaron estos ejemplares funcionando; no se hicieron pedidos, inicios de sesión, pagos ni pruebas con servicios de terceros. Las capturas analizadas proceden de fuentes públicas y pueden ser históricas, promocionales, de otra región o sistema.
- **Arquitectura interna del servidor, reglas reales de ranking, pagos, despacho y bases de datos de los competidores: desconocidos.** Los APK y las capturas no permiten afirmarlos. La arquitectura decidida para Velzia no se cambia por esta investigación.

El inventario, hashes completos de los APK y notas de la primera entrega están en [ESTUDIO-REFERENCIAS.md](ESTUDIO-REFERENCIAS.md).

El análisis de jerarquía, design system, dirección visual y flujo, medido en vivo sobre las webs públicas de las referencias, está en [ANALISIS-VISUAL-REFERENCIAS.md](ANALISIS-VISUAL-REFERENCIAS.md).

## 2. Qué se observó y cómo lo traducimos

| Pregunta de la persona | Evidencia observada | Propuesta para Velzia | Certeza / límite |
|---|---|---|---|
| ¿Dónde recibo? | Capturas públicas de iFood muestran contexto de entrega en la parte superior; la ayuda de Uber indica establecer dirección en su flujo [1](https://techtudo.com.br/dicas-e-tutoriais/2020/11/como-ver-o-endereco-do-restaurante-no-ifood.ghtml) [2](https://help.uber.com/ubereats/restaurants/article/how-to-place-an-order-on-uber-eats?nodeId=509d1b2f-087c-4dac-9e94-6ab248e87491). | Dirección visible arriba y fácil de cambiar. Si falta precisión, pedirla antes de cotizar; no fingir ubicación actual. | Captura iFood de 2020; no es el APK recibido en ejecución. |
| ¿Qué puedo comprar? | Imagen pública de iFood Brasil muestra categorías e inicio con navegación inferior [3](https://tecnoblog.net/noticias/ifood-libera-retrospectiva-do-que-as-pessoas-comeram-em-2025/); una captura de Rappi Turbo muestra «pasillos» y búsqueda [4](https://restofworld.org/2023/rappi-everything-app-latin-america/). | Categorías reconocibles, búsqueda de tienda o producto y lista de comercios. Empezar con comida y tiendas reales del piloto, no una superapp vacía. | Muestras parciales de Brasil/iOS y Turbo, no garantía de diseño actual del APK. |
| ¿Cuál tienda me conviene? | En una captura de Uber Eats aparecen nombre, valoración, tiempo y domicilio; ayuda oficial indica tarifa antes del pedido [5](https://mobbin.com/explore/screens/9b0ca411-1d0b-4a5a-bbcd-78c538f4d910) [6](https://help.uber.com/ubereats/restaurants/article/how-do-consumer-fees-work?nodeId=9e028052-ce30-4e57-b1cb-f36b8e0e9d82). | Tarjeta con nombre, categoría, disponibilidad, calificación verificada cuando exista, ETA y domicilio si están cotizados. Etiquetar «Nuevo» sin inventar estrellas. | Captura sin fecha verificada; ningún dato de ejemplo es cotización real. |
| ¿Qué contiene este producto? | Menú iFood con secciones y filas de producto, descripción, precio y foto [7](https://tecnoblog.net/noticias/ifood-ate-libera-ia-em-fotos-de-cardapios-mas-recomenda-cautela/). Capturas de Uber muestran opciones y botón inferior con total [8](https://mobbin.com/explore/flows/fc1be6df-3208-4027-a321-4a3f83082ebe). | Menú por secciones; detalle con opciones obligatorias/optativas, sus precios y cantidad. Mostrar el total actualizado antes de agregar. | Algunas capturas son fragmentos; no se ha recorrido completo. |
| ¿Cuánto voy a pagar? | El ejemplo histórico iFood muestra subtotal, domicilio, total y pago antes de confirmar; Uber documenta cargos antes de confirmar [9](https://www.buscape.com.br/celular/conteudo/ifood) [6](https://help.uber.com/ubereats/restaurants/article/how-do-consumer-fees-work?nodeId=9e028052-ce30-4e57-b1cb-f36b8e0e9d82). | Desglosar productos, domicilio y cualquier cargo **realmente aplicable**; total antes de pagar. No trasladar tarifas ni reglas de Uber a Velzia. | Referencia iFood histórica; cobro real aún no implementado. |
| ¿Dónde está mi pedido? | Ayuda de Uber describe estados de confirmación, preparación y repartidor, con contacto desde seguimiento [10](https://help.uber.com/ubereats/restaurants/article/check-the-status-of-my-order?nodeId=0341399a-092f-4012-b4c6-478b9906700d). | Línea de estado confiable, ETA honesta y ayuda contextual. Actualizar solo con información confirmada; si no hay conexión, indicarlo. | Es una descripción de ayuda, no inspección técnica del servidor. |
| ¿Qué hago con el pedido en mi tienda? | iFood describe recibir, confirmar/rechazar, preparar, gestionar despacho, editar catálogo y responder reseñas [11](https://parceiros.ifood.com.br/restaurante/como-funciona/ferramentas) [12](https://parceiros.ifood.com.br/restaurante/como-funciona). | Panel enfocado en pedidos nuevos, preparación y listos, con acciones según estado; catálogo y disponibilidad accesibles. | Documentación pública, sin recorrer la app de comercio. |
| ¿Me conviene aceptar la entrega? | DiDi Entrega muestra una oferta ilustrada con pago estimado, distancia y acciones; DiDi Food documenta sus componentes de ganancia [13](https://web.didiglobal.com/co/food/repartidores/preguntas-frecuentes/como-funciona-didi-entrega-para-repartidores/) [14](https://web.didiglobal.com/co/food/repartidores/ganancias/). | Pago ofrecido propio, distancia, tiempo estimado y aceptar/rechazar claros; después, recogida y entrega con confirmaciones. **Lo ofrecido es lo pagado.** | Material oficial DiDi Entrega/Food; no es una observación del APK de pasajeros. |

### Qué no trasladamos automáticamente

- **Carrera por promociones y banners:** pueden distraer de descubrir comercios. Ninguna suscripción compra posición; sin preferidos secretos y con rotación para nuevos. La publicidad solo se contempla después del piloto y etiquetada.
- **Múltiples tiendas en un carrito:** Uber documenta opciones de pedidos combinados [15](https://help.uber.com/ubereats/restaurants/article/pre-checkout-bundling?nodeId=812dcbd2-6385-4587-a956-a1a4b789156d). En Velzia la propuesta ya acordada es **una tienda por pedido**, con confirmación antes de vaciar al cambiar.
- **Promesas de «10 minutos» o tarifas de otros países:** se muestran solo ETA y cotizaciones que podamos sostener. Cobertura extendida con precio y tiempo honestos, sin muro geográfico.
- **Presión por aceptar:** DiDi describe tasa de aceptación [16](https://web.didiglobal.com/co/food/repartidores/preguntas-frecuentes/). Velzia no castiga rechazos; sí comunica con claridad si una oferta vence.
- **Mostrar dinero ajeno:** cliente, tienda y repartidor ven su propia información. El repartidor nunca ve el porcentaje de comisión de la tienda; su calificación es privada y no afecta su pago.

## 3. Guion propuesto de la app de clientes

Correspondencia con el [mapa D.1](MAPA-PANTALLAS.md). Los detalles son propuestas para dibujar y revisar con Daniel, no funcionalidades implementadas.

### C03 · Inicio

**Primera pantalla:** dirección arriba → búsqueda reconocible → categorías → comercios que pueden atender. La navegación inferior mantiene Inicio, Buscar, Pedidos y Cuenta. Un acceso claro al carrito debe existir cuando hay productos, incluso si la persona sale de la tienda.

**Tarjeta:** imagen opcional, nombre, tipo de tienda, abierto/cerrado, tiempo estimado y domicilio cotizado; mostrar nota y número de reseñas solo si existen y son verificadas. Si falta información, decirlo en vez de poner un cero o prometer una cifra.

**Por qué:** permite explorar por antojo y comparar sin entrar en cada tienda. Mantener los elementos prioritarios por encima de una imagen decorativa grande; usar la paleta Velzia v1 (blanco/negro/naranja, [PALETA-VELZIA-V1.md](PALETA-VELZIA-V1.md)) con contraste suficiente.

### C04 · Búsqueda y filtros

Campo de búsqueda de tienda, producto o categoría; botón de filtro que realmente abra filtros cuando se diseñe; ordenar por criterios explícitos. Mantener consulta y filtros al volver de una tienda. En vacío explicar qué búsqueda se hizo y ofrecer limpiarla. La disponibilidad, relevancia, calificación verificada, precio total y ETA orientan el descubrimiento; el orden exacto requiere diseño y validación, sin beneficios secretos por pagar suscripción.

### C05 · Tienda

Cabecera con nombre, estado, ETA, domicilio y acceso a información/reseñas. Menú en secciones legibles, productos con foto opcional, nombre, descripción y precio. Si está cerrada o un producto no está disponible, mostrarlo claramente y ofrecer una salida; no simular que acepta el pedido.

### C06 · Producto

Nombre y precio base → descripción → grupos de opciones; diferenciar selección obligatoria y opcional, límite permitido y costo de cada extra. Cantidad y **agregar con total actualizado** cerca de la zona inferior. Atrás cancela sin agregar. Si no existen opciones, no mostrar secciones vacías. Las validaciones y precios son de ejemplo hasta que existan datos reales.

### C07 · Carrito

Mostrar la tienda, productos, opciones y cantidades editables; indicar subtotal. Si se conoce la cotización, mostrar domicilio y total estimado; si no, explicar qué falta para calcularlo. Al cambiar de tienda, pedir confirmación antes de reemplazar. Con carrito vacío, ofrecer volver a explorar. Una sola tienda por pedido.

### C08 · Dirección y zona

Dirección escrita y pin ajustable; referencias o indicaciones útiles. Confirmar destino antes de cotizar. Distinguir zona de promesa y extendida **sin bloquear por geografía**; explicar precio y ETA extendidos antes de confirmar. La viabilidad operativa y la cotización requieren validación real, no un cálculo ficticio disfrazado de real.

### C09 · Resumen y confirmación simulada

Dirección editable, tienda y productos → desglose de productos/domicilio/cargos aplicables → total. El medio de pago solo se muestra cuando sea pertinente a la fase y con su estado real. En la maqueta de Fase 1 el botón debe decir que **simula** la confirmación; no sugiere cobro ni envío. Pago real, estados pendientes e integración Mercado Pago son posteriores y no se declaran implementados.

### C11–C14 · Seguimiento, ayuda y calificaciones futuras

Después de una entrega real, la persona puede acceder al estado, pedir ayuda contextual y calificar tienda y repartidor por separado. La reseña de tienda es pública y moderable; la del repartidor es privada. Solo compra verificada y plazo de siete días. Estas pantallas forman parte del mapa futuro; no son prueba de funcionalidad en Fase 1.

## 4. Comercio y repartidor: marco para maquetas posteriores

### Comercio · M05–M11

Inicio operativo con estado abierto/cerrado y cola de pedidos. Nuevos → aceptados/preparando → listos; entrar en el detalle antes de una acción irreversible. Catálogo con opción de pausar un artículo y horarios claros. Ventas y detalle muestran **su** dinero; comisión y domicilio/fondo logístico se presentan en líneas separadas cuando correspondan. Suscripción de web/menú es opcional y no requisito para marketplace. No mostrar la calificación privada del repartidor. Los estados de onboarding, pagos y fallos todavía requieren diseño y pruebas.

### Repartidor · R04–R11

Pantalla de disponibilidad voluntaria; oferta con pago propio, trayecto/tiempo y bonos propios relevantes, más aceptar o rechazar sin castigo. Tras aceptación confirmada: recogida, navegación, entrega y ayuda contextual. El detalle de ganancias muestra pagos, propinas y bonos propios; propina 100% del repartidor y ningún porcentaje de comisión del comercio. Misiones/niveles no anulan el piso de pago. Los mecanismos de confirmación y escenarios de fallo deben validarse antes de implementar.

## 5. Comparación con la primera maqueta

**Corrección tras revisión de Daniel:** la primera propuesta parecía un menú digital en aplicación, no un marketplace. Faltaba elegir claramente entre tipos de compra y descubrir productos fuera de comida. Se preparó una nueva iteración con categorías de Comida, Mercado, Farmacia y Tiendas, búsqueda global y productos/comercios ficticios para explorar. Esta corrección es una propuesta pendiente de revisión, no aprobación. Farmacia ilustra cuidado personal, no venta de medicamentos. Ver [README del prototipo](prototipo/README.md) para su alcance actual.

La tabla siguiente conserva la evaluación de la **versión anterior** como evidencia del diagnóstico, no como descripción de la nueva maqueta:

| Prioridad | Situación actual | Próxima propuesta para revisión |
|---|---|---|
| Alta | La pantalla inicial muestra dirección, buscador, categorías, comercios y barra inferior; hay un banner decorativo antes de categorías. | Conservar identidad y hacer más fácil llegar a comercios; revisar cuánto espacio ocupa el banner en un teléfono. |
| Alta | El carrito se abre desde la tienda; no hay acceso global visible al salir de ella. | Diseñar acceso persistente cuando haya artículos, sin tapar navegación ni confundir el total. |
| Alta | El producto solo permite cantidad; no muestra opciones ni extras. | Diseñar un ejemplo con opción obligatoria y extra, costo y total actualizado. |
| Alta | Dirección es una ubicación de ejemplo; «Cambiar» abre una explicación, no un selector. | Maquetar dirección/pin y cobertura extendida como pasos ficticios claramente identificados. |
| Alta | El resumen y confirmación son simulados, sin pago. | Mantener esa honestidad; completar diseño de desglose y edición sin presentar pago real. |
| Media | Hay categorías y búsqueda simples; el icono tipo filtros envía la búsqueda, no abre filtros. | Hacer que el control visual corresponda a su acción y diseñar filtros/orden sin callejones sin salida. |
| Media | La tienda muestra nota como dato, pero no una vista de reseñas ni estado abierto/cerrado. | Diseñar información, disponibilidad y reseñas verificadas, con estado «Nuevo». |
| Posterior | Pedidos y cuenta son estados de muestra; no hay seguimiento, ayuda ni calificación. | Diseñar estados futuros sin afirmar que estén en el alcance operativo de la Fase 1. |
| Pendiente | Hay datos, imágenes, notas, ETA y precios ficticios; hay chequeos de escritorio/móvil, no una auditoría completa. | Probar contraste, tamaños táctiles, lector de pantalla, navegación y mala conexión en las iteraciones pertinentes. |

Algunas brechas de esta tabla se abordaron en la nueva iteración descrita arriba; otras siguen pendientes. No hay pantallas aprobadas.

## 6. Secuencia recomendada al retomar

1. **Revisión de propuesta de inicio y descubrimiento** (C03–C04), con la jerarquía y tarjetas anteriores. Aprobación o correcciones de Daniel pantalla por pantalla.
2. **Tienda y producto** (C05–C06), incluyendo opciones, disponibilidad y precios.
3. **Carrito, dirección y resumen ficticios** (C07–C09), con una tienda y costos visibles.
4. **Panel de comercio para Fase 1** (M05–M08) y sus estados, sin representar integraciones futuras como completas.
5. Diseñar **repartidor y seguimiento** con el material específico que falte, dejando claro qué va después del recorrido simulado.
6. Cuando se consiga JADX y un entorno Android apropiado, contrastar con los APK completos y registrar qué se pudo observar. No es condición para consultar las fuentes públicas ni sustituye la revisión del fundador.

**Punto abierto para una investigación comparativa más completa:** faltan las aplicaciones en ejecución, posibles splits requeridos, un APK específico de repartidores, y evidencia visual completa de búsqueda, checkout, errores y seguimiento. Hasta entonces este documento es el resultado de la investigación disponible, no un retrato definitivo de la arquitectura o diseño actuales de los competidores.
