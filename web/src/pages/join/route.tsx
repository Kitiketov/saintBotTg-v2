import { useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation, useNavigate, useOutletContext } from 'react-router';
import { roomQueries, roomKeys } from '../../entities/room';
import { useJoinRoom } from '../../features/room-join';
import { saveWishlistComment } from '../../features/wishlist';
import { ApiError, apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import { useTelegramBack } from '../../shared/platform';
import { JoinCodeScreen, JoinConfirmationScreen, JoinWishesScreen } from './screen';

type Schema = components['schemas'];

export function JoinRoute() {
  const { user } = useOutletContext<{ user: Schema['User'] }>();
  const navigate = useNavigate();
  const location = useLocation();
  const client = useQueryClient();
  const join = useJoinRoom();
  const initialCode: unknown = location.state?.code;
  const [code, setCode] = useState(typeof initialCode === 'string' ? initialCode : '');
  const [previewCode, setPreviewCode] = useState(code);
  const preview = useQuery({
    ...roomQueries.preview(previewCode), enabled: Boolean(previewCode),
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

  const busy = useRef(false);

  async function run(task: () => Promise<void>, fallback: string) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setError('');
    try {
      await task();
    } catch (error) {
      setError(apiMessage(error, error instanceof ApiError && error.status === 404 ? 'Приглашение не найдено.' : fallback));
    } finally {
      busy.current = false;
      setPending(false);
    }
  }

  function openRoom(addGift = false) {
    if (joined) void navigate('/rooms/' + joined.id + (addGift ? '?screen=wishlist&gift=1' : ''), { replace: true });
  }

  function saveWishes(body: Schema['WishlistPatch'], addGift = false) {
    if (!joined) return;
    void run(async () => {
      const wishlist = await saveWishlistComment(joined.id, body);
      client.setQueryData(roomKeys.wishlist(joined.id), wishlist);
      void client.invalidateQueries({ queryKey: roomKeys.detail(joined.id) });
      openRoom(addGift);
    }, 'Не удалось сохранить пожелания.');
  }

  if (joined) return <JoinWishesScreen roomName={joined.name} comment={comment} onCommentChange={setComment}
    pending={pending} error={error} onBack={back} onSkip={() => openRoom()}
    onSave={saveWishes}
    onAddGift={() => { if (comment.trim()) saveWishes({ comment }, true); else openRoom(true); }} />;

  if (details) return <JoinConfirmationScreen invitation={details} displayName={user.display_name}
    pending={pending} error={error} onBack={back} onSubmit={() => { void run(async () => {
      setJoined(await join.mutateAsync(previewCode));
    }, 'Не удалось вступить в комнату.'); }} />;

  return <JoinCodeScreen code={code} codeLength={8} pending={preview.isFetching} error={previewError} onBack={back}
    onCodeChange={(value) => { setPreviewCode(''); setCode(value); }}
    onSubmit={(value) => {
      if (value === previewCode) void preview.refetch();
      else setPreviewCode(value);
    }} />;
}
