import { useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, Navigate, Outlet, useLocation } from 'react-router';

import { api, apiData, apiMessage } from '../../shared/api';
import { bindTelegramBack, telegramInitData, telegramStartCode } from '../../shared/platform';

export function Status({ message, retry, busy }: { message: string; retry?: () => void; busy?: boolean }) {
  return (
    <div className="app-status">
      <p role={busy ? 'status' : 'alert'}>{message}</p>
      {retry && <button type="button" onClick={retry}>Повторить</button>}
      {!busy && <Link to="/">На главную</Link>}
    </div>
  );
}

export function useTelegramBack(back: () => void) {
  useEffect(() => bindTelegramBack(back), [back]);
}

export function SessionLayout() {
  const initData = telegramInitData();
  const location = useLocation();
  const session = useQuery({
    queryKey: ['session'],
    enabled: Boolean(initData),
    retry: false,
    staleTime: Infinity,
    queryFn: () => apiData(api.POST('/api/v1/auth/telegram', { body: { init_data: initData } })),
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
  return <Outlet context={{ user: session.data }} />;
}
