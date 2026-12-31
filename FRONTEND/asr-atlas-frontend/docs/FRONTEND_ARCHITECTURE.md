# Frontend Architecture

## Phase 1 Scope

Phase 1 establishes an npm workspace monorepo shared by the web and mobile applications. Backend implementation and endpoint assumptions are excluded.

## Applications

### Web

The web application uses React, Vite, and TypeScript. Routing, server-state data, UI state, and GIS integration will be layered into reusable modules during later phases.

The web foundation includes TanStack Query, Axios, React Router, React Hook Form, Zod, i18next, Tailwind CSS, and MapLibre GL JS.

### Mobile

The mobile application uses Expo and React Native. Offline field inspection, camera capture, location capture, and synchronization require native Expo integrations and will be implemented in later phases.

The mobile foundation includes Expo SQLite, Location, Camera, and Notifications.

## Phase 2 Scope

Phase 2 establishes the responsive government visual identity and reusable web UI primitives. It includes the application shell, navigation, cards, tables, form controls, status, state, dialog, pagination, dropdown, and notification patterns.

The web preview demonstrates light and dark themes and responsive behavior. The mobile application uses the same visual colors and spacing direction in a component-only foundation screen. No authentication, role navigation, backend calls, GIS, or business workflows are implemented.

## Phase 3 Scope

Phase 3 establishes login, password recovery, session state, logout, protected routes, role-aware navigation, and permission-aware action visibility.

Backend-provided roles and permissions are consumed by the authentication context in `apps/web/src/auth/AuthContext.tsx`. The current adapter is mock-only until a verified API contract is available. Frontend guards improve navigation and are not authorization controls.

## Phase 4 Scope

Phase 4 adds a React Query-powered dashboard and a MapLibre schematic Atlas. Current dashboard and GeoJSON records are synthetic development fixtures. The map uses a local, blank MapLibre style with arbitrary demo coordinate geometry and no external basemap. It must not be presented as real district data.

Mandal, GP, habitation, department, status, layer, and text filters are client-side demonstration filters. The Map/List switch and CSV/GeoJSON export operate only on the visible mock fixture. Replace these sources with documented backend services and verified district geometry before operational deployment.

## Phase 5 Scope

Phase 5 adds shared management views for mandals, Gram Panchayats, habitations, roads, buildings, works, contractors, officers, grants, financials, and review decisions. The current in-memory adapter uses synthetic data only and is not a substitute for a backend contract. The pages demonstrate forms, filtering, pagination, record details, UX permission checks, and review confirmation flows.

Work detail views keep status, progress, and handover separate. Missing financial figures, agreement information, contractor identities, officer assignments, and schedule data remain unavailable; no financial or contractor facts are synthesized. Review actions are demonstration-only and do not establish payment or completion.

## Phase 6 Scope

The Expo mobile application provides a mock Field Engineer sign-in, synthetic assigned-work list, work details, fresh-camera inspection capture, foreground GPS capture, remarks/progress observations, a local SQLite queue, and a connectivity-aware synchronization coordinator. Inspection images are copied into app document storage, while queue records retain the UUID idempotency key and pending/syncing/synced/failed state.

Backend notes only propose an inspections route group and do not define its method or schema. The app therefore makes no inspection upload request; the transport reports the missing contract, preserves failed items, and retries the same UUID on user retry or network reconnection. FCM is also disabled because Firebase native configuration and device-registration contracts are absent. Demo assignments and sign-in must be replaced with approved APIs/authentication before deployment.

## Phase 8 Scope

The shared i18n package supplies Telugu, English, and Hindi resources. Web language selection is
persisted in local storage; mobile selection is persisted through Expo SQLite key-value storage.
Web bundles Noto Telugu/Devanagari fonts and mobile loads the corresponding Expo font packages for
UI text and text inputs. Language changes are applied without restarting either application.

Reports and notification screens clearly distinguish unavailable integrations from development
fixtures. Report dates and exports remain disabled until authorized backend contracts exist.
Notification fixtures support local read/unread interaction only; no history/read-state API,
WebSocket event schema, or FCM registration contract has been supplied.

## Phase 9 Scope

The web router lazy-loads dashboard, Atlas, management/review, report, and notification feature
modules. Atlas and MapLibre styles are loaded with the Atlas feature; MapLibre JavaScript is
imported when the map mounts. The web bundle includes only the regular and bold Telugu/Devanagari
font weights used by the interface. Android imports only the four regular/bold Telugu and
Devanagari font assets used by the UI instead of bundling every weight exported by the font
packages.

The environment template defaults demo data to disabled and ignores local `.env*` files except
`.env.example`. The Android app includes preview/production EAS profiles; EAS project, organization,
signing, API-origin, and Firebase values remain release-owner configuration. See
[DEPLOYMENT.md](./DEPLOYMENT.md) for build, hosting, test, and release instructions.

Phase 9 verification does not certify operational production readiness: backend integrations are
unavailable, dependency audit advisories remain, and native Android device and assistive-technology
validation still require the release environment.

## Shared Packages

- `shared-types`: API, domain, and role types
- `shared-ui`: shared design primitives
- `api-client`: centralized REST and WebSocket configuration boundary
- `i18n`: Telugu, English, and Hindi configuration

## Architectural Rules

- The frontend is independent of the backend repository.
- API contracts must be verified before endpoint integration.
- Mock data is temporary and must be clearly identified.
- Server state uses the typed API-client boundary.
- Permissions are advisory in the UI and authoritative in the backend.
- Work progress and handover status remain separate domain fields.
