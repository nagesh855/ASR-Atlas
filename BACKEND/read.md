# ASR ATLAS – BACKEND MASTER DEVELOPMENT PROMPT

Act as a Senior Backend Architect, Python Developer, FastAPI Engineer, PostgreSQL/PostGIS Database Architect, GIS Engineer, AI Engineer and Security Engineer.

Build a production-quality backend named **ASR ATLAS – AI Powered Rural Infrastructure Monitoring and Management System** for ITDA Paderu, Andhra Pradesh.

## 1. IMPORTANT ARCHITECTURE RULE

Backend must be developed as a completely independent project and repository.

Do NOT build React, Vite, React Native, frontend components, UI screens or frontend styling in this repository.

The backend must provide secure REST APIs and WebSocket services for the separately developed ASR ATLAS Frontend.

Maintain a clear, versioned API contract.

## 2. TECHNOLOGY STACK

Core:
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

Database:
- PostgreSQL
- PostGIS

AI:
- Gemini API
- Gemini Live API
- Gemini Vision
- OpenCV
- NumPy
- PyTorch where justified

Real-time and background processing:
- WebSockets
- Redis
- Celery

Storage:
- Private S3-compatible object storage

Infrastructure:
- Docker
- Docker Compose
- Nginx
- HTTPS
- Linux cloud server

Testing:
- Pytest
- API integration tests
- Database tests
- Security tests

## 3. ITDA PADERU GEOGRAPHICAL STRUCTURE

Support these 11 mandals:

1. Ananthagiri
2. Araku Valley
3. Chintapalli
4. Dumbriguda
5. G. Madugula
6. G.K. Veedhi
7. Hukumpeta
8. Koyyuru
9. Munchingiputtu
10. Paderu
11. Pedabayalu

The system must support Gram Panchayats, habitations, roads, buildings, structures and infrastructure works.

Use imported official datasets as the source of truth.

Reference counts for initial reconciliation:
- 244 Gram Panchayats
- 3,905 habitations
- 457 suspected no-road habitations
- 2,435 roads
- 5,594 structures
- 606 works in progress
- 548 halted/stopped works
- 60 not-grounded works

Do not hardcode these counts as permanent production values.

## 4. DATABASE DESIGN

Design normalized PostgreSQL/PostGIS tables for:

- Users
- Roles
- Permissions
- Jurisdictions
- Mandals
- Gram Panchayats
- Habitations
- Roads
- Buildings
- Structures
- Departments
- Grants
- Works
- Contractors
- Officers
- Agreements
- Sanctions
- Work Progress
- Bills
- Certified Payments
- Inspections
- Inspection Images
- AI Comparisons
- Review Decisions
- Notifications
- Audit Logs
- Device Registrations
- Sync Records

Use:
- UUID primary keys
- Foreign keys
- Indexes
- Unique constraints
- Timestamps
- Soft deletion where appropriate
- PostGIS geometry types and spatial indexes

Create migrations using Alembic.

## 5. AUTHENTICATION AND AUTHORIZATION

Implement secure authentication and authorization.

Roles:
- Super Admin
- District Officer
- EE
- DEE
- AEE
- AE
- Field Engineer
- Authorized Viewer

Requirements:
- Secure login
- JWT access tokens
- Refresh-token strategy
- Password hashing
- Role-based access control
- Jurisdiction-based access control
- Account status
- Token revocation strategy
- Audit logging

Enforce all permissions on the backend.

Users must not access data outside their assigned jurisdiction.

## 6. GIS AND DATA IMPORT

Build services for:
- GeoJSON import
- KML import
- Excel workbook import
- GIS validation
- Duplicate detection
- Coordinate validation
- Spatial queries
- Nearest motorable road
- Habitation connectivity analysis
- Road and building layers

Support filters by:
- Mandal
- Gram Panchayat
- Department
- Work type
- Grant
- Year
- Contractor
- Officer
- Work status

Keep separate data fields for:
- No linked work
- No road work
- Suspected no-road habitation
- Doli status

Ensure map data, list data, counts and exports reconcile.

## 7. WORK MANAGEMENT

Implement complete work management APIs.

Each work must support:
- Work ID
- Work name
- Department
- Mandal
- Gram Panchayat
- Habitation
- Work type
- Grant
- Sanction
- Agreement
- Contractor
- Responsible officers
- Start date
- Expected completion date
- Extension details
- Physical progress
- Financial progress
- Expenditure
- Bills
- Certified payments
- Pending payments
- Bottlenecks
- Action owners
- Deadlines
- Handover status

Financial calculation:

Pending certified payment = Net amount passed minus payments made against that bill.

Keep uncertified claims separate from certified pending payments.

100% progress must not automatically mean handover completed.

Unpaid bills must remain visible after handover.

## 8. FIELD INSPECTION APIs

Implement secure inspection submission APIs.

Capture:
- Work ID
- Inspection UUID
- User ID
- Device information
- Device timestamp
- GPS coordinates
- GPS accuracy
- Current inspection photo
- Remarks
- Progress observations
- No-visible-progress reason

