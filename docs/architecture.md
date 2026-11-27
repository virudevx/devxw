# Yojana Saathi Architecture & Privacy Controls

## AWS Service Mapping
| Need | AWS Service | Rationale |
|---|---|---|
| Frontend hosting | S3 + CloudFront (OAC) | HTTPS, global CDN, free-tier friendly |
| Auth | Cognito User Pool + JWT Authorizer | Managed sign-in with JWTs for PWA and Chrome extension |
| API | API Gateway HTTP API + Lambda (Python 3.12) | Serverless, pay-per-use, built-in throttling |
| Data | DynamoDB (`PAY_PER_REQUEST`, TTL on Documents & Events) | Simple key-value access, TTL retention limits |
| Documents | S3 + KMS + Lifecycle rules | Private, encrypted at rest, automated cleanup |
| Document reading | Bedrock (Claude vision) + Textract fallback | Hindi/Marathi/English docs to strict JSON |
| Matching/eligibility | Plain Lambda code | Deterministic rules decide; AI only explains |
| Assistant | Bedrock + DynamoDB retrieval | Grounded in curated official sources; avoids OpenSearch fixed cost |
| Notifications | SES + EventBridge Scheduler | Email deadline reminders (skip SMS due to DLT) |
| Ops | CloudWatch, Budgets, SSM, SAM | Cost control and reproducibility |

## Hard Privacy & Safety Rules
1. **Aadhaar Zero-Storage**: Aadhaar images are processed strictly in memory and never uploaded to S3 or persisted; full 12-digit Aadhaar numbers are never stored or logged. Only user-confirmed derived demographic fields are retained.
2. **Versioned Consent & Right to Erasure**: `POST /consent` records timestamped, versioned consent. `DELETE /me` performs hard deletion across all user-scoped DynamoDB tables (`Users`, `Documents`, `Applications`, `Events`) and all S3 objects under `users/{user_id}/`.
3. **PII-Safe Logging**: All Lambda logs pass through `shared.pii_logger` which masks Aadhaar, phone, email, bank account numbers, JWTs, and sensitive profile keys.
4. **No Credential Touch / No Auto-Submit**: The extension never reads/fills passwords, OTPs, or CAPTCHAs and never clicks Submit.
