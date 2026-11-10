# Arquitectura móvil — monorepo Expo, 3 apps (VLZ-44)

> **Tarea:** VLZ-44 (Fase 0 · Descubrimiento) · **Fecha:** 2026-10-28
> **Decisión base (fundador):** monorepo Expo (React Native + TypeScript) con 3 apps y paquetes
> compartidos. Insumos: [DISENO-DE-DATOS.md](DISENO-DE-DATOS.md) (VLZ-43) y la auditoría (VLZ-39:
> ya existe `mobile_sync` Clerk→JWT y OpenAPI con apispec).

## La película (qué se construye)

Tres aplicaciones hermanas que comparten el mismo motor invisible:

- **Velzia GO (clientes):** descubrir comercios de su zona, pedir, pagar en el MP del comercio,
  seguir su domicilio y reclamar si algo sale mal.
- **Velzia Hub (comercios):** la evolución móvil del panel actual — activar la vitrina, catálogo,
  pedidos entrantes, preparación, sus números (ventas y comisión, lo suyo) y conectar su Mercado Pago.
- **Velzia Rider (repartidores):** conectarse cuando quieran, recibir ofertas con su pago claro,
  entregar, ver ganancias, misiones, racha y nivel (VLZ-47). La consola interna de operaciones se llamará **Velzia Control** si hace falta distinguirla de Hub.

Lo que el cliente ya conoce **no se toca**: la web `velzia.shop`, el menú QR de cada restaurante
(Astro) y el panel web siguen vivos. La consola del operador es web (B10).

## Estructura del monorepo

Vive en una carpeta nueva `mobile/` en la raíz del repo (el Flask ni se entera). Workspaces de
npm — sin Turborepo ni herramientas exóticas: simplicidad primero (AGENTS.md).

```
mobile/
  apps/
    clientes/          # Expo Router · shop.velzia.clientes
    comercios/         # Expo Router · shop.velzia.comercios
    repartidores/      # Expo Router · shop.velzia.repartidores
  packages/
    api-client/        # cliente tipado de /api/v1/marketplace + auth JWT
    ui/                # tokens, componentes, fuentes (paleta: PALETA-VELZIA-V1.md, pendiente)
    auth/              # Clerk Expo + mobile_sync + sesión segura
    config/            # tsconfig/eslint compartidos
  package.json         # workspaces
```

Regla de oro: **ninguna app importa de otra app.** Todo lo compartido baja a `packages/`.
Si algo se usa en una sola app, vive en esa app. Sin excepciones "temporales".

## Cómo se consume el backend

- Contrato: la API nueva `/api/v1/marketplace/...` (superficie propuesta en la auditoría).
  El backend ya genera OpenAPI (`api_docs` + apispec): el `api-client` se escribe contra ese
  contrato y en TypeScript estricto — si el backend cambia un campo, la app *grita* al compilar.
- Datos del servidor: **TanStack Query** (caché, reintentos, refetch al volver a la app).
  Estado de pantalla: **Zustand** (carrito, filtros, oferta en curso). Nada de Redux.
- Navegación: **Expo Router** (rutas por archivo) igual en las 3 apps: quien sabe una, sabe todas.
- Baja conectividad (el dossier la exige): el repartidor puede marcar *recogido/entregado*
  sin señal — el evento se encola en el teléfono y se sincroniza al volver; el servidor valida
  el orden de los eventos y la app muestra "pendiente de confirmar" mientras tanto.

## Identidad (login) — se reusa lo que ya existe

1. La app autentica con **Clerk** (SDK de Expo): el mismo Clerk del SaaS — clientes y
   repartidores son usuarios Clerk nuevos; el comercio entra con su cuenta de siempre.
2. La app manda el token de Clerk a **`POST /api/auth/mobile_sync`** (ya existe) y recibe el
   **JWT propio** + refresh, que es lo que la API entiende.
3. Tokens guardados en **SecureStore** (la caja fuerte del teléfono), nunca en almacenamiento plano.
4. Empleados del comercio con PIN (hoy existen en el SaaS): **fuera del MVP de la app** —
   la app Comercios arranca con el dueño; el PIN llega después si el piloto lo pide.
5. Ninguna llave de Mercado Pago vive en el teléfono: conectar la cuenta del comercio es un
   flujo OAuth que pasa por el backend (VLZ-41).

## Notificaciones push

**Expo Notifications** → FCM (Android) y APNs (iOS) detrás. Eventos que empujan:
al cliente (estado de su pedido), al comercio (pedido nuevo — ntfy se mantiene como canal
interno web) y al repartidor (oferta nueva, misión completada). El push es aviso, no verdad:
si el push se pierde, la app al abrirse muestra el estado real (las ofertas vencen en el
servidor, que es quien manda).

