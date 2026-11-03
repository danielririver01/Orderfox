# Copilot VZ · propuesta de conversación para compradores

Maqueta independiente creada a partir de la referencia que compartió Daniel. **Daniel aprobó la pantalla de conversación con el botón de ayuda**, aunque indicó que no pudo hacer funcionar el **?** desde su dispositivo; la comprobación de acceso y funcionamiento allí sigue pendiente. No modifica Inicio ni las otras maquetas de Stitch. La forma y posición del acceso visible en Inicio aún están por diseñar y aprobar.

Los comercios, precios y mensajes son ficticios; las fotografías de producto se reutilizaron de `prototipo/assets/` como imágenes de ejemplo, no son las fotos originales de Stitch. El **?** abre una ayuda con ejemplos y explicación del uso previsto. El texto escrito y las sugerencias no se envían a ningún servidor ni a una IA: muestran una respuesta fija que informa que es una maqueta, incluso para preguntas sobre cómo comprar. Las flechas de producto y de regreso abren un aviso, sin navegar ni agregar al carrito. No hay búsqueda, pedidos, recomendaciones o cálculo de domicilio reales.

## Siguiente pantalla: recomendación

[`recomendacion/`](recomendacion/) es una maqueta **aprobada por Daniel** para mostrar un producto, su comercio y precio, y explicar por qué corresponde a la petición del cliente. [Captura](recomendacion/propuesta-recomendacion.png). Es independiente: no se ha cambiado ni enlazado desde la conversación aprobada. La flecha de regreso lleva a esa conversación y «Ver producto» solo abre un aviso; no abre un producto real ni agrega al carrito. La ayuda `?` conserva el mismo contenido de muestra. El comercio y la descripción son ficticios y la foto es del plato de ejemplo, procedente de `prototipo/assets/bowl.jpg`. La acción al seleccionar el producto está en conversación.

Para ver las maquetas, servir la carpeta `docs/05-MARKETPLACE/` con un servidor estático y abrir `prototipo-copilot-vz/` o `prototipo-copilot-vz/recomendacion/`. Las imágenes y fuentes son locales y sus rutas dependen de servir esa carpeta padre. `test-maqueta.cjs` y `recomendacion/test-recomendacion.cjs` requieren Playwright y Chromium disponibles en el entorno; `BASE_URL` configura la URL de prueba.
