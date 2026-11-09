# Velzia mobile workspace

Monorepo npm workspaces for the three Expo apps. The first iteration is deliberately a **technical scaffold**, not the approved product screens.

## Apps and packages

Product names approved by the founder: `apps/clientes` is **Velzia GO**, `apps/repartidores` is **Velzia Rider**, and `apps/comercios` is **Velzia Hub**. The internal operator console is **Velzia Control** if it needs a distinct name.

- `apps/clientes`, `apps/comercios`, `apps/repartidores`: independent Expo Router apps; no app imports another app.
- `packages/api-client`: typed discovery response shapes and a small fetch client for the existing Flask API.
- `packages/auth`: secure storage for first-party API tokens and the Clerk-to-Flask `mobile-sync` exchange. The Clerk secret remains server-side.
- `packages/ui`: placeholder shell only, intentionally un-styled (no colors, type scale or brand tokens). The Warm-Dark / V-dorada visual system (D.3) is built after the founder approves the designs.
- `packages/config`: shared strict TypeScript configuration.

## Start with Expo Go

```sh
cd mobile
cp .env.example .env
# Set EXPO_PUBLIC_API_URL to a backend address reachable by the phone over Wi-Fi.
npm install
npm run start:clientes
# or npm run start:comercios / npm run start:repartidores
```

The app scripts explicitly pass `--go`, so the presence of `expo-dev-client` for future EAS profiles does not switch the current workflow away from Expo Go.

On a physical phone, `localhost` points to the phone itself. Use the development computer's LAN IP (and allow the Flask port through the local firewall). These apps don't need Google Navigation SDK to run the scaffold in Expo Go.

## Typecheck and config validation

```sh
npm run typecheck
npm --workspace @velzia/clientes exec expo config -- --json
npm --workspace @velzia/comercios exec expo config -- --json
npm --workspace @velzia/repartidores exec expo config -- --json
```

EAS profiles are included per app. EAS project IDs and store credentials are intentionally not fabricated; configure them when connecting the owner's EAS account. The native Google Navigation SDK will require a development build later, only for the driver app.
