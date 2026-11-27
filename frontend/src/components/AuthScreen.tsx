import React, { useState } from 'react';
import { ShieldCheck, LogIn, UserPlus, Sparkles } from 'lucide-react';
import { confirmSignUp, isCognitoConfigured, signIn, signUp, AuthSession } from '@/auth/cognito';
import { useI18n } from '@/i18n/I18nContext';

interface AuthScreenProps {
  onAuthenticated: (session: AuthSession) => void;
}

export const AuthScreen: React.FC<AuthScreenProps> = ({ onAuthenticated }) => {
  const { t } = useI18n();
  const [mode, setMode] = useState<'signin' | 'signup' | 'confirm'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cognitoReady = isCognitoConfigured();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === 'signin') {
        const session = await signIn(email, password);
        onAuthenticated(session);
      } else if (mode === 'signup') {
        const res = await signUp(email, password);
        if (res.needsConfirmation) {
          setMode('confirm');
        } else {
          const session = await signIn(email, password);
          onAuthenticated(session);
        }
      } else {
        await confirmSignUp(email, code);
        const session = await signIn(email, password);
        onAuthenticated(session);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setError(null);
    setLoading(true);
    try {
      const session = await signIn('rajesh.demo@college.edu.in', 'DemoPass123');
      onAuthenticated(session);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section
      aria-labelledby="auth-heading"
      className="mx-auto max-w-md rounded-2xl border-2 border-slate-900 bg-white p-6 shadow-sm"
    >
      <div className="mb-5 flex items-start gap-3">
        <div className="rounded-xl bg-amber-100 p-2.5 text-amber-900">
          <ShieldCheck className="h-7 w-7" aria-hidden="true" />
        </div>
        <div>
          <h1 id="auth-heading" className="text-2xl font-bold text-slate-950">
            {mode === 'signin'
              ? t.auth.titleSignIn
              : mode === 'signup'
              ? t.auth.titleSignUp
              : t.auth.titleConfirm}
          </h1>
          <p className="mt-1 text-base text-slate-700">{t.auth.subtitle}</p>
        </div>
      </div>

      {!cognitoReady && (
        <div
          role="status"
          className="mb-5 rounded-xl border-2 border-amber-600 bg-amber-50 p-4 text-base text-amber-950"
        >
          <p className="font-semibold">{t.auth.mockAuthHint}</p>
          <button
            type="button"
            onClick={handleDemoLogin}
            disabled={loading}
            className="touch-target mt-3 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-amber-600 px-4 py-3 text-base font-bold text-white hover:bg-amber-700 disabled:opacity-60"
          >
            <Sparkles className="h-5 w-5" aria-hidden="true" />
            {t.auth.demoQuickSignIn}
          </button>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mb-4 rounded-xl border-2 border-red-700 bg-red-50 p-3 text-base font-semibold text-red-900"
        >
          {t.common.errorPrefix}: {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="auth-email" className="mb-1.5 block text-base font-bold text-slate-900">
            {t.auth.emailLabel}
          </label>
          <input
            id="auth-email"
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="student@college.edu.in"
            className="touch-target w-full rounded-xl border-2 border-slate-400 bg-white px-4 py-3 text-base text-slate-950 focus:border-slate-950"
          />
        </div>

        {mode !== 'confirm' ? (
          <div>
            <label htmlFor="auth-password" className="mb-1.5 block text-base font-bold text-slate-900">
              {t.auth.passwordLabel}
            </label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={8}
              autoComplete={mode === 'signin' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="touch-target w-full rounded-xl border-2 border-slate-400 bg-white px-4 py-3 text-base text-slate-950 focus:border-slate-950"
            />
            {mode === 'signup' && (
              <p className="mt-1 text-sm text-slate-700">{t.auth.passwordRules}</p>
            )}
          </div>
        ) : (
          <div>
            <p className="mb-2 text-base text-slate-800">{t.auth.checkEmailCode}</p>
            <label htmlFor="auth-code" className="mb-1.5 block text-base font-bold text-slate-900">
              {t.auth.codeLabel}
            </label>
            <input
              id="auth-code"
              type="text"
              inputMode="numeric"
              required
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="touch-target w-full rounded-xl border-2 border-slate-400 bg-white px-4 py-3 text-base text-slate-950"
            />
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="touch-target inline-flex w-full items-center justify-center gap-2 rounded-xl bg-slate-950 px-5 py-3 text-lg font-bold text-white hover:bg-slate-800 disabled:opacity-60"
        >
          {mode === 'signin' ? (
            <LogIn className="h-5 w-5" aria-hidden="true" />
          ) : (
            <UserPlus className="h-5 w-5" aria-hidden="true" />
          )}
          {loading
            ? t.common.loading
            : mode === 'signin'
            ? t.auth.signInBtn
            : mode === 'signup'
            ? t.auth.signUpBtn
            : t.auth.confirmBtn}
        </button>
      </form>

      {mode !== 'confirm' && (
        <div className="mt-5 border-t border-slate-200 pt-4 text-center">
          <button
            type="button"
            onClick={() => {
              setError(null);
              setMode(mode === 'signin' ? 'signup' : 'signin');
            }}
            className="touch-target inline-flex items-center justify-center px-3 py-2 text-base font-bold text-slate-900 underline underline-offset-4 hover:text-amber-800"
          >
            {mode === 'signin' ? t.auth.switchToSignUp : t.auth.switchToSignIn}
          </button>
        </div>
      )}
    </section>
  );
};
