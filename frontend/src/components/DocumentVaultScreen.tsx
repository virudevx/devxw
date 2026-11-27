import React, { useCallback, useEffect, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  Clock,
  FileCheck2,
  FileWarning,
  RefreshCw,
  ShieldAlert,
  Upload,
} from 'lucide-react';
import type { ApiClient, DocumentRecord, UploadUrlRequest } from '@/api/client';
import { useI18n } from '@/i18n/I18nContext';

type DocType = UploadUrlRequest['docType'];

const REQUIRED_DOCS: DocType[] = [
  'aadhaar_masked',
  'marksheet_10',
  'marksheet_12',
  'income_cert',
  'caste_cert',
  'domicile',
  'bank_passbook',
];

const OPTIONAL_DOCS: DocType[] = ['pan', 'admission_fee_receipt'];

interface DocumentVaultScreenProps {
  api: ApiClient;
  isMockMode: boolean;
}

export const DocumentVaultScreen: React.FC<DocumentVaultScreenProps> = ({
  api,
  isMockMode,
}) => {
  const { t } = useI18n();
  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploadingType, setUploadingType] = useState<DocType | null>(null);
  const [confirmingDoc, setConfirmingDoc] = useState<DocumentRecord | null>(null);
  const [editFields, setEditFields] = useState<Record<string, string>>({});
  const [savingConfirm, setSavingConfirm] = useState(false);
  const [savedBanner, setSavedBanner] = useState<string | null>(null);

  const fetchDocuments = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listDocuments();
      setDocs(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load documents');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    void fetchDocuments();
  }, [fetchDocuments]);

  const openConfirmPanel = (doc: DocumentRecord) => {
    const draft: Record<string, string> = {};
    for (const [key, val] of Object.entries(doc.extractedFields || {})) {
      draft[key] = val === null || val === undefined ? '' : String(val);
    }
    setEditFields(draft);
    setConfirmingDoc(doc);
    setSavedBanner(null);
  };

  const handleFileSelected = async (docType: DocType, file: File | undefined) => {
    if (!file) return;
    setError(null);
    setSavedBanner(null);
    setUploadingType(docType);
    try {
      const contentType = file.type || 'image/jpeg';
      const uploadMeta = await api.createDocumentUploadUrl({
        docType,
        contentType,
        fileSizeBytes: file.size || 1024,
      });

      if (!isMockMode && !uploadMeta.uploadUrl.startsWith('https://mock-s3.local')) {
        const putRes = await fetch(uploadMeta.uploadUrl, {
          method: 'PUT',
          headers: { 'Content-Type': contentType },
          body: file,
        });
        if (!putRes.ok) {
          throw new Error(`Upload failed (${putRes.status})`);
        }
      }

      const refreshed = await api.listDocuments();
      setDocs(refreshed.items);
      const created = refreshed.items.find((d) => d.docId === uploadMeta.docId);
      if (created) {
        openConfirmPanel(created);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploadingType(null);
    }
  };

  const handleConfirmSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!confirmingDoc) return;
    setSavingConfirm(true);
    setError(null);
    try {
      const confirmedPayload: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(editFields)) {
        const trimmed = v.trim();
        if (trimmed === '') {
          confirmedPayload[k] = null;
        } else if (k === 'amount' || k === 'percentage') {
          const num = Number(trimmed);
          confirmedPayload[k] = Number.isNaN(num) ? trimmed : num;
        } else {
          confirmedPayload[k] = trimmed;
        }
      }
      const updated = await api.confirmDocument(confirmingDoc.docId, {
        confirmedFields: confirmedPayload,
      });
      setDocs((prev) => prev.map((d) => (d.docId === updated.docId ? updated : d)));
      setConfirmingDoc(null);
      setSavedBanner(t.vault.confirmSavedBanner);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Confirmation failed');
    } finally {
      setSavingConfirm(false);
    }
  };

  const renderDocCard = (docType: DocType, isRequired: boolean) => {
    const existing = docs.find((d) => d.docType === docType);
    const label = t.vault.docLabels[docType] || docType;
    const isUploading = uploadingType === docType;

    const statusBadge = existing ? (
      existing.status === 'confirmed' ? (
        <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-100 px-2.5 py-1 text-xs font-extrabold text-emerald-950">
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          {t.vault.statusConfirmed}
        </span>
      ) : (
        <span className="inline-flex items-center gap-1 rounded-lg bg-amber-100 px-2.5 py-1 text-xs font-extrabold text-amber-950">
          <Clock className="h-4 w-4" aria-hidden="true" />
          {t.vault.statusUnconfirmed}
        </span>
      )
    ) : (
      <span className="inline-flex items-center gap-1 rounded-lg bg-slate-200 px-2.5 py-1 text-xs font-extrabold text-slate-900">
        <FileWarning className="h-4 w-4" aria-hidden="true" />
        {t.vault.statusMissing}
      </span>
    );

    return (
      <article
        key={docType}
        className="rounded-xl border-2 border-slate-300 bg-white p-4 shadow-xs"
      >
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <h3 className="text-lg font-bold text-slate-950">{label}</h3>
            <p className="text-xs font-bold uppercase tracking-wide text-slate-600">
              {isRequired ? 'Required' : 'Optional'}
            </p>
          </div>
          {statusBadge}
        </div>

        {docType === 'aadhaar_masked' && (
          <p className="mt-2 rounded-lg border border-amber-600 bg-amber-50 px-3 py-2 text-sm font-semibold text-amber-950">
            {t.vault.aadhaarNotice}
          </p>
        )}

        <div className="mt-4 flex flex-wrap gap-2">
          <label className="touch-target inline-flex cursor-pointer items-center gap-2 rounded-xl border-2 border-slate-900 bg-slate-950 px-4 py-2 text-sm font-bold text-white hover:bg-slate-800">
            <Camera className="h-4 w-4" aria-hidden="true" />
            <span>{isUploading ? t.vault.uploading : t.vault.uploadCameraBtn}</span>
            <input
              type="file"
              accept="image/*"
              capture="environment"
              className="sr-only"
              disabled={isUploading}
              onChange={(e) => {
                void handleFileSelected(docType, e.target.files?.[0]);
                e.currentTarget.value = '';
              }}
            />
          </label>

          <label className="touch-target inline-flex cursor-pointer items-center gap-2 rounded-xl border-2 border-slate-900 bg-white px-4 py-2 text-sm font-bold text-slate-950 hover:bg-slate-100">
            <Upload className="h-4 w-4" aria-hidden="true" />
            <span>{isUploading ? t.vault.uploading : t.vault.uploadFileBtn}</span>
            <input
              type="file"
              accept="image/jpeg,image/png,application/pdf"
              className="sr-only"
              disabled={isUploading}
              onChange={(e) => {
                void handleFileSelected(docType, e.target.files?.[0]);
                e.currentTarget.value = '';
              }}
            />
          </label>

          {existing && (
            <button
              type="button"
              onClick={() => openConfirmPanel(existing)}
              className="touch-target inline-flex items-center gap-2 rounded-xl border-2 border-amber-700 bg-amber-100 px-4 py-2 text-sm font-bold text-amber-950 hover:bg-amber-200"
            >
              <FileCheck2 className="h-4 w-4" aria-hidden="true" />
              {t.vault.reviewConfirmBtn}
            </button>
          )}
        </div>
      </article>
    );
  };

  if (confirmingDoc) {
    const docLabel = t.vault.docLabels[confirmingDoc.docType] || confirmingDoc.docType;
    return (
      <section
        aria-labelledby="confirm-heading"
        className="mx-auto max-w-2xl rounded-2xl border-2 border-slate-900 bg-white p-5 shadow-sm"
      >
        <h1 id="confirm-heading" className="text-2xl font-bold text-slate-950">
          {t.vault.confirmTitle}: {docLabel}
        </h1>
        <p className="mt-1 text-base text-slate-800">{t.vault.confirmSubtitle}</p>

        {isMockMode && (
          <div
            role="note"
            className="mt-4 rounded-xl border-2 border-slate-700 bg-slate-100 p-3.5 text-sm font-semibold text-slate-900"
          >
            Demo Mock Mode is active: browser mock mode does not send images to AWS Bedrock Vision.
            Enter or edit your own document values below before saving (real OCR runs once deployed to AWS).
          </div>
        )}

        {confirmingDoc.docType === 'aadhaar_masked' && (
          <div
            role="note"
            className="mt-4 flex items-start gap-2 rounded-xl border-2 border-amber-700 bg-amber-50 p-4 text-base font-bold text-amber-950"
          >
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
            <span>{t.vault.aadhaarNotice}</span>
          </div>
        )}

        {error && (
          <div role="alert" className="mt-4 rounded-xl border-2 border-red-700 bg-red-50 p-3 text-base font-bold text-red-900">
            {t.common.errorPrefix}: {error}
          </div>
        )}

        <form onSubmit={handleConfirmSubmit} className="mt-5 space-y-4">
          {Object.keys(editFields).map((key) => (
            <div key={key}>
              <label
                htmlFor={`confirm-${key}`}
                className="mb-1.5 block text-base font-bold text-slate-950"
              >
                {t.vault.fieldLabels[key] || key}
              </label>
              <input
                id={`confirm-${key}`}
                type="text"
                value={editFields[key]}
                onChange={(e) =>
                  setEditFields((prev) => ({ ...prev, [key]: e.target.value }))
                }
                className="touch-target w-full rounded-xl border-2 border-slate-500 bg-white px-4 py-3 text-base text-slate-950"
              />
            </div>
          ))}

          <div className="flex flex-wrap justify-end gap-3 border-t border-slate-200 pt-4">
            <button
              type="button"
              onClick={() => setConfirmingDoc(null)}
              className="touch-target rounded-xl border-2 border-slate-900 bg-white px-4 py-2.5 text-base font-bold text-slate-950"
            >
              {t.settings.cancelBtn}
            </button>
            <button
              type="submit"
              disabled={savingConfirm}
              className="touch-target rounded-xl bg-slate-950 px-5 py-2.5 text-base font-bold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              {savingConfirm ? t.common.loading : t.vault.confirmSaveBtn}
            </button>
          </div>
        </form>
      </section>
    );
  }

  return (
    <section aria-labelledby="vault-heading" className="mx-auto max-w-3xl space-y-6">
      <div className="rounded-2xl border-2 border-slate-900 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 id="vault-heading" className="text-2xl font-bold text-slate-950">
              {t.vault.title}
            </h1>
            <p className="mt-1 text-base text-slate-800">{t.vault.subtitle}</p>
          </div>
          <button
            type="button"
            onClick={() => void fetchDocuments()}
            className="touch-target inline-flex items-center gap-1.5 rounded-xl border-2 border-slate-900 bg-white px-3.5 py-2 text-sm font-bold text-slate-950"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            {t.vault.retryBtn}
          </button>
        </div>

        {savedBanner && (
          <div
            role="status"
            className="mt-4 flex items-center gap-2 rounded-xl border-2 border-emerald-800 bg-emerald-50 p-3 text-base font-bold text-emerald-950"
          >
            <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            <span>{savedBanner}</span>
          </div>
        )}

        {error && (
          <div role="alert" className="mt-4 rounded-xl border-2 border-red-700 bg-red-50 p-3 text-base font-bold text-red-900">
            {t.common.errorPrefix}: {error}
          </div>
        )}
      </div>

      {loading ? (
        <div className="rounded-2xl border-2 border-slate-300 bg-white p-8 text-center text-lg font-bold text-slate-900">
          {t.common.loading}
        </div>
      ) : (
        <>
          {docs.length === 0 && (
            <div className="rounded-xl border-2 border-dashed border-slate-400 bg-white p-4 text-base font-semibold text-slate-800">
              {t.vault.emptyState}
            </div>
          )}

          <div className="space-y-3">
            <h2 className="text-xl font-bold text-slate-950">{t.vault.requiredSection}</h2>
            <div className="grid grid-cols-1 gap-3">
              {REQUIRED_DOCS.map((docType) => renderDocCard(docType, true))}
            </div>
          </div>

          <div className="space-y-3">
            <h2 className="text-xl font-bold text-slate-950">{t.vault.optionalSection}</h2>
            <div className="grid grid-cols-1 gap-3">
              {OPTIONAL_DOCS.map((docType) => renderDocCard(docType, false))}
            </div>
          </div>
        </>
      )}
    </section>
  );
};
