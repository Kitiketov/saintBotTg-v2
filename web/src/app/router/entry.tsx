import { useRef, useState } from 'react';
import { useQueries, useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation, useNavigate, useOutletContext } from 'react-router';

import { CreateRoomFlow } from '../../pages/create-room';
import { JoinCodeScreen, JoinConfirmationScreen, JoinWishesScreen } from '../../pages/join';
import { RoomsScreen } from '../../pages/rooms';
import { api, ApiError, apiData, apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import { copyUrl, shareUrl } from '../../shared/platform';
import { Status, useTelegramBack } from './session';

type Schema = components['schemas'];

async function listRooms(scope: 'active' | 'history', signal: AbortSignal) {
  const rooms: Schema['RoomSummary'][] = [];
  const limit = 100;
  for (let offset = 0; ; offset += limit) {
    const page = await apiData(api.GET('/api/v1/rooms', { params: { query: { scope, limit, offset } }, signal }));
    rooms.push(...page);
    if (page.length < limit) return rooms;
  }
}

export function RoomsRoute() {
  const navigate = useNavigate();
  const back = () => { void navigate('/'); };
  useTelegramBack(back);
  const scopes = ['active', 'history'] as const;
  const lists = useQueries({
    queries: scopes.map((scope) => ({
      queryKey: ['rooms', scope],
      queryFn: ({ signal }: { signal: AbortSignal }) => listRooms(scope, signal),
    })),
  });
  const rooms = lists.flatMap((list) => list.data ?? []);
  const hosts = rooms.filter((room) => room.status === 'registration' && room.my_membership.role === 'admin');
  const invitations = useQueries({
    queries: hosts.map((room) => ({
      queryKey: ['invitation', room.id],
      retry: false,
      queryFn: ({ signal }: { signal: AbortSignal }) => apiData(api.GET('/api/v1/rooms/{room_id}/invitation', {
        params: { path: { room_id: room.id } }, signal,
      })),
    })),
  });
  const codes = new Map(hosts.map((room, index) => [room.id, invitations[index]?.data?.code]));
  const failed = lists.find((list) => list.isError);
  if (failed) return <Status message={apiMessage(failed.error, 'Не удалось загрузить комнаты.')} retry={() => { void failed.refetch(); }} />;
  if (lists.some((list) => list.isPending)) return <Status message="Загружаем комнаты…" busy />;
  return <RoomsScreen entries={rooms.map((room) => ({ room, invitationCode: codes.get(room.id) }))}
    onOpenRoom={(room) => { void navigate('/rooms/' + room.id); }} />;
}

export function CreateRoute() {
  const navigate = useNavigate();
  const client = useQueryClient();
  const roomId = useRef<string>(undefined);
  const creationKeys = useRef(new Map<string, string>());
  const back = () => { void navigate(roomId.current ? '/rooms/' + roomId.current : '/'); };

  return <CreateRoomFlow
    initialDraft={{ name: '', participates: true, rules: { min: '', max: '', date: '', exchangeType: 'together' } }}
    createRoom={async (body) => {
      if (!roomId.current) {
        const draft = JSON.stringify(body);
        const key = creationKeys.current.get(draft) ?? crypto.randomUUID();
        creationKeys.current.set(draft, key);
        const created = await apiData(api.POST('/api/v1/rooms', {
          params: { header: { 'Idempotency-Key': key } }, body,
        }));
        roomId.current = created.id;
        creationKeys.current.clear();
        client.setQueryData(['room', created.id], created);
        void client.invalidateQueries({ queryKey: ['rooms'] });
      }
      const params = { path: { room_id: roomId.current } };
      try {
        return await apiData(api.GET('/api/v1/rooms/{room_id}/invitation', { params }));
      } catch (error) {
        if (error instanceof ApiError && [403, 404, 503].includes(error.status)) {
          back();
          return null;
        }
        throw error;
      }
    }}
    onExit={back} onCopy={copyUrl} onShare={shareUrl} />;
}

export function JoinRoute() {
  const { user } = useOutletContext<{ user: Schema['User'] }>();
  const navigate = useNavigate();
  const location = useLocation();
  const client = useQueryClient();
  const initialCode: unknown = location.state?.code;
  const [code, setCode] = useState(typeof initialCode === 'string' ? initialCode : '');
  const [previewCode, setPreviewCode] = useState(code);
  const preview = useQuery({
    queryKey: ['invitation-preview', previewCode],
    enabled: Boolean(previewCode),
    retry: false,
    gcTime: 0,
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/invitations/{code}/preview', {
      params: { path: { code: previewCode } }, signal,
    })),
  });
  const details = previewCode ? preview.data : undefined;
  const previewError = preview.isError ? apiMessage(preview.error,
    preview.error instanceof ApiError && preview.error.status === 404
      ? 'Приглашение не найдено.' : 'Не удалось проверить приглашение.') : '';
  const [joined, setJoined] = useState<Schema['RoomDetail']>();
  const [comment, setComment] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');

  function back() {
    if (pending) return;
    setError('');
    if (joined) void navigate('/rooms/' + joined.id, { replace: true });
    else if (details || preview.isFetching) setPreviewCode('');
    else void navigate('/');
  }
  useTelegramBack(back);

  async function run(task: () => Promise<void>, fallback: string) {
    if (pending) return;
    setPending(true);
    setError('');
    try {
      await task();
    } catch (error) {
      setError(apiMessage(error, error instanceof ApiError && error.status === 404 ? 'Приглашение не найдено.' : fallback));
    } finally {
      setPending(false);
    }
  }

  function openRoom(addGift = false) {
    if (joined) void navigate('/rooms/' + joined.id + (addGift ? '?screen=wishlist&gift=1' : ''), { replace: true });
  }

  function saveWishes(body: Schema['WishlistPatch'], addGift = false) {
    if (!joined) return;
    void run(async () => {
      const wishlist = await apiData(api.PATCH('/api/v1/rooms/{room_id}/wishlist/me', {
        params: { path: { room_id: joined.id } }, body,
      }));
      client.setQueryData(['wishlist', joined.id], wishlist);
      void client.invalidateQueries({ queryKey: ['room', joined.id] });
      openRoom(addGift);
    }, 'Не удалось сохранить пожелания.');
  }

  if (joined) return <JoinWishesScreen roomName={joined.name} comment={comment} onCommentChange={setComment}
    pending={pending} error={error} onBack={back} onSkip={() => openRoom()}
    onSave={saveWishes}
    onAddGift={() => { if (comment.trim()) saveWishes({ comment }, true); else openRoom(true); }} />;

  if (details) return <JoinConfirmationScreen invitation={details} displayName={user.display_name}
    pending={pending} error={error} onBack={back} onSubmit={() => { void run(async () => {
      const room = await apiData(api.POST('/api/v1/rooms/join', { body: { code: previewCode } }));
      client.setQueryData(['room', room.id], room);
      void client.invalidateQueries({ queryKey: ['rooms'] });
      setJoined(room);
    }, 'Не удалось вступить в комнату.'); }} />;

  return <JoinCodeScreen code={code} codeLength={8} pending={preview.isFetching} error={previewError} onBack={back}
    onCodeChange={(value) => { setPreviewCode(''); setCode(value); }}
    onSubmit={(value) => {
      if (value === previewCode) void preview.refetch();
      else setPreviewCode(value);
    }} />;
}
