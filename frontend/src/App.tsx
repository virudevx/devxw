import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Download,
  FileText,
  LogOut,
  Settings,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { ApiClient, ProfileResponse, StudentProfile } from '@/api/client';
import { AuthSession, getCurrentSession, signOut } from '@/auth/cognito';
import { AuthScreen } from '@/components/AuthScreen';
import { ConsentScreen } from '@/components/ConsentScreen';
import { DocumentVaultScreen } from '@/components/DocumentVaultScreen';
import { MismatchReportScreen } from '@/components/MismatchReportScreen';
import { ProfileWizard } from '@/components/ProfileWizard';
import { SettingsScreen } from '@/components/SettingsScreen';
import { useI18n } from '@/i18n/I18nContext';
import { LANGUAGE_LABELS, Language } from '@/i18n/translations';

type Tab = 'consent' | 'profile' | 'vault' | 'mismatch' | 'settings';

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

export const App: React.FC = () => {
  const { t, lang, setLang } = useI18n();
  const [session, setSession] = useState<AuthSession | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [profileData, setProfileData] = useState<ProfileResponse | null>(null);
  const [loadingProfile, setLoadingProfile] = useState(false);
  const [activeTab, setActiveTab] = useState<Tab>('consent');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);

  const isMockMode = import.meta.env.VITE_USE_MOCKS === 'true';

  const api = useMemo(
    () =>
      new ApiClient(async () => {
        const s = await getCurrentSession();
        return s?.idToken ?? null;
      }),
    []
  );

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener('beforeinstallprompt', handler);
    return () => window.removeEventListener('beforeinstallprompt', handler);
  }, []);

  const loadUserProfile = useCallback(async () => {
    setLoadingProfile(true);
    try {
      const data = await api.getProfile();
      setProfileData(data);
      const consentValid =
        data.consent.accepted &&
        data.consent.accepted_version === data.consent.current_required_version;
      setActiveTab(consentValid ? 'profile' : 'consent');
    } catch {
      setProfileData(null);
    } finally {
      setLoadingProfile(false);
    }
  }, [api]);

  useEffect(() => {
    getCurrentSession()
      .then((s) => {
        setSession(s);
        if (s) {
          void loadUserProfile();
        }
      })
      .finally(() => setAuthChecked(true));
  }, [loadUserProfile]);

  const handleAuthenticated = async (nextSession: AuthSession) => {
    setStatusMessage(null);
    setSession(nextSession);
    await loadUserProfile();
  };

  const handleAcceptConsent = async (version: string) => {
    const res = await api.postConsent({
      version,
      accepted: true,
      language: lang,
    });
    setProfileData((prev) =>
      prev ? { ...prev, consent: res.consent } : prev
    );
    setActiveTab('profile');
  };

  const handleSaveProfile = async (profile: StudentProfile) => {
    const updated = await api.putProfile(profile);
    setProfileData(updated);
  };

  const handleDeleteAllData = async () => {
    await api.deleteMe();
    signOut();
    setSession(null);
    setProfileData(null);
    setStatusMessage(t.settings.deletedSuccess);
  };

  const handleSignOut = () => {
    signOut();
    setSession(null);
    setProfileData(null);
  };

  const handleInstallApp = async () => {
    if (!installPrompt) return;
    await installPrompt.prompt();
    await installPrompt.userChoice;
    setInstallPrompt(null);
  };

  const requiredVersion = profileData?.consent.current_required_version || '2026.1';
  const acceptedVersion = profileData?.consent.accepted_version;

  return (
    <div className="min-h-screen bg-slate-100 text-slate-950">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-amber-500 focus:px-4 focus:py-2 focus:font-bold focus:text-slate-950"
      >
        {t.skipToContent}
      </a>

      <header className="sticky top-0 z-30 border-b-2 border-slate-900 bg-slate-950 text-white">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl font-extrabold tracking-tight">{t.appName}</span>
              {isMockMode && (
                <span className="rounded-md bg-amber-400 px-2 py-0.5 text-xs font-extrabold text-slate-950">
                  {t.mockModeBadge}
                </span>
              )}
            </div>
            <p className="text-sm text-slate-200">{t.tagline}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {installPrompt && (
              <button
                type="button"
                onClick={handleInstallApp}
                className="touch-target inline-flex items-center gap-1.5 rounded-lg bg-amber-400 px-3 py-2 text-sm font-bold text-slate-950 hover:bg-amber-300"
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                {t.installApp}
              </button>
            )}

            <div role="group" aria-label="Language switcher" className="flex rounded-lg border border-slate-600 bg-slate-900 p-0.5">
              {(Object.keys(LANGUAGE_LABELS) as Language[]).map((code) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setLang(code)}
                  aria-pressed={lang === code}
                  className={`touch-target rounded-md px-3 py-1.5 text-sm font-bold ${
                    lang === code
                      ? 'bg-white text-slate-950'
                      : 'text-slate-100 hover:bg-slate-800'
                  }`}
                >
                  {LANGUAGE_LABELS[code]}
                </button>
              ))}
            </div>
          </div>
        </div>

        {session && (
          <nav aria-label="Primary navigation" className="border-t border-slate-800 bg-slate-900">
            <div className="mx-auto flex max-w-4xl items-center justify-between gap-2 overflow-x-auto px-4 py-2">
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setActiveTab('consent')}
                  aria-current={activeTab === 'consent' ? 'page' : undefined}
                  className={`touch-target inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-base font-bold ${
                    activeTab === 'consent'
                      ? 'bg-amber-400 text-slate-950'
                      : 'text-white hover:bg-slate-800'
                  }`}
                >
                  <ShieldCheck className="h-5 w-5" aria-hidden="true" />
                  {t.nav.consent}
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab('profile')}
                  aria-current={activeTab === 'profile' ? 'page' : undefined}
                  className={`touch-target inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-base font-bold ${
                    activeTab === 'profile'
                      ? 'bg-amber-400 text-slate-950'
                      : 'text-white hover:bg-slate-800'
                  }`}
                >
                  <UserCheck className="h-5 w-5" aria-hidden="true" />
                  {t.nav.profile}
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab('vault')}
                  aria-current={activeTab === 'vault' ? 'page' : undefined}
                  className={`touch-target inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-base font-bold ${
                    activeTab === 'vault'
                      ? 'bg-amber-400 text-slate-950'
                      : 'text-white hover:bg-slate-800'
                  }`}
                >
                  <FileText className="h-5 w-5" aria-hidden="true" />
                  {t.nav.vault}
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab('mismatch')}
                  aria-current={activeTab === 'mismatch' ? 'page' : undefined}
                  className={`touch-target inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-base font-bold ${
                    activeTab === 'mismatch'
                      ? 'bg-amber-400 text-slate-950'
                      : 'text-white hover:bg-slate-800'
                  }`}
                >
                  <AlertTriangle className="h-5 w-5" aria-hidden="true" />
                  {t.nav.mismatch}
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab('settings')}
                  aria-current={activeTab === 'settings' ? 'page' : undefined}
                  className={`touch-target inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-base font-bold ${
                    activeTab === 'settings'
                      ? 'bg-amber-400 text-slate-950'
                      : 'text-white hover:bg-slate-800'
                  }`}
                >
                  <Settings className="h-5 w-5" aria-hidden="true" />
                  {t.nav.settings}
                </button>
              </div>

              <button
                type="button"
                onClick={handleSignOut}
                className="touch-target inline-flex items-center gap-1.5 rounded-lg border border-slate-500 px-3 py-2 text-sm font-bold text-white hover:bg-slate-800"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                {t.nav.signOut}
              </button>
            </div>
          </nav>
        )}
      </header>

      <main id="main-content" className="mx-auto max-w-4xl px-4 py-6">
        {statusMessage && (
          <div
            role="status"
            className="mx-auto mb-5 max-w-md rounded-xl border-2 border-emerald-800 bg-emerald-50 p-4 text-base font-bold text-emerald-950"
          >
            {statusMessage}
          </div>
        )}

        {!authChecked || loadingProfile ? (
          <div className="py-12 text-center text-lg font-bold text-slate-900">
            {t.common.loading}
          </div>
        ) : !session ? (
          <AuthScreen onAuthenticated={handleAuthenticated} />
        ) : activeTab === 'consent' ? (
          <ConsentScreen
            acceptedVersion={acceptedVersion}
            requiredVersion={requiredVersion}
            onAcceptConsent={handleAcceptConsent}
          />
        ) : activeTab === 'profile' ? (
          <ProfileWizard
            initialProfile={profileData?.profile || {}}
            onSaveProfile={handleSaveProfile}
          />
        ) : activeTab === 'vault' ? (
          <DocumentVaultScreen api={api} isMockMode={isMockMode} />
        ) : activeTab === 'mismatch' ? (
          <MismatchReportScreen api={api} />
        ) : (
          <SettingsScreen
            acceptedVersion={acceptedVersion}
            onDeleteAllData={handleDeleteAllData}
          />
        )}
      </main>
    </div>
  );
};

export default App;
