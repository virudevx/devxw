import React, { useState } from 'react';
import { CheckCircle2, Lock, ShieldAlert } from 'lucide-react';
import { useI18n } from '@/i18n/I18nContext';

interface ConsentScreenProps {
  acceptedVersion: string | null | undefined;
  requiredVersion: string;
  onAcceptConsent: (version: string) => Promise<void>;
}

export const ConsentScreen: React.FC<ConsentScreenProps> = ({
  acceptedVersion,
  requiredVersion,
  onAcceptConsent,
}) => {
  const { t } = useI18n();
  const [checked, setChecked] = useState(Boolean(acceptedVersion === requiredVersion));
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checked) return;
    setError(null);
    setSubmitting(true);
    try {
      await onAcceptConsent(requiredVersion);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save consent');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section
      aria-labelledby="consent-heading"
      className="mx-auto max-w-2xl rounded-2xl border-2 border-slate-900 bg-white p-6 shadow-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 id="consent-heading" className="text-2xl font-bold text-slate-950">
          {t.consent.title}
        </h1>
        <span className="rounded-lg border border-slate-900 bg-slate-100 px-3 py-1 text-sm font-bold text-slate-900">
          {t.consent.versionLabel}: {requiredVersion}
        </span>
      </div>
      <p className="mt-2 text-base text-slate-800">{t.consent.subtitle}</p>

      {acceptedVersion === requiredVersion && (
        <div
          role="status"
          className="mt-4 flex items-center gap-2 rounded-xl border-2 border-emerald-800 bg-emerald-50 p-3 text-base font-bold text-emerald-950"
        >
          <CheckCircle2 className="h-5 w-5 shrink-0" aria-hidden="true" />
          <span>
            {t.consent.acceptedBadge} (v{acceptedVersion})
          </span>
        </div>
      )}

      <div className="mt-5 space-y-4">
        <div className="rounded-xl border-2 border-slate-300 bg-slate-50 p-4">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-950">
            <Lock className="h-5 w-5 text-slate-900" aria-hidden="true" />
            {t.consent.whatWeStoreTitle}
          </h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-base text-slate-900">
            {t.consent.whatWeStoreItems.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border-2 border-amber-700 bg-amber-50 p-4">
          <h2 className="flex items-center gap-2 text-lg font-bold text-amber-950">
            <ShieldAlert className="h-5 w-5 text-amber-900" aria-hidden="true" />
            {t.consent.whatWeNeverStoreTitle}
          </h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-base text-amber-950">
            {t.consent.whatWeNeverStoreItems.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border border-slate-300 bg-white p-4">
          <h2 className="text-lg font-bold text-slate-950">{t.consent.whyWeStoreTitle}</h2>
          <p className="mt-1 text-base text-slate-800">{t.consent.whyWeStoreBody}</p>
          <p className="mt-2 text-base font-semibold text-slate-900">
            {t.consent.deleteAnytimeNote}
          </p>
        </div>
      </div>

      {error && (
        <div role="alert" className="mt-4 rounded-xl border-2 border-red-700 bg-red-50 p-3 text-base font-bold text-red-900">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        <label className="touch-target flex cursor-pointer items-start gap-3 rounded-xl border-2 border-slate-900 bg-slate-50 p-4">
          <input
            type="checkbox"
            checked={checked}
            onChange={(e) => setChecked(e.target.checked)}
            className="mt-1 h-6 w-6 shrink-0 accent-slate-950"
          />
          <span className="text-base font-semibold text-slate-950">{t.consent.checkboxLabel}</span>
        </label>

        <button
          type="submit"
          disabled={!checked || submitting}
          className="touch-target w-full rounded-xl bg-slate-950 px-5 py-3.5 text-lg font-bold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {submitting ? t.common.loading : t.consent.acceptBtn}
        </button>
      </form>
    </section>
  );
};
