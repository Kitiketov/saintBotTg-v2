import { useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useParams, useSearchParams } from 'react-router';

import { roomKeys, roomQueries, refreshRoomCache } from '../../entities/room';
import { useRoomManagement } from '../../features/room-management';
import { useRoomActions } from '../../features/room-play';
import { saveWishlistComment, useGiftActions } from '../../features/wishlist';
import { apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import { copyUrl, shareUrl, useTelegramBack } from '../../shared/platform';
import { ActionButton, Status } from '../../shared/ui';
import { GiftEditor } from './gift-editor';
import { MembersScreen } from './members';
import { DrawCelebration, PlayRoomScreen, RecipientScreen } from './play-room';
import { RoomConfirmation } from './room-confirmation';
import { RoomInvitationScreen, RoomSettingsScreen } from './room-management';
import { WaitingRoomScreen } from './waiting';
import { WishlistScreen } from './wishlist';

type Schema = components['schemas'];
type Page = 'main' | 'wishlist' | 'members' | 'settings' | 'invitation' | 'draw' | 'recipient';
type Action = 'participation' | 'start' | 'complete' | 'cancel' | 'rotate' | 'revoke' | 'leave' | 'transfer';

export function RoomRoute() {
  const { id } = useParams();
  if (!id) return <Status message="Комната не найдена." />;
  return <RoomController key={id} id={id} />;
}

function RoomController({ id }: { id: string }) {
  const navigate = useNavigate();
  const client = useQueryClient();
  const [params, setParams] = useSearchParams();
  const actions = { ...useRoomActions(id), ...useRoomManagement(id) };
  const gifts = useGiftActions(id);
  const [action, setAction] = useState<Action>();
  const [draft, setDraft] = useState<string>();
  const [selectedGift, setSelectedGift] = useState<{ item?: Schema['WishlistItem'] }>();
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const busy = useRef(false);
  const giftBusy = useRef(false);
  const [pending, setPending] = useState(false);

  const roomQuery = useQuery(roomQueries.detail(id));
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

  const wishlist = useQuery({ ...roomQueries.wishlist(id), enabled: view === 'wishlist' });
  const members = useQuery({ ...roomQueries.members(id), enabled: view === 'members' && Boolean(room) });
  const invitation = useQuery({ ...roomQueries.invitation(id), enabled: view === 'invitation', staleTime: 0 });
  const recipient = useQuery({ ...roomQueries.recipient(id), enabled: view === 'recipient' });

  function show(next: Page, replace = false) {
    setError('');
    setNotice('');
    gifts.reset();
    setSelectedGift(undefined);
    setParams(next === 'main' ? {} : { screen: next }, { replace });
    window.scrollTo(0, 0);
  }

  function closeGift() {
    gifts.reset();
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
      await actions.reveal();
      show('recipient');
    }, 'Не удалось открыть конверт.');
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

  const operations: Record<Action, () => Promise<void>> = {
    start: async () => {
      const next = await actions.start();
      show(next.capabilities.reveal_recipient ? 'draw' : 'main');
    },
    complete: async () => { await actions.complete(); show('main'); },
    cancel: async () => { await actions.cancel(); show('main'); },
    rotate: actions.rotate,
    revoke: actions.revoke,
    leave: async () => { await actions.leave(); void navigate('/rooms', { replace: true }); },
    transfer: async () => show('members'),
    participation: () => actions.setParticipation(true),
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
      onCommentChange={setDraft} items={wishlist.data.items} onBack={back} pending={pending}
      onAdd={() => setSelectedGift({})} onEdit={(item) => setSelectedGift({ item })}
      onSave={(body) => run(async () => {
        const next = await saveWishlistComment(id, body);
        client.setQueryData(roomKeys.wishlist(id), next);
        setDraft(undefined);
        show('main');
        setNotice('Пожелания сохранены.');
        await refreshRoomCache(client, id);
      })} />;
  } else if (view === 'members' && members.data) {
    content = <MembersScreen room={room} members={members.data} onBack={back}
      onRemove={(id) => run(() => actions.removeMember(id))}
      onRoleChange={(id, role) => run(() => actions.changeRole(id, role))} />;
  } else if (view === 'settings') {
    content = <RoomSettingsScreen room={room} onBack={back} pending={pending}
      onCancel={caps.cancel_room ? () => ask('cancel') : undefined}
      onSave={(body) => run(async () => {
        await actions.saveSettings(body);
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
        () => actions.setParticipation(participates), 'Не удалось изменить участие в обмене.',
      )}
      onMembers={() => show('members')} onLeave={leave} onReveal={reveal}
      onStart={() => ask(!room.my_membership.participates && caps.set_participation ? 'participation' : 'start')}
      onReady={(ready) => run(async () => {
        await actions.markReady(ready);
      })}
      onReminder={() => run(async () => {
        setNotice(await actions.remind());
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
        onClose={closeGift} onSave={(body, files) => gifts.save(editingGift.item?.id, body, files)}
        onPendingChange={(pending) => { giftBusy.current = pending; }}
        onDelete={() => editingGift.item && gifts.remove(editingGift.item.id)} />}
    </>
  );
}
