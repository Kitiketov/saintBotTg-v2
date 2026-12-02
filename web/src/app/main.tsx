import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router/dom';

import '../shared/ui/fonts.css';
import '../shared/ui/tokens.css';
import './layouts/base.css';

import { AppProviders } from './providers';
import { initializeTelegram, showTelegramApp } from '../shared/platform';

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
  const headerColor = getComputedStyle(document.documentElement).getPropertyValue('--color-home-start').trim();
  showTelegramApp(headerColor);
});
