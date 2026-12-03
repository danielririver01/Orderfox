# Mapa de pantallas y recorridos — Velzia (D.1)

**Actualizado: 17 de noviembre de 2026.**

**Estado:** mapa de trabajo para alcance, navegación e identificadores; no aprueba
pantallas por sí solo. La dirección visual vigente se decide contra las capturas
oficiales aprobadas y el [análisis visual vigente](ESTUDIO-VISUAL-PREMIUM.md).
Los nombres y números de ejemplo no son datos reales.

> **La serie visual del 4–5 de noviembre de 2026 quedó descartada.** Daniel la revisó
> y la consideró un fracaso: sus capturas y HTML dejan de ser referencia de diseño y
> las aprobaciones del 5 de noviembre quedan **sin efecto**. No usar
> `referencias/disenos-nuevos-2026-11-04/` para diseñar ni programar; se conserva solo
> como antecedente histórico. Todo trabajo nuevo se guía por el estudio y las capturas
> aprobadas del 12 de noviembre de 2026.

## Fuentes de verdad vigentes

| Documento | Qué protege |
|---|---|
| [ESTUDIO-VISUAL-PREMIUM.md](ESTUDIO-VISUAL-PREMIUM.md) | **Análisis visual vigente (12 nov 2026):** el mapa de diseño que se toma en cuenta para decidir y programar |
| [referencias/explorar-premium-aprobada-2026-11-12.png](referencias/explorar-premium-aprobada-2026-11-12.png) | Captura oficial aprobada de **Explorar** |
| [referencias/inicio-premium-aprobada-2026-11-12.png](referencias/inicio-premium-aprobada-2026-11-12.png) | Captura oficial aprobada de **Inicio** |
| [referencias/pedidos-premium-aprobada-2026-11-12.png](referencias/pedidos-premium-aprobada-2026-11-12.png) | Captura oficial aprobada de **Pedidos** |
| [referencias/buscar-premium-aprobada-2026-11-12.png](referencias/buscar-premium-aprobada-2026-11-12.png) | Captura oficial aprobada de **Buscar** |
| [referencias/carrito-premium-aprobada-2026-11-12.png](referencias/carrito-premium-aprobada-2026-11-12.png) | Captura oficial aprobada de **Carrito** |
| [DESIGN-MD-STITCH.md](DESIGN-MD-STITCH.md) | Sistema visual documentado para GO, cuando aplique |
| [DISENO-UX.md](DISENO-UX.md) | Reglas de experiencia e identidad de cada superficie |
| [ANALISIS-VISUAL-REFERENCIAS.md](ANALISIS-VISUAL-REFERENCIAS.md) | Origen y límites de las referencias visuales |
| [ARQUITECTURA-MOVIL.md](ARQUITECTURA-MOVIL.md) | Stack, separación de aplicaciones y límites |

Ante un conflicto manda la captura oficial aprobada **más reciente**; después, las
decisiones aprobadas documentadas; nunca el gusto del agente ni una maqueta descartada.

## Pantallas aprobadas

### Splash de Velzia GO — aprobación visual vigente

El 13 de noviembre de 2026 Daniel aprobó la [referencia oficial del Splash](referencias/splash-premium-aprobada-2026-11-13.png). La composición conserva el fondo crema, las curvas doradas, el logotipo completo y el indicador circular. Se usa durante la preparación inicial y cede a la ruta de entrada sin una espera mínima.

La capa nativa de Android usa el fondo crema y un recorte de la V de la referencia. La composición completa se muestra en React Native cuando esa vista está disponible.

### Perfil de Velzia GO — aprobación visual vigente

El 13 de noviembre de 2026 Daniel aprobó la [referencia oficial de Perfil](referencias/perfil-premium-aprobada-2026-11-13.png). Define la cabecera, los datos personales, los accesos de cuenta, las aplicaciones oficiales y el cierre de sesión. Los datos personales de la imagen son ilustrativos. La foto es opcional.

