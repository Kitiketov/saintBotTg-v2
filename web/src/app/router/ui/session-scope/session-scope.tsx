import { useEffect,useState } from 'react';
import type { SessionScopeProps } from './model/types';

import { QueryClient,QueryClientProvider } from '@tanstack/react-query';

import { Outlet } from 'react-router';


import { ApiError,subscribeToSession } from '../../../../shared/api';






export function SessionScope({ user }: SessionScopeProps) {
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: {
      retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status < 500),
    } },
  }));
  useEffect(() => subscribeToSession(() => client.clear()), [client]);
  return <QueryClientProvider client={client}><Outlet context={{ user }} /></QueryClientProvider>;
}
