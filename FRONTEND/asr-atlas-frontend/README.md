# ASR ATLAS Frontend

Independent npm-workspace monorepo for the ASR ATLAS web and Android clients. It includes the
frontend foundation, design system, demo-only workflows, and integration boundaries; it contains
no backend services.

## Deployment readiness

**Not ready for operational production use.** Backend authentication, API, GIS, reports, notifications,
inspection synchronization, and FCM contracts are still unavailable. The web and mobile apps
explicitly show unavailable-contract states when demo data is disabled. Do not enable synthetic data
in a production build.

## Structure

- `apps/web`: React, Vite, TypeScript, MapLibre GIS demonstration
- `apps/mobile`: Expo and React Native Android field-inspection demonstration
- `packages/shared-types`: Cross-platform frontend types
- `packages/shared-ui`: Shared UI primitives
- `packages/api-client`: Typed REST and WebSocket integration boundary
- `packages/i18n`: English, Telugu, and Hindi resources
- `docs`: API, architecture, and deployment documentation

## Prerequisites

- Node.js 20 or newer
- npm 10 or newer
- Android Studio and Android SDK for local device/emulator runs
- An Expo account, EAS CLI access, and Android signing credentials for EAS builds

## Install and run locally

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev:web
```

The example environment disables demo data. To explore synthetic development-only screens, set
`VITE_ENABLE_DEMO_DATA=true` and `EXPO_PUBLIC_ENABLE_DEMO_DATA=true` in a local, untracked
`.env.local`. These flags never enable demo data in a production build. Do not put credentials,
private keys, or tokens in `VITE_*` or `EXPO_PUBLIC_*` variables.

Start the mobile development server with:

```powershell
npm run start --workspace @asr-atlas/mobile
```

## Quality and build commands

- `npm run check` — TypeScript, ESLint, and web/mobile unit/component tests
- `npm run build:web` — TypeScript and optimized Vite production build
- `npm run export:android` — Expo Android JavaScript bundle export (not a signed APK/AAB)
- `npm run test`
- `npm run lint`
- `npm run format:check`
- `npm run format`

See [Deployment](./docs/DEPLOYMENT.md) for environment setup, static hosting, EAS build profiles,
manual browser checks, and release blockers.

## Backend integration

No proposed backend route is treated as implemented. Read [API Contract](./docs/API_CONTRACT.md)
and obtain approved schemas, authorization rules, and event contracts before connecting services.
Frontend permission checks are UX-only; the backend must authorize every request and operation.
