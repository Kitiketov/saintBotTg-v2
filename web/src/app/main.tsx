import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router/dom';

import '../shared/ui/fonts.css';
import '../shared/ui/tokens.css';
import './layouts/base.css';

import { AppProviders } from './providers';
import { router } from './router';

const root = document.getElementById('root');

if (!root) {
  throw new Error('Missing app root');
}

createRoot(root).render(
  <StrictMode>
    <AppProviders>
      <RouterProvider router={router} />
    </AppProviders>
  </StrictMode>,
);
