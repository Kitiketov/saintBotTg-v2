import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';

import { roomQueries } from '../../../../entities/room';
import { useRoomManagement } from '../../../../features/room-management';
import { useRoomActions } from '../../../../features/room-play';
import { GiftEditor, useWishlistEditor } from '../../../../features/wishlist';
import { apiMessage } from '../../../../shared/api';
import { copyUrl, shareUrl, useTelegramBack } from '../../../../shared/platform';
import { ActionButton, Status } from '../../../../shared/ui';
import { MembersScreen, DrawCelebration, PlayRoomScreen, RecipientScreen, RoomConfirmation, RoomInvitationScreen, RoomSettingsScreen, WaitingRoomScreen, WishlistScreen } from '../../../../widgets/room';
import { getRoomConfirmations } from '../../model/confirmations';
import type { RoomAction } from '../../model/types';
import { useRoomNavigation } from '../../model/use-room-navigation';
import { useRoomViewQueries } from '../../model/use-room-queries';
import { useRoomTask } from '../../model/use-room-task';
import type { RoomControllerProps } from './model/types';

export function RoomController({ id }: RoomControllerProps) {
  const roomQuery = useQuery(roomQueries.detail(id));
  const room = roomQuery.data;
  const caps = room?.capabilities;
  const game = useRoomActions(id);
  const management = useRoomManagement(id);
  const editor = useWishlistEditor(id);
  const [action, setAction] = useState<RoomAction>();
  const task = useRoomTask();
  const { busy, pending, notice, error, setError, setNotice, run } = task;
  const { view, canInvite, show, navigate, clearGiftLink, giftLink } = useRoomNavigation({
    room, reset: () => { task.clearFeedback(); editor.resetGift(); },
  });
  const { wishlist, members, invitation, recipient, subquery } = useRoomViewQueries(id, view, Boolean(room));

  function closeGift() {
    editor.resetGift();
    clearGiftLink();
  }
  const editingGift = editor.selectedGift ?? (giftLink ? {} : undefined);
  const back = () => {
    if (busy.current || editor.isGiftPending()) return;
    if (editingGift) closeGift();
    else if (action) setAction(undefined);
    else if (view === 'main') void navigate('/rooms');
    else show('main', true);
  };
  useTelegramBack(back);

  function reveal() {
    if (room?.assignment?.revealed) {
      show('recipient');
      return;
    }
    run(async () => {
      await game.reveal();
      show('recipient');
    }, 'Не удалось открыть конверт.');
  }

  if (roomQuery.isError) return <Status message={apiMessage(roomQuery.error, 'Комната недоступна.')}
    retry={() => { void roomQuery.refetch(); }} />;
  if (!room || !caps) return <Status message="Загружаем комнату…" busy />;

  const ask = (next: RoomAction) => {
    if (busy.current) return;
    setError('');
    setAction(next);
  };
  const leave = caps.leave_room ? () => ask('leave')
    : room.status === 'registration' && caps.manage_admins ? () => ask('transfer') : undefined;

  const operations: Record<RoomAction, () => Promise<void>> = {
    start: async () => {
      const next = await game.start();
      show(next.capabilities.reveal_recipient ? 'draw' : 'main');
    },
    complete: async () => { await game.complete(); show('main'); },
    cancel: async () => { await management.cancel(); show('main'); },
    rotate: management.rotate,
    revoke: management.revoke,
    leave: async () => { await management.leave(); void navigate('/rooms', { replace: true }); },
    transfer: async () => show('members'),
    participation: () => game.setParticipation(true),
  };

  let content;
  if (subquery?.isError) {
    content = <Status message={apiMessage(subquery.error, 'Не удалось загрузить данные.')}
      retry={() => { void subquery.refetch(); }} />;
  } else if (subquery?.isPending) {
    content = <Status message="Загружаем данные…" busy />;
  } else if (view === 'wishlist' && wishlist.data) {
    content = <WishlistScreen roomName={room.name} comment={editor.draft ?? wishlist.data.comment ?? ''}
      onCommentChange={editor.setDraft} items={wishlist.data.items} onBack={back} pending={pending}
      onAdd={() => editor.openGift()} onEdit={editor.openGift}
      onSave={(body) => run(async () => {
        await editor.comment.mutateAsync(body);
        show('main');
        setNotice('Пожелания сохранены.');
        await editor.refresh();
      })} />;
  } else if (view === 'members' && members.data) {
    content = <MembersScreen room={room} members={members.data} onBack={back}
      onRemove={(id) => run(() => management.removeMember(id))}
      onRoleChange={(id, role) => run(() => management.changeRole(id, role))} />;
  } else if (view === 'settings') {
    content = <RoomSettingsScreen room={room} onBack={back} pending={pending}
      onCancel={caps.cancel_room ? () => ask('cancel') : undefined}
      onSave={(body) => run(async () => {
        await management.saveSettings(body);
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
        () => game.setParticipation(participates), 'Не удалось изменить участие в обмене.',
      )}
      onMembers={() => show('members')} onLeave={leave} onReveal={reveal}
      onStart={() => ask(!room.my_membership.participates && caps.set_participation ? 'participation' : 'start')}
      onReady={(ready) => run(async () => {
        await game.markReady(ready);
      })}
      onReminder={() => run(async () => {
        setNotice(await game.remind());
      })}
      onComplete={() => ask('complete')} />;
  }

  const confirmation = action && getRoomConfirmations(Boolean(invitation.data))[action];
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
        onClose={closeGift} onSave={(body, files) => editor.gifts.save(editingGift.item?.id, body, files)}
        onPendingChange={editor.setGiftPending}
        onDelete={() => editingGift.item && editor.gifts.remove(editingGift.item.id)} />}
    </>
  );
}
