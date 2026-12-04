# Alta de Hub MVP · Decisiones del 4 de diciembre de 2026

Decisiones explícitas de Daniel en el chat, posteriores a los documentos anteriores.
No equivalen a una revisión legal integral ni a la contratación de un proveedor.

## Alcance aprobado

1. **Identidad visual:** grafito, blanco frío y lima. GO permanece intacto.
2. **Sin suscripción web obligatoria:** el comercio puede entrar solo al marketplace;
   su registro no activa suscripción, período pago ni créditos de IA del SaaS.
3. **Verificación automática:** los casos favorables se activarán automáticamente;
   el operador resolverá únicamente casos dudosos o excepcionales. Esto sustituye
   la revisión manual universal aprobada el 17 de noviembre.
4. **Sin certificado bancario en Hub:** los cobros del comercio usan Mercado Pago
   Connect. La vinculación/capacidad de cobro se comprueba en VLZ-58, sin crear una
   dependencia circular antes del opt-in de VLZ-54. Los repartidores mantienen su
   tarea propia de pago; esta decisión no cambia sus requisitos.
5. **Sin copia del RUT obligatoria en el alta general del MVP.** Se conservan los
   datos de identificación y contacto del comercio y lo que MP exija en su proceso.
   Esto no declara al comerciante exento de obligaciones tributarias.
6. **Identidad/selfie:** se mantienen por ahora; no se aprobó retirar estos controles.
   La recolección en la app no se presenta como una verificación automática terminada.
7. **Truora:** preparar como primera opción técnica y confirmar cobertura/coste antes
   de habilitar. No contratar, generar cargos ni iniciar verificaciones reales.
8. **Módulos oficiales Expo autorizados:** DocumentPicker para adjuntos y Sharing
   para constancias privadas. Se reutilizan Clerk, FileSystem y Maps ya existentes.
9. **Una sola autenticación:** se elimina el segundo código del alta general de Hub.
   El propietario acepta expresamente el acuerdo desde su sesión autenticada.
   Se conserva usuario, fecha UTC, dispositivo, versión y huella del acuerdo.

## Implementación de recolección y aceptación

Hub conecta M01–M05 con autenticación Clerk y JWT propio, datos de negocio,
dirección/coordenadas, categorías, horarios, identidad/selfie, lectura del acuerdo
exacto guardado, aceptación explícita desde la sesión, consulta de estado,
corrección y constancia PDF. No muestra archivos de ejemplo como evidencia real.

El botón de aceptación exige marcar las condiciones. El servidor exige JWT propio,
actor propietario activo, expediente propio y hash exacto; registra la identidad,
fecha UTC, dispositivo y huella del identificador de sesión sin guardar el token.
La repetición devuelve la aceptación original sin cambiar fecha, evidencia ni sello.
La API anterior con OTP se conserva para clientes y expedientes históricos;
el recorrido nuevo de Hub no solicita ni envía ese segundo código.

Los datos del perfil están protegidos mientras hay un expediente borrador,
pendiente o aprobado. Cambiar el perfil de una tienda aprobada mediante el alta
podía despublicarla; primero se reprodujo el defecto y después se bloqueó esa
mutación. Un borrador sin aceptación puede descartarse explícitamente y sus
documentos se eliminan; un expediente aceptado no puede borrarse por esa API.

La respuesta incierta a una escritura se reconcilia con los expedientes propios
antes de permitir el reenvío. Recargar la app recupera el borrador del servidor y
el contrato de ese expediente, no una copia de condiciones distintas.

Los expedientes anteriores pueden tener RUT/certificado bancario: su snapshot,
documentos y aceptación no se reescriben ni se borran por estas decisiones. La API
acepta el conjunto mínimo nuevo y conserva compatibilidad con conjuntos anteriores.

## Preparación de Truora y límites actuales

Pendientes y cotización preparada, sin enviar: [requisitos y costes de Truora](TRUORA-REQUISITOS-COSTES-2026-12-04.md).

El adaptador inicial de servidor `app/services/truora_client.py` prepara creación
y consulta de validación documental. Comprueba identificadores internos y la
asociación cuenta/validación; no acepta que cualquier resultado favorable active
una tienda. No implementa aún la política de decisión, auditoría de ejecuciones,
captura SDK, prueba de vida ni transporte/correlación de callbacks.

La integración **no se conecta todavía a la aceptación ni activa comercios**.
`TRUORA_REQUESTS_ENABLED` es falso por defecto; ni siquiera una clave configurada
habilita tráfico. Los tests usan respuestas sintéticas; no se realizaron llamadas
autenticadas a Truora, ni se contrataron servicios. No hay reintentos automáticos
de creación que puedan duplicar cargos después de un timeout.

Faltan cuenta/entorno de prueba autorizado, precio del flujo de identidad y prueba
de vida, alcance comercial de cobertura, consentimiento informado aplicable y
validación de captura/resultados reales. El SDK nativo exige development build;
una foto cargada desde galería no se equipara a una prueba de vida.

Por eso VLZ-54/80 continúan en progreso: **aceptación recibida** y **verificación
favorable con activación** son estados distintos. La resolución de excepciones
con operador existe; no demuestra que la activación automática esté integrada.
La cola existente de Control conserva compatibilidad histórica; la selección
exclusiva de excepciones requiere la orquestación verificable del proveedor.

## Fuentes primarias revisadas

- [Truora: configuración y documentos por país](https://dev.truora.com/guides/config_document/):
  documenta cédulas y RUT colombianos. El RUT ya no forma parte del requisito general
  de Hub por decisión posterior del propietario.
- [Truora: API documental](https://dev.truora.com/guides/document_validation_api/):
  creación, consentimiento, cuenta y estados pendientes/favorables/desfavorables.
- [Truora: SDK React Native](https://dev.truora.com/guides/validations_sdk_react_native/):
  captura nativa y limitación de Expo Go. No se instaló el SDK por este trabajo.
- [Mercado Pago: requisitos del split 1:1](https://www.mercadopago.com.co/developers/es/docs/split-payments/split-1-1/prerequisites?scope=prod):
  establece identificación del vendedor y autorización OAuth. Tener OAuth no se
  interpreta aquí como disponer de una copia de su expediente de identidad.
- [DIAN: RUT](https://www.dian.gov.co/tramitesservicios/tramites-y-servicios/tributarios/Paginas/RUT.aspx):
  distingue la inscripción tributaria del documento que nuestro producto exige subir.
- [Expo DocumentPicker](https://docs.expo.dev/versions/latest/sdk/document-picker/) y
  [Expo Sharing](https://docs.expo.dev/versions/latest/sdk/sharing/): módulos oficiales.

No se confirmó un precio contractual de Truora para este flujo. No se mandaron
mensajes a ventas ni se compartieron documentos personales con proveedores.

## Validación

Ver [capturas, resultados y límites de la implementación](alta-hub-implementacion-2026-12-04/README.md).
La suite completa pasó 1504 pruebas; las tres específicas de aceptación también
pasaron, incluida una prueba de permisos incorporada después de recoger la suite.
PostGIS pasó 8 pruebas aisladas y el navegador 14 grupos de comportamiento.
Android ejecutó el recorrido con adjuntos reales sintéticos, aceptación desde
sesión y apertura/cancelación del PDF; se corrigieron la subida de archivos de
Expo 58 y el desplazamiento entre pasos. Clerk fue sintético en esas pruebas.
La fixture de QA y el servidor sintético no se incorporan a las apps de producto
ni leen claves del propietario.
