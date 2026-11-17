# Estudio visual premium · Velzia Marketplace

**Fecha** 12 de noviembre de 2026. **Estado** propuesta para revisión visual.

**Decisión posterior.** Daniel aprobó oficialmente la versión premium multicategoría
de Explorar el 12 de noviembre de 2026. Para implementar esa pantalla, consultar la
[decisión vigente](MAPA-PANTALLAS.md#explorar-de-velzia-go--aprobación-visual-vigente)
y la [captura oficial](referencias/explorar-premium-aprobada-2026-11-12.png).
Las medidas de este estudio siguen siendo referencias de investigación.

El estudio cubre cinco pantallas identificadas. **Observado** describe lo visible en las capturas. Las medidas con «≈» son estimaciones en píxeles de imagen o proporciones del encuadre. La escala de pantalla, la densidad del dispositivo y las fuentes exactas de terceros quedan sin verificar. **Propuesta** indica decisiones para una futura revisión, pendientes de aprobación.

## Referencias y análisis

### 1. 6amMart · Inicio del administrador web

**Evidencia** demo pública 4.2.1, captura de 1278 × 719 del estudio funcional. La publicación oficial de v4.0 muestra la misma organización general con áreas superiores, carril lateral y panel contextual.

![Captura complementaria del tablero web de 6amMart publicada por el fabricante](https://6ammart.app/wp-content/uploads/2023/07/1-6ammart-admin-panel-module-wise-dashboard.webp)

La imagen insertada es una referencia complementaria del fabricante. Las estimaciones corresponden a la captura de la demo 4.2.1.

[Publicación de 6amTech](https://6ammart.app/blog/6ammart-v4-0/) · [Demo del administrador](https://6ammart-admin.6amtech.com/login/admin)

- **Composición.** Cabecera transversal, carril de iconos y panel lateral de navegación. En el área principal, título y zona en una fila, tarjetas de métricas y una segunda fila de estados operativos. Los filtros de periodo se agrupan fuera de las tarjetas.
- **Proporciones.** La navegación lateral ocupa aproximadamente una cuarta parte del ancho. Cuatro tarjetas comparten el resto del ancho útil con separaciones similares. El encabezado tiene más espacio vertical que una fila de estados.
- **Componentes y tipografía.** Selector de zona, controles de periodo y tarjetas enlazadas. En la captura, título ≈22 px, cifras ≈26–30 px, etiquetas ≈13–15 px. Los números pesan más que la etiqueta y el título de página establece el contexto.
- **Tratamiento visual.** Fondo gris claro, superficies blancas, iconos de color y cifras con distintos acentos. La foto tiene un papel marginal. La captura incluía una capa de bienvenida que altera el contraste visible del fondo.
- **Lectura para Control.** La separación entre navegación, contexto y área de trabajo es útil en escritorio. El carril de iconos y el panel contextual juntos consumen demasiado ancho para una vista compacta de Velzia.

### 2. 6amMart · Inicio del comerciante web

**Evidencia** captura de 1278 × 719 del panel del restaurante en la demo pública 4.2.1. La captura en vivo se mostró durante el estudio funcional. La página oficial aporta una imagen complementaria de la lista de pedidos, que corresponde a otra vista.

[Demo de comerciantes](https://6ammart-admin.6amtech.com/login/vendor) · [Captura oficial complementaria de la lista de pedidos](https://6ammart.app/wp-content/uploads/2023/07/3-6ammart-vendor-panel-order-management.webp)

- **Composición.** La cabecera identifica el negocio. Debajo, carril lateral de ≈64 px y panel contextual de ≈248 px. En el lienzo principal se enfrentan el título y un banner promocional. El bloque operativo dispone cuatro tarjetas altas y cuatro tarjetas bajas.
- **Proporciones.** El bloque operativo deja ≈32 px desde el panel lateral. Tarjetas principales de ≈200 × 135 px, separadas por ≈16 px. La segunda fila mide alrededor de la mitad de la altura de la primera.
- **Componentes y tipografía.** Navegación por icono y etiqueta activa, selector de estadísticas, tarjetas de estado y gráficos. Título ≈22 px en negrita, contador ≈24 px con peso fuerte, etiquetas de tarjeta ≈13–15 px.
- **Tratamiento visual.** Fondo gris claro, tarjetas blancas y tintes pastel para estados, con iconos ilustrados. El banner azul es el elemento más saturado y compite con los pedidos. La composición no depende de fotografías.
- **Lectura para Hub móvil.** Conservar el orden «negocio → trabajo pendiente» y traducir los estados a un selector compacto con una lista vertical. Una tarjeta alta por cada estado desplazaría el primer pedido fuera del área visible.

### 3. iFood · Exploración de restaurantes en móvil

![Captura promocional de iFood archivada en el estudio de Velzia](referencias/visual-2026-11-04/ifood-3.png)

- **Composición.** Pestañas horizontales, filtros pequeños, fila de categorías con imagen, zona promocional, fila de círculos de comercios y navegación inferior. La imagen archivada es promocional y parte de la gráfica sobrepasa el marco del teléfono.
- **Proporciones.** Dentro del marco visible, cada categoría ocupa ≈20–23% del ancho; los círculos de comercios tienen un diámetro ≈19% del ancho del teléfono. Filtros y categorías quedan separados por una pausa corta antes de la pieza promocional.
- **Componentes y tipografía.** Pestaña activa subrayada, filtros en pastillas, nombres debajo de las imágenes y encabezados de sección con más peso. En el montaje, las pestañas y los encabezados rondan ≈17–19 px de imagen, frente a ≈11–14 px en filtros y categorías.
- **Tratamiento visual.** Fondo claro, imágenes recortadas sobre bloques de color, iconos oscuros con etiquetas y acento rojo en selección. Los círculos se ven como formas de color en esta imagen; el contenido de sus logos y su interacción no se pueden verificar.
- **Lectura para GO.** Una fila horizontal funciona cuando los elementos se reconocen rápido y queda una pista de que hay más contenido. Este patrón respalda los círculos ya aprobados para Explorar.

### 4. Uber Eats · Ficha de comercio en web

![Ficha web de un comercio en Uber Eats, archivada por Velzia](referencias/visual-2026-11-04/ubereats-store.png)

- **Composición.** Barra superior con búsqueda y carrito. Columna izquierda con identidad, metadatos y navegación del menú. Columna derecha con foto de portada, búsqueda dentro del comercio, modalidad de entrega y productos destacados.
- **Proporciones.** En la captura de 1051 px de ancho, márgenes laterales ≈40–48 px, menú ≈276 px y contenido principal ≈665 px. Portada ≈665 × 210 px. Fotos de destacados ≈148 × 188 px, separadas por ≈24 px.
- **Componentes y tipografía.** Navegación de categorías con fila activa, selector de modalidad y flechas de carrusel con estado deshabilitado visible. Nombre del comercio ≈30–32 px y encabezado de sección ≈23–24 px, ambos fuertes. Metadatos ≈13–14 px.
- **Tratamiento visual.** Blanco, superficies grises de bajo contraste decorativo e iconos oscuros. La fotografía de portada domina y las fotos de producto tienen encuadres consistentes. El verde aparece en distintivos puntuales.
- **Lectura para GO.** En móvil, la identidad y la navegación de menú requieren un orden vertical o un control horizontal compacto. La idea aprovechable es reservar protagonismo para la foto y mantener la información secundaria alineada.

### 5. Velzia GO · Explorar, base visual aprobada

![Captura de referencia aprobada de Explorar](referencias/disenos-nuevos-2026-11-04/explorar/captura-original.png)

- **Composición observada en la base.** Dirección y acciones arriba, búsqueda, filtros, categorías, destacados y bloques de comercios. Barra inferior al cierre. Las decisiones posteriores para Explorar fijaron círculos, carrusel de ideas, comercios y cuadrícula de dos columnas.
- **Proporciones de la captura original.** Margen lateral ≈20 px sobre un ancho de 487 px. Tarjetas de categoría ≈141 px de ancho y separaciones ≈13 px. Las fotos de comercio ocupan casi todo el ancho de su tarjeta y su relación se acerca a 4:3.
- **Componentes y tipografía.** Encabezados fuertes, nombres de comercios en un segundo nivel y datos de envío en texto secundario. Encabezados visibles ≈28–32 px de imagen, nombres ≈21–24 px y metadatos ≈14–17 px. El sistema de GO especifica **Plus Jakarta Sans**.
- **Tratamiento visual.** Lienzo claro, tarjetas blancas, fotografías de producto y comercio, iconos sobrios y naranja para acciones. Los nombres, tarifas y etiquetas de la imagen son material de referencia.

[Decisiones y alcance de las referencias de GO](MAPA-PANTALLAS.md) · [Sistema visual claro de GO](DESIGN-MD-STITCH.md)

## Propuesta para aprobación

La identidad general documenta Warm-Dark y la V dorada. Para GO, la serie aprobada establece el fondo claro, el acento naranja y Plus Jakarta Sans. La aplicación de identidad en Hub y Control se revisa contra sus propias referencias. Cada propuesta conserva la composición aprobada de su superficie.

| Superficie | Propuesta visual para revisar | Referencia |
|---|---|---|
| **GO · Explorar** | Mantener el orden aprobado. Usar un margen lateral común de **16 dp**, separación de **12 dp** entre tarjetas y **24 dp** entre secciones como punto de partida. Círculos de **56–64 dp**, carrusel con un borde de la siguiente tarjeta visible y dos columnas de igual ancho. Foto **4:3**, nombre de hasta dos líneas y precio alineado en un lugar constante. Mostrar iniciales cuando falte la imagen de un comercio. | Círculos de iFood, encuadres de Uber Eats y referencia de Explorar de Velzia. |
| **Hub · Resumen de pedidos** | Dar prioridad a «Pedidos que requieren acción». Probar encabezado de **22–24 dp**, selector compacto de estados y filas verticales con número, hora y estado textual. Alinear cantidades y reservar la fotografía para Catálogo. | Jerarquía del panel de comerciantes de 6amMart y pantallas M05–M07 de Velzia. |
| **Control · Resumen operativo** | Mantener visible el contexto de operación y dar más superficie al área de trabajo. Probar un encabezado de **24–28 px**, grupos separados por **24 px** y una tabla con filas de **44–52 px**. Usar texto para estados y acento solo para selección, alerta o acción principal. | Panel web del administrador de 6amMart y alcance O02–O04 de Velzia. |

Los tamaños anteriores son **propuestas**, no mediciones de las interfaces de Velzia ni cambios aprobados. Para cada composición se revisarán el estado normal, la carga, el vacío, el error y los nombres largos. En móvil se evaluará qué aparece antes del primer desplazamiento. En web, si la tabla conserva una lectura clara con la navegación abierta.

**Orden sugerido de revisión.** Primero, una lámina de Explorar en el Pixel con la composición vigente y una muestra de consistencia de fotos, tarjetas y textos. Después, una lámina de Hub y otra de Control en sus respectivos tamaños. La aprobación se registra por pantalla antes de programar.

[Reglas de identidad y UX](DISENO-UX.md) · [Arquitectura y superficies](ARQUITECTURA-MOVIL.md) · [Estudio visual previo y procedencia de capturas](ANALISIS-VISUAL-REFERENCIAS.md)
