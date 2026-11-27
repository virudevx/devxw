# Backend (`/backend`)

Python 3.12 Lambda handlers and shared domain/security modules for Yojana Saathi.

## Phase 1 Modules
- `src/shared/pii_logger.py` — Structured JSON logger that redacts Aadhaar numbers, phone numbers, emails, bank account numbers, JWTs, and sensitive profile keys.
- `src/shared/phase1_repo.py` — Data access layer for `UsersTable`, `DocumentsTable` (TTL), `ApplicationsTable`, `EventsTable` (TTL), and KMS-encrypted S3 `VaultBucket`, including hard-deletion for `DELETE /me`.
- `src/handlers/identity.py` — HTTP API Lambda handler for:
  - `GET /profile`
  - `PUT /profile`
  - `POST /consent` (versioned DPDP consent + audit event)
  - `DELETE /me` (hard-deletes all user records across DynamoDB tables and S3 vault)

## Running Tests
```bash
PYTHONPATH=backend/src pytest backend/tests -v
```
