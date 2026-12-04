# Implementación del tema aprobado · 3 de diciembre de 2026

> Registro histórico del tema. El propietario reanudó posteriormente el alta de Hub;
> consultar [implementación y decisiones vigentes del 4 de diciembre](../alta-hub-implementacion-2026-12-04/README.md).

**Alcance:** identidad grafito/blanco frío/lima de Hub, Control y Rider autorizada
por Daniel en este chat. No se reanuda automáticamente la cola de Linear pausada,
ni se cierran los tickets funcionales por completar este trabajo visual.

[Capturas de implementación](implementacion/index.html) ·
[Referencia aprobada](index.html) · [Captura aprobada conjunta](capturas/familia-grafito-lima.png).

## Cambios aplicados

- Tokens, tipografía local y marco móvil propios en `mobile/packages/ui/src/operations-*`.
  Se consumen por importación explícita desde Hub/Rider. No se cambian la paleta,
  `AppFrame`, `AppVersionGate` ni los archivos de GO. Cada app pasa su apariencia
  al gate existente; Hub declara apariencia clara y Rider fondo grafito.
- Hub implementa M01 con fotografía existente, mensaje, beneficios y CTA de la
  nueva familia. El componente acepta una acción real cuando el alta se integre.
- Rider implementa el estado inicial sin ofertas y deja `RiderOfferCard` con el
  diseño R05 listo para consumir datos. La tarjeta recibe pago propio, ruta, tiempo,
  vencimiento y callbacks. Deshabilita aceptación/rechazo al vencer o confirmar;
  no tiene datos de muestra en la aplicación ni asigna entregas por sí misma.
- Control estrena una consola web independiente en
  `/api/v1/marketplace/operator/control`, con estilos separados del SaaS. Una sesión
  Flask existente debe corresponder a un operador; anónimo recibe 401 y otro rol 403.
  La página obtiene un JWT propio de 15 minutos, solo en memoria, para consumir las
  API privadas existentes. No se guardan tokens ni documentos en localStorage.
- Cola y revisión usan expedientes/perfiles unidos por `restaurant_id`; la
  asociación aditiva ya existente localmente se conserva y valida. Las categorías
  se muestran por nombre y el pin como latitud/longitud. La búsqueda solo filtra
  la consulta actual, cuyo límite de expedientes es 100.
- Control carga cuatro evidencias privadas, muestra imágenes aisladas y permite
  descargar documentos. Los PDF se descargan para revisión en vez de depender de
  un visor embebido no verificado. Se revocan los enlaces temporales al cerrar/salir.
- Comprobaciones inicialmente vacías, motivo obligatorio, confirmación/cancelación,
  resultados de servidor y tratamiento de errores/vacío/sesión vencida. Si una
  respuesta de escritura es incierta, se impide reenviar hasta volver y consultar.

Se reutiliza `expo-font` 58.0.11 ya instalado y usado por GO/Expo; `ui` declara su
peer existente. No se instalaron paquetes ni se cambió la resolución del lockfile.
`npm ci --dry-run --ignore-scripts --offline --no-audit --no-fund` confirmó que el
lock existente satisface el árbol actual. Fuentes y fotografía se copiaron al
paquete compartido, sin importar desde otra aplicación.

## Fidelidad y diferencias explícitas

| Superficie | Conservado de la referencia aprobada | Diferencia de implementación |
|---|---|---|
| Hub | Fondo claro, grafito/lima, Plus Jakarta Sans, fotografía con rótulo, titular y beneficios | No existe aún el alta completa en la app. El CTA está deshabilitado y explica su disponibilidad; no simula registro. Beneficios usan marcas tipográficas en lugar de los iconos de la maqueta. Recorte fotográfico adaptado a React Native. M03 sigue pendiente de integración. |
| Rider | Grafito frío, lima, tipografía, jerarquía de R05 en componente reutilizable | La entrada real muestra ausencia de ofertas, no la oferta sintética aprobada. R05 aún no está conectado al motor de despacho ni validado visualmente en ejecución; no se finge disponibilidad, vencimiento de servidor ni entrega asignada. |
| Control | Navegación grafito, selección lima, área clara, tabla y revisión | Datos de API, sin ejemplos en producto. Módulos no implementados se identifican como próximos. Detalle usa dos columnas en escritorio y una en móvil. PDF descargable. Capturas usan un comercio sintético, no datos comerciales. |

La referencia aprobada queda intacta en `capturas/`. Las capturas reales se
conservan separadas en `implementacion/`: Hub/Rider son Expo web a 390 × 844;
Control es Flask a 1440 × 1040 y su detalle estrecho a 320 px. Se inspeccionaron
las capturas; no equivalen a validación en dispositivos físicos.

## Evidencia ejecutada

| Comprobación | Resultado |
|---|---|
| Test-first de acceso al shell Control | Dos fallos iniciales 404 antes de implementar; dos aprobadas después |
| Regresiones de enlace expediente/comercio | Tres aprobadas; incluye permisos y OpenAPI |
| Suite Python completa aislada | **1488 aprobadas**, 2235 advertencias, 411,54 s |
| Ruff y `py_compile` de Python afectado | Sin errores |
| Sintaxis JS de módulos y runner | Sin errores; módulos comprobados con `node --input-type=module --check` |
| TypeScript de las tres apps | Aprobado |
| Exportaciones Expo de Hub y Rider | Web, Android e iOS aprobadas; no se publicaron builds |
| Navegador de apps exportadas y Control aislado | **15 grupos aprobados**, sin errores JS |
| Anchos verificados | Apps: 320/390/1440; detalle Control: 320/768/1440 |
| Aislamiento visual de GO | `git diff --exit-code` de GO y UI compartida preexistente sin diferencias |

Los grupos de navegador verifican CTA de Hub deshabilitado, ausencia de ofertas
ficticias en Rider, no desbordamiento, acceso de operador, búsqueda con tildes y
texto HTML, documentos privados y revocación de enlaces, checks no seleccionados,
observación propuesta/cancelación, decisión incierta sin reenvío, aprobación real
persistida contra servidor sintético y distinción sesión vencida/vacío.

Los guardas de la suite completa bloquearon tres intentos de red y seis de base
no segura provocados por las pruebas de aislamiento; no se usó PostgreSQL local
ni producción. La fixture de navegador usa SQLite temporal y correo simulado.
No hay cambios de persistencia ni migraciones en este trabajo; no se añadió una
prueba PostgreSQL nueva para la presentación del shell.

Artefactos de pruebas: `.pytest_cache/operations-theme/` y
`.pytest_cache/operations-theme-full.log`. Runner reproducible:
`python -m tests.browser.operations_theme_server` y, con Playwright/Chromium
existentes configurados, `node tests/browser/operations_theme.cjs`.

## Pendientes ajenos al cierre del tema

No se completan onboarding, firma/OTP en Hub, autenticación móvil de comercios o
repartidores, motor de ofertas, navegación GPS, reclamos ni tablero. Permanecen
pendientes los recorridos/pantallas y AC de sus respectivos tickets. Se conserva
la revisión manual del piloto y todos los contratos del backend.

Faltan lector de pantalla, dispositivo/emulador representativo y ejecución visual
de R05 con datos del motor real. No se declara aprobación visual de esas capacidades.
No hubo commits, push, cambios de producción ni modificaciones a GO o al tema SaaS.
