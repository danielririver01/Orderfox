## Protección de investigación y diseño — Velzia Marketplace (OBLIGATORIO)

> **Regla principal:** un agente no puede reemplazar silenciosamente una interfaz aprobada, descartar investigación existente ni presentar una pantalla genérica como diseño final. La calidad visual es un requisito del producto, no una mejora opcional.

### Alcance y superficies

Esta política aplica a toda tarea de UX/UI de Velzia Marketplace:

- **Velzia GO:** aplicación del cliente, desarrollada con React Native y Expo.
- **Velzia Hub:** aplicación del comercio en el entorno móvil definido por la arquitectura vigente.
- **Velzia Control:** consola web del operador.

No confundir estas superficies con el SaaS web de Orderfox (Flask/Astro). Consultar `docs/05-MARKETPLACE/ARQUITECTURA-MOVIL.md` y el código real antes de elegir componentes, rutas o tecnologías. **No migrar el stack por razones estéticas.**

### 1. Fuentes de verdad y orden de prioridad

Antes de crear, rehacer o modificar una pantalla, revisar los documentos pertinentes dentro de `docs/05-MARKETPLACE/`:

| Documento | Qué protege |
|---|---|
| `MAPA-PANTALLAS.md` | Pantallas, navegación, identificadores y alcance |
| `BACKLOG.md` | Fases, dependencias y requisitos aprobados |
| `DISENO-UX.md` | Reglas de experiencia e identidad de cada superficie |
| `DESIGN-MD-STITCH.md` | Sistema visual documentado para GO, cuando aplique |
| `ESTUDIO-VISUAL-PREMIUM.md` | Evidencia y recomendaciones visuales de la investigación |
| `ANALISIS-VISUAL-REFERENCIAS.md` | Origen y límites de las referencias visuales |
| `ARQUITECTURA-MOVIL.md` | Stack, separación de aplicaciones y límites de implementación |

Usar las decisiones de identidad y las capturas aprobadas conservadas en el repositorio cuando sean pertinentes. Verificar que cada ruta exista; si falta una referencia, decirlo en lugar de inventar su contenido.

**Jerarquía ante conflictos:** (1) instrucción explícita y más reciente del propietario; (2) decisiones de diseño y alcance aprobadas y documentadas; (3) implementación coherente con esas decisiones; (4) estudios y propuestas aún no aprobadas; (5) gustos del agente, ejemplos externos o valores por defecto de librerías. No declarar «aprobado» algo que el estudio etiquete como «propuesta».

### 2. Prohibido improvisar o degradar el diseño

- No sustituir una composición aprobada por una lista genérica de rectángulos blancos, iconos repetidos o componentes predeterminados solo porque sea más rápido codificarla.
- No modificar sin autorización la jerarquía, navegación, proporciones, paleta, tipografía, tratamiento de fotografías o componentes distintivos definidos para la pantalla.
- No inventar pantallas, flujos, promociones, productos, tarifas ni funcionalidades fuera del mapa y de la fase aprobada. Los datos de demostración deben estar identificados como tales.
- No aplicar automáticamente a GO los patrones de Control, ni trasladar sin adaptación un dashboard web a Hub móvil.
- No confundir accesibilidad y comportamiento correcto con diseño visual premium: **ambos son obligatorios**.
- No instalar un kit UI ni incorporar una dependencia para «modernizar» el diseño sin justificar su compatibilidad y obtener aprobación cuando corresponda.

### 3. Rediseñar desde cero está permitido

**No hay obligación de conservar una interfaz mediocre por el hecho de que ya funcione.** Si el propietario solicita elevar la calidad visual o aprueba un rediseño, el agente puede replantear completamente la composición de esa pantalla, incluso desde cero, sin alterar por ello lógica de negocio, contratos API, permisos ni fases.

Para un rediseño importante:

1. Identificar la pantalla (`GO`, `Hub` o `Control`), su propósito, sus datos y los requisitos existentes.
2. Revisar las referencias internas aprobadas y las investigaciones externas; distinguir lo **observado**, lo **propuesto** y lo **aprobado**.
3. Crear **una propuesta visual de alta fidelidad** que muestre contenido representativo, imágenes, tamaños y jerarquía. No limitarse a una descripción textual ni a un wireframe si se pidió calidad final.
4. Mostrar una comparación breve con la pantalla actual y explicar qué se conserva, qué cambia y por qué.
5. Solicitar aprobación visual **antes de implementar** el rediseño. Una vez aprobado, no volver a decidir el estilo por cuenta propia.

Para correcciones pequeñas dentro de un diseño ya aprobado, ejecutar el cambio solicitado sin imponer un nuevo ciclo de aprobación innecesario.

### 4. Referencias premium e ingeniería inversa responsable

Se permite estudiar demos públicas, capturas, patrones de interacción y sistemas visuales de productos como 6amMart, iFood o Uber Eats para aprender de su jerarquía, distribución, navegación y estados. Documentar la procedencia y las limitaciones de cada hallazgo.

- Adaptar **principios y patrones**, no copiar marcas, recursos gráficos propietarios, código privado ni pantallas completas de terceros.
- Una demo permite comprobar lo visible e interactivo; no demuestra cómo está implementado internamente el backend.
- Medidas estimadas de capturas (`≈`) no son especificaciones definitivas. Convertirlas a dimensiones apropiadas para el dispositivo y validarlas visualmente.
- Astryx u otras bibliotecas pueden servir como referencia de patrones, pero no se copian componentes web a React Native sin adaptación técnica.

### 5. Definición de terminado para una pantalla

Una interfaz solo puede presentarse como terminada si cumple lo siguiente:

- **Fidelidad:** captura de la implementación comparada con la referencia **aprobada más reciente**; las diferencias relevantes se corrigen o se explican.
- **Contenido:** fotografías proporcionadas o autorizadas bien recortadas, textos legibles, alineación consistente y jerarquía reconocible. Si no hay contenido real, usar datos de muestra explícitos sin venderlos como producción.
- **Estados:** normal, carga, vacío y error; también textos largos, ausencia de foto y acciones deshabilitadas cuando aplique. Un estado vacío intencional no es un diseño genérico de toda la pantalla.
- **Móvil:** verificar tamaños táctiles, recortes, navegación inferior, área segura y lo visible antes del primer desplazamiento en un dispositivo/emulador representativo; probar lector de pantalla cuando la tarea afecte accesibilidad.
- **Web:** revisar el comportamiento responsive y la legibilidad de tablas con navegación abierta.
- **Funcionalidad:** no romper flujos, APIs, permisos ni contratos existentes; ejecutar las comprobaciones pertinentes de la superficie editada.

**Compilar o pasar tests no equivale a aprobación visual.** Informar siempre qué se comprobó y qué quedó pendiente. Si no es posible obtener capturas, declararlo explícitamente en lugar de inventar una validación.

### 6. Protocolo de trabajo y entrega a otros agentes

Antes de editar una pantalla, el agente debe poder responder de forma breve:

1. ¿Qué pantalla y qué fase estoy tocando?
2. ¿Qué archivo o captura contiene su diseño vigente aprobado?
3. ¿Qué decisiones están protegidas y cuáles siguen siendo propuestas?
4. ¿Estoy implementando una aprobación existente, corrigiendo un detalle o proponiendo un rediseño?
5. ¿Cómo comprobaré la fidelidad visual y que no haya regresiones?

Al delegar, pasar estas respuestas al subagente. El subagente **no recibe libertad para cambiar decisiones aprobadas** salvo instrucción expresa del propietario. Si encuentra una contradicción material, debe señalar la fuente y proponer una resolución concreta, no sustituir unilateralmente el diseño.

**Al cerrar:** entregar la captura o referencia de comparación, lista concisa de cambios, verificaciones ejecutadas y cualquier diferencia pendiente. Registrar una nueva decisión de diseño en la documentación del proyecto **solo después** de la aprobación del propietario; nunca convertir automáticamente una recomendación de investigación en norma.
