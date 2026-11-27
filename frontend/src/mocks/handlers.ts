import { http, HttpResponse } from 'msw';

import profileFixture from '@fixtures/profile.json';
import consentFixture from '@fixtures/consent.json';
import deleteMeFixture from '@fixtures/delete_me.json';
import uploadUrlFixture from '@fixtures/upload_url.json';
import documentsFixture from '@fixtures/documents.json';
import mismatchFixture from '@fixtures/mismatch.json';
import schemesForMeFixture from '@fixtures/schemes_for_me.json';
import schemeDetailFixture from '@fixtures/scheme_detail.json';
import schemeChecklistFixture from '@fixtures/scheme_checklist.json';
import portalAdapterFixture from '@fixtures/portal_adapter.json';
import mapFieldsFixture from '@fixtures/map_fields.json';
import applicationsFixture from '@fixtures/applications.json';
import applicationEventsFixture from '@fixtures/application_events.json';
import assistantFixture from '@fixtures/assistant.json';

interface MockUserSessionState {
  profile: typeof profileFixture;
  documents: typeof documentsFixture;
  dirtyDocs: boolean;
}

const DOC_FIELD_SCHEMAS: Record<string, Record<string, unknown>> = {
  aadhaar_masked: { name: null, date_of_birth: null, last4_digits: null, language: null },
  pan: { name: null, father_name: null, date_of_birth: null, pan_last4: null, language: null },
  marksheet_10: { name: null, father_name: null, mother_name: null, date_of_birth: null, issuer: null, issue_date: null, percentage: null, language: null },
  marksheet_12: { name: null, father_name: null, mother_name: null, date_of_birth: null, issuer: null, issue_date: null, percentage: null, language: null },
  income_cert: { name: null, father_name: null, issuer: null, issue_date: null, amount: null, validity: null, certificate_number: null, language: null },
  caste_cert: { name: null, father_name: null, category: null, issuer: null, issue_date: null, validity: null, certificate_number: null, language: null },
  domicile: { name: null, father_name: null, state: null, district: null, issuer: null, issue_date: null, validity: null, certificate_number: null, language: null },
  bank_passbook: { account_holder_name: null, bank_name: null, ifsc_code: null, account_last4: null, aadhaar_seeded: null, language: null },
  admission_fee_receipt: { name: null, institution: null, course: null, amount: null, issue_date: null, academic_year: null, language: null },
};

const sessionStates = new Map<string, MockUserSessionState>();

function getSessionKey(request: Request): string {
  const auth = request.headers.get('Authorization') || '';
  return auth.replace(/^Bearer\s+/i, '').trim() || 'mock-jwt-token';
}

function getUserState(request: Request): MockUserSessionState {
  const key = getSessionKey(request);
  let state = sessionStates.get(key);
  if (!state) {
    if (key === 'mock-jwt-token') {
      state = {
        profile: structuredClone(profileFixture),
        documents: structuredClone(documentsFixture),
        dirtyDocs: false,
      };
    } else {
      const email = key.startsWith('mock-jwt-user:') ? key.slice('mock-jwt-user:'.length) : '';
      state = {
        profile: {
          user_id: key,
          exists: false,
          profile: { email } as typeof profileFixture.profile,
          consent: {
            accepted: false,
            current_required_version: '2026.1',
            accepted_version: '',
            updated_at: '',
            history: [],
          },
          updated_at: '',
        },
        documents: { items: [], nextToken: null },
        dirtyDocs: true,
      };
    }
    sessionStates.set(key, state);
  }
  return state;
}

export function resetMockState(): void {
  sessionStates.clear();
}