El avatar sustituye la campana del encabezado y abre Perfil. La barra inferior conserva Inicio, Explorar, Pedidos, Buscar y Carrito. Se reutilizan la cuenta, los pedidos, las direcciones y el soporte contextual del pedido. Las secciones que dependen de capacidades futuras conservan su posición y muestran su disponibilidad. Rider y Hub requieren fichas oficiales verificadas por plataforma. El sitio oficial es velzia.shop.

### Inicio de Velzia GO — aprobación visual vigente

El 12 de noviembre de 2026 Daniel aprobó y congeló la referencia visual de **Inicio**
(captura adjunta en la revisión de ese día). La tarea es implementar con alta
fidelidad: **no rediseñar, no reinterpretar, no reorganizar ni «mejorar»** la pantalla
por iniciativa propia. Esta aprobación sustituye a la dirección anterior de Inicio
(maqueta Stitch del 30 de octubre, [DECISION-INICIO-STITCH.md](DECISION-INICIO-STITCH.md)),
que deja de ser referencia visual.

Composición que se conserva exactamente, en orden:

1. **Encabezado:** V dorada; selector de ubicación («Tu ubicación» + ciudad, con
   chevron); campana de notificaciones con indicador; carrito.
2. **Buscador:** «Buscar productos, platos o comercios».
3. **Banner principal** (carrusel): «Promos que te antojan», texto de apoyo,
   botón «Ver promociones» y puntos de paginación.
4. **Fila de categorías:** Todo (seleccionado), Restaurantes, Supermercados, Café, Postres.
5. **«Vuelve a pedir»** con enlace «Ver historial».
6. **«Comercios destacados»** con enlace «Ver todos».
7. **«Ofertas del día»** con enlace «Ver todas».
8. **Navegación inferior:** Inicio, Explorar, Pedidos, Buscar, Carrito.

Reglas de esta pantalla:

- No cambiar textos principales, nombres de secciones, ubicación de elementos,
  estructura, navegación inferior, estilo general ni el peso visual de cada bloque
  sin autorización expresa de Daniel.
- Solo se ajustan detalles técnicos: responsividad, accesibilidad, estados (carga,
  vacío y error), nombres largos, calidad de imágenes y datos dinámicos reales.
- Ante una limitación técnica no se decide el diseño en solitario: explicar qué no se
  puede replicar, por qué y proponer la alternativa mínima **antes** de implementar.
- Tono genérico: la pantalla debe sentirse utilizable en cualquier ciudad, no centrada
  en una sola.
- Al cerrar: captura de la implementación comparada lado a lado con la referencia,
  lista de diferencias y verificaciones ejecutadas. Compilar o pasar tests no sustituye
  la aprobación visual.

Capturas de validación de la implementación:
[implementación](referencias/implementacion-inicio-2026-11-12.png) ·
[comparación lado a lado](referencias/comparacion-inicio-2026-11-12.png).

### Pedidos de Velzia GO — aprobación visual vigente

El 12 de noviembre de 2026 Daniel aprobó la referencia visual de **Pedidos**. La
captura adjunta es la fuente de verdad de la composición; en el estado vacío
**prevalece la corrección de copy del propietario** sobre el texto de la imagen.

Composición que se conserva, en orden:

1. **Encabezado** compartido con Inicio: V, ubicación real, campana (visual) y carrito.
2. **Título** «Pedidos» y descripción «Consulta el estado de tus pedidos y tu historial.».
3. **Pestañas** «En curso (n)» y «Historial».
4. **Pedido activo**: comercio, número de pedido, estado, progreso y acceso «Ver pedido».
5. **«Historial reciente»** con enlace «Ver todo» y filas con estado, importe y «Volver a pedir».
6. **Estado sin pedidos** con el copy corregido.
7. **Navegación inferior** compartida con Inicio y Explorar.

Corrección oficial de copy del estado vacío (sustituye al texto de la captura):

- Título: **Aún no tienes pedidos**
- Descripción: **Descubre comercios y productos cerca de ti.**
- Botón: **Explorar ahora**

No usar «Explora restaurantes y supermercados»: Velzia GO es un marketplace
multicategoría y el copy no debe limitar conceptualmente el producto.

