# Velzia · propuesta de inicio del marketplace

**Maqueta navegable para revisión; no aprobada y separada del producto.** Es una interpretación propia del estudio de referencias y de la dirección visual escogida por Daniel, no una copia de un kit. No modifica la aplicación ni implementa pagos o pedidos.

## Cómo verla

Desde la raíz del repositorio, servir la carpeta que contiene ambas propuestas:

```sh
python3 -m http.server 4173 --bind 0.0.0.0 --directory docs/05-MARKETPLACE
```

Abrir `/prototipo-claro/` en ese servidor. Se necesita también la carpeta hermana `prototipo/`, de donde esta versión reutiliza las fotografías generadas, el catálogo ficticio, la fuente de símbolos y estilos base. En Arena, la vista previa puede redirigir la raíz directamente a la maqueta.

## Qué permite revisar

- Apertura simulada con la V y el nombre; luego la marca desaparece para dar paso al inicio. La maqueta es web: no crea un APK ni instala un ícono en el teléfono.
- Inicio centrado en la dirección de ejemplo, búsqueda de comercio o producto, categorías compactas, una pieza editorial y distintos comercios, sin saludo ni marca permanente.
- Categorías de ejemplo con filtros, comercios y productos; **Más** explica que el catálogo real aún no se ha definido.
- Detalle de comercio y producto; selección obligatoria y extra en los productos de ejemplo que los tienen. Un comercio de muestra aparece cerrado y no deja agregar productos.
- Carrito de una tienda, confirmación antes de sustituirlo, dirección editable ficticia, resumen y confirmación simulada. Pedidos y cuenta son estados de ejemplo.

**Todo es ficticio:** comercios, imágenes generadas, ubicaciones, calificaciones, horarios, productos, disponibilidad, tiempos y precios. Ninguna cifra es una cotización real. La dirección no consulta geolocalización ni cambia el domicilio de ejemplo; no se calculan zonas ni cobertura. Farmacia solo ilustra cuidado personal y no representa venta de medicamentos.

No hay autenticación, servidor de negocio, pedidos, pagos, entrega, seguimiento o calificaciones reales. Al recargar se pierde el carrito. La pantalla de inicio es la primera a revisar; los demás recorridos son auxiliares para explorar la propuesta y no se dan por aprobados.

## Comprobación

El 29 de octubre de 2026 se verificaron sintaxis de JavaScript y recorridos automatizados Chromium en 320 × 568, 390 × 844 y 1440 × 950. Se comprobaron categorías, búsqueda, opciones, cantidades y totales, dirección y confirmación simulada; también la tienda cerrada, la negativa a sustituir el carrito y el escape de la dirección. No se observaron errores JS, fallos de carga ni desbordamiento horizontal en el inicio durante esas pruebas. No son una auditoría completa de accesibilidad ni pruebas en el teléfono de Daniel.

La prueba opcional `test-smoke.cjs` usa `playwright-core` y Chromium instalados aparte; no añade dependencias al producto. Con el servidor activo, se puede ejecutar con `node test-smoke.cjs` desde esta carpeta; las variables `PROTOTYPE_URL`, `CHROMIUM_EXECUTABLE` y `CHROMIUM_ARGS` permiten configurar el entorno.

Para evitar mezclar archivos guardados en caché con otros más nuevos, las hojas de estilo y scripts usan el mismo parámetro de versión en `index.html`. Al modificar cualquiera de ellos, aumentar el valor en todos los enlaces.