function computeDynamicMismatch(state: MockUserSessionState) {
  const findings: typeof mismatchFixture.findings = [];
  const confirmed = state.documents.items.filter((d) => d.status === 'confirmed');
  const profileName = String(state.profile.profile.full_name || '').trim();

  const nameSources: Array<{ doc: string; value: string }> = [];
  if (profileName) {
    nameSources.push({ doc: 'Student Profile', value: profileName });
  }
  for (const d of confirmed) {
    const f = d.extractedFields as Record<string, unknown>;
    const raw =
      d.docType === 'bank_passbook'
        ? f.account_holder_name
        : f.full_name ?? f.name;
    if (typeof raw === 'string' && raw.trim()) {
      nameSources.push({ doc: d.docType, value: raw.trim() });
    }
  }

  if (nameSources.length >= 2) {
    const anchor = nameSources[0];
    for (const other of nameSources.slice(1)) {
      if (anchor.value.toLowerCase() !== other.value.toLowerCase()) {
        findings.push({
          id: `name-mismatch-${other.doc}`,
          severity: 'BLOCKER',
          field: 'full_name',
          docA: anchor.doc,
          valueA: anchor.value,
          docB: other.doc,
          valueB: other.value,
          plainExplanation: `Name on ${anchor.doc} ('${anchor.value}') does not match ${other.doc} ('${other.value}').`,
          fixSteps: [
            'Verify spelling across Aadhaar, Marksheet, and Certificates.',
            'Update the mismatched field or document before applying.',
          ],
        });
      }
    }
  }

  const dobSources: Array<{ doc: string; value: string }> = [];
  if (state.profile.profile.date_of_birth) {
    dobSources.push({ doc: 'Student Profile', value: String(state.profile.profile.date_of_birth) });
  }
  for (const d of confirmed) {
    const dob = (d.extractedFields as Record<string, unknown>).date_of_birth;
    if (typeof dob === 'string' && dob.trim()) {
      dobSources.push({ doc: d.docType, value: dob.trim() });
    }
  }
  if (dobSources.length >= 2) {
    const base = dobSources[0];
    for (const other of dobSources.slice(1)) {
      if (base.value !== other.value) {
        findings.push({
          id: `dob-mismatch-${other.doc}`,
          severity: 'BLOCKER',
          field: 'date_of_birth',
          docA: base.doc,
          valueA: base.value,
          docB: other.doc,
          valueB: other.value,
          plainExplanation: `Date of Birth on ${base.doc} (${base.value}) does not match ${other.doc} (${other.value}).`,
          fixSteps: ['Ensure DOB matches your Class 10 Marksheet and Aadhaar.'],
        });
      }
    }
  }

  const blockerCount = findings.filter((f) => f.severity === 'BLOCKER').length;
  const warningCount = findings.filter((f) => f.severity === 'WARNING').length;
  return {
    readyToApply: blockerCount === 0,
    blockerCount,
    warningCount,
    findings,
  };
}