Datos disponibles hoy: número, comercio, fecha, estado e ítems del pedido. El flujo
real de estados es pendiente, confirmado, entregado y cancelado; el módulo de entrega
(ETA, «En camino», mapa) y el importe en la respuesta de pedidos todavía no existen.
Cualquier ampliación del backend requiere aprobación previa del propietario.

Capturas de validación de la implementación:
[pedidos con actividad](referencias/implementacion-pedidos-2026-11-12.png) ·
[estado sin pedidos](referencias/implementacion-pedidos-vacio-2026-11-12.png) ·
[comparación lado a lado](referencias/comparacion-pedidos-2026-11-12.png).

### Buscar de Velzia GO — aprobación visual vigente

El 12 de noviembre de 2026 Daniel aprobó la referencia visual de **Buscar**. La
captura es la fuente de verdad de la composición; la pantalla se implementa con
fidelidad y sin reinterpretar.

Composición que se conserva, en orden:

1. **Encabezado** compartido: V, ubicación real, campana (visual) y carrito.
2. **Título** «Buscar» y descripción «Encuentra comercios, productos y más cerca de ti.».
3. **Buscador** con foco/contorno naranja y acción de limpiar.
4. **Búsquedas recientes** con chips y enlace «Ver todo».
5. **«Explorar por categoría»**: fila genérica que admite categorías futuras y un
   acceso «Más categorías».
6. **Resultados para la consulta** con recuento total y pestañas «Comercios» / «Productos».
7. **Tarjetas de comercio** con imagen, nombre, tipos, calificación, tiempo y estado
   abierto/cerrado; **tarjetas de producto**.
8. **«Productos destacados»** con «Ver más».
9. **Navegación inferior** con Buscar activo.

La estructura es multicategoría: las categorías y los tipos de comercio salen de los
datos reales, no de una lista fija de restaurantes y supermercados.

Datos disponibles hoy: búsqueda de comercios y productos (nombre, precio, comercio),
categorías reales y estado abierto/cerrado. No existen todavía el cálculo de tiempo de
entrega por comercio, la imagen del producto en el resultado de búsqueda ni una fuente
de «productos destacados»; cualquier ampliación del backend requiere aprobación previa
del propietario y se documenta como limitación mientras tanto.

Capturas de validación de la implementación:
[inicio de búsqueda](referencias/implementacion-buscar-inicio-2026-11-12.png) ·
[resultados](referencias/implementacion-buscar-2026-11-12.png) ·
[sin resultados](referencias/implementacion-buscar-sin-resultados-2026-11-12.png) ·
[productos](referencias/implementacion-buscar-productos-2026-11-12.png) ·
[comparación lado a lado](referencias/comparacion-buscar-2026-11-12.png).

Estados definidos: **sin consulta** (recientes si existen + categorías + destacados en
cuadrícula), **con resultados** (recientes + categorías + pestañas Comercios/Productos +
destacados en carrusel, como la captura) y **sin resultados** (aviso explícito + el mismo
contenido de descubrimiento con destacados en cuadrícula). La cuadrícula usa la tarjeta
de producto ya existente; no se añaden datos ni se inventan resultados.

### Carrito de Velzia GO — aprobación visual vigente

El 12 de noviembre de 2026 Daniel aprobó la referencia visual de **Carrito**. La captura
es la fuente de verdad de la composición; se implementa con fidelidad y sin reinterpretar.

Composición que se conserva, en orden:

1. **Encabezado** compartido: V, ubicación real, campana y carrito con contador.
2. **Título** «Carrito» y subtítulo «Revisa tu pedido y finaliza la compra.».
3. **Bloque del comercio**: imagen, nombre, categorías reales, calificación, tiempo
   estimado y «Ver tienda».
4. **Lista de productos** con imagen, nombre, descripción, precio, control de cantidad y
   menú contextual (visual, sin acciones implementadas).
5. **«Agregar más productos»** hacia la ficha del comercio.
6. **Cupón**, **dirección de entrega** y **aviso de domicilio gratis**.
7. **Resumen del pedido**: subtotal, domicilio (tachado y «Gratis» cuando aplica) y total.
8. **Método de pago** (informativo).
9. **CTA «Continuar con el pedido»**.
10. **Navegación inferior** con Carrito activo.

