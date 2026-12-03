import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useEffect } from 'react';

import type { AppProvidersProps } from './model/types';

const queryClient = new QueryClient();

export function AppProviders({ children }: AppProvidersProps) {
  useEffect(() => {
    const preventImageGesture = (event: Event) => {
      if (event.target instanceof HTMLImageElement) {
        event.preventDefault();
      }
    };
    document.addEventListener('dragstart', preventImageGesture);
    document.addEventListener('contextmenu', preventImageGesture);
    return () => {
      document.removeEventListener('dragstart', preventImageGesture);
      document.removeEventListener('contextmenu', preventImageGesture);
    };
  }, []);
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
