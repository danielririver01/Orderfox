# GO · Direcciones y pin de entrega (VLZ-52)

Implementación técnica validada el 3 de diciembre de 2026. La nueva vista se
entrega para revisión visual consolidada; estas capturas no son una aprobación
del propietario. Se conservan el catálogo, el carrito y la navegación existentes.

## Recorrido y contrato

Antes, GO solo listaba y seleccionaba direcciones existentes. Ahora permite
agregar y editar etiqueta, dirección, indicaciones opcionales y ubicación.
El mapa nativo permite explorar, hacer zoom y **tocar para ajustar el pin**.
También se puede solicitar ubicación en primer plano o introducir coordenadas.
No se solicita ubicación al abrir la pantalla ni se captura en segundo plano.

Se reutilizan `DeliveryAddressProvider`, `AddressSheet` y el carrito actual.
Guardar selecciona la dirección y una edición del mismo ID invalida la cotización
anterior. La confirmación queda deshabilitada hasta tener la cotización vigente.

- `GET /api/v1/marketplace/cart/addresses`: conserva campos previos y añade
  coordenadas e indicaciones compatibles.
- `POST /api/v1/marketplace/cart/addresses`: crea una dirección del cliente activo.
- `PATCH /api/v1/marketplace/cart/addresses/{address_id}`: modifica únicamente una
  dirección propia. Latitud y longitud deben enviarse juntas.
- JSON 401 para identidad no autorizada, 404 indistinguible para dirección ajena
  o inexistente, 400 ante datos inválidos, sin escrituras parciales.
- Cliente y zona se resuelven en servidor; fuera de zona no se rechaza la dirección.
  OpenAPI y cliente TypeScript se amplían sin cambiar los contratos del carrito.

## Estados

| Situación | Respuesta |
|---|---|
| Cargando direcciones | Estado de carga existente |
| Sin direcciones | Ilustración existente y acción para agregar |
| Error al listar | Reintento explícito |
| Datos incompletos o coordenadas inválidas | Validación, conservando los campos |
| Guardando / obteniendo ubicación | Acción ocupada y controles bloqueados |
| Error de guardado o conectividad | Campos conservados y reintento explícito |
| Ubicación denegada/no disponible | Mensaje y selección manual |
| Sesión cerrada/cambiada | Formulario inaccesible; resultados de otra sesión descartados |

## Verificación real

- **1.481 pruebas Python aprobadas**, 2.215 advertencias, 189,28 s.
  Incluye 19 contratos de direcciones: persistencia, aislamiento, negativos,
  límites, coordenadas cero y valores pequeños. La regresión de notación
  científica se reprodujo antes de corregir WKT sin redondear coordenadas.
- **6 pruebas PostgreSQL/PostGIS aprobadas**, 24 advertencias, 8,71 s.
  Contenedor efímero, rol restringido, identidad verificada, observador con otra
  conexión y limpieza confirmada. Incluye frontera, exterior y precisión del pin.
- **8 grupos web aprobados**: creación, validación, edición, cotización con el mismo
  ID, error/reintento, ubicación solicitada, sesión y anchos 320/390/768.
- **5 comprobaciones Android aprobadas** en Pixel 10 Pro XL emulado, Expo Go 58:
  descubrimiento, agregado/carrito, mapa real, pin persistido con el mismo ID y
  recotización. Se comprobó después que el total nuevo estaba visible y la acción
  habilitada. No se creó ningún pedido.
- Regresión: **12 grupos de carrito compacto y 13 de personalización aprobados**.
- TypeScript de las tres apps, Ruff de archivos Python nuevos/afectados, sintaxis,
  configuración pública y `git diff --check`: correctos.
- Exportación de GO para **web, Android e iOS** aprobada, con la identidad real de
  la aplicación: el alias de Clerk usado en QA se retiró antes de exportar.

La suite completa previa tenía 1.448 casos. Se añadieron 14 de catálogo y 19 de
direcciones: total 1.481, sin eliminar pruebas.

