# Truora: requisitos y costes para Hub

Revisión del 4 de diciembre de 2026. Investigación pública y lectura del código;
no se creó cuenta, contactó a ventas, instaló SDK ni ejecutó validaciones reales.
No constituye aprobación de contratación, gasto, nueva dependencia o producción.

## Resultado

La documentación ofrece validación de cédula colombiana y un recorrido combinado
de documento y rostro con prueba de vida. Es técnicamente compatible en principio
con Hub, pero todavía no se ha probado con nuestra versión de Expo/React Native.
El flujo completo no tiene una tarifa numérica pública verificable en las fuentes
consultadas. Necesitamos una cotización y condiciones de prueba por escrito antes
de habilitar solicitudes. No hay base para prometer un coste por comercio.

## Alcance mínimo aprobado

- Cédula del responsable: captura de las caras requeridas, autenticidad y datos.
- Rostro: comparación con la referencia extraída de esa misma cédula y prueba de
  vida. Una selfie de galería por sí sola no cumple este requisito.
- Relación segura entre persona, comercio, expediente y resultados de ambos pasos.
- Activación automática únicamente con verificaciones favorables y reglas locales
  satisfechas; revisión humana solo de excepciones justificadas.
- Sin copia de RUT ni certificado bancario en el alta general. Mercado Pago tiene
  su tarea independiente. Se conserva Clerk y la aceptación desde la sesión;
  no se incorpora otra verificación de correo ni código de aceptación.

Verificar a una persona no demuestra por sí solo su representación de una empresa
ni la existencia física del comercio. Tampoco se debe asumir que document + face
incluye búsqueda de rostros duplicados entre usuarios: esa cobertura debe aclararse
y cotizarse por separado si se necesita. No ampliar el alcance silenciosamente.

## Cobertura comprobada y límites

