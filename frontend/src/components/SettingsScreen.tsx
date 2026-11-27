import React, { useState } from 'react';
import { Trash2, Shield, Globe } from 'lucide-react';
import { LANGUAGE_LABELS, Language } from '@/i18n/translations';
import { useI18n } from '@/i18n/I18nContext';

interface SettingsScreenProps {
  acceptedVersion: string | null | undefined;
  onDeleteAllData: () => Promise<void>;
}

export const SettingsScreen: React.FC<SettingsScreenProps> = ({
  acceptedVersion,
  onDeleteAllData,
}) => {
  const { t, lang, setLang } = useI18n();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleConfirmDelete = async () => {
    setError(null);
    setDeleting(true);
    try {
      await onDeleteAllData();
      setConfirmOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <section aria-labelledby="settings-heading" className="mx-auto max-w-2xl space-y-6">
      <div className="rounded-2xl border-2 border-slate-900 bg-white p-6 shadow-sm">
        <h1 id="settings-heading" className="text-2xl font-bold text-slate-950">
          {t.settings.title}
        </h1>

        <div className="mt-5">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-950">
            <Globe className="h-5 w-5" aria-hidden="true" />
            {t.settings.languageTitle}
          </h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {(Object.keys(LANGUAGE_LABELS) as Language[]).map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => setLang(code)}
                aria-pressed={lang === code}
                className={`touch-target rounded-xl border-2 px-4 py-2.5 text-base font-bold ${
                  lang === code
                    ? 'border-slate-950 bg-slate-950 text-white'
                    : 'border-slate-400 bg-white text-slate-950 hover:border-slate-900'
                }`}
              >
                {LANGUAGE_LABELS[code]}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-6 rounded-xl border-2 border-slate-300 bg-slate-50 p-4">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-950">
            <Shield className="h-5 w-5" aria-hidden="true" />
            {t.settings.privacyTitle}
          </h2>
          <p className="mt-1 text-base text-slate-800">{t.settings.privacyBody}</p>
          <p className="mt-2 text-base font-bold text-slate-950">
            {t.settings.consentStatus}: {acceptedVersion || 'Not accepted'}
          </p>
        </div>
      </div>

      <div className="rounded-2xl border-2 border-red-800 bg-red-50 p-6">
        <h2 className="text-xl font-bold text-red-950">{t.settings.dangerTitle}</h2>
        <p className="mt-2 text-base text-red-900">{t.settings.dangerBody}</p>

        {error && (
          <div role="alert" className="mt-3 rounded-xl border border-red-800 bg-white p-3 text-base font-bold text-red-900">
            {error}
          </div>
        )}

        <button
          type="button"
          onClick={() => setConfirmOpen(true)}
          className="touch-target mt-4 inline-flex items-center gap-2 rounded-xl bg-red-700 px-5 py-3 text-base font-bold text-white hover:bg-red-800"
        >
          <Trash2 className="h-5 w-5" aria-hidden="true" />
          {t.settings.deleteAllBtn}
        </button>
      </div>

      {confirmOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4"
        >
          <div className="w-full max-w-md rounded-2xl border-2 border-red-800 bg-white p-6 shadow-xl">
            <h2 id="delete-modal-title" className="text-xl font-bold text-red-950">
              {t.settings.confirmModalTitle}
            </h2>
            <p className="mt-2 text-base text-slate-800">{t.settings.confirmModalBody}</p>
            <div className="mt-6 flex flex-wrap justify-end gap-3">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setConfirmOpen(false)}
                className="touch-target rounded-xl border-2 border-slate-900 bg-white px-4 py-2.5 text-base font-bold text-slate-950"
              >
                {t.settings.cancelBtn}
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={handleConfirmDelete}
                className="touch-target rounded-xl bg-red-700 px-4 py-2.5 text-base font-bold text-white hover:bg-red-800 disabled:opacity-60"
              >
                {deleting ? t.common.loading : t.settings.confirmDeleteBtn}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
