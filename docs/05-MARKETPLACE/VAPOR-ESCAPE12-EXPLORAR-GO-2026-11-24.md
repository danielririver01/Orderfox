# Explorar — vapor con escape máximo de 12 px

24 de noviembre de 2026. El propietario autoriza mejorar la aproximación al vídeo de referencia y permitir hasta 12 px fuera del círculo, sin cambiar el diseño de Explorar. **Versión aprobada por el propietario; parte visual cerrada el 24 de noviembre de 2026.**

Tras revisar la grabación, el propietario confirmó: «Apruebo esta versión del vapor y damos por cerrada la parte visual». Se conserva la intensidad actual, más perceptible en la hamburguesa y más discreta en la parrilla; el café del escenario continúa sin vapor porque no está seleccionado. Esta aprobación no implica nuevas selecciones, aumentos de intensidad ni cambios de diseño. La comprobación en dispositivos físicos permanece pendiente.

## Ajuste

Se reutilizan los tres PNG existentes. Se eleva el origen de las capas para que el vapor se lea sobre el alimento y ascienda hacia el borde superior. La opacidad aparece antes, con máximos de 0,42/0,26/0,16 multiplicados por el alfa de cada PNG; la deriva sigue siendo pequeña y los ciclos son de 2900/3300/3700 ms. No se añaden nubes, partículas ni dependencias.

La fotografía conserva su tamaño y radio. El vapor se coloca dentro de una máscara circular concéntrica con márgenes de 12 px: diámetro del círculo más 24 px. `overflow: hidden` de esa máscara limita el escape en cualquier dirección; no se trata solo de recortar a un rectángulo. Se conserva la observación del círculo del producto para pausar fuera del viewport.

No se modifican las dimensiones del escenario, el fondo, el halo, el texto, la fotografía, los destinos, la flotación ni los tiempos de cambio de producto. Se mantienen selección explícita por datos del escenario, fotografía requerida, foco, aplicación activa y movimiento reducido. No se infiere temperatura por nombres ni se modifica el backend.

## Archivos y validación

- `mobile/apps/clientes/components/explore-showcase.tsx`: permite la superposición y añade la máscara circular ampliada.
- `mobile/apps/clientes/components/product-steam.tsx`: ajusta origen, ascenso, opacidad y ciclos del vapor.
- `tests/browser/go_product_steam.cjs`: verifica la máscara, sus dimensiones y el límite de 12 px en tres anchos. Espera a que la observación de visibilidad se estabilice después de redimensionar.
- Este documento y nota en el informe anterior.

La comparación de hashes identifica únicamente esas dos fuentes de producción modificadas entre los 108 archivos de GO examinados; las otras 106 permanecen idénticas, incluidas las fotografías y texturas. Evidencia: `scope-verification.json` de la carpeta de artefactos.

La ejecución final terminó con salida 0: **10 grupos aprobados y cero errores JavaScript registrados**. Incluye PNG cargados, movimiento real de opacidad/transformaciones, máscara circular con 12 px máximos a 320/390/768 px, pausa fuera del viewport, reanudación, selección explícita, producto no seleccionado aunque su nombre contenga «caliente», cambio de producto, movimiento reducido inicial y dinámico, ausencia de fotografía y grabación real.

TypeScript de clientes aprobado; `node --check` del contrato y `git diff --check` de los archivos editados sin errores. No se repiten la suite Python ni la exportación nativa completa: no hay cambios de backend, dependencias o recursos. No se realizaron commits ni push.

## Grabación obligatoria

- [Antes/después y detalle ampliado](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-steam-escape12-20261124/revision-vapor.html).
- [Nuevo vídeo completo, 14 segundos](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-steam-escape12-20261124/explorar-vapor-12px.mp4).
- [Detalle del mismo vídeo](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-steam-escape12-20261124/explorar-vapor-detalle.mp4).

Grabación de la implementación ejecutándose en Expo web: H.264, 390 × 844, 14 segundos. El detalle únicamente recorta y amplía; no cambia contraste, opacidad o velocidad ni añade vapor en posproducción. La hamburguesa y parrilla de demostración tienen selección explícita; el café no.

El arnés utiliza Chromium, API sintética interceptada en 5999, Expo QA local 8087, `EXPO_NO_DOTENV=1`, `EXPO_OFFLINE=1` y una clave de sesión sintética. No se usaron cuentas o bases comerciales. El servidor QA se detuvo al terminar.

El efecto es más perceptible sobre la parte superior del alimento, pero no se declara equivalente al vapor del vídeo de referencia ni fotorealista. El fondo claro y el tamaño del círculo siguen limitando su lectura. No se validaron interacción ni FPS en dispositivos Android/iOS físicos. El propietario aceptó el resultado visual observado en la grabación; esas limitaciones técnicas se mantienen registradas.
