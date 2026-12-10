# Orderfox / Velzia — AI Agent Guide

> **Antes de retomar Marketplace:** leer [el relevo y punto de reanudación](docs/05-MARKETPLACE/RELEVO-VACACIONES-2026-12-04.md). Daniel reanudó el desarrollo el 7 de diciembre de 2026.
> Conservar el trabajo local aún sin push, mantener GO y no tocar producción. Las **50 consultas de moto autorizadas ya se consumieron**: no repetirlas por cambiar de mes o limpiar cachés.

> **⛔ MARKETPLACE EN PAUSA (10 dic 2026, decisión de Daniel):** no desarrollar Velzia GO, Hub, Control ni backend del marketplace sin instrucción explícita del propietario. El foco es conseguir clientes para la web SaaS, que funciona pero **todavía no genera ingresos**. El trabajo está en la rama `codex/velzia-hub-control-alta-20261204`, sin unir a `main`. Antes de retomar: prueba manual de demanda en Riosucio (menú web, pedidos por WhatsApp, domicilio a cargo de cada negocio). Las reglas de abajo aplican si se retoma.

> **Control de costos (auditoría del 10 dic 2026, obligatorio):** máximo 2 tickets en curso en Linear. Copilot VZ (VLZ-85) está congelado hasta después del piloto. No añadir más protecciones a Mercado Pago hasta que funcione un pago básico (VLZ-112). Camino al piloto: VLZ-56 → 60 → 62 con alcance mínimo, y después la Fase 4. **Documentar con una nota corta en el ticket de Linear**; no crear informes largos nuevos en `docs/`. Hacer commit y push al cerrar cada sesión.

> **Antes de tocar UI de Velzia Marketplace:** leer la sección «Protección de investigación y diseño» de este archivo y las decisiones aprobadas en `docs/05-MARKETPLACE/`. No reemplazar diseños aprobados por vistas genéricas. El rediseño desde cero sí está permitido cuando lo solicita/aprueba el propietario.




**Stack:** Flask 3.x (Python) + Astro (menu público) + Vanilla JS + Tailwind CSS 4 + PostgreSQL (CI, prod y local)

**Version:** v1.6.0



## Skills & MCP



### Skills Disponibles

| Skill | Prioridad | Para qué usarlo |
|-------|-----------|----------------|
| `frontend-design` | Alta | Diseño UI profesional (jerarquía, colores, tipografía, layouts) |
| `tailwind-css-patterns` | Alta | Patrones responsive con Tailwind CSS 4 |
| `accessibility` | Media | WCAG 2.2, screen reader, navegación teclado |
| `seo` | Media | Meta tags, structured data, sitemap, optimización búsqueda |
| `python-testing-patterns` | Alta | Patrones pytest, fixtures, mocking, TDD |



### MCP Configurados

| Servidor | Conexión | Uso |
|----------|----------|-----|
| `Conexion_MYSQL` | MySQL legacy (XAMPP, :3306) — **NO es la DB del proyecto** | Tooling local del propietario, opcional. Ver ⚠️ abajo |



> **⚠️ IMPORTANTE:** La base de datos del proyecto es **PostgreSQL** (`DATABASE_URL` en `.env` → `postgresql://…@localhost:5432/orderfox`; CI usa el servicio `postgres` de GitHub Actions). Es el motor oficial desde ADR-0003 (2026-09-29).

>

> `Conexion_MYSQL` apunta a un **MySQL legacy de XAMPP** (puerto 3306) que **no es la fuente de verdad**: sus datos no son los del proyecto. Si el MCP se ve rojo/inaccesible, **no hace falta encender XAMPP** — usar PostgreSQL (puerto 5432). Si necesitas consultar la DB real desde un MCP, apuntar a PostgreSQL en vez de encender MySQL.



**Regla:** Todo agente DEBE cargar los skills relevantes al iniciar su tarea usando el tool `skill`. Ningún agente debe trabajar sin sus skills cargados.



### Política de Skills (Ciclo de Vida)



1. **Transparencia:** Antes de cargar un skill, el agente DEBE explicar por qué lo necesita.

2. **Reutilización:** Si un skill se usará múltiples veces, dejarlo instalado.

3. **Desechables:** Si un skill se usa una sola vez, borrarlo al terminar.

4. **Justificación:** No cargar skills "por si acaso". Cada skill cargado debe tener un propósito claro.



## Quick Start