Datos reales: cotización del carrito con la dirección guardada (subtotal, domicilio, ETA y
total) y domicilio gratis desde el umbral vigente ($40.000). No existen todavía cupones ni
selección de método de pago: sus filas son informativas y muestran un aviso al tocarlas.
La calificación se muestra como «Nuevo» cuando el comercio no tiene reseñas verificadas y
el tiempo de entrega es la estimación única del cotizador (no un rango). El menú de tres
puntos es visual. El carrito vive durante la sesión del dispositivo.

Capturas de validación de la implementación:
[implementación](referencias/implementacion-carrito-2026-11-12.png) ·
[comparación lado a lado](referencias/comparacion-carrito-2026-11-12.png).

### Explorar de Velzia GO — aprobación visual vigente

El 12 de noviembre de 2026, Daniel aprobó oficialmente la versión premium
multicategoría de **Explorar**. La [captura oficial aprobada](referencias/explorar-premium-aprobada-2026-11-12.png)
es la referencia vigente de esta pantalla y prevalece sobre la captura de Explorar
del 4 de noviembre. La serie anterior queda como antecedente.

- Conservar la composición y la jerarquía de la captura, incluida la cabecera con
  dirección y búsqueda, los círculos de **Todo**, **Restaurantes** y **Supermercados**,
  el carrusel **Ideas para pedir**, los comercios en círculos, la cuadrícula de dos
  columnas **Más para explorar** y la navegación inferior.
- Mantener fondo claro, acento naranja, V dorada, Plus Jakarta Sans y el tratamiento
  fotográfico de la maqueta. Combinar platos preparados y productos de supermercado
  en el descubrimiento, y representar ambos tipos de comercio. Las fotos, nombres
  y precios de la captura son ilustrativos. Mostrar categorías adicionales solo
  cuando su fase esté habilitada.
- Implementar en React Native y Expo. Los ajustes permitidos son de responsividad,
  accesibilidad y comportamiento dentro del diseño y alcance aprobados. Cualquier
  rediseño requiere autorización expresa de Daniel.
- Antes de dar por validada la implementación, comparar capturas del Pixel con la
  referencia oficial y documentar cualquier diferencia relevante y su motivo.
- Usar esta pantalla como referencia del nivel de calidad visual de Velzia GO.
  Las demás pantallas pueden tener composiciones propias según su propósito.

Capturas de validación de la implementación:
[implementación](referencias/implementacion-explorar-2026-11-12.png) ·
[comparación lado a lado](referencias/comparacion-explorar-2026-11-12.png).

## Evidencia de validación web — Expo + Playwright (17 de noviembre de 2026)

El 17 de noviembre de 2026 Daniel pidió validar Velzia GO **con Expo web en localhost
y Playwright** en lugar de en el teléfono. La validación nativa de Android quedó
pendiente por un bloqueo de entorno (MAX_PATH de Windows en ninja/CMake al compilar
`react-native-worklets`), no por código.

Estas capturas son **evidencia web** (viewport 448×997 dp, la misma anchura de las
referencias del Pixel) y **no sustituyen ni modifican** las referencias aprobadas del
12–13 de noviembre: prueban que los estados implementados se comportan como lo
documentado. No son aprobación visual de Android.