> **Pendiente menor detectado:** el diseño de datos (VLZ-43) no incluyó dónde guardar los
> tokens push de cada teléfono. Se agrega como migración chica junto a M1: `push_devices`
> (actor + token + plataforma). Sin esto no hay push que valga.

## Mapas y navegación integrada (decisión de Daniel)

- **Repartidores:** usar Google Navigation SDK dentro de `apps/repartidores` para navegación giro a giro con voz y recálculo de ruta, sin abrir Google Maps/Waze ni salir de Velzia. La guía se inicia cuando el repartidor acepta una entrega y se detiene al completar/cancelar la navegación.
- **Clientes:** no necesitan navegación giro a giro; el mapa del cliente se usa para elegir/ajustar el pin de entrega. No integrar navegación de Google en su app.
- **Backend:** Google Routes API calcula distancia/ETA para la cotización; es independiente del SDK que presenta la navegación.
- Navigation SDK es nativo Android/iOS: usar un development build / EAS build con integración nativa, no depender de Expo Go. Revisar permisos de ubicación/voz, términos y pruebas en dispositivos reales.
- Las claves Google de backend y móvil son distintas y restringidas por uso; ninguna clave secreta del servidor va en el cliente.
- Las interfaces deben mantener una capa de adaptación para no acoplar pantallas a APIs nativas del proveedor.

## Deep links (el puente web ↔ app)

- `velzia://` para navegación interna y notificaciones.
- Enlaces universales `velzia.shop/...`: compartir un comercio o producto abre la app si
  está instalada; si no, abre la web. El pedido se puede ver desde el navegador (el cliente
  sin app no queda huérfano).

## Publicación y versiones (lo que pide el runbook del dossier)

- **EAS Build** con tres perfiles por app: `development` (simulador), `preview` (APK interno
  para probar en Riosucio) y `production` (AAB para Google Play; iOS el día que exista la
  cuenta Apple — VLZ-42).
- **EAS Update (OTA)** solo para arreglos de JavaScript; lo que toque permisos o código
  nativo va por tienda sí o sí.
- **Actualización forzada:** el backend expone la versión mínima soportada por app; si el
  teléfono trae una vieja, la app muestra pantalla de "actualiza para seguir" (el dossier
  exige compatibilidad con apps viejas: el backend nuevo nunca rompe a la app vieja sin
  este mecanismo).
- Versionado semántico por app, independiente entre las tres: Comercios puede ir en 1.4
  mientras Repartidores estrena la 1.0.

## Pantallas del MVP por app (enlazadas a fases)

| App | Fase 1 | Fase 2 | Fase 3 |
|---|---|---|---|
| Clientes | Cuenta, direcciones, descubrir por zona, ficha del comercio, carrito (una tienda) | Checkout MP, mis pedidos, reclamo básico | Seguimiento con mapa y estados en vivo |
| Comercios | Activar vitrina, catálogo y horarios (reusa la API de productos) | Pedidos entrantes y preparación, **conectar Mercado Pago**, mis ventas y mi comisión | Pedido listo → esperando repartidor |
| Repartidores | — (registro técnico) | — | Registro y verificación, on/off, ofertas con **mi pago**, entrega con prueba, ganancias, misiones y nivel |

## Seguridad mínima (desde el día 1)

Tokens en SecureStore · nada de datos de pago en el teléfono (MP procesa todo) · GPS del
repartidor solo con permiso y solo durante la entrega (VLZ-38) · la app nunca decide precios
ni comisiones: **el servidor valida cada peso** — la app propone, el backend dispone.

## Decisiones registradas (resumen)

| # | Decisión |
|---|---|
| M1 | Monorepo en `mobile/` con npm workspaces; 3 apps Expo Router, cero imports entre apps |
| M2 | Backend: `/api/v1/marketplace/*` con contrato OpenAPI; TanStack Query + Zustand |
| M3 | Auth: Clerk (las 3 apps) → `mobile_sync` (existente) → JWT propio en SecureStore |
| M4 | Push con Expo Notifications; tokens en `push_devices` (migración junto a M1) |
| M5 | Google Navigation SDK embebido para navegación giro a giro solo en Repartidores; Google Routes API separado para cotizaciones backend; cliente solo mapa/pin |
| M6 | EAS Build/Update; versión mínima desde el backend con actualización forzada amable |
| M7 | PIN de empleados fuera del MVP de la app Comercios |
