# Propuesta · Revisión de solicitudes en Velzia Control

**3 de diciembre de 2026 · Pendiente de aprobación visual.** Propuesta parcial
O03/O04 de VLZ-82 para preparar la revisión humana de comercios de VLZ-54/80.
No es una consola integrada y no cierra esos tickets.

Abrir `index.html` directamente. No necesita servidor, instalación, cuentas ni
conexión. Tres expedientes totalmente ficticios permiten recorrer la lista,
abrir documentos de muestra, registrar las cuatro comprobaciones y un motivo,
confirmar o cancelar la revisión y regresar a la lista. Restablecer devuelve los
datos iniciales; no se almacena ni transmite nada.

## Decisiones representadas

- Lista de pendientes y buscador sobre la consulta actual; no promete búsqueda
  global ni paginación que el contrato no ofrece. El límite actual es 100 expedientes.
- Evidencia y datos separados de la decisión para revisar sin perder contexto.
- Sin comprobaciones preseleccionadas. Todas favorables proponen aprobación;
  alguna desfavorable propone observación para corregir y reenviar, con motivo.
- Un perfil incompleto impide aprobar, conforme al servicio existente.
- El resultado muestra operador, decisión, motivo y hora UTC de la simulación.
- Carga, vacío, error, sin conexión, acceso denegado y resultado incierto tienen
  estados explícitos. Ante resultado incierto se impide reenviar y se indica
  consultar el estado; no se simula que la decisión se guardó.
- Los controles de escenarios en la franja superior son de revisión de la maqueta,
  no funciones propuestas para operadores de producción.

## Fuentes, arquitectura y límites de integración

`DISENO-UX.md`, `MAPA-PANTALLAS.md` O03/O04 y `ARQUITECTURA-MOVIL.md` definen
Control como consola web separada de Hub. La identidad oscura/dorada procede del
marco vigente de esas superficies; este uso es una propuesta, no nuevos tokens
aprobados. El estudio de 6amMart en `ESTUDIO-VISUAL-PREMIUM.md` inspira separar
navegación, contexto y trabajo; no se copian recursos o interfaces de terceros.
Se reutilizan las fuentes locales Plus Jakarta Sans/Material Symbols y el logo
existente, sin crear iconos ni dependencias.

El contrato de `api_merchant_dossiers.py` y `merchant_dossier_service.py` es la
fuente de los cuatro checks, documentos privados, motivo obligatorio y resultado
`approved`/`observed`. La observación del expediente deja el comercio no publicado
y su estado `rejected`; no se añade una regla de rechazo definitivo. El endpoint
legacy de revisión de tiendas no puede sustituir la revisión de su expediente.

**Brecha que debe resolverse al integrar:** `_summary()` de expedientes no expone
`restaurant_id`, nombre ni categoría del comercio. `/operator/pending` sí contiene
el perfil, pero no existe una clave compartida en la respuesta del expediente
para enlazarlos de forma fiable. Los nombres y perfiles de esta maqueta son
ejemplos, no datos que ya devuelve esa API. La integración necesitará resolver esa
asociación en el servidor con el permiso de operador; no unir por nombre o correo
ni divulgar más evidencia de la necesaria. Se documenta antes de modificar contratos.
Tampoco existe aquí una sesión de operador ni se implementa un visor real de PDF.

No se modifican backend, reglas, autenticación, base de datos, Hub, Rider ni GO.
O01/O02, repartidores, reclamos O05 y tablero O06 siguen fuera de esta propuesta.
No hay validación de identidad real, OCR, verificación automática, envío de
notificaciones o activación. Los permisos y auditoría de producción se probarán
contra el servidor durante la implementación, no mediante estos datos de muestra.

## Verificación y capturas

Playwright/Chromium ya instalados: **18 grupos** en 320, 768 y 1.440 px; cero
errores JavaScript y cero peticiones HTTP externas. Se probaron búsqueda con
tildes y texto HTML, ausencia de datos requeridos, consulta de las cuatro
referencias, motivo en blanco, aprobación/observación, cancelación, bloqueo por
perfil incompleto/conexión/resultado incierto, ausencia de acceso, estados de
lista y restablecimiento. Una primera corrida detectó desbordamiento móvil:
el texto accesible del encabezado de tabla estaba fuera de su bloque de recorte;
se corrigió el contenedor y la corrida posterior pasó.

Las capturas de `capturas/` proceden del navegador a 1.440 px, fueron inspeccionadas
y muestran lista, revisión y resultado observado. No son una consola conectada.
La tabla se desplaza dentro de su contenedor en móvil; el resto de la página no
desborda. El panel de decisión se sitúa debajo de la evidencia en pantallas estrechas.

Para repetir: definir `NODE_PATH` al Playwright existente y `CHROMIUM_PATH` al
Chromium instalado; ejecutar `node verificar.cjs`. `node --check` pasa en ambos
archivos JS. No se repite pytest para esta documentación aislada. Quedan pendientes
aprobación visual, lector de pantalla y validaciones de integración del backend.
