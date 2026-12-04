# Propuesta de identidad · Grafito y lima

**3 de diciembre de 2026 · Aprobada por Daniel para Hub, Control y Rider.**

Daniel pidió retirar el tema café de Hub, Control y Rider, dejar GO como está y
ver una propuesta más moderna antes de implementar. Tras verla, confirmó:
«Sí, me gusta mucho más. Aprobado para Hub, Control y Rider; impleméntalo y deja GO
como está». Quedan aprobadas la paleta y las composiciones mostradas en las capturas.
Esta decisión sustituye el tema café de las propuestas anteriores de Hub y Control.
La web SaaS existente queda fuera del cambio.

Abrir `index.html` para revisar la familia completa. No necesita servidor,
instalación ni conexión. Las interacciones son simulaciones locales identificadas
como tales; no registran comercios, aceptan acuerdos ni asignan entregas.

## Dirección propuesta

- Grafito frío `#15191e`: texto, navegación de Control y fondo de Rider.
- Niebla `#f3f5f7` y blanco: Hub y área de trabajo de Control.
- Lima `#c4f45d`: acción principal y selección. No sustituye el texto de los estados.
- Plus Jakarta Sans y Material Symbols locales, reutilizados del repositorio.
- Sin marrones ni dorados en los componentes. La fotografía existente de Hub
  conserva los colores naturales del comercio; no define la paleta de interfaz.

Antes: las propuestas `propuesta-hub-alta/` y `propuesta-control-solicitudes/`
usaban superficies cálidas oscuras y acento dorado. Después propuesto: Hub claro,
Control con área clara y navegación grafito, Rider oscuro con pago de alto contraste.
Se conservan los propósitos, permisos, revisión manual y separación por actor.
Se cambian composición, contraste, jerarquía y tratamiento de acciones.

## Pantallas y límites

| Superficie | Muestra visual | Interacción disponible |
|---|---|---|
| Hub | M01 bienvenida; M03 documentos | Alternar entre ambas vistas; campos locales de muestra |
| Rider | R05 oferta | Simular aceptación o rechazo sin penalización |
| Control | O03 solicitudes; O04 revisión | Buscar, abrir expediente ficticio, checks, motivo y resultado propuesto |

Hub M01 → M03 es un atajo de revisión visual, no el recorrido definitivo:
M02 datos/dirección sigue siendo obligatorio al integrar el alta. Los documentos
se muestran como filas de diseño, no controles de subida implementados.

La oferta Rider es ficticia. Distancia, tiempo y vencimiento están congelados
para inspeccionar el diseño; no son cotizaciones ni ofertas vigentes. No hay mapa,
geometría real ni navegación. Se respeta la regla de mostrar solo el pago propio.

La revisión Control no carga documentos personales, no publica comercios y no
persiste decisiones. Las comprobaciones empiezan sin seleccionar. Solo se
simula el resultado después de escribir un motivo; no se declara una revisión real.

No es el prototipo completo de ninguna aplicación. Faltan los demás recorridos,
estados de carga/vacío/error/sin conexión, navegación completa y validación nativa.
La aprobación de la dirección visual no cierra VLZ-82, VLZ-54, VLZ-80 ni VLZ-68.

## Fuentes

Se revisaron `DISENO-UX.md`, `MAPA-PANTALLAS.md`, `ARQUITECTURA-MOVIL.md`,
`ESTUDIO-VISUAL-PREMIUM.md` y `ANALISIS-VISUAL-REFERENCIAS.md`. La investigación
interna aporta los principios de jerarquía operativa, oferta con pago claro y
separación de navegación/contexto/trabajo. No se realizó investigación externa
nueva ni se presentan recomendaciones históricas como decisiones aprobadas.

La aprobación del propietario sustituye la obligación anterior de Warm-Dark/dorado
para estas tres superficies. Las capturas de `capturas/` se conservan como referencia
previa a la implementación. Al crear la propuesta no se alteraron las aplicaciones.

## Verificación ejecutada

- `node --check propuesta.js` y `node --check verificar.cjs`: sin errores.
- Playwright/Chromium existentes: **75 comprobaciones**, en 320, 390, 768, 1440 y
  1920 px; cero errores JS y cero solicitudes HTTP externas.
- Búsqueda con tildes y texto HTML, regreso, checks vacíos, motivo obligatorio,
  resultado observado/aprobado y simulación de aceptación/rechazo.
- Sin desbordamiento de página. La tabla tiene desplazamiento propio en móvil.
  Una primera corrida detectó una etiqueta accesible fuera del área de tabla;
  se corrigió su contenedor y la corrida posterior pasó en los cinco anchos.
- Capturas reales del navegador en `capturas/`, incluida la familia completa,
  documentos Hub, revisión Control y la vista estrecha de 320 px.
- Inspección visual de la captura conjunta y las vistas secundarias; no son
  capturas de aplicaciones Expo ni de un dispositivo físico.

Para repetir, apuntar `NODE_PATH` al Playwright ya instalado y `CHROMIUM_PATH` al
Chromium local; ejecutar `node verificar.cjs`. No se instalaron dependencias.
No se ejecutó pytest por esta propuesta aislada HTML/CSS/JS. Las pruebas Python
de otro cambio previo son independientes y no validan este diseño.

Pendientes: revisión de pantallas restantes,
lector de pantalla y pruebas de contraste/tamaños táctiles completos al integrar.
