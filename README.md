# Yojana Saathi

**Yojana Saathi** is an AWS-powered PWA and Manifest V3 Chrome Extension that helps Indian college students prepare, verify, fill, and track government scholarship applications (MahaDBT 2.0 & NSP) with fewer rejections and less cyber-café dependence.

## Monorepo Layout

- [`/infra`](infra/README.md) — AWS SAM template (`template.yaml`), Cognito, HTTP API, DynamoDB tables, KMS-encrypted S3 vault, SSM parameters, CloudWatch & Budget guardrails.
- [`/backend`](backend/README.md) — Python 3.12 Lambda handlers, shared domain/validation modules, PII-safe logging utility, and unit tests.
- [`/frontend`](frontend/README.md) — React + Vite + TypeScript + Tailwind CSS PWA (mobile-first, English/Hindi/Marathi).
- [`/extension`](extension/README.md) — Manifest V3 Chrome Extension using Portal Adapters (label-only mapping; never touches passwords/OTPs/CAPTCHAs or Submit).
- [`/mock-portal`](mock-portal/README.md) — Clearly labelled **SIMULATED** scholarship portal for safe end-to-end demos.
- [`/data`](data/README.md) — Data-driven scholarship scheme definitions (`verified: false` until human-verified), portal adapters, and curated official KB sources.
- [`/docs`](docs/README.md) — Architecture, data model, privacy/DPDP consent rules, and hackathon deployment notes.

## Quick Commands

```bash
make test     # Run backend unit tests
make build    # Build SAM artifacts
make deploy   # Deploy stack via AWS SAM
make logs     # Tail Lambda logs via SAM
```
