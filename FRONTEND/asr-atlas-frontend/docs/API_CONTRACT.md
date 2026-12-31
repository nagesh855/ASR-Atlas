# API Contract

## Status

No backend API contract has been supplied yet. This document is a placeholder and must not be treated as an implemented API specification.

Before integrating a feature:

1. Obtain the backend OpenAPI document or approved endpoint contract.
2. Confirm request and response schemas, authorization, pagination, and error formats.
3. Confirm JWT access and refresh-token behavior.
4. Confirm WebSocket topics and event schemas.
5. Add typed contracts under `packages/shared-types`.
6. Implement only the confirmed endpoints in `packages/api-client`.

## Environment

The web application reads public configuration from Vite environment variables:

- `VITE_API_BASE_URL`
- `VITE_WS_BASE_URL`
- `VITE_ENABLE_DEMO_DATA`

The mobile application reads public Expo variables:

- `EXPO_PUBLIC_API_BASE_URL`
- `EXPO_PUBLIC_WS_BASE_URL`
- `EXPO_PUBLIC_ENABLE_DEMO_DATA`

`.env.example` leaves service URLs empty because the backend has not provided a deployed API
contract. These public variables must never contain credentials or secrets. Demo data can only be
enabled by a development build; production builds reject the demo flag.

## Security Rules

- Store tokens only according to the approved backend and deployment contract.
- Never implement frontend-only authorization as a security boundary.
- Send role and permission information from the backend to render permitted navigation and actions.
- Use UUID request identifiers for field-inspection submissions to prevent duplicates.

## Phase 3 Mock Authentication Adapter

No login, refresh, logout, or password-reset contract was supplied. Phase 3 therefore uses a clearly labelled mock adapter in `apps/web/src/auth/mockAuthAdapter.ts`.

Mock behavior:

- Session data is stored in `sessionStorage` or `localStorage` only for development demonstration.
- Passwords and credentials are not sent to or validated by a backend.
- The mock derives a role and permissions from the identifier for navigation-preview purposes.
- `invalid` is a test-only rejected password sentinel.
- Mock reset requests do not send email.

The web app loads this adapter only when the development-only demo flag is enabled. In production,
login, session retrieval, logout, and password reset fail explicitly with an unavailable-contract
message; no credentials are transmitted and no demo session is read. Token storage, JWT attachment,
and refresh behavior are intentionally not implemented until the backend contract defines them.

## Phase 4 Dashboard and GIS Data

No dashboard aggregation, mandal/Gram Panchayat/habitation lookup, work-feature, road-network, building, connectivity, export, or map-layer endpoint has been documented or assumed.

The Phase 4 web demonstration currently reads static, explicitly synthetic data through `apps/web/src/features/dashboard/demoData.ts` and `apps/web/src/features/atlas/atlasData.ts`. GeoJSON coordinates are arbitrary schematic coordinates around `[0, 0]`; they do not depict ITDA Paderu. Mock identifiers and names use demo labels. Suspected no-road examples are explicitly unverified examples, and Doli status is a distinct field.

Before connecting real GIS data, confirm API schemas and coordinate reference system, geometry types, pagination, filter parameter names, export behavior, and the provenance/review status of connectivity indicators. Replace the mock query functions with typed services only after that contract is approved.

## Phase 5 Resource and Work Management

No backend contracts have been supplied for administrative areas, habitations, roads, buildings, works, contractors, officers, grants, financials, or review decisions. Phase 5 therefore uses the explicitly mock-only in-memory adapter at `apps/web/src/features/management/mockManagementApi.ts`. Its data is synthetic and is not persisted or sent to a service.

The resource pages provide demo CRUD, search, filters, pagination, detail views, and UX-only permission checks. Work details reuse synthetic dashboard fields where available. Contractor identities, agreement details, dates, expenditure, sanction values, bills, certified or pending payments, and other absent facts are shown as unavailable rather than invented. Grant fixtures contain demo labels only, without amounts. Financial management intentionally has no seeded records.

Review queue entries and decisions are mock-only. A human review decision does not certify payment, quantity, progress, completion, or handover. Work status, progress, and handover remain distinct fields; 100% progress is never used to derive a completion or handover status.

Before replacing the mock adapter, obtain approved API schemas and permission mappings for each resource and operation, including create/update/delete semantics, financial precision and currency, audit requirements, review decision states, validation errors, pagination, and authorization. The frontend permissions must not be treated as a security boundary.

## Phase 6 Mobile Inspection and Synchronization

The supplied backend development notes list `/api/v1/inspections` as a proposed route group, but explicitly leave endpoint methods, payloads, permissions, and response schemas undefined. No mobile request is sent to that route. `apps/mobile/src/services/inspectionSync.ts` defines the synchronization boundary; `apps/mobile/src/services/apiInspectionTransport.ts` fails explicitly before making a request. The queue retains the inspection and image, marks the record failed, and retries the same UUID idempotency key when requested or when connectivity returns. Replace the unconfigured transport only after an approved inspection submission contract is supplied.

The mobile app currently uses synthetic demo assignments and a clearly labelled mock-only sign-in. Official inspection photos are taken only with Expo Camera; no gallery or file-picker upload dependency or flow is included. Camera captures are copied from cache into the app document directory before the offline row is inserted. SQLite stores the inspection UUID/idempotency key, image metadata and durable URI, device and GPS timestamps, optional coordinates/accuracy, remarks, progress observation, no-progress reason, and synchronization status. Unknown GPS accuracy remains `null` and is displayed as unknown.

