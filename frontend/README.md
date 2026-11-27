# Frontend (`/frontend`)

React + Vite + TypeScript + Tailwind CSS Progressive Web App (PWA) for **Yojana Saathi**.

## Features Implemented (Step F1)
- **Installable PWA**: `vite-plugin-pwa` Web Manifest + Service Worker + 192px/512px icons.
- **Trilingual i18n**: English (`en`), Hindi (`hi`), and Marathi (`mr`) with instant header & settings toggle.
- **Accessibility**: Mobile-first (`360px+`), large fonts, high contrast, `>=44px` touch targets, keyboard navigation, skip link, and ARIA roles.
- **Screens**:
  - Cognito Sign-in / Sign-up / Email verification (plus Demo Mode when `VITE_USE_MOCKS=true`)
  - Plain-language versioned Consent screen (`POST /consent`)
  - 4-step Student Profile Wizard (`GET /profile`, `PUT /profile`)
  - Settings screen with **Delete all my data** confirmation modal (`DELETE /me`)
- **Generated API Client & MSW Mock Layer**:
  - `src/api/schema.d.ts` generated from `/docs/openapi.yaml` via `npm run generate:api`.
  - Mock Service Worker (`src/mocks/handlers.ts`) serves `/docs/fixtures/*.json` for every contract endpoint when `VITE_USE_MOCKS=true`.

## Local Development
```bash
cd frontend
cp .env.example .env
npm install
npm run generate:api
npm run dev
```

## Build & Test
```bash
cd frontend
npm test
npm run build
```