## Capturas de revisión

Datos, cuenta y comercio identificados como sintéticos. La cartografía urbana de
la prueba no define la zona operativa del piloto ni promociones comerciales.

![Lista vacía de direcciones en web](referencias/go-direcciones-2026-12-03/direcciones-vacias-web.png)
![Pin ajustable por toque en Android](referencias/go-direcciones-2026-12-03/pin-ajustable-android.png)
![Carrito Android recotizado](referencias/go-direcciones-2026-12-03/carrito-recotizado-android.png)

## Entorno y límites

Dependencia autorizada: `react-native-maps@1.29.11`, correspondiente a Expo 58;
`expo-location` ya existía. Sin cambios en Hub, Rider, navegación giro a giro,
servicios comerciales, pagos, reglas financieras ni producción.

En Android distribuido debe configurarse `EXPO_PUBLIC_GOOGLE_MAPS_ANDROID_API_KEY`
con restricción por paquete/SHA-1 y habilitar su SDK por el procedimiento operativo
autorizado. No se configuró una cuenta ni se activaron gastos. Expo Go aporta su
mapa para la prueba. iOS usa el proveedor nativo predeterminado. Sin configuración
Android se muestra el respaldo de ubicación/coordenadas; web tiene ese respaldo
explícito y no simula un mapa táctil. No se ejecutó iOS ni un dispositivo físico.

La interacción validada es por **toque**, no arrastre. El arrastre ensayado en
Expo Go movía el marcador sin entregar una coordenada nueva al formulario; se
retiró esa interacción. El requisito de pin ajustable y recotización se conserva.

El servidor de UI usa SQLite temporal, JWT sintético y protecciones de conexión,
SMTP y scheduler; solo sustituye Clerk. Su diagnóstico no tiene rate limit para
no interferir con los sondeos; no cambia el limitador de Velzia. Los servidores y
el emulador de solo lectura se cerraron al terminar.

Artefactos locales: `.pytest_cache/linear-continuous-20261202/` (JUnit y logs) y
`.pytest_cache/go-addresses-20261203/` (capturas, contratos y exportación). Para
repetir, ejecutar `tests.browser.go_address_server`, iniciar Metro de QA en 8087
con `EXPO_NO_DOTENV=1`, API local 5999 e identidad sintética exclusivamente de
`tests/browser/go_clerk_fixture.tsx`. Los scripts `go_addresses.cjs` y
`go_native_addresses.cjs` comprueban los recorridos; el segundo requiere abrir
previamente Inicio de GO en el emulador. Nunca usar esta identidad en una entrega.

Para esa sesión de QA únicamente, el `metro.config.js` temporal en `apps/clientes`
usó el siguiente resolver. **Retirarlo antes de exportar o publicar**; no forma
parte de la configuración entregada:

```js
const path = require('node:path');
const { getDefaultConfig } = require('expo/metro-config');
const config = getDefaultConfig(__dirname);
const fixture = path.resolve(__dirname, '../../../tests/browser/go_clerk_fixture.tsx');
config.watchFolders = [...(config.watchFolders ?? []), path.dirname(fixture)];
config.resolver.resolveRequest = (context, name, platform) => {
  if (name === '@clerk/expo' || name === '@clerk/expo/token-cache') {
    return { type: 'sourceFile', filePath: fixture };
  }
  return context.resolveRequest(context, name, platform);
};
module.exports = config;
```

Metro se inició con `EXPO_OFFLINE=1`, `EXPO_NO_DOTENV=1`, `CI=1`,
`EXPO_PUBLIC_API_URL=http://127.0.0.1:5999` y clave pública sintética. Para Android
se redirigió el puerto 5999 con `adb -e reverse tcp:5999 tcp:5999` y se abrió
`exp://10.0.2.2:8087` en Expo Go. La prueba web requiere la instalación local ya
existente de Playwright/Chromium indicada en `PLAYWRIGHT_MODULE`/`CHROMIUM_PATH`.
