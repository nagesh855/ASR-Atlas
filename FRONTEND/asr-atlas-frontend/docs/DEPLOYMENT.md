# Deployment and release checklist

## Readiness status

This repository is **not operational-production-ready**. Authentication and all operational data
services are still unconfigured because no verified backend API contract was supplied. A successful
frontend build is not evidence that login, GIS, management, reports, notifications, inspection
synchronization, or FCM work against production services.

Before an operational release:

- Obtain and implement the approved backend contracts listed in [API_CONTRACT.md](./API_CONTRACT.md).
- Upgrade and validate dependencies affected by the current `npm audit` findings. Do not use
  `npm audit fix --force` as a substitute for a compatible Expo SDK migration.
- Complete native-device permission, offline/reconnection, performance, and accessibility
  verification with release hardware and assistive technology.
- Provision production API, WebSocket, hosting, EAS, and Android signing configuration.
- Have backend owners verify authorization, CORS, rate limits, audit logging, and data access.

## Environment configuration

The repository root `.env.example` contains public client configuration names only:

| Variable                       | App     | Purpose                                                        |
| ------------------------------ | ------- | -------------------------------------------------------------- |
| `VITE_API_BASE_URL`            | Web     | Absolute HTTPS API origin from the approved backend deployment |
| `VITE_WS_BASE_URL`             | Web     | WSS origin only after WebSocket contract approval              |
| `VITE_ENABLE_DEMO_DATA`        | Web     | Development demonstration switch; keep `false` for releases    |
| `EXPO_PUBLIC_API_BASE_URL`     | Android | Absolute HTTPS API origin from the approved backend deployment |
| `EXPO_PUBLIC_WS_BASE_URL`      | Android | WSS origin only after WebSocket contract approval              |
| `EXPO_PUBLIC_ENABLE_DEMO_DATA` | Android | Development demonstration switch; keep `false` for releases    |

Vite and Expo expose these values to the client bundle. **Never place secrets, tokens, credentials,
private signing material, or service-account JSON in these variables.** Keep deployment-specific
`.env*` files out of version control. Blank API URLs are intentional until approved backend
contracts and deployment origins are supplied.

For local UI demonstrations only, opt into synthetic data in an ignored `.env.local`. The runtime
also checks the development build flag, so a production bundle cannot enable the mock adapters by
setting the demo variable to `true`. Preview and production EAS profiles explicitly set the demo
switch to `false`.

## Web build and static hosting

Run these commands from the monorepo root in PowerShell:

```powershell
npm ci
npm run check
npm run build:web
npm run preview --workspace @asr-atlas/web -- --host 127.0.0.1
```

The Vite artifact is `apps/web/dist`. Configure the selected static host to:

- Serve the SPA entry point for client-side routes such as `/reports` and `/atlas`.
- Serve versioned assets with long-lived immutable caching and revalidate `index.html`.
- Enforce HTTPS and configure CSP/security headers appropriate to the backend and MapLibre worker
  requirements. Test `worker-src` and `connect-src` policies against the built app.
- Permit API calls only to approved origins; configure backend CORS for the deployed web origin.
- Avoid caching authenticated API responses at shared proxies.
- Keep source maps private unless the release process intentionally uploads them to a controlled
  error-monitoring service.

No backend host, API origin, tile server, or production domain is configured by this repository.
Setting a base URL alone does not implement any backend service.

## Android bundle and EAS builds

`npm run export:android` runs `expo export --platform android` and checks JavaScript/native-module
bundling. It does **not** create a signed APK or Android App Bundle.

The app config defines Android package ID `org.itda.asratlas`; `apps/mobile/eas.json` defines an
internal preview APK and a production AAB. Before the first EAS build, a release owner must:

1. Use the approved Expo organization and run `npx eas-cli@latest login`.
2. Run `npx eas-cli@latest init` from `apps/mobile` and commit the generated EAS project ID only
   after confirming it belongs to the intended organization.
3. Add the approved `EXPO_PUBLIC_API_BASE_URL` and, when specified by contract,
   `EXPO_PUBLIC_WS_BASE_URL` to the appropriate EAS `preview` and `production` environments.
   These are public client origins, not secrets.
4. Configure Android signing credentials through EAS or the organization’s approved signing
   process; do not commit keystores or passwords.
5. Build and validate the preview on real release-target devices before requesting a production
   build.

Example commands, run from `apps/mobile`:

```powershell
npx eas-cli@latest build --platform android --profile preview
npx eas-cli@latest build --platform android --profile production
```

The EAS project ID, organization, signing credentials, Firebase project, and FCM registration
contract are intentionally absent. Push notification registration is unavailable until those
requirements are approved. Camera, GPS, background behavior, SQLite persistence, and real
reconnection must be exercised on supported Android devices; an Expo JavaScript export cannot
validate those native runtime behaviors.

## Verification commands and scope

| Check                            | Command / method                                    | Scope                                                                                                                                    |
| -------------------------------- | --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| TypeScript                       | `npm run typecheck`                                 | Web and mobile                                                                                                                           |
| Lint                             | `npm run lint`                                      | Apps and shared packages                                                                                                                 |
| Unit/component/integration suite | `npm test`                                          | Vitest workspaces                                                                                                                        |
| Release quality gate             | `npm run check`                                     | TypeScript, lint, tests                                                                                                                  |
| Web bundle                       | `npm run build:web`                                 | Production-mode Vite build                                                                                                               |
| Android JS bundle                | `npm run export:android`                            | Expo Metro Android export only                                                                                                           |
| Accessibility                    | `npm test`                                          | Axe-core DOM checks on login, dashboard, Atlas, management, reports, and notifications (JSDOM does not validate visual contrast)         |
| Browser smoke / E2E              | Manual on dev server and production preview         | Route guard and unavailable-auth production state; dev login/logout, language switch, reports/notifications, map/list, forms and filters |
| Responsive                       | Manual at 360, 768, 1280, and 1440 CSS-pixel widths | Web layout; does not replace device/browser matrix testing                                                                               |
| API failures                     | `npm test`                                          | API-client normalization, 401 handling, missing contract, and retry policy                                                               |
| Dependency advisories            | `npm audit` and `npm audit --omit=dev`              | Current lockfile; see outstanding findings below                                                                                         |

Development browser smoke checks use the explicitly enabled development mock and are not a
substitute for automated CI E2E coverage or backend integration tests. Mobile tests use injected
camera/location, network, SQLite, and transport fakes; native hardware behavior has not been
certified here.

## Phase 9 implementation report

Verified on 2026-12-31:

- Passed: TypeScript typecheck for web and mobile.
- Passed: ESLint for apps and shared packages with zero warnings.
- Passed: Prettier formatting check.
- Passed: 51 unit/component tests (43 web and 8 mobile).
- Passed: production web build and route fallback SPA preview smoke checks.
- Passed: Expo Android JavaScript bundle export (`index-e73487f6015bbd85bc406b0bc4c30fae.hbc`).
- The web build has non-blocking bundle-size warnings for the main application and MapLibre chunks.
- The test runner reported JSDOM canvas warnings for two map-related cases; tests still passed.
- `npm audit` and `npm audit --omit=dev` both report 16 advisories: 13 moderate and 3 high.
- No automated test failed in this release check.

Failed or blocked operational checks:

- Live authentication, GIS, management, report, notification, upload, synchronization, and
  WebSocket behavior cannot pass until approved backend contracts and environments are supplied.
- Real camera, GPS, permissions, SQLite offline behavior, reconnection, and native performance
  remain unverified on release hardware.
- Browser responsive testing, assistive-technology validation, and release E2E automation remain
  manual or outstanding.
- Signed Android APK/AAB, EAS project setup, and Firebase/FCM configuration are unavailable.

**Deployment readiness: not ready for operational production release.** The frontend build and
quality gate passed, but release approval is blocked by backend integrations, dependency
advisories, native-device validation, and deployment credentials.

## Known release blockers

- No authentication, GIS, work-management, report, notification, upload, inspection-sync, or
  WebSocket service is implemented against an approved backend contract.
- All operational mock data is synthetic; production builds reject it. Reports and exports remain
  disabled; notifications are demo-only.
- At this phase review, `npm audit` reports 16 advisories (13 moderate, 3 high), including findings
  in the Expo toolchain, `postcss`, `tar`, `image-size`, and the direct `i18next` dependency. The
  required compatible Expo SDK migration and regression testing are not performed in this phase.
- No EAS project ID, Expo organization, Android signing setup, production API origin, or Firebase
  configuration is provided.
- Automated axe checks cover representative UI routes. Browser and responsive E2E checks remain
  manual, and native-device testing is outstanding.

Release approval requires these blockers to be resolved and revalidated against the target
deployment environment.
