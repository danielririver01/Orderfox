# Velzia GO — carrusel y tarjetas editoriales

> Actualización posterior del propietario: el carrusel superior pasa a cuatro tarjetas independientes 5:4. Sus medidas y cantidad anteriores quedan sustituidas por [CARRUSEL-INICIO-5X4-GO-2026-11-23.md](CARRUSEL-INICIO-5X4-GO-2026-11-23.md). La fila editorial vertical es otro componente y se conserva.

Implementación del 23 de noviembre de 2026, según la misión explícita del propietario. La instrucción más reciente distingue tres componentes: carrusel superior, nueva fila editorial y tarjetas informativas existentes de comercios. Esta entrega aplica esa distinción en Inicio; no reemplaza las tarjetas de Explorar, Buscar ni la tienda.

## Referencias y resultado visual

Se estudiaron las dos imágenes adjuntas antes de editar los componentes. Se adoptaron fotografías gastronómicas protagonistas y títulos breves. No se copiaron la identidad roja, logotipos, descuentos, composiciones exactas ni marcos de Instagram presentes en las referencias.

La galería local reúne las referencias, el antes/después de seis escenarios, las tres posiciones del carrusel, recortes de las tarjetas, la sección informativa conservada y capturas de tres anchos:

- [Revisión visual consolidada](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-premium-cards-20261123/revision-editorial.html).
- [Inicio antes/después](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-premium-cards-20261123/inicio-antes-despues.jpg).
- [Referencias frente a tarjetas implementadas](C:/Users/danie/.codex/visualizations/2026/11/18/01a1ef55-507b-7732-b9db-2553e0aa9b1d/go-premium-cards-20261123/referencias-y-resultado.jpg).

Las capturas utilizan datos de demostración o sintéticos; no acreditan comercios ni ofertas de producción. Los artefactos se conservan fuera del repositorio y sus enlaces corresponden a este equipo.

## Comportamiento implementado

**A. Carrusel superior:** exactamente tres posiciones configuradas mediante una tupla independiente del componente. Altura 180 dp, radio 22 dp, desplazamiento horizontal por gesto, ajuste por página e indicadores pulsables. No hay reproducción automática. Se conserva la posición activa al cambiar el ancho.

Las piezas presentan descubrimiento general, el primer comercio del orden ya recibido y una categoría de café cuando existe en la respuesta. Se utilizan nombre, foto e identificador reales recibidos; no se modifica el ranking. Sin datos se conservan piezas genéricas de descubrimiento con destinos existentes. No se inventan descuentos, disponibilidad, tiempos de entrega ni condiciones comerciales.

**B. Fila editorial:** aparece inmediatamente después del carrusel, antes de las categorías. Componente reutilizable con fotografía completa, recorte proporcional `cover`, título breve sobre degradado oscuro y toda la tarjeta pulsable. Relación 3:4, 140 × 186,67 dp o 150 × 200 dp cuando el ancho permite la variante, separación 12 dp y radio 20 dp. En 390 px se ven dos tarjetas y una parte de la tercera. Desplazamiento horizontal libre, sin cuadrícula ni botones interiores.

Las tres selecciones son descubrimientos de sabores, café y postres. Las fotografías Unsplash ya usadas como referencias en GO se solicitan a 900 × 1200 con recorte proporcional. Son contenido editorial genérico, no fotografías atribuidas a comercios concretos ni ofertas comerciales. Los destinos son Explorar y búsquedas existentes. No se añaden precios, calificaciones, insignias ni descuentos.

**C. Comercios:** se conserva el componente informativo de Inicio, así como los componentes de las otras vistas. Se mantienen Plus Jakarta Sans, paleta, navegación y funciones existentes. No se introducen nuevas secciones en otras pantallas.

La configuración está en `mobile/apps/clientes/lib/home-promotions.ts`. El carrusel recibe tres piezas; la fila recibe elementos y título por propiedades. Cambiar el contenido no exige modificar sus componentes. No se incorpora un CMS ni un nuevo contrato API.

## Archivos de esta misión

| Archivo | Cambio |
|---|---|
| `mobile/apps/clientes/app/index.tsx` | Integra A y B conservando el resto de Inicio. |
| `mobile/apps/clientes/components/product-photo.tsx` | Explicita `resizeMode="cover"`, que ya era el comportamiento predeterminado. |
| `mobile/apps/clientes/components/promo-carousel.tsx` | Nuevo carrusel reutilizable de tres posiciones. |
| `mobile/apps/clientes/components/editorial-cards.tsx` | Nuevas tarjeta y fila editoriales reutilizables. |
| `mobile/apps/clientes/components/photo-shade.tsx` | Sombreado con primitivas RN existentes, sin dependencias nuevas. |
| `mobile/apps/clientes/lib/home-promotions.ts` | Configuración y adaptación del contenido disponible. |
| `tests/browser/go_catalog_fixtures.cjs` | API sintética y bloqueo de destinos externos no permitidos. |
| `tests/browser/go_catalog_presentation.cjs` | Contratos de gestos, proporciones, navegación y regresión. |
| Este documento | Evidencia, resultados y limitaciones. |

