import React from 'react';
import ReactDOM from 'react-dom/client';
import { registerSW } from 'virtual:pwa-register';
import App from './App';
import { I18nProvider } from './i18n/I18nContext';
import './index.css';

async function enableMocking(): Promise<void> {
  if (import.meta.env.VITE_USE_MOCKS !== 'true') {
    return;
  }
  const { worker } = await import('./mocks/browser');
  await worker.start({
    onUnhandledRequest: 'bypass',
  });
}

if (import.meta.env.PROD && import.meta.env.VITE_USE_MOCKS !== 'true') {
  registerSW({ immediate: true });
}

enableMocking()
  .catch((err) => {
    console.warn('MSW failed to start; continuing without mocks:', err);
  })
  .then(() => {
    ReactDOM.createRoot(document.getElementById('root')!).render(
      <React.StrictMode>
        <I18nProvider>
          <App />
        </I18nProvider>
      </React.StrictMode>
    );
  });
