import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  RefreshCw,
} from 'lucide-react';
import type { ApiClient, MismatchFinding, MismatchResponse } from '@/api/client';
import { useI18n } from '@/i18n/I18nContext';

interface MismatchReportScreenProps {
  api: ApiClient;
}

const OFFICIAL_PORTAL_LINKS = [
  { label: 'MahaDBT 2.0 Portal', url: 'https://mahadbt.maharashtra.gov.in/' },
  { label: 'National Scholarship Portal (NSP)', url: 'https://scholarships.gov.in/' },
  { label: 'UIDAI MyAadhaar Portal', url: 'https://myaadhaar.uidai.gov.in/' },
];

export const MismatchReportScreen: React.FC<MismatchReportScreenProps> = ({ api }) => {
  const { t } = useI18n();
  const [report, setReport] = useState<MismatchResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadReport = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getMismatch();
      setReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load mismatch report');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    void loadReport();
  }, [loadReport]);

  const severityStyles = (sev: MismatchFinding['severity']) => {
    if (sev === 'BLOCKER') {
      return {
        border: 'border-red-800 bg-red-50',
        badge: 'bg-red-800 text-white',
        label: t.mismatch.blockerLabel,
        icon: <AlertOctagon className="h-5 w-5 text-red-900" aria-hidden="true" />,
      };
    }
    if (sev === 'WARNING') {
      return {
        border: 'border-amber-700 bg-amber-50',
        badge: 'bg-amber-700 text-white',
        label: t.mismatch.warningLabel,
        icon: <AlertTriangle className="h-5 w-5 text-amber-900" aria-hidden="true" />,
      };
    }
    return {
      border: 'border-emerald-800 bg-emerald-50',
      badge: 'bg-emerald-800 text-white',
      label: t.mismatch.okLabel,
      icon: <CheckCircle2 className="h-5 w-5 text-emerald-900" aria-hidden="true" />,
    };
  };

  return (
    <section aria-labelledby="mismatch-heading" className="mx-auto max-w-3xl space-y-5">
      <div className="rounded-2xl border-2 border-slate-900 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 id="mismatch-heading" className="text-2xl font-bold text-slate-950">
              {t.mismatch.title}
            </h1>
            <p className="mt-1 text-base text-slate-800">{t.mismatch.subtitle}</p>
          </div>
          <button
            type="button"
            onClick={() => void loadReport()}
            className="touch-target inline-flex items-center gap-2 rounded-xl bg-slate-950 px-4 py-2.5 text-sm font-bold text-white hover:bg-slate-800"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            {t.mismatch.recheckBtn}
          </button>
        </div>

        {report && !loading && !error && (
          <div
            role="status"
            className={`mt-4 rounded-xl border-2 p-4 text-base font-bold ${
              report.readyToApply
                ? 'border-emerald-800 bg-emerald-50 text-emerald-950'
                : 'border-red-800 bg-red-50 text-red-950'
            }`}
          >
            <p>{report.readyToApply ? t.mismatch.readyBanner : t.mismatch.blockedBanner}</p>
            <p className="mt-1 text-sm">
              {t.mismatch.blockerLabel}: {report.blockerCount} · {t.mismatch.warningLabel}:{' '}
              {report.warningCount}
            </p>
          </div>
        )}
      </div>

      {loading && (
        <div className="rounded-2xl border-2 border-slate-300 bg-white p-8 text-center text-lg font-bold text-slate-900">
          {t.common.loading}
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-2xl border-2 border-red-800 bg-red-50 p-5 text-base font-bold text-red-950">
          <p>
            {t.common.errorPrefix}: {error}
          </p>
          <button
            type="button"
            onClick={() => void loadReport()}
            className="touch-target mt-3 rounded-xl bg-red-800 px-4 py-2 text-sm font-bold text-white"
          >
            {t.mismatch.retryBtn}
          </button>
        </div>
      )}

      {!loading && !error && report && report.findings.length === 0 && (
        <div className="rounded-2xl border-2 border-dashed border-slate-400 bg-white p-6 text-base font-semibold text-slate-800">
          {t.mismatch.emptyState}
        </div>
      )}

      {!loading && !error && report && report.findings.length > 0 && (
        <div className="space-y-4">
          {report.findings.map((finding) => {
            const style = severityStyles(finding.severity);
            return (
              <article
                key={finding.id}
                className={`rounded-2xl border-2 p-5 shadow-xs ${style.border}`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {style.icon}
                    <span className={`rounded-lg px-2.5 py-1 text-xs font-extrabold ${style.badge}`}>
                      {style.label}
                    </span>
                  </div>
                  <span className="text-sm font-bold uppercase tracking-wide text-slate-800">
                    {t.vault.fieldLabels[finding.field] || finding.field}
                  </span>
                </div>

                {/* Side-by-side conflicting document comparison (stacks cleanly on 360px) */}
                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border-2 border-slate-900 bg-white p-3">
                    <p className="text-xs font-bold uppercase text-slate-600">
                      {t.mismatch.docALabel}: {t.vault.docLabels[finding.docA] || finding.docA}
                    </p>
                    <p className="mt-1 text-lg font-extrabold text-slate-950">{finding.valueA}</p>
                  </div>
                  <div className="rounded-xl border-2 border-slate-900 bg-white p-3">
                    <p className="text-xs font-bold uppercase text-slate-600">
                      {t.mismatch.docBLabel}: {t.vault.docLabels[finding.docB] || finding.docB}
                    </p>
                    <p className="mt-1 text-lg font-extrabold text-slate-950">{finding.valueB}</p>
                  </div>
                </div>

                <p className="mt-4 text-base font-semibold text-slate-950">
                  {finding.plainExplanation}
                </p>

                {finding.fixSteps.length > 0 && (
                  <div className="mt-4 rounded-xl border border-slate-300 bg-white p-4">
                    <h2 className="text-base font-bold text-slate-950">
                      {t.mismatch.fixStepsTitle}
                    </h2>
                    <ol className="mt-2 list-decimal space-y-1 pl-5 text-base text-slate-900">
                      {finding.fixSteps.map((step, idx) => (
                        <li key={idx}>{step}</li>
                      ))}
                    </ol>
                  </div>
                )}

                <div className="mt-4 border-t border-slate-300 pt-3">
                  <p className="text-sm font-bold text-slate-900">
                    {t.mismatch.officialLinksTitle}:
                  </p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {OFFICIAL_PORTAL_LINKS.map((link) => (
                      <a
                        key={link.url}
                        href={link.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="touch-target inline-flex items-center gap-1.5 rounded-xl border-2 border-slate-900 bg-white px-3 py-2 text-sm font-bold text-slate-950 hover:bg-slate-100"
                      >
                        <span>{link.label}</span>
                        <ExternalLink className="h-4 w-4" aria-hidden="true" />
                      </a>
                    ))}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
};
