import { useQuery } from '@tanstack/react-query';
import { useSyncExternalStore } from 'react';

import { sessionRecoveryPaused, sessionVersion, subscribeToSession } from '../../../shared/api';
import { telegramInitData } from '../../../shared/platform';
import { loginTelegram } from '../api/login';

export function useTelegramSession() {
  const initData = telegramInitData();
  const version = useSyncExternalStore(subscribeToSession, sessionVersion);
  const paused = sessionRecoveryPaused();
  const session = useQuery({
    queryKey: ['session', version],
    enabled: Boolean(initData) && !paused,
    retry: false,
    staleTime: Infinity,
    gcTime: 0,
    queryFn: () => loginTelegram(initData),
  });
  return { hasInitData: Boolean(initData), version, paused, session };
}
