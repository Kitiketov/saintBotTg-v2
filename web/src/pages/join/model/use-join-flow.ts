import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useRef, useState } from 'react';
import { useNavigate } from 'react-router';

import type { RoomDetail, WishlistPatch } from '../../../entities/room';
import { roomKeys, roomQueries } from '../../../entities/room';
import { useJoinRoom } from '../../../features/room-join';
import { saveWishlistComment } from '../../../features/wishlist';
import { ApiError, apiMessage } from '../../../shared/api';
import { useTelegramBack } from '../../../shared/platform';

export function useJoinFlow(initialCode: unknown) {
  const navigate = useNavigate();
  const client = useQueryClient();
  const join = useJoinRoom();
  const [code, setCode] = useState(typeof initialCode === 'string' ? initialCode : '');
  const [previewCode, setPreviewCode] = useState(code);
  const preview = useQuery({
    ...roomQueries.preview(previewCode),
    enabled: Boolean(previewCode),
  });
  const details = previewCode ? preview.data : undefined;
  const previewError = preview.isError
    ? apiMessage(
        preview.error,
        preview.error instanceof ApiError && preview.error.status === 404
          ? 'Приглашение не найдено.'
          : 'Не удалось проверить приглашение.',
      )
    : '';
  const [joined, setJoined] = useState<RoomDetail>();
  const [comment, setComment] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');

  function back() {
    if (pending) {
      return;
    }
    setError('');
    if (joined) {
      void navigate('/rooms/' + joined.id, { replace: true });
    } else if (details || preview.isFetching) {
      setPreviewCode('');
    } else {
      void navigate('/');
    }
  }
  useTelegramBack(back);

  const busy = useRef(false);

  async function run(task: () => Promise<void>, fallback: string) {
    if (busy.current) {
      return;
    }
    busy.current = true;
    setPending(true);
    setError('');
    try {
      await task();
    } catch (error) {
      setError(
        apiMessage(
          error,
          error instanceof ApiError && error.status === 404 ? 'Приглашение не найдено.' : fallback,
        ),
      );
    } finally {
      busy.current = false;
      setPending(false);
    }
  }

  function openRoom(addGift = false) {
    if (joined) {
      void navigate('/rooms/' + joined.id + (addGift ? '?screen=wishlist&gift=1' : ''), {
        replace: true,
      });
    }
  }

  function saveWishes(body: WishlistPatch, addGift = false) {
    if (!joined) {
      return;
    }
    void run(async () => {
      const wishlist = await saveWishlistComment(joined.id, body);
      client.setQueryData(roomKeys.wishlist(joined.id), wishlist);
      void client.invalidateQueries({ queryKey: roomKeys.detail(joined.id) });
      openRoom(addGift);
    }, 'Не удалось сохранить пожелания.');
  }

  function joinPreview() {
    void run(async () => {
      setJoined(await join.mutateAsync(previewCode));
    }, 'Не удалось вступить в комнату.');
  }
  function changeCode(value: string) {
    setPreviewCode('');
    setCode(value);
  }
  function previewInvitation(value: string) {
    if (value === previewCode) {
      void preview.refetch();
    } else {
      setPreviewCode(value);
    }
  }
  function addGift() {
    if (comment.trim()) {
      saveWishes({ comment }, true);
    } else {
      openRoom(true);
    }
  }
  return {
    joined,
    comment,
    setComment,
    pending,
    error,
    back,
    openRoom,
    saveWishes,
    addGift,
    details,
    joinPreview,
    code,
    previewing: preview.isFetching,
    previewError,
    changeCode,
    previewInvitation,
  };
}
