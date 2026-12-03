import { useEffect, useState, useSyncExternalStore } from 'react';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { Navigate, Outlet, useLocation } from 'react-router';

import {
  api, ApiError, apiData, apiMessage, retrySession, sessionRecoveryPaused, sessionVersion, subscribeToSession,
} from '../../shared/api';
import type { components } from '../../shared/api';
import { bindTelegramBack, telegramInitData, telegramStartCode } from '../../shared/platform';
import { Status } from '../../shared/ui';

function SessionScope({ user }: { user: components['schemas']['User'] }) {
  const [client] = useState(() => new QueryClient({
    defaultOptions: { queries: {
      retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status < 500),
    } },
  }));
  useEffect(() => subscribeToSession(() => client.clear()), [client]);
  return <QueryClientProvider client={client}><Outlet context={{ user }} /></QueryClientProvider>;
}

export function SessionLayout() {
  const initData = telegramInitData();
  const location = useLocation();
  const version = useSyncExternalStore(subscribeToSession, sessionVersion);
  const paused = sessionRecoveryPaused();
  const session = useQuery({
    queryKey: ['session', version],
    enabled: Boolean(initData) && !paused,
    retry: false,
    staleTime: Infinity,
    gcTime: 0,
    queryFn: () => apiData(api.POST('/api/v1/auth/telegram', { body: { init_data: initData } }), false),
  });
  const startCode = telegramStartCode();
  const initialLaunch = location.pathname === '/' && location.key === 'default';
  const params = new URLSearchParams(location.search);
  const roomId = params.get('room_id');
  const screen = params.get('screen');

  useEffect(() => {
    if (location.pathname === '/') return bindTelegramBack();
  }, [location.pathname]);

  if (!initData) return <Status message="Открой Тайного Санту из Telegram." />;
  if (paused) return <Status message="Сессия истекла. Открой приложение снова в Telegram." retry={retrySession} />;
  if (session.isPending) return <Status message="Входим в Тайного Санту…" busy />;
  if (session.isError) {
    return <Status message={apiMessage(session.error, 'Не удалось войти в приложение.')}
      retry={() => { void session.refetch(); }} />;
  }
  if (initialLaunch && roomId && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(roomId)) {
    const wanted = screen === 'settings' || screen === 'wishlist' || screen === 'admins' ? '?screen=' + screen : '';
    return <Navigate to={'/rooms/' + roomId + wanted} replace />;
  }
  if (initialLaunch && startCode) return <Navigate to="/rooms/join" state={{ code: startCode }} replace />;
  return <SessionScope key={version} user={session.data} />;
}
