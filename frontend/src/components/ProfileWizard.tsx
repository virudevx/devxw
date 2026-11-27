import React, { useEffect, useState } from 'react';
import { CheckCircle2, ChevronLeft, ChevronRight, Save } from 'lucide-react';
import type { components } from '@/api/schema';
import { useI18n } from '@/i18n/I18nContext';

type StudentProfile = components['schemas']['StudentProfile'];

interface ProfileWizardProps {
  initialProfile: StudentProfile;
  onSaveProfile: (profile: StudentProfile) => Promise<void>;
}

const INDIAN_STATES = [
  'Maharashtra',
  'Karnataka',
  'Gujarat',
  'Madhya Pradesh',
  'Uttar Pradesh',
  'Bihar',
  'Rajasthan',
  'Tamil Nadu',
  'Delhi',
  'Other',
];

export const ProfileWizard: React.FC<ProfileWizardProps> = ({
  initialProfile,
  onSaveProfile,
}) => {
  const { t, lang } = useI18n();
  const [step, setStep] = useState(0);
  const [form, setForm] = useState<StudentProfile>({
    domicile_state: 'Maharashtra',
    preferred_language: lang,
    ...initialProfile,
  });
  const [saving, setSaving] = useState(false);
  const [savedOk, setSavedOk] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setForm((prev) => ({ ...prev, ...initialProfile }));
  }, [initialProfile]);

  const updateField = <K extends keyof StudentProfile>(key: K, value: StudentProfile[K]) => {
    setSavedOk(false);
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await onSaveProfile({ ...form, preferred_language: lang });
      setSavedOk(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save profile');
    } finally {
      setSaving(false);
    }
  };

  const inputClass =
    'touch-target w-full rounded-xl border-2 border-slate-500 bg-white px-4 py-3 text-base text-slate-950 focus:border-slate-950';
  const labelClass = 'mb-1.5 block text-base font-bold text-slate-950';

  return (
    <section
      aria-labelledby="profile-heading"
      className="mx-auto max-w-2xl rounded-2xl border-2 border-slate-900 bg-white p-6 shadow-sm"
    >
      <h1 id="profile-heading" className="text-2xl font-bold text-slate-950">
        {t.profile.title}
      </h1>
      <p className="mt-1 text-base text-slate-800">{t.profile.subtitle}</p>

      {/* Stepper */}
      <nav aria-label="Profile steps" className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
        {t.profile.steps.map((label, idx) => {
          const active = idx === step;
          return (
            <button
              key={label}
              type="button"
              onClick={() => setStep(idx)}
              aria-current={active ? 'step' : undefined}
              className={`touch-target rounded-xl border-2 px-3 py-2 text-left text-sm font-bold transition ${
                active
                  ? 'border-slate-950 bg-slate-950 text-white'
                  : 'border-slate-300 bg-slate-50 text-slate-900 hover:border-slate-700'
              }`}
            >
              <span className="block text-xs opacity-80">
                {idx + 1}/{t.profile.steps.length}
              </span>
              <span>{label}</span>
            </button>
          );
        })}
      </nav>

      {savedOk && (
        <div
          role="status"
          className="mt-4 flex items-center gap-2 rounded-xl border-2 border-emerald-800 bg-emerald-50 p-3 text-base font-bold text-emerald-950"
        >
          <CheckCircle2 className="h-5 w-5 shrink-0" aria-hidden="true" />
          <span>{t.profile.savedBanner}</span>
        </div>
      )}

      {error && (
        <div role="alert" className="mt-4 rounded-xl border-2 border-red-700 bg-red-50 p-3 text-base font-bold text-red-900">
          {t.common.errorPrefix}: {error}
        </div>
      )}

      <form onSubmit={handleSave} className="mt-6 space-y-4">
        {step === 0 && (
          <fieldset className="space-y-4">
            <legend className="sr-only">{t.profile.steps[0]}</legend>
            <div>
              <label htmlFor="p-fullname" className={labelClass}>
                {t.profile.fullName}
              </label>
              <input
                id="p-fullname"
                type="text"
                value={form.full_name || ''}
                onChange={(e) => updateField('full_name', e.target.value)}
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="p-dob" className={labelClass}>
                  {t.profile.dob}
                </label>
                <input
                  id="p-dob"
                  type="date"
                  value={form.date_of_birth || ''}
                  onChange={(e) => updateField('date_of_birth', e.target.value)}
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="p-gender" className={labelClass}>
                  {t.profile.gender}
                </label>
                <select
                  id="p-gender"
                  value={form.gender || ''}
                  onChange={(e) => updateField('gender', e.target.value)}
                  className={inputClass}
                >
                  <option value="">-- Select --</option>
                  {t.profile.genderOptions.map((g) => (
                    <option key={g} value={g}>
                      {g}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="p-father" className={labelClass}>
                {t.profile.fatherName}
              </label>
              <input
                id="p-father"
                type="text"
                value={form.father_name || ''}
                onChange={(e) => updateField('father_name', e.target.value)}
                className={inputClass}
              />
            </div>

            <div>
              <label htmlFor="p-mother" className={labelClass}>
                {t.profile.motherName}
              </label>
              <input
                id="p-mother"
                type="text"
                value={form.mother_name || ''}
                onChange={(e) => updateField('mother_name', e.target.value)}
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="p-email" className={labelClass}>
                  {t.profile.email}
                </label>
                <input
                  id="p-email"
                  type="email"
                  value={form.email || ''}
                  onChange={(e) => updateField('email', e.target.value)}
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="p-mobile" className={labelClass}>
                  {t.profile.mobile}
                </label>
                <input
                  id="p-mobile"
                  type="tel"
                  inputMode="numeric"
                  maxLength={10}
                  value={form.mobile || ''}
                  onChange={(e) => updateField('mobile', e.target.value)}
                  className={inputClass}
                />
              </div>
            </div>
          </fieldset>
        )}

        {step === 1 && (
          <fieldset className="space-y-4">
            <legend className="sr-only">{t.profile.steps[1]}</legend>
            <div>
              <label htmlFor="p-category" className={labelClass}>
                {t.profile.category}
              </label>
              <select
                id="p-category"
                value={form.category || ''}
                onChange={(e) => updateField('category', e.target.value)}
                className={inputClass}
              >
                <option value="">-- Select --</option>
                {t.profile.categoryOptions.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="p-income" className={labelClass}>
                {t.profile.annualIncome}
              </label>
              <input
                id="p-income"
                type="number"
                min={0}
                value={form.annual_family_income_inr ?? ''}
                onChange={(e) =>
                  updateField(
                    'annual_family_income_inr',
                    e.target.value === '' ? undefined : Number(e.target.value)
                  )
                }
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="p-state" className={labelClass}>
                  {t.profile.domicileState}
                </label>
                <select
                  id="p-state"
                  value={form.domicile_state || 'Maharashtra'}
                  onChange={(e) => updateField('domicile_state', e.target.value)}
                  className={inputClass}
                >
                  {INDIAN_STATES.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="p-district" className={labelClass}>
                  {t.profile.district}
                </label>
                <input
                  id="p-district"
                  type="text"
                  value={form.district || ''}
                  onChange={(e) => updateField('district', e.target.value)}
                  className={inputClass}
                />
              </div>
            </div>
          </fieldset>
        )}

        {step === 2 && (
          <fieldset className="space-y-4">
            <legend className="sr-only">{t.profile.steps[2]}</legend>
            <div>
              <label htmlFor="p-level" className={labelClass}>
                {t.profile.educationLevel}
              </label>
              <select
                id="p-level"
                value={form.education_level || ''}
                onChange={(e) => updateField('education_level', e.target.value)}
                className={inputClass}
              >
                <option value="">-- Select --</option>
                {t.profile.levelOptions.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    {lvl}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="p-college" className={labelClass}>
                {t.profile.collegeName}
              </label>
              <input
                id="p-college"
                type="text"
                value={form.college_name || ''}
                onChange={(e) => updateField('college_name', e.target.value)}
                className={inputClass}
              />
            </div>

            <div>
              <label htmlFor="p-course" className={labelClass}>
                {t.profile.courseName}
              </label>
              <input
                id="p-course"
                type="text"
                value={form.course_name || ''}
                onChange={(e) => updateField('course_name', e.target.value)}
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="p-year" className={labelClass}>
                  {t.profile.academicYear}
                </label>
                <input
                  id="p-year"
                  type="text"
                  placeholder="First Year / Second Year"
                  value={form.academic_year || ''}
                  onChange={(e) => updateField('academic_year', e.target.value)}
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="p-pct" className={labelClass}>
                  {t.profile.previousPct}
                </label>
                <input
                  id="p-pct"
                  type="number"
                  step="0.1"
                  min={0}
                  max={100}
                  value={form.previous_exam_percentage ?? ''}
                  onChange={(e) =>
                    updateField(
                      'previous_exam_percentage',
                      e.target.value === '' ? undefined : Number(e.target.value)
                    )
                  }
                  className={inputClass}
                />
              </div>
            </div>
          </fieldset>
        )}

        {step === 3 && (
          <fieldset className="space-y-4">
            <legend className="sr-only">{t.profile.steps[3]}</legend>
            <div>
              <label htmlFor="p-bank-name" className={labelClass}>
                {t.profile.bankName}
              </label>
              <input
                id="p-bank-name"
                type="text"
                value={form.bank_name || ''}
                onChange={(e) => updateField('bank_name', e.target.value)}
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="p-ifsc" className={labelClass}>
                  {t.profile.ifscCode}
                </label>
                <input
                  id="p-ifsc"
                  type="text"
                  maxLength={11}
                  value={form.ifsc_code || ''}
                  onChange={(e) => updateField('ifsc_code', e.target.value.toUpperCase())}
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="p-last4" className={labelClass}>
                  {t.profile.bankLast4}
                </label>
                <input
                  id="p-last4"
                  type="text"
                  inputMode="numeric"
                  maxLength={4}
                  value={form.bank_account_last4 || ''}
                  onChange={(e) =>
                    updateField('bank_account_last4', e.target.value.replace(/\D/g, '').slice(0, 4))
                  }
                  className={inputClass}
                />
                <p className="mt-1 text-sm text-slate-700">{t.profile.bankLast4Hint}</p>
              </div>
            </div>
          </fieldset>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="touch-target inline-flex items-center gap-1 rounded-xl border-2 border-slate-900 bg-white px-4 py-2.5 text-base font-bold text-slate-950 disabled:opacity-40"
          >
            <ChevronLeft className="h-5 w-5" aria-hidden="true" />
            {t.profile.prevBtn}
          </button>

          <div className="flex flex-wrap gap-3">
            {step < t.profile.steps.length - 1 && (
              <button
                type="button"
                onClick={() => setStep((s) => Math.min(t.profile.steps.length - 1, s + 1))}
                className="touch-target inline-flex items-center gap-1 rounded-xl border-2 border-slate-900 bg-amber-100 px-4 py-2.5 text-base font-bold text-slate-950 hover:bg-amber-200"
              >
                {t.profile.nextBtn}
                <ChevronRight className="h-5 w-5" aria-hidden="true" />
              </button>
            )}

            <button
              type="submit"
              disabled={saving}
              className="touch-target inline-flex items-center gap-2 rounded-xl bg-slate-950 px-5 py-2.5 text-base font-bold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              <Save className="h-5 w-5" aria-hidden="true" />
              {saving ? t.profile.saving : t.profile.saveBtn}
            </button>
          </div>
        </div>
      </form>
    </section>
  );
};