| Captura | Pantalla / estado verificado |
|---|---|
| [go-web-01-inicio.png](referencias/go-web-01-inicio.png) | Inicio con datos reales del seed; gate en estado **pass** |
| [go-web-02-explorar.png](referencias/go-web-02-explorar.png) | Explorar: chips Todo/Restaurantes/Supermercados, Ideas para pedir, Comercios |
| [go-web-03-buscar-sin-consulta.png](referencias/go-web-03-buscar-sin-consulta.png) | Buscar sin consulta: buscador, categorías y destacados |
| [go-web-04-buscar-con-resultados.png](referencias/go-web-04-buscar-con-resultados.png) | Buscar con resultados: recuento, pestañas Comercios/Productos |
| [go-web-05-buscar-sin-resultados.png](referencias/go-web-05-buscar-sin-resultados.png) | Buscar sin resultados: aviso con la consulta y «Editar búsqueda» |
| [go-web-06-buscar-cargando.png](referencias/go-web-06-buscar-cargando.png) | Buscar cargando: «Buscando…» con spinner, sin anunciar cero |
| [go-web-07-carrito-sin-sesion.png](referencias/go-web-07-carrito-sin-sesion.png) | Carrito sin sesión: puerta de acceso de Clerk (estado documentado) |
| [go-web-08-pedidos-sin-sesion.png](referencias/go-web-08-pedidos-sin-sesion.png) | Pedidos sin sesión: puerta de acceso de Clerk (estado documentado) |
| [go-web-09-perfil.png](referencias/go-web-09-perfil.png) | Perfil |
| [go-web-10-gate-bloqueado.png](referencias/go-web-10-gate-bloqueado.png) | Gate de versión **bloqueado** en Clientes («Actualiza para seguir») |
| [go-web-11-comercios-pass.png](referencias/go-web-11-comercios-pass.png) | Comercios (Velzia Hub): gate en estado **pass**, petición `app-version` 200 |
| [go-web-12-comercios-gate-bloqueado.png](referencias/go-web-12-comercios-gate-bloqueado.png) | Comercios: gate **bloqueado** con enlace de tienda y «Reintentar» |

Verificación de la actualización forzada amable (VLZ-53): el gate se probó contra un
segundo Flask con `MOBILE_*_MIN_VERSION=2.0.0` y `MOBILE_*_STORE_URL`; «Reintentar»
reconsulta y mantiene el bloqueo, y al retirar la condición la app vuelve a pasar sin
recargar. Cero errores de consola y cero peticiones fallidas en toda la sesión.

**Defecto encontrado y corregido durante la validación:** `expo-secure-store` no tiene
implementación web (`ExpoSecureStore.web.ts` exporta `{}`), así que en web
`readAccessToken` rechazaba y **toda** llamada a la API de Comercios/Repartidores
moría antes del `fetch` — el gate caía en el «falla abierto» en silencio y jamás
consultaba `app-version`. `@velzia/auth` ahora degrada a no-op en web (leer → `null`;
escribir/borrar → sin efecto, sin persistir tokens en `localStorage`); en Android/iOS
no cambia nada. En Clientes no aparecía porque su proveedor de token sale del cache
de Clerk.

## Decisiones y cuestiones para conversar

- Daniel confirmó que se podrá pedir ayuda **sin esperar cuatro horas** y aprobó que cada caso quede registrado para seguimiento. La condición de un solo uso, los canales y el procedimiento de atención aún requieren definición; el registro no está implementado y no se ha implementado ningún servicio de emergencia. La anonimización y la restricción de contacto con repartidor también necesitan definir; el HTML contiene contenido no necesariamente visible en la captura.
- Daniel eligió Mercado Pago para el flujo de pago. Los medios concretos habilitados se deben verificar con el proveedor; no se aprobó dar por válidos comprobantes o pagos manuales mostrados en la imagen. No usar datos ficticios. El saldo Velzia mencionado en soporte no implica aprobación de cartera.
- Daniel quiere **puntos, niveles y premios en la primera versión** y aprobó: por cada $1.000 en productos de pedidos entregados, **1 punto**; **100 puntos se canjean por $1.000 de descuento** en una compra futura. Velzia financia el descuento, sin cargarlo al comercio ni al repartidor. Las cifras de las capturas y las demás condiciones específicas, incluidos redondeo, tratamiento de descuentos, devoluciones, rachas, niveles y vigencia, siguen por definir; validar sostenibilidad y liquidación. No está implementado.
- Daniel decidió domicilio gratis **desde $40.000 en productos**, inclusive: el cliente paga $0 de domicilio y Velzia cubre el 100% del pago ofrecido al repartidor. Por debajo de $40.000, el cliente paga el domicilio completo; no hay cobro adicional obligatorio al comercio. El repartidor recibe el monto ofrecido sin descuentos. Por debajo del umbral, Daniel aprobó en zona de promesa $5.000 hasta 2 km más $700 por kilómetro adicional iniciado, y en cobertura extendida $6.500 hasta 2 km más $900 por kilómetro adicional iniciado; distancia por ruta desde comercio a dirección confirmada, mostrando domicilio y total antes de confirmar/pagar. Cambio de dirección previo a confirmar recalcula; al realizar el pedido se guardan distancia estimada y tarifa aplicada, y la cotización confirmada no aumenta por la salida del repartidor. El mapa, integración, promociones, liquidación y sostenibilidad siguen pendientes; ver `TARIFAS-V1.md`. Daniel confirmó el 12% para comida/tiendas al comenzar y descartó el 15%; el 10% documentado para supermercado no cambia automáticamente.
- Las capturas muestran tarifas de ejemplo y garantías, tiempos, identidad verificada, saldos o reembolsos como hechos; no son datos ni capacidades reales. La gratuidad desde $40.000 es una decisión de producto, no una capacidad ya implementada.
- Aparece un botón fijo «Confirmar pedido» en seguimiento, soporte y entrega ya completada; Daniel aprobó retirarlo de estados posteriores a la confirmación. En la captura de calificación solo se reseña al comercio; aprobó añadir la calificación separada del repartidor, privada y sin afectar su pago. Ajustes aún pendientes de implementar.

