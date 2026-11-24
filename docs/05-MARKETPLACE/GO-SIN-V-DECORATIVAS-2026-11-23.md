# Velzia GO — retirar V decorativas

Ajuste solicitado por el propietario el 23 de noviembre de 2026, complementario al carrusel de cuatro tarjetas 5:4. Esta instrucción sustituye la presencia decorativa de la V en las referencias anteriores, sin rediseñar las pantallas.

Se revisaron las fuentes de todas las vistas de GO y un inventario visual de sus imágenes. Se encontraron dos referencias al recurso `explore-velzia-v.png`: el encabezado compartido y el encabezado de Explorar. Se retiraron ambas imágenes y sus separadores asociados, sin añadir sustitutos. Se mantienen altura y acciones de los encabezados; la dirección aprovecha el espacio liberado.

El encabezado compartido aplica el ajuste a Inicio, Buscar, Carrito, Pedidos y Perfil. La tienda y las pantallas de ayuda/detalle usan encabezados sin esa marca. Las ilustraciones de carrito, pedidos, búsqueda y direcciones vacíos no contienen una V de marca; se conservaron.

Se mantienen el splash, la configuración de instalación, las identificaciones necesarias de la plataforma y los iconos de Rider/Hub en la sección Aplicaciones oficiales de Perfil, donde identifican esas aplicaciones. No se alteran los logotipos de comercios, fuentes, paleta, fotografías ni tarjetas. Ningún archivo de Rider, Hub o paquetes compartidos fue modificado.

## Archivos

- `mobile/apps/clientes/components/home-header.tsx`: retira V, separador y estilos exclusivos de esos elementos.
- `mobile/apps/clientes/app/explorar.tsx`: mismo ajuste en su encabezado propio.
- Este documento: registra la decisión explícita del propietario y su validación.

## Validación real

- TypeScript del workspace aprobado para clientes, comercios y repartidores.
- 15 grupos de contratos de Inicio/catálogo y 9 de Buscar aprobados, con cero errores JavaScript registrados. Se conserva el carrusel de cuatro tarjetas 5:4, sus gestos y destinos, así como las sugerencias y búsquedas activas.
- Capturados 14 escenarios de Inicio, Explorar, Buscar y resultados, tienda, Carrito, Pedidos, Perfil y ayuda, incluidos estados vacíos/error. El arnés terminó con salida 0 y cero errores registrados.
- Hashes: solo dos fuentes cambiaron entre los 96 archivos examinados; las otras 94 permanecen idénticas. Todos los archivos de imágenes, fuentes y `app.json` se conservan, incluidos los recursos del splash.
- `git diff --check` de las fuentes modificadas, sin errores.

Evidencias locales:

- [Revisión visual y escenarios](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-remove-decorative-v-20261123/revision-sin-v.html).
- [Inicio antes/después](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-remove-decorative-v-20261123/inicio-antes-despues.jpg).

En esa carpeta se conservan los registros de ejecución, `scope-verification.json`, hashes previos e inventario de imágenes. Las capturas utilizan API sintética y navegación pública sin sesión comercial; no validan flujos autenticados de producción. Chromium con emulación táctil, Expo local 8087, API interceptada 5999, `EXPO_NO_DOTENV=1` y `EXPO_OFFLINE=1`; sin cuentas ni bases comerciales. El servidor QA se detuvo al terminar.

No se ejecutó otra exportación nativa ni se probó esta corrección en dispositivo físico. No hubo cambios de backend, dependencias, reglas de negocio, commits ni push.
