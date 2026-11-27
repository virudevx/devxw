# Infrastructure (`/infra`)

AWS SAM Infrastructure-as-Code for Yojana Saathi.

## Resources Provisioned
- **Cognito**: User Pool (`Email` sign-in) + App Client (`ALLOW_USER_SRP_AUTH`, `ALLOW_REFRESH_TOKEN_AUTH`)
- **API Gateway HTTP API**: Cognito JWT Authorizer + stage throttling (`ThrottlingBurstLimit` & `ThrottlingRateLimit`)
- **DynamoDB (`PAY_PER_REQUEST`)**:
  - `UsersTable` (`PK: user_id`) — student profile & versioned consent state
  - `DocumentsTable` (`PK: user_id`, `SK: doc_id`, TTL: `expires_at`) — non-Aadhaar document metadata & user-confirmed derived fields
  - `SchemesTable` (`PK: scheme_id`, GSI `PortalIndex`) — data-driven scheme definitions
  - `ApplicationsTable` (`PK: user_id`, `SK: application_id`) — tracked applications & statuses
  - `KnowledgeBaseTable` (`PK: kb_id`, GSI `PortalIndex`) — curated official troubleshooting entries
  - `EventsTable` (`PK: user_id`, `SK: event_id`, TTL: `expires_at`) — audit/consent/reminder events
- **S3 Vault + KMS**: Private KMS-encrypted S3 bucket for non-Aadhaar documents with public access blocked and lifecycle expiration rules
- **Frontend Hosting**: Private S3 bucket + CloudFront OAC distribution
- **SSM Parameter Store**: Non-secret configuration parameters under `/yojana-saathi/<env>/...`
- **CloudWatch + AWS Budgets**: Log group retention + monthly budget alert guardrail

## Deploy
```bash
sam build -t infra/template.yaml
sam deploy --guided --template-file .aws-sam/build/template.yaml
```
