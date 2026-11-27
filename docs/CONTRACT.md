# API Contract (`/docs/CONTRACT.md`)

## Authentication
- All endpoints require an **Amazon Cognito JWT** passed as `Authorization: Bearer <id_token_or_access_token>`.
- In local mock mode (`VITE_USE_MOCKS=true`), Mock Service Worker intercepts requests and serves JSON from `/docs/fixtures/`.
- In local backend dev mode (`USE_LOCAL_STORE=1`), `X-Demo-User` may be used for iteration.

## Error Format
All `4xx` / `5xx` responses return JSON matching `ErrorResponse`:
```json
{
  "error": "Human-readable error description",
  "code": "VALIDATION_ERROR",
  "requestId": "optional-aws-request-id"
}
```

## Pagination
List endpoints (`GET /documents`, `GET /applications`) support cursor pagination via `nextToken` (null when no further items exist) and `limit` query parameter.
