# Estudio inicial de referencias para Velzia

**Estado: exploración parcial, no es aprobación de diseño.** Fecha: 29 de octubre de 2026. Objetivo: aprender jerarquías, recorridos y patrones generales para proponer una interfaz propia, sin copiar código, marca ni imágenes de terceros. No se ha recorrido ninguno de los APK en un dispositivo o emulador.

## Nuevos archivos recibidos

En una segunda entrega el fundador compartió `iFood.apk`, `DiDi.apk`, `Rappi.apk` y `Uber Eats.apk`. El nuevo iFood, descargado y examinado estáticamente con Androguard, declara paquete `br.com.brainweb.ifood` y versión 10.146.0; sus bytes coinciden con el SHA-256 registrado en Drive (`1b58cb1002fe0335fc0f3215fd3e5038bc14518d787781f54f069c7b862e94c9`). REA no detectó un payload Flutter AOT de los que busca. Esto no verifica su procedencia ni su diseño en ejecución. Es un paquete y una versión diferentes a la primera entrega.

Los nuevos archivos DiDi, Rappi y Uber Eats pesan respectivamente 225.470.513, 211.880.302 y 209.585.718 bytes. Superan el límite de descarga de 100 MiB del conector en este entorno; por ello **no se han descargado ni verificado sus contenidos**. Se pueden analizar si se facilitan en partes menores que el límite para reconstruir y cotejar el hash. No se han visto sus pantallas en ejecución.

## Primera entrega: archivos y verificación

Carpeta compartida por el fundador en Drive. Se revisaron en lectura estática; los APK no se incorporan al repositorio.

| Archivo recibido | Resultado observado | Alcance |
|---|---|---|
| `ifood-comida-a-domicilio-9-176-0.apk` | Android lo declara como `comeya.android`, nombre iFood, versión 9.176.0. | Es una versión concreta; no demuestra el diseño actual ni la autenticidad del archivo. No se ejecutó. |
| `uptodown-com.didi.global.rider.apk` | Su manifiesto declara `com.uptodown`, Uptodown App Store 7.42, no DiDi Repartidor. | Es la tienda Uptodown, no sirve como APK de la app pedida. |
| `uptodown-com.ubercab.eats.apk` | Igual tamaño y SHA-256 que el archivo anterior. | Son los mismos bytes, por lo que tampoco es el APK de Uber Eats. |

REA 6.8.0 se usó mediante consola para inventario estático y revisión estructural de firmas; Androguard se usó para leer el manifiesto. El SHA-256 del iFood recibido termina en `fac2a9`; el de ambos archivos Uptodown termina en `66b76`. Las firmas declaradas y los hashes identifican los archivos examinados, pero **no se verificó criptográficamente la procedencia**. No se ejecutaron ni instalaron los APK. REA informó que iFood no contiene el payload Flutter AOT que busca esa comprobación; esto no demuestra toda su tecnología ni permite deducir su backend.

### Lo que falta para REA Android

El comando de análisis Android profundo requiere un JDK y `jadx-headless-mcp` 0.7.1. Se preparó un JDK aislado; el proveedor JADX aún no está instalado: la descarga de su archivo de distribución redirigió a un servidor no accesible desde este entorno. Por tanto **no hubo análisis de clases ni descompilación con REA**. Tampoco hay aquí un dispositivo/emulador Android disponible para observar el comportamiento en vivo.

## Referencias visuales externas revisadas

Estas capturas son de fuentes públicas, no son capturas de los APK recibidos; pueden corresponder a otras versiones, países, sistemas o momentos. Se enlazan para consulta, no se incorporan sus imágenes al producto.

| Fuente | Qué se ve realmente | Idea aplicable a Velzia, aún por diseñar |
|---|---|---|
| [iFood Brasil · pantalla inicial, 2025](https://tecnoblog.net/noticias/ifood-libera-retrospectiva-do-que-as-pessoas-comeram-em-2025/) | Tras una superposición promocional se alcanzan a ver ubicación arriba, categorías ilustradas, módulos de contenido y navegación inferior Inicio/Busca/Pedidos/Perfil. La superposición oculta parte de la pantalla. | Ubicación y acceso a categorías tempranos; navegación principal persistente. No inferir orden completo ni funcionamiento del APK colombiano a partir de esta imagen. |
| [iFood Brasil · fragmento de menú, 2025](https://tecnoblog.net/noticias/ifood-ate-libera-ia-em-fotos-de-cardapios-mas-recomenda-cautela/) | Productos agrupados por sección, texto y precio a un lado, imagen pequeña al otro. | Priorizar nombre, descripción breve, precio y foto en filas fáciles de recorrer. |
| [iFood · ejemplo de pago, 2021](https://www.buscape.com.br/celular/conteudo/ifood) | En el ejemplo se ven entrega, subtotal, domicilio, total, elección del medio de pago y una confirmación posterior. Es una referencia histórica. | Resumen claro, total visible y oportunidad de revisar antes de confirmar; los medios y reglas de Velzia siguen las decisiones propias. |
| [Uber Eats · inicio Android, Mobbin](https://mobbin.com/explore/screens/9b0ca411-1d0b-4a5a-bbcd-78c538f4d910) | Dirección y búsqueda arriba; comercios con imagen, nombre, calificación, tarifa de entrega y tiempo; navegación inferior. La captura no tiene fecha verificada aquí. | Ayudar a comparar comercios con tiempo y costo visibles, sin prometer que la misma pantalla esté vigente en todas las regiones. |
| [DiDi Entrega · explicación oficial para repartidores](https://web.didiglobal.com/co/food/repartidores/preguntas-frecuentes/como-funciona-didi-entrega-para-repartidores/) | Una ilustración de oferta de entrega muestra monto estimado, distancia y aceptar/rechazar; otras muestran recolección y código. Es DiDi Entrega, no observación del APK de DiDi Food. | En Velzia mostrar la remuneración ofrecida y distancia de forma clara antes de aceptar; mantener nuestras reglas de pago y seguridad. |

## Primeras propuestas para la siguiente iteración

1. En inicio: dirección y búsqueda visibles, categorías antes del listado y tarjetas con nombre, tiempo, calificación verificada cuando exista y domicilio visible. La presentación final y el orden se revisarán con el fundador.
2. En tienda: datos esenciales y menú por secciones; cada producto se identifica con nombre, descripción, precio e imagen si existe.
3. En carrito y resumen: productos, domicilio y total separados; dirección y pago revisables antes de confirmar. Sin ocultar costos y sin simular que el pago ya existe.
4. En repartidores: oferta clara con lo que recibirá, trayecto y decisiones explícitas; nunca mostrar comisión ajena ni castigar rechazos. El pago ofrecido debe ser el pagado.

Estas son **hipótesis de diseño propias**, basadas en una muestra parcial, no una reproducción ni validación de los flujos completos de otras apps. Faltan productos, opciones, errores, seguimiento, cuentas y comercio; no se ha comprobado que cada patrón observado sea el actual ni que funcione para usuarios de Riosucio. Tampoco se ha investigado la arquitectura interna de los servidores externos.

## Siguiente paso

Conseguir los APK reales de Uber Eats y DiDi Repartidor, o capturas/grabaciones que muestren sus pantallas. Para contrastar los flujos de iFood, se necesitan pantallas de la app en uso o un entorno Android autorizado: los archivos estáticos por sí solos no revelan la jerarquía visual completa. Antes de usar cualquier APK, revisar origen y permisos. Continuar REA con JADX cuando se pueda obtener el proveedor desde una fuente accesible y verificable. No modificar ni aprobar la maqueta hasta terminar la revisión acordada con el fundador.
