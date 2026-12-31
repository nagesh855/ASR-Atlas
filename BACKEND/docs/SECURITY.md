# Phase 3 Authentication and Authorization Security

## Authentication

- Passwords use bcrypt.
- Access JWTs expire after 15 minutes by default.
- Refresh JWTs expire after 7 days by default.
- Refresh tokens are stored as SHA-256 hashes.
- Refresh-token rotation revokes the old token and records its replacement.
- Logout revokes the refresh token.
- Password reset tokens are stored as SHA-256 hashes and expire after 30 minutes.
- Password reset confirmation revokes all refresh tokens.

## Authorization

- Backend dependencies parse access JWTs and load the current user from PostgreSQL.
- Disabled/deleted users cannot authenticate.
- RBAC checks role codes.
- Permission checks use role-to-permission assignments.
- Super Admin is system-wide.
- Non-super-admin user APIs enforce jurisdiction overlap.
- User jurisdiction assignments support district, mandal, Gram Panchayat, and habitation scope.
- Phase 5 work APIs enforce district/mandal/Gram Panchayat/habitation scope.
- Field Engineer work access is limited to assigned work or responsible officer work.
- Later inspection APIs must additionally check assigned work/officer scope.

Phase 6 inspection APIs enforce:

- authenticated user ID must match submitted user ID
- Field Engineer work access requires assigned or responsible officer scope
- ordinary roles require district/mandal/GP/habitation work scope
- device UUID must be registered to the authenticated user
- inspection UUID conflict is returned instead of silent overwrite
- current image is validated as JPEG/PNG and SHA-256 checksum is verified

Phase 8 review APIs enforce:

- AE/AEE/Super Admin role check
- `reviews.decide` permission
- work jurisdiction access
- append-only review decision history
- mandatory return reason and correction deadline

## Jurisdiction Critical Rule

The backend must never rely on frontend restrictions.

For user APIs:

- Super Admin: all users.
- District Officer: users within assigned district.
- EE/DEE/AEE/AE: users within assigned mandal/GP/habitation scope.
- Field Engineer: assigned work and assigned jurisdiction only.
- Authorized Viewer: assigned jurisdiction only.

The current Phase 3 user APIs enforce jurisdiction overlap. Phase 5 work APIs enforce
work jurisdiction and Field Engineer assigned-work scope.

## Failed Login Protection

- Invalid username/password returns a generic 401 response.
- Failed count increments on bad passwords.
- Five failures lock the account for 15 minutes by default.
- Login attempts are rate-limited per IP plus identifier.
- The rate limiter is process-local. Production multi-instance deployments must use Redis
  or a shared gateway rate limiter.

## Password Reset

- Reset request always returns a generic message.
- Reset tokens are random, hashed in database, single-use, and short-lived.
- Development can return a reset token only when `PASSWORD_RESET_RETURN_TOKEN=true`.
- Production requires SMTP configuration and `PASSWORD_RESET_RETURN_TOKEN=false`.
- SMTP delivery is implemented through `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`,
  `SMTP_PASSWORD`, `SMTP_FROM`, and `PASSWORD_RESET_BASE_URL`.
- A missing SMTP host in production returns an explicit 503.

## Audit

Authentication events are written to `audit_logs`:

- login_success
- login_failed
- login_disabled
- login_locked
- refresh_rotated
- logout
- password_reset_requested
- password_reset_completed

Identifiers are hashed before audit storage.

## Production Requirements

- Set a strong random `JWT_SECRET_KEY`.
- Production startup rejects missing, empty, short, or development-default JWT secrets.
- SMTP delivery failures return the same generic reset response as nonexistent accounts.
- Disabled/locked accounts return generic invalid-credentials responses.
- Role assignment to super_admin is restricted to super_admin callers.
- Jurisdiction assignment creation/update is restricted to caller scope.
- Payment transactions lock the bill row to prevent concurrent overpayment.
- Set `PASSWORD_RESET_RETURN_TOKEN=false`.
- Configure SMTP.
- Use HTTPS.
- Store refresh tokens in secure HTTP-only cookies for web where possible.
- Mobile clients must store refresh tokens in secure storage.
- Run `scripts/bootstrap_security.py` once to create fixed roles, permissions, and the
  initial Super Admin. Change the bootstrap password immediately.
- Replace process-local rate limiting with Redis/shared gateway limits.
- Global process-local rate limiting is enabled for HTTP; production multi-instance
  deployments require Redis/shared gateway limits.
- Restrict CORS origins.
- Rotate JWT secrets through a controlled key-management process.
- Nginx production configuration redirects HTTP to HTTPS and uses TLS 1.2/1.3.
- Private image storage requires S3 private ACL and signed URLs.
- SQLAlchemy parameterized queries protect database access from SQL injection.