Validate:
- User assignment
- Work jurisdiction
- Location
- Required fields
- Image metadata
- Duplicate request IDs

Support offline synchronization.

Use UUID-based idempotency so the same offline inspection cannot be inserted twice.

Support automatic synchronization when the mobile device reconnects.

## 9. IMAGE STORAGE AND AI COMPARISON

Store inspection images in private object storage.

Use:
- SHA-256
- Perceptual hashing
- OpenCV
- Image quality validation
- Blur detection
- Brightness checks
- Viewpoint matching

Compare only suitable matching viewpoints.

Return exactly one of these AI result categories:

1. visible_progress
2. no_visible_change
3. possible_damage
4. cannot_compare

If no baseline exists, save the first image as the baseline.

If last week's image is missing, report the actual inspection gap.

Never invent progress percentages.

AI must never certify:
- Work quantity
- Bill amount
- Payment
- Work completion
- Contractor misconduct

Human reviewers must make official decisions.

Record:
- AI provider
- Model
- Timestamp
- Input image references
- Output
- Human review decision

Use approved AI providers only.

Do not send real government/project images to external AI services without written authorization and appropriate data protection safeguards.

## 10. REVIEW AND APPROVAL WORKFLOW

Implement APIs for AE/AEE review.

Reviewers can:
- Accept inspection
- Return inspection
- Provide return reason
- Set correction deadline
- Add remarks
- View previous inspection
- View AI comparison
- View audit history

Maintain immutable review history.

## 11. REAL-TIME SERVICES

Implement WebSockets for:
- Inspection status updates
- Work progress updates
- Review decisions
- Notifications
- Sync status

Use Redis and Celery for appropriate background jobs.

Implement reliable reconnection and retry handling.

## 12. MULTILINGUAL AI VOICE ASSISTANT

Integrate Gemini Live API where approved.

Support:
- Telugu
- English
- Hindi

The assistant must answer using authorized backend information.

It must respect user roles and jurisdiction restrictions.

Do not expose private information to unauthorized users.

Provide clear fallback responses when information is unavailable.

## 13. API DESIGN

Use versioned APIs:

/api/v1/auth
/api/v1/users
/api/v1/roles
/api/v1/mandals
/api/v1/gram-panchayats
/api/v1/habitations
/api/v1/roads
/api/v1/structures
/api/v1/gis
/api/v1/works
/api/v1/contractors
/api/v1/officers
/api/v1/finance
/api/v1/inspections
/api/v1/ai
/api/v1/reviews
/api/v1/notifications
/api/v1/reports

These are proposed route groups. Define exact endpoint methods, schemas, permissions and response structures in the API contract.

Use:
- Consistent JSON responses
- Pagination
- Filtering
- Validation
- Error handling
- OpenAPI documentation

## 14. PROJECT STRUCTURE

Create an independent repository:

asr-atlas-backend/
  app/
    api/
      v1/
    core/
    models/
    schemas/
    services/
    repositories/
    security/
    gis/
    ai/
    integrations/
    workers/
    db/
    main.py
  migrations/
  tests/
  scripts/
  docs/
    API_CONTRACT.md
    DATABASE_SCHEMA.md
    SECURITY.md
  infrastructure/
  .env.example
  Dockerfile
  docker-compose.yml
  README.md

## 15. SECURITY REQUIREMENTS

Implement:
- HTTPS
- Secure password hashing
- JWT validation
- Role and jurisdiction authorization
- Rate limiting
- Input validation
- Private image storage
- Temporary signed image URLs
- Secure secrets management
- Audit logs
- Database backups
- Backup restoration tests
- File upload validation
- CORS restricted to approved frontend origins

Never expose credentials or private storage URLs.

## 16. TESTING AND VALIDATION

Test:
- Authentication
- Authorization
- Jurisdiction restrictions
- GIS import
- Spatial queries
- Work management
- Financial calculations
- Inspection submission
- Duplicate sync prevention
- Offline synchronization
- AI comparison categories
- Review workflow
- WebSocket updates
- Backup and restore

Use realistic test data and test at least 20 randomly selected villages/works where source data is available.

## 17. IMPLEMENTATION PHASES

Phase 1: Backend architecture and environment setup.

Phase 2: PostgreSQL/PostGIS and database models.

Phase 3: Authentication and role permissions.

Phase 4: GIS and official data import.

Phase 5: Work and financial management.

Phase 6: Inspection and offline synchronization APIs.

Phase 7: AI image comparison.

Phase 8: Review and notification services.

Phase 9: WebSocket and Gemini Live integration.

Phase 10: Testing, Docker and cloud deployment.

## 18. FINAL INSTRUCTION

Start with Phase 1 only.

First inspect the existing backend repository and report its current structure.

Do not delete or overwrite existing working code.

Prepare the architecture, environment configuration and implementation plan.

Do not proceed to the next phase until the current phase has been implemented and tested.

The backend must provide a documented, secure API contract that the separately developed ASR ATLAS Frontend can consume.