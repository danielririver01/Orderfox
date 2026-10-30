# Velzia · propuesta de inicio del marketplace

**Maqueta navegable para revisión; no aprobada y separada del producto.** El inicio adapta el HTML y la captura de Stitch compartidos por Daniel: paleta naranja, tipografía Plus Jakarta Sans con titulares de estilo serif como en la imagen, categorías con iconos y tarjetas de comercios amplias. Conserva las decisiones anteriores: sin marca fija ni saludo, buscador solo al pulsar Buscar, cuatro categorías y menú para el resto. La imagen de referencia muestra toda la página larga; la maqueta se desplaza dentro de la ventana para ver los módulos siguientes. Se omiten las promesas, precios, suscripción y ubicaciones del ejemplo de Stitch que no corresponden al proyecto. No modifica la aplicación ni implementa pagos o pedidos.

## Cómo verla

Desde la raíz del repositorio, servir la carpeta que contiene ambas propuestas:

```sh
python3 -m http.server 4173 --bind 0.0.0.0 --directory docs/05-MARKETPLACE
```

Abrir `/prototipo-claro/` en ese servidor. Se necesita también la carpeta hermana `prototipo/`, de donde esta versión reutiliza las fotografías generadas, el catálogo ficticio, la fuente de símbolos y estilos base. La fuente Plus Jakarta Sans se sirve localmente; su licencia SIL OFL está en `assets/PLUS-JAKARTA-LICENSE.txt`. En Arena, la vista previa puede redirigir la raíz directamente a la maqueta.

## Qué permite revisar

- Apertura simulada con la V y el nombre; luego la marca desaparece para dar paso al inicio. La maqueta es web: no crea un APK ni instala un ícono en el teléfono.
- Inicio sin saludo ni marca permanente, con dirección de ejemplo, cuatro categorías visibles, carruseles comerciales ficticios y comercios. **Ver más** abre un menú lateral con las siete categorías de ejemplo; la lista real está por definir. La fila horizontal de comercios y la lista completa tienen orden fijo de muestra, no un ranking ni posiciones vendidas.
- La búsqueda se abre desde la pestaña **Buscar**. La maqueta conserva hasta cinco búsquedas recientes durante la visita y sube las categorías que coinciden con lo buscado; el orden inicial completa los puestos restantes. También ofrece esas categorías y las búsquedas recientes como sugerencias. **Borrar historial** reinicia ambas cosas; al recargar se pierden. No se envían datos a un servidor, no existe perfil persistente ni recomendador real. Las reglas definitivas de personalización y privacidad requieren diseño y validación.
- Cuatro banners manuales con indicadores y desplazamiento táctil. El Día de la Madre lleva a Tiendas; el cupón de 10 % es solo una muestra no redimible y no modifica el carrito. El segundo carrusel muestra productos y precios ficticios coherentes con el catálogo y abre su detalle. No son anuncios pagados ni campañas activas; no cambian las reglas de descubrimiento justo ni autorizan publicidad durante el piloto. La [decisión sobre quién financia los cupones de Velzia](../DECISION-CUPONES-VELZIA.md) y sus pendientes están documentados por separado.
- Categorías de ejemplo con filtros, comercios y productos.
- Detalle de comercio y producto; selección obligatoria y extra en los productos de ejemplo que los tienen. Un comercio de muestra aparece cerrado y no deja agregar productos.
- Carrito de una tienda, confirmación antes de sustituirlo, dirección editable ficticia, resumen y confirmación simulada. Pedidos y cuenta son estados de ejemplo.

**Todo es ficticio:** comercios, imágenes generadas, ubicaciones, calificaciones, horarios, productos, disponibilidad, tiempos y precios. Ninguna cifra es una cotización real. La dirección no consulta geolocalización ni cambia el domicilio de ejemplo; no se calculan zonas ni cobertura. Farmacia solo ilustra cuidado personal y no representa venta de medicamentos.

No hay autenticación, servidor de negocio, pedidos, pagos, entrega, seguimiento o calificaciones reales. Al recargar se pierde el carrito. La pantalla de inicio es la primera a revisar; los demás recorridos son auxiliares para explorar la propuesta y no se dan por aprobados.

## Comprobación

El 29 de octubre de 2026 se verificaron sintaxis de JavaScript y recorridos automatizados Chromium en 320 × 568, 390 × 844 y 1440 × 950. Se comprobaron categorías, búsqueda, opciones, cantidades y totales, dirección y confirmación simulada; también la tienda cerrada, la negativa a sustituir el carrito y el escape de la dirección. No se observaron errores JS, fallos de carga ni desbordamiento horizontal en el inicio durante esas pruebas. No son una auditoría completa de accesibilidad ni pruebas en el teléfono de Daniel.

La prueba opcional `test-smoke.cjs` usa `playwright-core` y Chromium instalados aparte; no añade dependencias al producto. Con el servidor activo, se puede ejecutar con `node test-smoke.cjs` desde esta carpeta; las variables `PROTOTYPE_URL`, `CHROMIUM_EXECUTABLE` y `CHROMIUM_ARGS` permiten configurar el entorno.

Para evitar mezclar archivos guardados en caché con otros más nuevos, las hojas de estilo y scripts usan el mismo parámetro de versión en `index.html`. Al modificar cualquiera de ellos, aumentar el valor en todos los enlaces.