## Cómo leerlo

Cada código identifica una **pantalla o estado de diseño**, no una URL ni una promesa
de que ya exista. Las flechas describen recorridos esperados; atrás siempre vuelve al
paso anterior sin confirmar una acción. No todo se construye en Fase 1: pedidos
pagados, entrega y reputación se muestran aquí como partes futuras del recorrido.

- **C**: cliente. **M**: comercio. **R**: repartidor. **O**: operador.
- **$** significa qué dinero corresponde mostrar en esa pantalla. «Ninguno» no oculta
  dinero propio que sea relevante para una decisión: significa que el paso no lo usa.
- El operador solo accede a la información necesaria para su función autorizada. Los
  comercios y repartidores nunca acceden al dinero o la calificación privada ajenos.
- El mapa **no decide** cómo se implementarán cancelaciones, reintentos, validaciones
  de identidad o conciliación; se muestran estados y pendientes sin prometer automatismos.

## Estados que acompañan a cada pantalla

| Situación | Comportamiento de diseño |
|---|---|
| Cargando | Indicar que se está consultando; conservar el contexto y evitar que un segundo toque duplique una acción. |
| Vacío | Explicar qué falta y ofrecer un paso útil: explorar, agregar, actualizar o volver. |
| Error | Explicar en lenguaje sencillo; permitir reintentar o volver sin afirmar que se guardó o cobró algo. Si el resultado de una operación es incierto, consultar su estado antes de repetirla. |
| Sin conexión | Mostrar que no hay conexión; no presentar datos viejos como confirmados ni inventar estados. Mantener lo que sea seguro en pantalla y ofrecer reintentar. |
| Pendiente o revisión | Explicar qué está pendiente y cómo consultar el resultado; no prometer un plazo de aprobación sin definirlo. |
| Permiso o acceso no disponible | Explicar para qué sirve y dar una salida apropiada; el detalle se valida en el prototipo y en cada integración. |

## Cliente — descubrir, comprar y recibir

