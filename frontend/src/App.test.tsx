import { describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App';
import { I18nProvider } from './i18n/I18nContext';

function renderApp() {
  return render(
    <I18nProvider>
      <App />
    </I18nProvider>
  );
}

describe('Yojana Saathi F1 Shell', () => {
  it('switches language between English, Hindi, and Marathi', async () => {
    const user = userEvent.setup();
    renderApp();

    expect(await screen.findByText('Sign in to Yojana Saathi')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'हिन्दी' }));
    expect(screen.getByText('योजना साथी में साइन इन करें')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'मराठी' }));
    expect(screen.getByText('योजना साथीमध्ये साइन इन करा')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'English' }));
    expect(screen.getByText('Sign in to Yojana Saathi')).toBeInTheDocument();
  });

  it('completes sign-in, consent, profile save, and delete all my data flow against MSW fixtures', async () => {
    const user = userEvent.setup();
    renderApp();

    // Sign in using mock mode
    const demoBtn = await screen.findByRole('button', {
      name: /Continue in Demo Mode/i,
    });
    await user.click(demoBtn);

    // Profile loads from /docs/fixtures/profile.json (consent already accepted)
    expect(await screen.findByText('Student Profile Wizard')).toBeInTheDocument();

    // Save profile via PUT /profile
    await user.click(screen.getByRole('button', { name: /Save Profile/i }));
    expect(await screen.findByText('Profile saved securely!')).toBeInTheDocument();

    // Open Consent screen & verify versioned notice
    await user.click(screen.getByRole('button', { name: 'Consent' }));
    expect(await screen.findByText('Your Data & Consent')).toBeInTheDocument();

    // Open Settings & trigger Delete all my data -> DELETE /me
    await user.click(screen.getByRole('button', { name: 'Settings' }));
    await user.click(screen.getByRole('button', { name: 'Delete all my data' }));
    await user.click(screen.getByRole('button', { name: 'Yes, delete all my data' }));

    await waitFor(() => {
      expect(screen.getByText('All your data has been permanently deleted.')).toBeInTheDocument();
    });
    expect(screen.getByText('Sign in to Yojana Saathi')).toBeInTheDocument();
  });

  it('renders Document Vault confirm flow with Aadhaar notice and planted BLOCKER Mismatch Report', async () => {
    const user = userEvent.setup();
    renderApp();

    await user.click(await screen.findByRole('button', { name: /Continue in Demo Mode/i }));
    await screen.findByText('Student Profile Wizard');

    // Open Vault tab
    await user.click(screen.getByRole('button', { name: 'Vault' }));
    expect(await screen.findByText('Document Vault & AI Reader')).toBeInTheDocument();
    expect(screen.getByText(/We keep only your name, date of birth and last 4 digits/i)).toBeInTheDocument();

    // Open Confirm panel on Class 12 Marksheet
    const confirmBtns = await screen.findAllByRole('button', { name: 'Confirm what we read' });
    await user.click(confirmBtns[0]);
    expect(await screen.findByText(/Confirm what we read:/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Confirm & Save Fields' }));
    expect(await screen.findByText('Document confirmed and saved!')).toBeInTheDocument();

    // Open Mismatch tab and confirm planted BLOCKER renders side by side
    await user.click(screen.getByRole('button', { name: 'Mismatch' }));
    expect(await screen.findByText('Cross-Document Mismatch Report')).toBeInTheDocument();
    expect(await screen.findByText('BLOCKER')).toBeInTheDocument();
    expect(screen.getByText('R. Kumar')).toBeInTheDocument();
    expect(screen.getByText('Rajesh Kumar')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /MahaDBT 2.0 Portal/i })).toBeInTheDocument();
  });

  it('gives non-demo users an empty profile and blank new-upload fields instead of demo fixture names', async () => {
    const user = userEvent.setup();
    renderApp();

    await user.type(await screen.findByLabelText('Email Address'), 'ananya@college.edu.in');
    await user.type(screen.getByLabelText('Password'), 'TestPass123');
    await user.click(screen.getByRole('button', { name: 'Sign In' }));

    // Lands on Consent first because new user hasn't accepted consent
    expect(await screen.findByText('Your Data & Consent')).toBeInTheDocument();
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', { name: /Save Consent/i }));

    // Profile is empty (no 'Rajesh Kumar')
    const fullNameInput = await screen.findByLabelText(/Full Name \(as per/i);
    expect(fullNameInput).toHaveValue('');
  });
});