export const handlers = [
  http.get('*/profile', ({ request }) => {
    return HttpResponse.json(getUserState(request).profile);
  }),

  http.put('*/profile', async ({ request }) => {
    const state = getUserState(request);
    const body = (await request.json()) as Record<string, unknown>;
    state.profile = {
      ...state.profile,
      exists: true,
      profile: {
        ...state.profile.profile,
        ...body,
      },
      updated_at: new Date().toISOString(),
    };
    return HttpResponse.json(state.profile);
  }),

  http.post('*/consent', async ({ request }) => {
    const state = getUserState(request);
    const body = (await request.json()) as {
      version?: string;
      accepted: boolean;
      purposes?: string[];
      language?: string;
    };
    const now = new Date().toISOString();
    const version = body.version || consentFixture.consent.current_required_version;
    const entry = {
      version,
      accepted: Boolean(body.accepted),
      purposes: body.purposes || consentFixture.consent.history[0].purposes,
      language: body.language || 'en',
      recorded_at: now,
    };
    state.profile = {
      ...state.profile,
      consent: {
        ...state.profile.consent,
        accepted: Boolean(body.accepted),
        accepted_version: body.accepted ? version : '',
        updated_at: now,
        history: [...state.profile.consent.history, entry],
      },
    };
    return HttpResponse.json(
      { user_id: state.profile.user_id, consent: state.profile.consent },
      { status: 201 }
    );
  }),

  http.delete('*/me', ({ request }) => {
    const state = getUserState(request);
    state.profile = {
      user_id: state.profile.user_id,
      exists: false,
      profile: {} as typeof profileFixture.profile,
      consent: {
        accepted: false,
        current_required_version: '2026.1',
        accepted_version: '',
        updated_at: new Date().toISOString(),
        history: [],
      },
      updated_at: new Date().toISOString(),
    };
    state.documents = { items: [], nextToken: null };
    state.dirtyDocs = true;
    return HttpResponse.json(deleteMeFixture);
  }),

  http.post('*/documents/upload-url', async ({ request }) => {
    const state = getUserState(request);
    const body = (await request.json()) as { docType?: string };
    const docType = body.docType || 'income_cert';
    const docId = `doc-${docType}-${Date.now().toString().slice(-4)}`;

    // Do NOT inject hardcoded 'Rajesh Kumar' onto user-uploaded files; leave fields blank for confirmation
    const blankFields = structuredClone(DOC_FIELD_SCHEMAS[docType] || { name: null, issue_date: null });
    const newRecord = {
      docId,
      docType,
      status: 'unconfirmed' as const,
      extractedFields: blankFields,
      updatedAt: new Date().toISOString(),
    };

    state.documents = {
      ...state.documents,
      items: [
        newRecord as (typeof state.documents.items)[number],
        ...state.documents.items.filter((d) => d.docType !== docType),
      ],
    };
    state.dirtyDocs = true;
    return HttpResponse.json({
      ...uploadUrlFixture,
      docId,
      s3Key: `users/${state.profile.user_id}/${docType}/${docId}.jpg`,
    });
  }),

  http.get('*/documents', ({ request }) => HttpResponse.json(getUserState(request).documents)),

  http.post('*/documents/:id/confirm', async ({ params, request }) => {
    const state = getUserState(request);
    const body = (await request.json()) as { confirmedFields?: Record<string, unknown> };
    const docId = String(params.id);
    const existing = state.documents.items.find((d) => d.docId === docId);
    const updated = {
      docId,
      docType: existing?.docType || 'marksheet_12',
      status: 'confirmed' as const,
      extractedFields: body.confirmedFields || existing?.extractedFields || {},
      updatedAt: new Date().toISOString(),
    };
    state.documents = {
      ...state.documents,
      items: state.documents.items.map((d) => (d.docId === docId ? (updated as typeof d) : d)),
    };
    state.dirtyDocs = true;
    return HttpResponse.json(updated);
  }),

  http.get('*/mismatch', ({ request }) => {
    const state = getUserState(request);
    if (!state.dirtyDocs && getSessionKey(request) === 'mock-jwt-token') {
      return HttpResponse.json(mismatchFixture);
    }
    return HttpResponse.json(computeDynamicMismatch(state));
  }),

  http.get('*/schemes/for-me', () => HttpResponse.json(schemesForMeFixture)),
  http.get('*/schemes/:id/checklist', () => HttpResponse.json(schemeChecklistFixture)),
  http.get('*/schemes/:id', () => HttpResponse.json(schemeDetailFixture)),
  http.get('*/portals/:portalId/adapter', () => HttpResponse.json(portalAdapterFixture)),
  http.post('*/map-fields', () => HttpResponse.json(mapFieldsFixture)),
  http.get('*/applications', () => HttpResponse.json(applicationsFixture)),
  http.post('*/applications', async ({ request }) => {
    const body = (await request.json()) as { schemeId: string; portalId: string; stage?: string };
    return HttpResponse.json(
      {
        applicationId: 'app-new-001',
        schemeId: body.schemeId,
        schemeName: 'Demo Scheme',
        portalId: body.portalId,
        stage: body.stage || 'Draft',
        rawRemark: null,
        plainReason: { en: '', hi: '', mr: '' },
        fixSteps: [],
        officialUrl: null,
        updatedAt: new Date().toISOString(),
      },
      { status: 201 }
    );
  }),
  http.post('*/applications/:id/status', () => HttpResponse.json(applicationsFixture.items[0])),
  http.get('*/applications/:id/events', () => HttpResponse.json(applicationEventsFixture)),
  http.post('*/assistant', () => HttpResponse.json(assistantFixture)),
];