| ID | Pantalla / estado | Siguiente o salida | $ que ve el cliente |
|---|---|---|---|
| C01 | Bienvenida y acceso | C02 o C03; volver a bienvenida | Ninguno |
| C02 | Registro / ingreso | C03; error de acceso → reintentar o C01 | Ninguno |
| C03 | Inicio y categorías | C04, C05, C08 o C12 | Precios públicos si se muestran |
| C04 | Búsqueda, filtros y orden | C05; sin resultados → cambiar filtros o C03 | Precios públicos y, cuando se conozca, total/ETA |
| C05 | Tienda, menú y reseñas públicas | C06, C07, C08 o C04/C03 | Precio de productos y costo/ETA mostrables |
| C06 | Detalle de producto y opciones | Agregar → C07; cancelar → C05 | Precio del producto y opciones |
| C07 | Carrito de **una tienda** | C08 o C09; cambiar de tienda pide confirmar vaciar; volver a C05 | Productos, domicilio cuando esté cotizado y total conocido |
| C08 | Dirección y pin ajustable | Confirmar → C07/C09; sin dirección → agregar; fuera de zona → cotización extendida, no bloqueo por geografía | Cotización y ETA cuando existan |
| C09 | Resumen y confirmación | Pago futuro → C10; cambiar dirección → C08; volver → C07 | Productos, domicilio, cargos aplicables y total **antes de pagar** |
| C10 | Pago / resultado pendiente o confirmado | Confirmado → C11; pendiente/incierto → consultar estado; fallo → C09 sin afirmar cobro | Solo su total y estado propio |
| C11 | Seguimiento del pedido | C13, C14 tras entrega, C12; atención/retorno/reembolso según estado confirmado | Solo total propio y datos de su pedido |
| C12 | Mis pedidos y detalle | C11 o C03 | Totales e historial propios |
| C13 | Ayuda contextual | Consultar/registrar caso → C11; repetir toque no crea otro caso | Solo información relevante de su caso |
| C14 | Calificar tienda y repartidor por separado | Enviar una o ambas → C11; omitir → C11; solo compra verificada y dentro de 7 días | Ninguno |

**Recorrido:** C01 → C02 → C03 → C04 → C05 → C06 → C07 → C08 → C09 → C10 → C11
→ C14. C10–C14 pertenecen a capacidades posteriores al primer recorrido simulado.
La tienda recibe sus reseñas públicas; la calificación del repartidor es privada.
No se diseñan reseñas como si ya existiera el mecanismo de verificación.

## Comercio — entrar, vender y atender

| ID | Pantalla / estado | Siguiente o salida | $ que ve el comercio |
|---|---|---|---|
| M01 | Acceso y elección de canal | M02 o M05; marketplace sin suscripción obligatoria | Ninguno |
| M02 | Datos de negocio, dirección y categorías | M03; guardar/volver según capacidad verificada | Ninguno |
| M03 | Documentos, selfie y validación digital | M04; observado → ver motivo y corregir; error → reintentar seguro | Ninguno |
| M04 | Documento, aceptación electrónica y constancia | Aceptar con OTP → estado pendiente/revisión → M05 cuando corresponda; volver → M03 | Condiciones propias de su acuerdo |
| M05 | Panel y estado de activación | M06, M08, M09, M10 o M11; pendiente/observado muestra motivo | Resumen propio si existe |
| M06 | Pedidos: nuevos, preparando y listos | M07; lista vacía → M05 | Total y desglose de sus pedidos |
| M07 | Detalle y acciones del pedido | Aceptar/rechazar/preparar/listo según estado → M06; error incierto → consultar estado | Productos, comisión y cargos propios aplicables; sin cargo adicional obligatorio de domicilio |
| M08 | Catálogo y horarios | Guardar → M05; error → conservar contexto | Precios propios de productos |
| M09 | Conexión de Mercado Pago | Conectar/consultar estado → M05; desconexión explica efecto en cobros nuevos | Estado y condiciones propias; sin fondos de otros |
| M10 | Reseñas públicas de su tienda | Responder o pedir moderación con motivo → M10; volver → M05 | Ninguno; **nunca** nota privada del repartidor |
| M11 | Ventas y desglose propio | Detalle → M07; volver → M05 | Sus ventas, tarifa MP y comisión en líneas visibles; sin cargo adicional obligatorio de domicilio |

**Recorrido:** M01 → M02 → M03 → M04 → M05 → M08/M09 → M06 → M07; M10 y M11
son caminos desde el panel. La verificación documental y los cobros requieren
integraciones y políticas posteriores; el mapa no afirma que ya estén implementados.
La suscripción web es opcional y no compra posición en el marketplace.

## Repartidor — activarse, recibir oferta y entregar

