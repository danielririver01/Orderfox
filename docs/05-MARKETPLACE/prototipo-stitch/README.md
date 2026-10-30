# Inicio de Stitch: base de revisión

Copia separada de la maqueta anterior, creada a partir del paquete de Inicio compartido por Daniel. **Trabajo en curso, no validado como idéntico**. La pantalla conserva los textos del ejemplo original (incluidas direcciones, moneda, Prime y garantía), únicamente como diseño ficticio, no como condiciones aprobadas de Velzia. No hay pedidos, pagos ni promociones reales.

- `stitch-original.html.txt`, `stitch-captura.png` y `stitch-design.md`: archivos originales del paquete de Inicio, conservados para comparar.
- `index.html`: cuerpo original de Stitch sin cambios; se quitó el tamaño fijo que impedía desplazar la página, se permitió el zoom, y se sustituyeron las dependencias remotas de Tailwind/fuentes por archivos locales. No se han conectado las acciones a recorridos: es una base visual, no una maqueta navegable terminada.
- `stitch.css`: utilidades Tailwind 3.4.17 compiladas desde las clases y configuración originales. `tailwind.css` y `tailwind.config.cjs` permiten regenerarlas. `adaptacion.css` contiene las fuentes locales y las reglas base.
- Las siete imágenes siguen apuntando a las URL originales de Stitch. En este entorno esas URL fallan al cargarse; la exportación ZIP incluye una captura, **no las fotografías individuales**. No se sustituyeron por otras. El resultado no puede validarse visualmente hasta disponer de las imágenes originales y comparar la tipografía contra la captura. El navegador del usuario podría cargar esas URL, pero eso no se ha verificado.

Para servir la carpeta junto con sus recursos compartidos, ejecutar desde `docs/05-MARKETPLACE`: `python3 -m http.server` y abrir `/prototipo-stitch/`. Para regenerar el CSS con una instalación temporal de Tailwind 3.4.17: `tailwindcss -c tailwind.config.cjs -i tailwind.css -o stitch.css --minify`. Prueba de preservación: `node test-original.cjs`.