Automatic connectivity monitoring and the local sync coordinator are implemented and covered with an injected transport in tests. Actual remote synchronization is blocked until the API contract exists. Firebase Cloud Messaging is not configured: no Firebase project/native configuration or documented device-registration endpoint was supplied, so the app reports push registration as unavailable and does not request or transmit a device token.

Before enabling production mobile sync, document login/session behavior; assigned-work retrieval; the inspection payload and image-upload protocol; idempotency semantics; server acknowledgments and retryable errors; device-registration/FCM requirements; and authorization rules. Do not treat the mobile mock session or local permissions as security controls.

## Phase 7 API Integration Foundation

The only supplied backend documentation (`BACKEND/read.md`) is a development prompt. It explicitly
labels the `/api/v1/...` route groups as proposals and requires exact methods, schemas, permissions,
and response structures to be defined later. Consequently, this phase does **not** connect to any
proposed URL or event.

Implemented frontend-only foundations:

- `packages/api-client/src/client.ts` creates a centralized Axios client, validates optional
  absolute HTTPS base URLs (HTTP is allowed only by the app runtime in development), permits an
  injected request-preparation hook, normalizes failures, and provides a generic multipart helper.
  A missing URL rejects a request before transport.
- App runtime modules read their respective environment variables without supplying a default
  server address. No token attachment, token persistence, refresh, or retrying of mutations is
  enabled.
- `packages/api-client/src/services/` provides explicit unconfigured service descriptors for
  authentication, dashboard, GIS, administrative locations, infrastructure, works, contractors,
  officers, finance, inspections, reports, notifications, reviews, audit, and user management.
  Calling a descriptor raises `ApiContractUnavailableError`; these descriptors do not claim to
  implement service methods or backend wire shapes.
- Pagination types and local helpers are client utilities only, not a backend pagination contract.
- `createReconnectingWebSocket` is a generic transport utility. No ASR event names, payload schemas,
  subscriptions, or production connections are configured.
- Web demo authentication/data and mobile sign-in/assignment/inspection capture are available only
  in development builds with the demo flag enabled. Production web pages display an unavailable
  contract state instead of mock dashboard, map, or management data. Production mobile displays
  that authentication, assignments, and synchronization are unavailable; it does not open the demo
  inspection flow.
- A 401 is surfaced as unauthenticated and may indicate expiry, but no refresh behavior is assumed.
  Error messages omit response bodies and token-like response data.

Required backend-team deliverables before real integration:

1. OpenAPI or approved REST contract for every module, including methods, paths, query parameters,
   request/response schemas, pagination, filtering, upload semantics, status codes, and error body.
2. Authentication login/session/logout/password-reset, token location and lifetime, refresh
   rotation, revocation, and logout semantics.
3. Exact permission identifiers and role/session response structure.
4. Inspection upload/submission schemas, UUID idempotency behavior, offline acknowledgment and
   retry semantics.
5. WebSocket URL/authentication, event topics, payload schemas, authorization and reconnect policy.
6. Notification device registration and FCM environment/project setup.
7. GIS coordinate reference system, geometry and feature schemas, data provenance, filters, export
   contract, and connectivity review status.

No backend endpoint, payload, event topic, token flow, upload field, or pagination wire schema is
inferred from the proposal document. The integration remains blocked pending these deliverables.

## Phase 8 Reports, Notifications, and Localization

No authorized report-data, Excel/PDF export, notification-history, notification-read-state, or
real-time notification contract has been supplied. The frontend therefore:

- Keeps report date inputs disabled and shows no report records.
- Keeps Excel and PDF export buttons disabled even when the current UI session includes
  `reports:export`. The report view currently checks `reports:view` and displays the export
  permission hint, but both identifiers and their role mappings must be confirmed by the backend.
- Displays notification history only as explicitly labelled development fixtures. Read/unread
  filtering and state changes are in-memory demonstration behavior and are not persisted or sent to
  a service.
- Makes no notification or report requests and configures no WebSocket event names or FCM
  registration.

Before enabling those features, provide the authorized report endpoints and export formats,
filter/date semantics, response schemas, report and export permissions, notification history and
read-state APIs, exact event names/payloads and WebSocket authentication policy, and any FCM device
registration contract. Until those are approved, no mock report records may be exported and no
notification fixture may be presented as live backend data.

The shared `@asr-atlas/i18n` package provides English, Telugu, and Hindi resources. The web app
persists the selected language in browser local storage; the Expo app uses Expo SQLite's key-value
store and bundled Noto Telugu/Devanagari fonts. Translation preference storage is a local UI
setting only and does not affect backend authorization or language negotiation.

## Phase 9 Release and Deployment Boundaries

The root `.env.example` now defaults demo flags to `false`. `VITE_*` and `EXPO_PUBLIC_*` values are
public bundle configuration, not secret storage. API and WebSocket origins must be supplied by the
deployment owner after the matching service contracts and HTTPS/WSS hosts are approved. A configured
origin does not activate any of the currently unconfigured service descriptors.

Production readiness remains blocked by absent backend service contracts, absent Expo/EAS/Firebase
project configuration, and unresolved dependency audit findings. See [DEPLOYMENT.md](./DEPLOYMENT.md)
for the release checklist, verification scope, and limitations.