| ID | Pantalla / estado | Siguiente o salida | $ que ve el repartidor |
|---|---|---|---|
| R01 | Acceso / registro | R02; volver | Ninguno |
| R02 | Identidad, documentos, selfie, vehículo y cuenta propia | R03; observado → motivo/corrección; pendiente → consultar | Ninguno |
| R03 | Acuerdo, aceptación electrónica y constancia | Aceptar con OTP → revisión → R04 cuando corresponda; volver → R02 | Condiciones propias de su acuerdo |
| R04 | Disponibilidad y estado de cuenta | Activarse/desactivarse voluntariamente; R05, R09, R10 | Resumen propio si existe |
| R05 | Oferta vigente | Aceptar → R06 si servidor confirma; rechazar/vencer → R04, sin castigo por rechazo | **Pago ofrecido**, distancia/tiempo y bonos propios aplicables; nunca comisión del comercio |
| R06 | Recogida y confirmación del comercio | Confirmada → R07; incidencia → R11; volver a oferta/estado | Pago propio congelado al asignar |
| R07 | Navegación a entrega activa | Guía interna de Google Navigation SDK, voz y recálculo sin salir de Velzia → R07; llegada → R08; incidencia → R11 | Pago propio y datos necesarios de entrega |
| R08 | Entrega con PIN/foto y estado | Confirmada por servidor → R09/R04; no-show/retorno → R11 | Pago propio; lo ofrecido es lo pagado |
| R09 | Ganancias y detalle | Detalle → R04; vacío → R04 | **Solo** pagos, propinas y bonos propios; nunca porcentaje de comisión |
| R10 | Nivel, misiones y calificación privada | Detalle → R04 | Bonos propios si corresponden; promedio/etiquetas privados |
| R11 | Ayuda / incidencia de entrega | Registrar/consultar → R06/R07/R08 según estado; no-show sigue protocolo validado | Solo información propia necesaria |

**Recorrido:** R01 → R02 → R03 → R04 → R05 → R06 → R07 → R08 → R09. La entrega
exige confirmación de recogida, ubicación solo durante entrega activa y evidencia de
entrega; los detalles de fallos de GPS/PIN se diseñan y verifican antes de programar.
La nota del repartidor nunca afecta su pago.

## Operador — revisar, ayudar y supervisar

| ID | Pantalla / estado | Siguiente o salida | $ visible |
|---|---|---|---|
| O01 | Acceso autorizado | O02; acceso rechazado → O01 | Ninguno |
| O02 | Resumen operativo | O03, O05, O06; sin datos → explicar y volver | Indicadores internos solo según permiso |
| O03 | Solicitudes de comercio/repartidor | O04; vacío → O02 | Ninguno salvo requisito justificado |
| O04 | Revisión de solicitud y evidencia | Aprobar/rechazar/observar con motivo → O03; resultado incierto → consultar | Solo lo necesario y autorizado; sin exponer secretos |
| O05 | Reclamos y evidencia | Caso → registrar decisión y volver a O05/O02 | Datos financieros necesarios para el caso, con permiso |
| O06 | Tablero del piloto | Detalle autorizado → O05/O02 | Indicadores internos agregados y acceso por rol |

**Recorrido:** O01 → O02 → O03 → O04 → O03; o bien O02 → O05/O06 → O02. El
rol de operador, los permisos, la auditoría y el tratamiento de datos sensibles aún
deben diseñarse e implementarse; una etiqueta de rol por sí sola no da acceso.

## Revisión de salidas y pasos siguientes

- Cada superficie tiene entrada, camino principal, regreso y salida de error/pendiente.
  Los estados comunes también aplican a las tablas anteriores.
- Los flujos de pago y entrega son el mapa del producto completo, **no evidencia de
  que ya existan en la Fase 1**. La Fase 1 apunta a compra simulada y panel de tienda.
- Pendientes de prototipo: mostrar visualmente los estados, contenido completo, foco y
  accesibilidad; confirmar retornos desde proveedores; detallar cambios de estado,
  políticas de cancelación/reembolso, excepciones de verificación y conexión deficiente.
- Siguiente paso D.2: convertir este mapa en una maqueta navegable con identidad Velzia
  y datos de demostración, sin atarla a una sola ciudad. La aprobación visual se da
  pantalla por pantalla contra su captura oficial; la serie del 4–5 de noviembre ya no
  es referencia. El resto de recorridos sigue pendiente.
