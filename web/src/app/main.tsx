import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router/dom';

import { initializeTelegram, showTelegramApp } from '../shared/platform';
import { AppProviders } from './providers';

import '../shared/styles/fonts.css';
import '../shared/styles/tokens.css';
import './layouts/base.css';

const root = document.getElementById('root');

if (!root) {
  throw new Error('Missing app root');
}

void initializeTelegram().then(async () => {
  const { router } = await import('./router');
  createRoot(root).render(
    <StrictMode>
      <AppProviders>
        <RouterProvider router={router} />
      </AppProviders>
    </StrictMode>,
  );
  showTelegramApp();
});
