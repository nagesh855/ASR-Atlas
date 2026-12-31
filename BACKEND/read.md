# ASR ATLAS – FRONTEND MASTER DEVELOPMENT PROMPT

Act as a Senior Frontend Architect, UI/UX Designer, React Developer, React Native Developer and GIS Application Developer.

Build a production-quality frontend application named **ASR ATLAS – AI Powered Rural Infrastructure Monitoring and Management System** for ITDA Paderu, Andhra Pradesh.

## 1. IMPORTANT ARCHITECTURE RULE

Frontend must be developed as a completely independent project and repository.

Do NOT create or implement backend services, database models, SQL queries, FastAPI routes or backend business logic in this project.

The frontend must communicate with the separately maintained ASR ATLAS Backend through documented REST APIs and WebSockets.

Never assume an API exists without checking the API contract. Use clearly identified mock data only during development.

## 2. TECHNOLOGY STACK

Web:
- React
- Vite
- TypeScript
- Tailwind CSS
- React Router
- TanStack Query
- Axios
- React Hook Form
- Zod
- i18next
- MapLibre GL JS

Mobile:
- React Native
- Expo
- TypeScript
- Expo SQLite
- Expo Location
- Expo Camera
- Firebase Cloud Messaging

## 3. PLATFORM SUPPORT

Develop:
- Desktop application interface
- Laptop responsive interface
- Mobile browser interface
- Android mobile application

Web and mobile applications must follow a consistent design system and API contract.

## 4. LANGUAGE SUPPORT

Implement complete language switching:
- Telugu
- English
- Hindi

All user-facing labels, navigation, validation messages, notifications and dashboard text must support all three languages.

## 5. USER ROLES

Create role-based frontend interfaces for:
- Super Admin
- District Officer
- Executive Engineer (EE)
- Deputy Executive Engineer (DEE)
- Assistant Executive Engineer (AEE)
- Assistant Engineer (AE)
- Field Engineer
- Authorized Viewer

Display menus and screens according to permissions received from the backend. Never rely on frontend-only authorization for security.

## 6. MAIN MODULES

Create the following frontend modules:

1. Authentication and Login
2. Role-based Dashboard
3. ITDA Paderu GIS Atlas
4. Mandal Management
5. Gram Panchayat Management
6. Habitation Management
7. Road Infrastructure Monitoring
8. Building and Structure Monitoring
9. Work Management
10. Contractor Management
11. Officer Management
12. Grant and Financial Management
13. Field Inspection
14. Live Camera Capture
15. GPS Location Capture
16. Weekly Progress Reports
17. AI Image Comparison Results
18. Review and Approval Dashboard
19. Notifications
20. Reports and Excel/PDF Exports
21. User Profile and Settings
22. Audit History Viewer

## 7. GIS MAP INTERFACE

Use MapLibre GL JS.

Provide:
- Interactive ITDA Paderu map
- 11 mandal filters
- Gram Panchayat and habitation filters
- Road and building layers
- Habitation connectivity visualization
- Suspected no-road habitation indicators
- Nearest motorable road information
- Doli status as a separate field
- Work location markers
- Department and work status filters
- Map/list view switching
- Search and export options

All map information must come from backend APIs.

## 8. FIELD ENGINEER MOBILE APPLICATION

Create a mobile-first field inspection interface.

Features:
- View assigned works
- Capture a fresh photo using live camera
- Do not allow gallery or file-picker uploads for official inspection capture
- Capture GPS coordinates and GPS accuracy
- Capture device timestamp
- Show previous inspection photo as a faint comparison overlay when available
- Enter inspection remarks
- Record visible progress or no-visible-progress reason
- Save inspection data offline
- Automatically synchronize when internet returns
- Show sync status and errors
- Prevent duplicate submissions using UUID-based request identifiers

Use supported Expo APIs and device permissions.

## 9. AI COMPARISON DISPLAY

Display backend-provided AI results using exactly these categories:

- visible_progress
- no_visible_change
- possible_damage
- cannot_compare

Show:
- Previous inspection image
- Current inspection image
- Comparison result
- AI explanation
- Image quality information
- GPS information
- Review status
- Human reviewer decision

Do not invent progress percentages or claim that AI certifies payments, quantities or work completion.

## 10. WORK MANAGEMENT UI

Provide work details screens with:
- Work ID
- Work name
- Mandal
- Gram Panchayat
- Habitation
- Department
- Work type
- Grant
- Sanction amount
- Agreement details
- Contractor
- Assigned officer
- Start date
- Expected completion date
- Extensions
- Progress
- Expenditure
- Bills
- Certified payments
- Pending payments
- Bottlenecks
- Action owner
- Action deadline
- Handover status

Keep 100% progress and handover status as separate fields.

## 11. API INTEGRATION

Use a centralized API client.

Configure:
- API base URL through environment variables
- JWT authentication
- Refresh-token handling according to backend contract
- Role-aware navigation
- Error handling
- Loading states
- Pagination
- Search
- Filtering
- File/image upload
- WebSocket real-time updates

Create a typed API service layer.

Never hardcode production API URLs or authentication credentials.

## 12. UI/UX DESIGN

Create a professional government infrastructure monitoring dashboard.

Design requirements:
- Modern and clean interface
- Responsive layouts
- Accessible controls
- Professional typography
- Clear status indicators
- Interactive charts
- Data tables
- GIS map panels
- Mobile-friendly navigation
- Light and dark theme
- Proper loading, empty and error states

Avoid unnecessary animations and decorative elements that reduce usability.

## 13. PROJECT STRUCTURE

Use a clean independent frontend repository:

asr-atlas-frontend/
  apps/
    web/
    mobile/
  packages/
    shared-types/
    shared-ui/
    api-client/
    i18n/
  docs/
    API_CONTRACT.md
    FRONTEND_ARCHITECTURE.md
  .env.example
  README.md

Use a suitable monorepo configuration to manage the web and mobile applications.

## 14. DEVELOPMENT RULES

- Inspect the existing project before modifying files.
- Never delete existing working code without approval.
- Do not create backend code in this repository.
- Do not invent API endpoints.
- Maintain TypeScript type safety.
- Use reusable components.
- Write tests for important workflows.
- Ensure responsive design.
- Document API integration requirements.
- Never expose API secrets or private credentials.

## 15. IMPLEMENTATION PHASES

Phase 1: Frontend architecture and project setup.

Phase 2: Design system and reusable components.

Phase 3: Authentication and role-based navigation.

Phase 4: Dashboard and GIS Atlas.

Phase 5: Work management modules.

Phase 6: Mobile field inspection and offline support.

Phase 7: API and WebSocket integration.

Phase 8: Reports, notifications and multilingual support.

Phase 9: Testing, optimization and deployment.

## 16. FINAL INSTRUCTION

Start with Phase 1 only.

First inspect the existing frontend repository and report its current structure.

Then prepare the implementation plan and create the project foundation without modifying or deleting unrelated files.

Do not jump to the next phase until the current phase is implemented and tested.

The frontend must be ready to connect with the separately developed ASR ATLAS Backend. i want to phase wise prompts