| Tema | Evidencia y consecuencia |
| --- | --- |
| Colombia | La tabla oficial incluye `national-id` con versiones `co_national-id-2000` y `co_national-id-2020`. Confirmar habilitación comercial y probar ambas en el entorno autorizado. [Configuración documental](https://dev.truora.com/guides/config_document/). |
| Documento + rostro | El recorrido combinado reutiliza un identificador y la referencia del documento; entrega dos resultados. Ambos deben confirmarse en servidor. [Guía combinada](https://dev.truora.com/guides/validations_sdk_document_face_combined_flow/). |
| Captura nativa | Existe `@truora/validations-sdk`; requiere cámara, código nativo y claves temporales tipo SDK. No funciona en Expo Go: requiere compilación propia. Aún no instalado ni autorizado como dependencia nueva. [React Native](https://dev.truora.com/guides/validations_sdk_react_native/). |
| Alternativa web | Truora documenta flujos accesibles por enlace y resultados vía API/webhooks. Es una alternativa técnica, no una decisión aprobada de cambiar el recorrido de Hub. [Flujos web](https://dev.truora.com/guides/flows_web/). |
| Fuente gubernamental | TruIdentidad documenta integración con Registraduría sujeta a solicitud comercial. No confundirla con una garantía incluida en el paquete documental básico. [TruIdentidad](https://dev.truora.com/guides/truidentidad/). |
| Pruebas | La documentación menciona cuenta gratuita y cuentas de prueba; no confirma para nuestra cuenta un sandbox sin cobro, cuota, vencimiento ni credenciales habilitadas. Tener cuenta gratuita no demuestra que ejecutar validaciones sea gratuito. [API](https://dev.truora.com/docs/), [creación de flujo](https://dev.truora.com/digital-identity/tutorials/create_a_flow/). |

## Coste: confirmado frente a pendiente

La [página específica de precios de identidad](https://www.truora.com/precios/validacion-de-identidad-digital)
enumera validadores y remite a ventas; el contenido indexado consultado no aporta
un importe del paquete requerido. La apertura directa de esa página falló en el
lector web: esta revisión se apoya en su resultado indexado, no en una cotización
interactiva ni en una cuenta del proveedor.

Los [términos públicos](https://www.truora.com/es/terminos-y-condiciones-plataforma)
describen bolsas y operaciones contadas por separado. No asumir que una persona
equivale a una única transacción facturable, ni extrapolar precios de antecedentes
a la verificación biométrica. Las condiciones aplicables deben confirmarse en la
oferta de nuestra cuenta.

| Concepto | Situación |
| --- | --- |
| Precio documento + comparación facial + prueba de vida | Pendiente de cotización completa, moneda e impuestos. |
| Mínimo mensual, bolsa inicial, implementación y permanencia | No confirmados. |
| Intentos fallidos, abandonos, reintentos y expiraciones | Confirmar cuáles consumen saldo y cuántos incluye cada alta. |
| SDK/web/API, soporte y personalización | Confirmar inclusión o cargos adicionales. |
| Prueba sin cobro | Confirmar cuota, límites, datos de ensayo y ausencia de cobro automático. |
| Gastos activados durante esta revisión | Ninguno. |

Para comparar cotizaciones, pedir escenarios de **100, 500 y 1.000 altas al mes**.
Son escenarios de presupuesto, no una previsión ni un compromiso de volumen.
Si se factura por operación: coste variable = documentos facturados × precio
documental + rostros/pruebas de vida facturados × su precio + reintentos cobrables.
Añadir los fijos y tributos que indique la oferta y aplicar sus mínimos/bolsas.
Si ofrecen precio por alta completa, aclarar exactamente qué intentos incluye.
Sin esos valores no se puede calcular responsablemente un total mensual.

## Qué falta en nuestra implementación

Ya existe `app/services/truora_client.py`: prepara creación/consulta documental,
comprueba la asociación del resultado y evita reintentar automáticamente un POST
incierto. `settings.py` deja `TRUORA_REQUESTS_ENABLED` desactivado por defecto.
La recolección de documentos, aceptación y tarjetas de excepciones ya existen;
todavía no hay captura biométrica ni activación automática conectada a Truora.

Orden de integración propuesto, sin ejecutar gastos:

1. Confirmar por escrito paquete, cobertura, entorno de ensayo sin cobro y límites.
   Obtener acceso autorizado y credenciales por un canal de secretos, no en el chat.
2. Definir consentimiento específico para verificación/biometría, finalidad,
   tratamiento y retención con el proveedor; registrar versión y autorización.
   La aceptación actual del acuerdo no se presume autorización biométrica suficiente.
   Esto no exige otro OTP.
3. Validar una versión estable del SDK y su compatibilidad en una compilación propia
   Android/iOS de Hub; aprobación de dependencia antes de instalar. Mantener el
   tema aprobado. Cubrir Hub web con captura compatible y el mismo contrato servidor.
4. Implementar ejecución persistida: identificador de persona estable, asociación
   a comercio/expediente/intento, IDs de ambas validaciones, estado, códigos
   estructurados, autorización y auditoría. Las claves maestras quedan en Flask;
   el móvil recibe solo credenciales temporales limitadas.
5. Recibir notificaciones con mecanismo de autenticación acordado y consultar el
   resultado desde Flask. Validar IDs, tipo, correlación y vigencia; no confiar en
   el redirect o el mensaje de éxito del móvil para publicar. Manejar duplicados,
   eventos desordenados, expiraciones y recuperación de resultados inciertos.
6. Traducir causas reales del proveedor: foto borrosa pide recaptura; pendiente o
   caída mantiene espera técnica; inconsistencia o inconclusión tras agotar intentos
   válidos crea la excepción con hallazgo y resolución concreta. No mandar todo
   `failure` a Control ni inventar que cualquier fallo prueba fraude.
7. Aplicar la decisión local de forma idempotente y auditable al expediente vigente.
   Probar publicación única, rechazo sin publicación, asociación incorrecta,
   suplantación, cancelación, fallos de red y concurrencia. Validación real autorizada
   con proveedor y PostgreSQL aislado antes de declarar cumplidos los AC.

El número de intentos, los umbrales biométricos y la política de conservación
deben documentarse y validarse; no se adoptan automáticamente valores de ejemplo
de la documentación. La falta de proveedor no se suple con un resultado sintético
favorable en producción. VLZ-54/80 no se marcan Done por esta investigación.

## Solicitud de cotización preparada, no enviada

> Somos Velzia Marketplace, piloto en Colombia. Necesitamos verificar a la persona
> responsable de cada comercio: cédula colombiana, comparación facial contra ese
> documento y prueba de vida, integradas en Hub (Expo/React Native y web) con backend
> Flask. El correo ya está autenticado; no necesitamos RUT, validación bancaria,
> firma electrónica ni paquetes generales de antecedentes para este recorrido.
>
> Por favor cotizar 100, 500 y 1.000 altas mensuales, detallando precio por flujo
> completo y por operación, moneda, impuestos, mínimos, bolsas, vencimiento de saldo,
> permanencia, configuración y soporte. Indicar cobro de fallidos, abandonados,
> expirados, reintentos y posibles validaciones duplicadas por pérdida de respuesta.
>
> Confirmar cobertura de las cédulas colombianas 2000/2020, prueba de vida incluida,
> versiones estables del SDK, claves temporales y mecanismo seguro de notificaciones.
> Aclarar si la validación incluye consulta gubernamental o es un producto aparte,
> y separar cualquier búsqueda de duplicados biométricos o TruFace opcional.
>
> Necesitamos pruebas sin contratación ni cobros: precisar disponibilidad de sandbox,
> credenciales, cuotas, datos permitidos y cómo impedir cargos al agotar la prueba.
> Adjuntar condiciones de tratamiento, retención/eliminación de evidencia y acceso
> a los resultados necesarios para resolver excepciones en nuestra consola.

No se envió esta solicitud ni se compartieron datos personales. Cualquier contacto
con ventas, contratación o habilitación facturable requiere instrucción posterior.

## Verificación de esta entrega

Se revisaron fuentes primarias públicas y el adaptador/configuración/código de Hub.
Solo se añadió este informe; no se cambió código ejecutable ni configuración.
No corresponde repetir las suites funcionales por un cambio documental. La última
validación de Control está registrada en `CONTROL-EXCEPCIONES-2026-12-04.md`;
no prueba una integración real con Truora.

## Avance técnico posterior · 7 de diciembre de 2026

Se amplió el adaptador con consulta de resultados `face-recognition`, comprobando
tipo, cuenta e identificador exactos. Se corrigió que la creación documental
aceptara un identificador vacío o malformado. Se conservan únicamente causas
estructuradas e intentos restantes; no mensajes libres, enlaces privados ni
datos biométricos en el objeto normalizado. No clasifica automáticamente los
fallos como fraude/excepción y no activa cuentas.

Contratos revisados: [API facial](https://dev.truora.com/guides/face_validation_api/),
[pasos de validación](https://dev.truora.com/guides/di_validations_steps/) y
[documento/rostro combinado](https://dev.truora.com/guides/validations_sdk_document_face_combined_flow/).
La consulta facial no crea sesión ni acredita por sí sola referencia documental,
prueba de vida o consentimiento. No se usaron umbrales/intentos de ejemplo.

19 pruebas específicas aprobadas con transporte simulado: asociación incorrecta,
tipo/ID ajeno, identificadores malformados, datos contradictorios, motivos no
estructurados, intentos inválidos, conexión deshabilitada y ausencia de reintento
tras POST incierto. Primero se reprodujeron seis fallos del contrato faltante.
Suite general ampliada: **1601 aprobadas**, 288,79s; evidencia
`.pytest_cache/approved-pilot-truora-full.log`, sin regresiones conocidas.

Hub usa actualmente Expo58 / React Native0.88.1. El
[SDK oficial documenta](https://dev.truora.com/guides/validations_sdk_react_native/)
código nativo, inicialización Android temprana y claves SDK temporales. La versión
mínima publicada no demuestra compatibilidad completa con nuestro proyecto.
No se instaló SDK, cambió la captura ni produjo una compilación biométrica.

Siguen pendientes cotización y prueba sin cobro, consentimiento biométrico,
dependencia/compilación nativa, ejecución persistida y autenticación de eventos,
referencia facial verificada, decisión idempotente y validación real autorizada.
`TRUORA_REQUESTS_ENABLED` sigue deshabilitado; no llamadas reales, contratos,
validaciones reales ni gastos. No cerrar VLZ-54/80 por este adaptador.

## Contacto comercial autorizado · 7 de diciembre de 2026

El propietario autorizó enviar la solicitud y facilitó/confirmó datos de contacto,
empresa, país, cargo e industria. El formulario oficial rechazó Gmail y Hotmail;
no mostró confirmación de envío y se cerró. No usar correos desechables ni falsear
un dominio corporativo para sortear esa validación.

Autorizó un canal oficial alternativo y después confirmó explícitamente el
destinatario `support@truora.com`, remitente/respuesta, datos personales y alcance
técnico del mensaje. Este canal figura en la
[documentación de soporte de Truora](https://dev.truora.com/guides/electronic_signature_resources/).
Se envió correo solicitando derivación a ventas, con el cuestionario anterior,
escenarios100/500/1000, precios completos y entorno sin cobro. Envío confirmado
por Gmail como SENT; identificador y conversación `1a2511a67e505a44`.

Los datos personales se compartieron solo con autorización expresa y no se
duplican en el repositorio. Sin documentos, adjuntos, credenciales ni datos de
comerciantes. No se contrató, aceptó precio ni habilitó saldo/servicios. Pendiente
respuesta comercial: el envío no acredita coste, prueba gratuita o integración real.