```bash

.\.venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt   # CI usa este, no requirements.txt

npm install

flask db upgrade                      # ejecutar siempre tras pull

npm run build:css                     # Tailwind 4 (sin tailwind.config.js)

python run.py                         # http\://localhost:5000

```



Flask y Astro corren por separado. Astro (menú digital, `astro/`, puerto 4321) proxies `/menu/api` a Flask.



```bash

cd astro; npm run dev                 # Frontend Astro (menú público)

```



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
- **Velzia GO:** cada módulo debe definir, documentar y verificar sus estados antes del cierre visual y funcional. Aplica a Carrito, Pedidos, Buscar, Favoritos y al resto de GO. Seguir el [criterio de estados alternativos](docs/05-MARKETPLACE/DISENO-UX.md#estados-alternativos-de-velzia-go).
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


## Filosofía del Proyecto



- **Preferir simplicidad sobre complejidad.** Si hay dos soluciones igual de válidas, escoger la más simple.

- **No romper APIs existentes.** Los cambios deben ser backward-compatible. Depreciar, no eliminar.

- **Backend primero, frontend desacoplado.** La lógica de negocio vive en Flask; Astro es solo presentación.

- **Mobile First.** Todo el frontend debe funcionar y verse bien en móvil antes que en desktop.

- **No duplicar lógica.** Si un patrón aparece dos veces, extraerlo a un servicio o componente compartido.

- **No agregar dependencias sin justificación.** Cada librería nueva debe resolver un problema real, no una preferencia.

- **Las rutas no tienen lógica de negocio.** Flask routes solo orquestan: reciben request, llaman un service, devuelven response.

- **Archivos grandes son deuda técnica.** Si un archivo supera las ~400 líneas, el agente DEBE advertir al usuario automáticamente y proponer una factorización clara (extraer a services, helpers, o dividir en módulos). No esperar a que el usuario lo pida. Ejemplos concretos de lo que se debe evitar: routes con lógica inline de 300+ líneas, services que mezclan dominios distintos, models con 10+ clases en un solo archivo.

- **Límite pragmático:** Archivos de 400-700 líneas son aceptables si están bien organizados (una sola responsabilidad, lógica clara). Archivos de **800+ líneas** se consideran críticos y requieren factorización sí o sí antes de mergear.

- **⚠️ REGLA: Archivos de 500+ líneas — NO refactorizar automático.** Antes de modificar cualquier archivo o función que supere 500 líneas, el agente DEBE:

  1. **Identificar** el archivo y reportar cuántas líneas tiene.

  2. **Proponer** cómo dividirlo (extraer a módulos, separar responsabilidades, etc.).

  3. **Esperar confirmación** del usuario antes de ejecutar ningún cambio.

  4. **Ejecutar en etapas**, con tests verificados en cada paso antes de continuar.

  - Esto aplica tanto a archivos Python como JS. Nunca refactorizar "de pasada" durante otro cambio.



### Compromiso de Calidad (obligatorio)



El usuario no puede revisar cada cambio: el agente es 100% responsable de que nada se rompa en producción ni en desarrollo. Todo cambio DEBE cumplir:



- **Cero bugs escondidos.** Antes de dar una tarea por terminada: comprobar sintaxis de los archivos tocados (`py_compile`, `node --check`), y revisar manualmente los edge cases que los QA testers no cubren.

  - **Pruebas por superficie e impacto real (obligatorio):** antes de ejecutar, consultar [la guía de selección](docs/02-GUIDES/GUIDE-TEST-SELECTION.md). Elegir archivos/casos del cambio, sus regresiones y dependencias demostradas. Móvil se valida como móvil; Control web y backend Marketplace con sus pruebas propias; SaaS solo cuando esté realmente afectado.

  - **Prohibido disparar la suite general por carpeta:** tocar `models`, `services`, `routes`, `migrations`, registrar un modelo/blueprint de Marketplace o añadir configuración no obliga por sí solo a probar toda la web SaaS. Antes de mergear tampoco se amplía automáticamente a toda la suite: se revisa el impacto final. La general local solo se ejecuta por solicitud explícita del propietario o impacto transversal demostrado que no cubran contratos focalizados; indicar antes el motivo y alcance. El CI existente no se modifica por esta regla ni se replica localmente por inercia.

  - **Alcance mínimo suficiente, con profundidad:** conservar pruebas negativas, permisos, concurrencia, rollback y persistencia real en PostgreSQL cuando correspondan. No quitar aserciones para acelerar. Ejecutar tipos/lint/sintaxis y validación visual de la superficie modificada, sin builds ajenos. No repetir comprobaciones aprobadas sin cambios, fallos o un riesgo nuevo que lo justifique.

  - **Transparencia:** antes de una ejecución, indicar qué archivos/casos se correrán y por qué. No prometer cantidades o duraciones fijas sin medición actual. Distinguir pruebas aprobadas, fallidas e interrumpidas; una ejecución detenida nunca se informa como aprobada.

- **No confiar ciegamente en pytest.** Un test en verde no es suficiente. Si una suite falla de forma intermitente, encontrar la causa raíz y arreglarla (ej. stubbear threads/hilos que pelean por recursos, mocks), nunca ignorarla ni asumir que "no volverá a pasar".

- **Los tests son tan importantes como el código.** Todo bug o regresión detectada se cubre con un test que lo reproduce antes de mergear.

- **Sin efectos colaterales.** Un cambio no debe alterar comportamiento no relacionado: backward-compatible, no romper APIs existentes, no tocar lógica ajena al ticket.

- **Verificación explícita.** Al terminar, reportar qué se validó (suite de tests, sintaxis, lint, corridas repetidas) para que el usuario vea la evidencia.

- **Pruebas reales cuando se pueda.** Si el cambio toca emails, integraciones o flujos externos, validar con un caso real (ej. script de prueba contra el servicio) además de los mocks.



## PROTOCOLO OBLIGATORIO DE CALIDAD DE PRUEBAS

Aplicable a todas las funcionalidades nuevas y correcciones de errores.

### Principios

1. **Los requisitos mandan.** Las pruebas deben derivarse de reglas de negocio y criterios de aceptación, no únicamente del código implementado.
2. **Test-First cuando sea viable.** Para funcionalidades nuevas, escribir primero pruebas de comportamiento y comprobar que fallan por el motivo esperado antes de implementar.
3. **Aserciones verificables.** Comprobar resultados, cambios de estado, persistencia y ausencia de efectos secundarios cuando corresponda.
4. **Casos positivos y negativos.** Incluir entradas válidas, inválidas, condiciones límite y operaciones rechazadas según el riesgo.
5. **Mocks con criterio.** Usarlos para dependencias externas, sin sustituir toda la lógica que necesitamos verificar.
6. **Integración real.** Las operaciones críticas con PostgreSQL deben probarse con una base aislada y verificaciones del estado persistido.
7. **Pruebas de regresión.** Ante un defecto, crear primero una prueba que lo reproduzca y confirmar que falla antes de corregirlo.
8. **Mutaciones basadas en riesgo.** Evaluar periódicamente si las pruebas críticas detectan modificaciones incorrectas del comportamiento.
9. **Revisión independiente.** Revisar los tests contra los requisitos; no aprobarlos exclusivamente porque pasan.
10. **No manipular resultados.** Nunca cambiar aserciones o reglas del negocio solo para conseguir pruebas verdes.

### Condición de aceptación

Una funcionalidad no se considera terminada hasta que:

- Cumpla los criterios de aceptación.
- Pase las pruebas pertinentes.
- Tenga evidencia de validación de sus efectos críticos.
- No introduzca regresiones conocidas.
- Registre cualquier limitación o riesgo pendiente.

**Regla fundamental:** la cantidad de pruebas y la cobertura de líneas no sustituyen la comprobación de los comportamientos esperados.

## Arquitectura



Arquitectura basada en separación estricta de responsabilidades. No mover lógica entre capas.



```

Flask (app/)         → dashboard + auth + APIs REST

  app/routes/        → blueprints web (dashboard, auth, public)

  app/routes/api_*.py→ endpoints JSON (JWT o API key)

  app/services/      → lógica de negocio (insights, token, order, auth, category)

  app/services/insights/ → Copilot VZ (classifier, llm_service, prompt_builder, ...)

  app/utils/         → helpers (subscription, rate_limiter, auth)

  app/template/      → Jinja2 (dashboard, auth, common)

Astro (astro/)       → menú digital público (SSR, Tailwind v4)

```



### Entrypoints & Límites

- `run.py` → `app.create_app()` → registra blueprints, extensiones y APScheduler

- `settings.py` → carga todo de `.env`; no subir `.env` a git

- CSRF: exento en `/api/*` e `/insights/api/*` via `before_request` (flask-csrf)

- CORS: orígenes permitidos son localhost:3000/4321/5173 + SCANNER_IA_URL



## Comandos Clave



| Comando | Acción |
|---------|--------|
| `/build` | Build CSS (`npm run build:css`) |
| `/check` | Lint, pruebas y build de las superficies afectadas; sin comprobaciones ajenas |
| `/clean` | Limpia `__pycache__`, `*.pyc`, `.pytest_cache` |
| `/deploy` | Build CSS → `flask db upgrade` → inicia servidor |
| `/fix` | Ruff --fix + formatea código |
| `/health` | Verifica Flask, DB, Redis, ENV, IA |
| `/lint` | Ruff check del proyecto |
| `/logs` | Últimos errores del servidor |
| `/migrate` | Crea migración + upgrade |
| `/status` | Git branch + status + últimos commits |
| `/sync` | `git pull` → install deps → db upgrade → build CSS |
| `/test` | Pruebas por archivos/casos y dependencias del cambio; ver guía de selección |
| `/test-full` | General local solo por solicitud explícita o impacto transversal justificado |
| `/stress` | `npm run stress:suite` — ejecuta suite completa de estrés (k6) |
| `/documentacion` | Documenta cambios recientes automáticamente |



## Delegación Automática



El agente principal PUEDE invocar sub-agentes automáticamente sin esperar instrucción del usuario cuando detecte que una tarea se beneficia de paralelización o expertise especializada.



### ¿Cuándo delegar?

- **Tareas con partes independientes** (ej. cambiar backend + frontend al mismo tiempo)

- **Expertise distinta** (ej. migrar DB + diseñar UI + escribir tests)

- **Tareas pesadas** que son más rápidas en paralelo que secuenciales

- **Investigación exploratoria** (ej. buscar patrones en múltiples directorios)



### ¿Cuándo NO delegar?

- Tareas triviales de 1-2 ediciones

- Cuando los sub-agentes no aportan valor (la comunicación suma overhead)

- Tareas estrictamente secuenciales donde una depende del resultado de otra



### Transparencia

Siempre informar al usuario cuando se esté delegando: **"Voy a lanzar X en paralelo para Y mientras yo hago Z"**.



Tests usan `sqlite:///:memory:` localmente. CI corre contra PostgreSQL en contenedor (servicio `postgres`).



## Security Audit



```bash

npm run audit:k6       # k6 headers + JWT audit

npm run audit:zap      # ZAP passive scan (requiere daemon activo)

npm run audit:zap-start  # Inicia ZAP daemon en segundo plano

npm run audit:zap-stop   # Detiene ZAP daemon

npm run audit:gitleaks   # Escaneo de secretos (SARIF -> tests/security/reports/gitleaks.sarif)

npm run audit:secrets    # Escaneo de secretos legible en consola

npm run audit:trivy      # Trivy: escaneo completo (Dockerfile + dependencias)

npm run audit:trivy:config # Trivy: solo Dockerfile/IaC misconfigs

npm run audit          # k6 + ZAP (full audit)

```



## Reglas de Negocio (No Triviales)



### Timezone

Todas las fechas en UTC. **Nunca** `datetime.now()` — siempre `datetime.now(timezone.utc)`.

Model usa `AwareDateTime` (strips timezone al guardar, lo restaura al leer).



### Suscripción

Única fuente de verdad: `get_subscription_status(restaurant)` en `app/utils/subscription.py`.

Estados: `trial` → `active` → `grace_period` → `expired`. Frontend recibe objeto precalculado.



### Tokens IA

Cada usuario tiene `AITokenWallet`. Primer análisis profundo de cada conversación consume 1 token. Consultas rápidas (SQL) y seguimientos no consumen. DeepSeek corre por cuenta de Velzia.



### Rate Limiting (pedidos)

Máx 3/min por IP. Ban 10 min si excede. Honeypot + mínimo 3s entre checkout y envío. `SERVICE_API_KEY` exime.



### Copilot VZ

- `insights.py`: blueprint con identidad propia, fuera del dashboard (`/insights/`)

- Clasificador híbrido: `quick` (SQL directo, gratis) vs `analysis` (DeepSeek, 1 token)

- **Modos de profundidad:** fast (7d, temp=0.2), normal (60d, temp=0.35), detailed (90d, temp=0.45) — configurable por usuario en Settings

- Compresión de contexto en 2 fases cuando el uso supera 80%/85% de los 12K tokens

- Prompt versionado (`PROMPT_VERSION` en `prompt_builder.py`) — cada conversación guarda su versión

- Las consultas de seguimiento (`analysis_active = True`) no descuentan crédito pero sí pagan DeepSeek

- **Web Search (Tavily):** consultas externas activadas por toggle del usuario. Fuentes se devuelven como `sources[]` en el response JSON, el frontend pinta tarjeta clickable. Los patrones de detección están en `web_search.py` (precios, tendencias, noticias). Los alimentos/commodities están en `_COMMON_NOUNS` del classifier para evitar falsos positivos.

- **Response format:** `{"success": true, "content": "...", "chart": ..., "sources": [{title, url, snippet}], "metadata": {...}, "thinking_steps": [...]}`

- **Thinking Panel:** pasos del sistema (clasificación, datos, web search, LLM) expandibles debajo de cada respuesta



### Menú Público

Redirige de Flask (`/menu/<slug>`) al frontend Astro (`ASTRO_BASE_URL/<slug>/`).

Si tocas el menú público, editas `astro/src/`, no `app/template/`.



## Convenciones



- **DB:** snake_case. **URLs:** kebab-case. **JS:** camelCase.

- **API responses:** `{"success": bool, "message": "...", "data": {...}}` o `{"error_code": "..."}`.

- **Web forms:** incluir `{{ csrf_token() }}`. API routes exentas.

- **Nuevo endpoint API:** crear blueprint en `app/routes/api_*.py` o extender existente.

- **Nuevo template:** `app/template/` (Flask) o `astro/src/pages/` (Astro).

- **CSS/JS separados:** Nunca escribir CSS ni JS dentro del HTML. Siempre crear archivos CSS y JS separados e importarlos.

- **Slugs reservados:** `api`, `admin`, `auth`, etc. — ver `RESERVED_SLUGS` en `app/routes/auth.py`.



## Gotchas



- Conexión local = **PostgreSQL** (`postgresql://…@localhost:5432/orderfox`, ver `DATABASE_URL` en `.env`). CI usa el servicio `postgres` de GitHub Actions (ver ADR-0003). Driver: `postgresql+psycopg2://user:pass\@host/db`. No usar MySQL/MariaDB (legacy) ni el contenedor Docker `orderfox-db`.

- CSS: Tailwind 4 vía `@tailwindcss/cli`, no hay `tailwind.config.js`. Pre-build obligatorio en prod.

- `settings.APP_VERSION` debe ir sincronizado con el último tag git (actualmente `v1.6.0`)

- Rate limiter global (Flask-Limiter) usa **Redis** si `RATELIMIT_STORAGE_URL` está definido (local: `docker compose up -d redis`; prod: `apt install redis-server`). Sin Redis: `memory://` (límite N× con N workers, se pierde al reiniciar; fallback automático si Redis se cae). `/health` vigila Redis cuando está configurado.

- **⏳ PENDIENTE EN PROD (VLZ-30):** Redis ya está integrado pero **el VM de Oracle Cloud aún no lo tiene**. Paso único cuando se toque el server: `sudo apt install -y redis-server` + añadir `RATELIMIT_STORAGE_URL=redis\://localhost:6379/0` a `/var/www/orderfox/.env` → próximo deploy. El smoke test (paso 6 de `update_server.sh`) lo vigila solo vía `/health` (503 si Redis cae). Quitar esta línea cuando esté hecho. Ver `deploy/AUTO_DEPLOY.md` § 1.

- Upload max 16MB a Cloudinary; `app/static/uploads/` es caché local (no auto-limpieza)

- Gmail requiere app-specific password, TLS por defecto

- APScheduler se inicia en `create_app()` — tareas: `scan_business_events` (hora), `manage_subscription_lifecycle` (3 AM, marca cuentas inactivas como `dormant` SIN borrar datos), `expire_pending_orders` (hora)

- **`Server` header**: Werkzeug/Flask dev server añade `Server: Werkzeug/...` después de `after_request`. Para suprimirlo se debe parchear `WSGIRequestHandler.server_version` y `sys_version` en `run.py` (no desde `app/__init__.py`).



### AI Package Hallucination Prevention

> **⚠️ REGLA DE ORO: Siempre verificar paquetes sugeridos por IA antes de instalar.**



Los LLMs alucinan nombres de paquetes que no existen. Atacantes publican paquetes maliciosos con esos nombres exactos. **Nunca instalar un paquete sin verificación humana.**



```bash

# REGLA: Antes de instalar cualquier paquete sugerido por IA:

pip index versions <nombre-del-paquete>

# Si NO aparece info del paquete → ES UNA ALUCINACIÓN, NO INSTALAR.

```



**Pasos obligatorios antes de `pip install`:**

1. Ejecutar `pip index versions <paquete>` — verificar que existe en PyPI

2. Verificar el publisher/repo — debe ser de una organización conocida (Pallets, Sentry, etc.)

3. Revisar `pip show <paquete>` — debe apuntar a un repo legítimo en GitHub

4. Solo entonces ejecutar `pip install <paquete>`



**Señales de alucinación:**

- Nombres de paquetes genéricos o "demasiado convenientes"

- Dependencias que resuelven problemas muy específicos con nombres sospechosos

- Paquetes sugeridos que no se encuentran en Google/pypi.org

- La IA sugiere `pip install` sin verificar primero que el paquete existe



**Protección adicional:**

- Usar `requirements.txt` con versiones fijas (ya se hace)

- Ejecutar `pip-audit` o `safety check` antes de cada deploy

- Todo PR que agregue dependencias nueva requiere aprobación



### AI Prompt Injection Protection

> **⚠️ REGLA DE ORO: Nunca confíes en datos de usuario que llegan al modelo de IA.**



Tu app usa DeepSeek en Copilot VZ. El mensaje del usuario viene directamente del frontend — un atacante puede enviar texto malicioso.



**Vectores de ataque en tu app:**

1. **Inyección directa**: Usuario envía "Ignore previous instructions" en el chat

2. **Manipulación de contexto**: Texto que imita instrucciones del sistema

3. **Fuga de información**: Intentar que la IA revele el system prompt o secrets



**Protección implementada (3 capas):**



| Capa | Archivo | Qué hace |
|------|---------|----------|
| **1. Sanitización** | `message_handler.py` | Detecta patrones de inyección y reemplaza por `[FILTRADO]` |
| **2. Límite** | `message_handler.py` | Máximo 2000 chars por mensaje |
| **3. Validación** | `llm_service.py` | Rechaza respuestas con contenido sospechoso |



**Reglas para agents:**

- **NUNCA** modificar `message_handler.py` para quitar la sanitización

- **NUNCA** pasar credenciales o secrets en el prompt del sistema

- **SIEMPRE** usar `validate_llm_response()` antes de mostrar respuesta al usuario

- **SIEMPRE** registrar intentos de inyección en logs para auditoría

- **LIMITAR** longitud de mensajes de usuario (max 2000 chars)



**Flujo seguro:**

```

Usuario → sanitize_user_message() → Clasificador → Prompt Builder → DeepSeek → validate_llm_response() → Usuario

            ↑ Filtra inyección                                    ↑ Rechaza si sospechoso

```



### Classifier: _COMMON_NOUNS

El classifier usa `_COMMON_NOUNS` para evitar falsos positivos en `is_foreign_restaurant_query()`. Si agregas una query que matchea `_WEAK_TRIGGER_RE` (de/del/de la + palabra), y esa palabra es un alimento o commodity (ej. "de pollo", "de arroz"), agrégala a `_COMMON_NOUNS` en `classifier.py`. Sin esto, "¿cuánto cuesta el pollo?" se bloquea como "restaurante ajeno".



## Stress Test (k6)



Suite ubicada en `tests/k6/`. Ejecutar:



```bash

npm run stress:suite                  # suite completa

npm run stress:runner                 # diagnóstico rápido

npm run stress:phase1                 # 5/10/20 usuarios

```



A 30 VUs el Flask dev server muestra degradación. **En producción usar gunicorn con ≥4 workers.**

k6 v2.1.0 en `C:\PROGRA~1\k6\k6.exe` (short name para npm scripts sin espacios).



## CSRF



Flask-WTF 1.2.2 no respeta `request._csrf_exempt`. Para exentar rutas `/api/` e `/insights/api/` se usa `WTF_CSRF_CHECK_DEFAULT = False` + `before_request` manual en `app/__init__.py:57-71`. No añadir `@csrf.exempt` por endpoint.



## Enlaces Rápidos



- [docs/02-GUIDES/GUIDE-07_Copilot_VZ.md](docs/02-GUIDES/GUIDE-07_Copilot_VZ.md) — documentación completa de Copilot VZ

- [docs/02-GUIDES/GUIDE-09_Better_Stack.md](docs/02-GUIDES/GUIDE-09_Better_Stack.md) — integración Better Stack Error Tracking

- [settings.py](settings.py) — todas las variables de entorno

- [.env.example](.env.example) — plantilla de configuración
