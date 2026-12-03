import { useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useParams, useSearchParams } from 'react-router';

import {
  DrawCelebration, GiftEditor, MembersScreen, PlayRoomScreen, RecipientScreen, RoomConfirmation,
  RoomInvitationScreen, RoomSettingsScreen, WaitingRoomScreen, WishlistScreen,
} from '../../pages/room';
import { api, ApiError, apiData, apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import { copyUrl, shareUrl } from '../../shared/platform';
import { ActionButton } from '../../shared/ui';
import { Status, useTelegramBack } from './session';

type Schema = components['schemas'];
type Page = 'main' | 'wishlist' | 'members' | 'settings' | 'invitation' | 'draw' | 'recipient';
type Action = 'participation' | 'start' | 'complete' | 'cancel' | 'rotate' | 'revoke' | 'leave' | 'transfer';
type GiftCreation = { key: string; body: Schema['WishlistItemRequest'] };

export function RoomRoute() {
  const { id } = useParams();
  if (!id) return <Status message="Комната не найдена." />;
  return <RoomController key={id} id={id} />;
}

function RoomController({ id }: { id: string }) {
  const navigate = useNavigate();
  const client = useQueryClient();
  const [params, setParams] = useSearchParams();
  const path = { room_id: id };
  const roomKey = ['room', id];
  const invitationKey = ['invitation', id];
  const wishlistKey = ['wishlist', id];
  const memberKey = ['members', id];
  const recipientKey = ['recipient', id];
  const [action, setAction] = useState<Action>();
  const [draft, setDraft] = useState<string>();
  const [selectedGift, setSelectedGift] = useState<{ item?: Schema['WishlistItem'] }>();
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const busy = useRef(false);
  const giftBusy = useRef(false);
  const giftCreations = useRef(new Map<string, GiftCreation>());
  const [pending, setPending] = useState(false);

  const roomQuery = useQuery({
    queryKey: roomKey, queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}', { params: { path }, signal })),
  });
  const room = roomQuery.data;
  const caps = room?.capabilities;
  const canInvite = caps?.rotate_invitation || caps?.revoke_invitation;
  const screen = params.get('screen');
  let view: Page = 'main';
  if (screen === 'wishlist' && caps?.edit_wishlist) view = 'wishlist';
  if (screen === 'members' || screen === 'admins') view = 'members';
  if (screen === 'settings' && caps?.edit_settings) view = 'settings';
  if (screen === 'invitation' && canInvite) view = 'invitation';
  if (screen === 'draw' && caps?.reveal_recipient) view = 'draw';
  if (screen === 'recipient' && room?.assignment?.revealed) view = 'recipient';

  const wishlist = useQuery({
    queryKey: wishlistKey, enabled: view === 'wishlist',
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}/wishlist/me', { params: { path }, signal })),
  });
  const members = useQuery({
    queryKey: memberKey, enabled: view === 'members' && Boolean(room),
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}/members', { params: { path }, signal })),
  });
  const invitation = useQuery({
    queryKey: invitationKey, enabled: view === 'invitation',
    queryFn: async ({ signal }) => {
      try {
        return await apiData(api.GET('/api/v1/rooms/{room_id}/invitation', { params: { path }, signal }));
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null;
        throw error;
      }
    },
  });
  const recipient = useQuery({
    queryKey: recipientKey, enabled: view === 'recipient',
    queryFn: ({ signal }) => apiData(api.GET('/api/v1/rooms/{room_id}/assignment/recipient', { params: { path }, signal })),
  });

  function show(next: Page, replace = false) {
    setError('');
    setNotice('');
    giftCreations.current.clear();
    setSelectedGift(undefined);
    setDraft(undefined);
    setParams(next === 'main' ? {} : { screen: next }, { replace });
    window.scrollTo(0, 0);
  }

  function closeGift() {
    giftCreations.current.clear();
    setSelectedGift(undefined);
    if (params.has('gift')) setParams({ screen: 'wishlist' }, { replace: true });
  }
  const editingGift = selectedGift ?? (view === 'wishlist' && params.has('gift') ? {} : undefined);
  const back = () => {
    if (busy.current || giftBusy.current) return;
    if (editingGift) closeGift();
    else if (action) setAction(undefined);
    else if (view === 'main') void navigate('/rooms');
    else show('main', true);
  };
  useTelegramBack(back);

  function updateRoom(next: Schema['RoomDetail']) {
    client.setQueryData(roomKey, next);
    void client.invalidateQueries({ queryKey: ['rooms'] });
  }

  async function refreshRoom() {
    await Promise.all([
      client.invalidateQueries({ queryKey: roomKey }),
      client.invalidateQueries({ queryKey: ['rooms'] }),
    ]);
  }

  async function updateParticipation(participates: boolean) {
    await apiData(api.PATCH('/api/v1/rooms/{room_id}/participation', {
      params: { path }, body: { participates },
    }));
    await Promise.all([refreshRoom(), client.invalidateQueries({ queryKey: memberKey })]);
  }

  function run(task: () => Promise<void>, fallback?: string) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setError('');
    setNotice('');
    void task().catch((error: unknown) => setError(apiMessage(error, fallback))).finally(() => {
      busy.current = false;
      setPending(false);
    });
  }

  function reveal() {
    if (room?.assignment?.revealed) {
      show('recipient');
      return;
    }
    run(async () => {
      const result = await apiData(api.POST('/api/v1/rooms/{room_id}/assignment/reveal', { params: { path } }));
      client.setQueryData(recipientKey, result);
      if (room?.assignment) updateRoom({ ...room, assignment: { ...room.assignment, revealed: true } });
      show('recipient');
    }, 'Не удалось открыть конверт.');
  }

  async function saveGift(body: Schema['WishlistItemRequest'], files: ReadonlyMap<string, File>) {
    const edited = editingGift?.item;
    const draft = JSON.stringify(body);
    const previous = edited ? undefined : giftCreations.current.get(draft);
    const uploaded: string[] = [];
    let creation = previous;
    let item: Schema['WishlistItem'];
    try {
      if (!creation) {
        const ids = await Promise.allSettled((body.media_ids ?? []).map(async (mediaId) => {
          const file = files.get(mediaId);
          if (!file) return mediaId;
          const media = await apiData(api.POST('/api/v1/media', {
            body: { file: file.name },
            bodySerializer: () => {
              const form = new FormData();
              form.set('file', file);
              return form;
            },
          }));
          uploaded.push(media.id);
          return media.id;
        }));
        const media_ids = ids.map((result) => {
          if (result.status === 'rejected') throw result.reason;
          return result.value;
        });
        body = { ...body, media_ids };
      }
      if (edited) {
        item = await apiData(api.PATCH('/api/v1/wishlist/items/{item_id}', {
          params: { path: { item_id: edited.id } }, body,
        }));
      } else {
        creation ??= { key: crypto.randomUUID(), body };
        giftCreations.current.set(draft, creation);
        item = await apiData(api.POST('/api/v1/rooms/{room_id}/wishlist/items', {
          params: { path, header: { 'Idempotency-Key': creation.key } }, body: creation.body,
        }));
        giftCreations.current.delete(draft);
      }
    } catch (error) {
      const rejected = error instanceof ApiError && error.status >= 400 && error.status < 500;
      // The write may already have committed. Keep its exact payload and photo IDs for replay.
      if (!previous && (!creation || rejected)) {
        giftCreations.current.delete(draft);
        await Promise.allSettled(uploaded.map((id) => api.DELETE('/api/v1/media/{media_id}', { params: { path: { media_id: id } } })));
      }
      throw error;
    }
    client.setQueryData<Schema['Wishlist']>(wishlistKey, (current) => current && ({
      ...current,
      items: current.items.some((old) => old.id === item.id)
        ? current.items.map((old) => old.id === item.id ? item : old) : [...current.items, item],
    }));
    void refreshRoom();
  }

  if (roomQuery.isError) return <Status message={apiMessage(roomQuery.error, 'Комната недоступна.')}
    retry={() => { void roomQuery.refetch(); }} />;
  if (!room || !caps) return <Status message="Загружаем комнату…" busy />;

  const subquery = { main: undefined, settings: undefined, draw: undefined, wishlist, members, invitation, recipient }[view];
  const ask = (next: Action) => {
    if (busy.current) return;
    setError('');
    setAction(next);
  };
  const leave = caps.leave_room ? () => ask('leave')
    : room.status === 'registration' && caps.manage_admins ? () => ask('transfer') : undefined;

  const operations = {
    start: async () => {
      const next = await apiData(api.POST('/api/v1/rooms/{room_id}/draw', { params: { path } }));
      updateRoom(next);
      show(next.capabilities.reveal_recipient ? 'draw' : 'main');
    },
    complete: async () => {
      updateRoom(await apiData(api.POST('/api/v1/rooms/{room_id}/complete', { params: { path } })));
      show('main');
    },
    cancel: async () => {
      updateRoom(await apiData(api.POST('/api/v1/rooms/{room_id}/cancel', { params: { path } })));
      show('main');
    },
    rotate: async () => {
      const next = await apiData(api.POST('/api/v1/rooms/{room_id}/invitation/rotate', { params: { path } }));
      client.setQueryData(invitationKey, next);
    },
    revoke: async () => {
      await apiData(api.DELETE('/api/v1/rooms/{room_id}/invitation', { params: { path } }));
      client.setQueryData(invitationKey, null);
    },
    leave: async () => {
      await apiData(api.POST('/api/v1/rooms/{room_id}/leave', { params: { path } }));
      void client.invalidateQueries({ queryKey: ['rooms'] });
      void navigate('/rooms', { replace: true });
    },
    transfer: async () => show('members'),
    participation: () => updateParticipation(true),
  };

  const confirmations: Record<Action, [title: string, lead: string, button: string]> = {
    participation: ['Ты пока только организатор', 'Хочешь тоже участвовать в обмене?', 'Да, я участвую'],
    start: ['Начать жеребьёвку?', 'После запуска состав участников изменить нельзя.', 'Начать жеребьёвку'],
    complete: ['Завершить игру?', 'Комната перейдёт в историю.', 'Завершить игру'],
    cancel: ['Отменить игру?', 'Жеребьёвка в этой комнате не состоится.', 'Отменить игру'],
    rotate: invitation.data
      ? ['Обновить приглашение?', 'Прежний код перестанет действовать.', 'Обновить код']
      : ['Создать приглашение?', 'Можно будет снова приглашать участников.', 'Создать приглашение'],
    revoke: ['Отозвать приглашение?', 'Участники, которые уже вступили, останутся в комнате.', 'Отозвать приглашение'],
    leave: ['Покинуть комнату?', 'До жеребьёвки можно вернуться по действующему приглашению.', 'Покинуть комнату'],
    transfer: ['Передай управление', 'Чтобы выйти, сначала назначь другого администратора.', 'К участникам'],
  };

  let content;
  if (subquery?.isError) {
    content = <Status message={apiMessage(subquery.error, 'Не удалось загрузить данные.')}
      retry={() => { void subquery.refetch(); }} />;
  } else if (subquery?.isPending) {
    content = <Status message="Загружаем данные…" busy />;
  } else if (view === 'wishlist' && wishlist.data) {
    content = <WishlistScreen roomName={room.name} comment={draft ?? wishlist.data.comment ?? ''}
      onCommentChange={setDraft} items={wishlist.data.items} onBack={back}
      onAdd={() => setSelectedGift({})} onEdit={(item) => setSelectedGift({ item })}
      onSave={(body) => run(async () => {
        const next = await apiData(api.PATCH('/api/v1/rooms/{room_id}/wishlist/me', { params: { path }, body }));
        client.setQueryData(wishlistKey, next);
        show('main');
        setNotice('Пожелания сохранены.');
        await refreshRoom();
      })} />;
  } else if (view === 'members' && members.data) {
    content = <MembersScreen room={room} members={members.data} onBack={back}
      onRemove={(id) => run(async () => {
        await apiData(api.DELETE('/api/v1/rooms/{room_id}/members/{member_id}', { params: { path: { ...path, member_id: id } } }));
        await Promise.all([client.invalidateQueries({ queryKey: memberKey }), refreshRoom()]);
      })}
      onRoleChange={(id, role) => run(async () => {
        const params = { path: { ...path, member_id: id } };
        if (role === 'admin') await apiData(api.PUT('/api/v1/rooms/{room_id}/admins/{member_id}', { params }));
        else await apiData(api.DELETE('/api/v1/rooms/{room_id}/admins/{member_id}', { params }));
        await Promise.all([client.invalidateQueries({ queryKey: memberKey }), refreshRoom()]);
      })} />;
  } else if (view === 'settings') {
    content = <RoomSettingsScreen room={room} onBack={back}
      onCancel={caps.cancel_room ? () => ask('cancel') : undefined}
      onSave={(body) => run(async () => {
        updateRoom(await apiData(api.PATCH('/api/v1/rooms/{room_id}', { params: { path }, body })));
        show('main');
      })} />;
  } else if (view === 'invitation') {
    content = <RoomInvitationScreen invitation={invitation.data ?? null} onBack={back} onCopy={copyUrl} onShare={shareUrl}
      onRotate={caps.rotate_invitation ? () => ask('rotate') : undefined}
      onRevoke={caps.revoke_invitation ? () => ask('revoke') : undefined} />;
  } else if (view === 'draw') {
    content = <DrawCelebration roomName={room.name} onOpen={reveal} onLater={back} />;
  } else if (view === 'recipient' && recipient.data) {
    content = <RecipientScreen room={room} data={recipient.data} onBack={back} />;
  } else if (room.status === 'registration' && room.my_membership.role !== 'admin') {
    content = <WaitingRoomScreen room={room} onBack={back} onWishes={() => show('wishlist')}
      onMembers={() => show('members')} onLeave={leave} />;
  } else {
    content = <PlayRoomScreen room={room} onBack={back} onInvite={canInvite ? () => show('invitation') : undefined}
      onSettings={caps.edit_settings ? () => show('settings') : undefined} onWishes={() => show('wishlist')}
      pending={pending} onParticipationChange={(participates) => run(
        () => updateParticipation(participates), 'Не удалось изменить участие в обмене.',
      )}
      onMembers={() => show('members')} onLeave={leave} onReveal={reveal}
      onStart={() => ask(!room.my_membership.participates && caps.set_participation ? 'participation' : 'start')}
      onReady={(ready) => run(async () => {
        await apiData(api.PUT('/api/v1/rooms/{room_id}/assignment/gift-ready', { params: { path }, body: { ready } }));
        await refreshRoom();
      })}
      onReminder={() => run(async () => {
        await apiData(api.POST('/api/v1/rooms/{room_id}/reminders', { params: { path } }));
        setNotice('Напоминание поставлено в очередь.');
      })}
      onComplete={() => ask('complete')} />;
  }

  const confirmation = action && confirmations[action];
  return (
    <>
      {pending && !action && <p className="app-toast" role="status">Выполняем действие…</p>}
      {error && !action && <p className="app-toast" role="alert">{error}</p>}
      {notice && <p className="app-toast" role="status">{notice}</p>}
      {content}
      {action && confirmation && <RoomConfirmation title={confirmation[0]} lead={confirmation[1]} action={confirmation[2]}
        pending={pending} error={error}
        onClose={() => { setError(''); setAction(undefined); }}
        onConfirm={() => run(async () => {
          await operations[action]();
          setAction(action === 'participation' ? 'start' : undefined);
        })}>
        {action === 'participation' && <ActionButton variant="text" disabled={pending} onClick={() => ask('start')}>
          Продолжить без участия
        </ActionButton>}
      </RoomConfirmation>}
      {view === 'wishlist' && wishlist.data && editingGift && <GiftEditor item={editingGift.item}
        onClose={closeGift} onSave={saveGift} onPendingChange={(pending) => { giftBusy.current = pending; }} onDelete={async () => {
          const item = editingGift.item;
          if (!item) return;
          await apiData(api.DELETE('/api/v1/wishlist/items/{item_id}', { params: { path: { item_id: item.id } } }));
          client.setQueryData<Schema['Wishlist']>(wishlistKey, (current) => current && ({
            ...current, items: current.items.filter(({ id }) => id !== item.id),
          }));
          void refreshRoom();
        }} />}
    </>
  );
}
