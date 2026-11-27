import type { components, paths } from './schema';

export type ProfileResponse = components['schemas']['ProfileResponse'];
export type StudentProfile = components['schemas']['StudentProfile'];
export type ConsentRequest = components['schemas']['ConsentRequest'];
export type ConsentResponse = components['schemas']['ConsentResponse'];
export type DeleteMeResponse = components['schemas']['DeleteMeResponse'];
export type UploadUrlRequest = components['schemas']['UploadUrlRequest'];
export type UploadUrlResponse = components['schemas']['UploadUrlResponse'];
export type DocumentRecord = components['schemas']['DocumentRecord'];
export type DocumentsListResponse = components['schemas']['DocumentsListResponse'];
export type ConfirmDocumentRequest = components['schemas']['ConfirmDocumentRequest'];
export type MismatchFinding = components['schemas']['MismatchFinding'];
export type MismatchResponse = components['schemas']['MismatchResponse'];

const API_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '');

export class ApiClient {
  private getToken: () => Promise<string | null>;

  constructor(getToken: () => Promise<string | null>) {
    this.getToken = getToken;
  }

  private async request<T>(path: keyof paths | string, init: RequestInit = {}): Promise<T> {
    const token = await this.getToken();
    const headers = new Headers(init.headers);
    headers.set('Content-Type', 'application/json');
    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
    });

    if (!res.ok) {
      let msg = `Request failed (${res.status})`;
      try {
        const errBody = (await res.json()) as { error?: string };
        if (errBody.error) msg = errBody.error;
      } catch {
        // Ignore parse error on non-JSON responses
      }
      throw new Error(msg);
    }

    return (await res.json()) as T;
  }

  getProfile(): Promise<ProfileResponse> {
    return this.request<ProfileResponse>('/profile', { method: 'GET' });
  }

  putProfile(profile: StudentProfile): Promise<ProfileResponse> {
    return this.request<ProfileResponse>('/profile', {
      method: 'PUT',
      body: JSON.stringify(profile),
    });
  }

  postConsent(payload: ConsentRequest): Promise<ConsentResponse> {
    return this.request<ConsentResponse>('/consent', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  deleteMe(): Promise<DeleteMeResponse> {
    return this.request<DeleteMeResponse>('/me', { method: 'DELETE' });
  }

  createDocumentUploadUrl(payload: UploadUrlRequest): Promise<UploadUrlResponse> {
    return this.request<UploadUrlResponse>('/documents/upload-url', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  listDocuments(): Promise<DocumentsListResponse> {
    return this.request<DocumentsListResponse>('/documents', { method: 'GET' });
  }

  confirmDocument(docId: string, payload: ConfirmDocumentRequest): Promise<DocumentRecord> {
    return this.request<DocumentRecord>(`/documents/${encodeURIComponent(docId)}/confirm`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  getMismatch(): Promise<MismatchResponse> {
    return this.request<MismatchResponse>('/mismatch', { method: 'GET' });
  }
}