Los cambios anteriores del árbol de trabajo pertenecen a otras misiones. No se hicieron commits, push, cambios de backend, reglas de negocio, contratos API, Rider, Hub ni dependencias.

## Validación ejecutada

1. **Prueba previa:** el contrato inicial falló con cero tarjetas frente a las tres requeridas, antes de la implementación. Evidencia: `contracts-red.log` en la carpeta de artefactos.
2. **Contratos de navegador:** ejecución final con salida 0, **14 grupos aprobados y cero errores JavaScript registrados**. Comprueban tres posiciones, ausencia de avance automático durante la observación, gestos táctiles 1→2→3→2, indicadores, conservación al redimensionar, sección editorial separada e inmediata, destinos de categoría/comercio, proporción y ausencia de desbordamiento a 320/390/768 px, navegación de productos, agregado al carrito existente, opciones, desplazamiento editorial y pulsación de la tarjeta completa. Comprueban además respuestas vacías, errores y ausencia de foto del comercio. Evidencias: `contracts.log`, `contracts.json` y capturas.
3. **TypeScript:** `npm run typecheck` desde `mobile/`, aprobado para clientes, comercios y repartidores.
4. **Exportación de producción:** Expo exportó web, Android e iOS con salida 0, usando la configuración normal y sin el alias sintético de QA. Tiempos de empaquetado registrados: web 51,177 s, iOS 64,722 s y Android 78,452 s; son tareas solapadas, no duraciones sumables. Evidencia: `build-all.log` y `export-all/`.
5. **Revisión de alcance:** de 35 fuentes existentes de GO capturadas al comenzar, 33 permanecen idénticas y solo cambian Inicio y ProductPhoto. Los cinco escenarios ajenos a Inicio conservan texto, geometría y fuentes en la comparación capturada. Evidencia: `baseline-hashes.json` y `scope-verification.json`.
6. **Sintaxis y diferencias:** `node --check` en ambos archivos CJS y `git diff --check` sobre los archivos de esta misión.

El escenario de agregado rápido requirió corregir la fixture de dos a tres productos para disponer simultáneamente de un destacado directo y otro con opciones según el comportamiento existente. No se modificó producción para resolver ese fallo del escenario de prueba.

## Entorno de ejecución y reproducción

El navegador usó Expo web en `127.0.0.1:8087`, identidad sintética y API interceptada en `127.0.0.1:5999`. La fixture impide peticiones a otros destinos, salvo las fotografías públicas de Unsplash, almacenadas en caché para las capturas. No se arrancó un backend ni se utilizaron cuentas comerciales o bases de datos.

Para repetir los contratos hace falta iniciar el mismo servidor QA con `EXPO_NO_DOTENV=1`, `EXPO_OFFLINE=1`, API local 5999 y alias de Metro exclusivamente de prueba para `@clerk/expo` hacia `clerk-fixture.tsx` conservado en la carpeta de artefactos. Después ejecutar `node tests/browser/go_catalog_presentation.cjs`, indicando `PLAYWRIGHT_MODULE` y, cuando corresponda, `CHROMIUM_PATH` de la instalación existente y `GO_VISUAL_ARTIFACTS` para las evidencias. El alias debe retirarse antes de exportar producción. El servidor QA quedó detenido y el archivo temporal de Metro fue retirado. Este arnés se ejecutó manualmente y no se incorporó a CI.

La exportación final usó `expo export --platform all --max-workers 2`, `EXPO_NO_DOTENV=1`, `EXPO_OFFLINE=1`, API local sintética y un valor de clave pública sintético. Compilar no autentica ni conecta con servicios reales.

## Riesgos y límites pendientes

- Las capturas y gestos se validaron en Chromium con emulación táctil; no se comprobó esta entrega en un dispositivo Android/iOS físico ni se midieron FPS nativos o rendimiento en red móvil. Los bundles nativos compilan, lo cual no sustituye esa comprobación.
- No se ejecutó la suite Python: no se modificaron archivos del backend en esta misión.
- Las imágenes siguen dependiendo del proveedor externo que ya se utilizaba; ante fallo se conserva la superficie neutra/oscura legible. No se acredita la carga de cada foto bajo redes reales ni un cambio a almacenamiento propio.
- Las campañas se configuran en TypeScript, no mediante administración remota. Las ofertas comerciales reales requieren contenido aprobado y datos disponibles; no se simularon.
- La advertencia de exportación observada fue la precedencia de `FORCE_COLOR` sobre `NO_COLOR`; no hubo errores de exportación.
- La comparación visual implementa la composición solicitada, pero la aprobación estética final corresponde al propietario.
