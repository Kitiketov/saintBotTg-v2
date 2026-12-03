import { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import '../src/app/layouts/base.css';
import { GiftEditor } from '../src/features/wishlist';
import type { components } from '../src/shared/api';
import { copyUrl, shareUrl } from '../src/shared/platform';
import '../src/shared/styles/fonts.css';
import '../src/shared/styles/tokens.css';
import { ActionButton } from '../src/shared/ui';
import {
  DrawCelebration,
  MembersScreen,
  PlayRoomScreen,
  RecipientScreen,
  RoomConfirmation,
  RoomInvitationScreen,
  RoomSettingsScreen,
  WaitingRoomScreen,
  WishlistScreen,
} from '../src/widgets/room';
import {
  demoCommentKey,
  demoLeftRoomsKey,
  getDemoAssignment,
  getDemoInvitation,
  getDemoMembers,
  getDemoRoomStatus,
  getDemoSettings,
  listDemoRooms,
  revokeDemoInvitation,
  rotateDemoInvitation,
  setDemoAssignment,
  setDemoRoomStatus,
  setDemoSettings,
  waitingRoom,
} from './room-data';
import './rooms.css';

const params = new URLSearchParams(location.search);
const entry = listDemoRooms().find(({ room }) => room.id === (params.get('id') ?? waitingRoom.id));
const leftRooms = new URLSearchParams(sessionStorage.getItem(demoLeftRoomsKey) ?? '');
const defaultComment = 'Люблю читать фантастику и играть с друзьями. Лучше без сладостей.';
type Gift = components['schemas']['WishlistItem'];
type GiftRequest = components['schemas']['WishlistItemRequest'];
type RoomView = 'waiting' | 'wishes' | 'members' | 'draw' | 'recipient' | 'settings' | 'invitation';
type RoomAction = 'participation' | 'start' | 'complete' | 'cancel' | 'rotate' | 'revoke';
type RoomStatus = components['schemas']['RoomStatus'];
type Recipient = components['schemas']['RevealedAssignment'];
type Member = components['schemas']['Membership'];
const demoUsernames: Record<string, string> = {
  '98f1c617-9a5d-49ff-b223-27b0e03e0200': 'maria_example',
  '98f1c617-9a5d-49ff-b223-27b0e03e0201': 'dmitry_example',
};
const initialItems: Gift[] = [
  {
    id: '98f1c617-9a5d-49ff-b223-27b0e03e0004',
    title: 'Книга',
    comment: 'Фантастика или подарочное издание',
    url: null,
    position: 0,
    media: [],
  },
  {
    id: '98f1c617-9a5d-49ff-b223-27b0e03e0005',
    title: 'Настольная игра',
    comment: 'Для компании друзей',
    url: null,
    position: 1,
    media: [],
  },
];

function demoAssignmentFor(target: Member): Recipient {
  return {
    recipient: { id: target.user_id, display_name: target.display_name },
    wishlist: target.wishlist_filled
      ? {
          comment: defaultComment,
          items: initialItems.map((item, index) =>
            index
              ? { ...item, url: 'https://example.com/board-game' }
              : { ...item, comment: 'Фантастика или красивое издание' },
          ),
        }
      : { comment: null, items: [] },
    gift_ready: false,
    revealed_at: new Date().toISOString(),
  };
}

function RoomDemo() {
  const initiallyAdding = params.has('gift') && !params.has('locked');
  const initialComment = entry
    ? (sessionStorage.getItem(demoCommentKey(entry.room.id)) ??
      (entry.room.id === waitingRoom.id ? defaultComment : ''))
    : '';
  const [view, setView] = useState<RoomView>(() => {
    if (initiallyAdding || (params.has('wishes') && !params.has('locked'))) {
      return 'wishes';
    }
    if (params.has('members')) {
      return 'members';
    }
    if (params.has('settings')) {
      return 'settings';
    }
    if (params.has('invite')) {
      return 'invitation';
    }
    if (params.has('recipient')) {
      return 'recipient';
    }
    return params.has('drawn') ? 'draw' : 'waiting';
  });
  const [comment, setComment] = useState(initialComment);
  const [draft, setDraft] = useState(initialComment);
  const [message, setMessage] = useState('');
  const [items, setItems] = useState(() => (entry?.room.id === waitingRoom.id ? initialItems : []));
  const [editor, setEditor] = useState<{ item?: Gift } | null>(initiallyAdding ? {} : null);
  const [members, setMembers] = useState(() =>
    entry ? getDemoMembers(entry, Number(params.has('observer'))) : [],
  );
  const [leaving, setLeaving] = useState(false);
  const [action, setAction] = useState<RoomAction>();
  const [status, setStatus] = useState<RoomStatus>(() => {
    if (
      params.has('drawn') ||
      params.has('sealed') ||
      params.has('observer') ||
      params.has('recipient')
    ) {
      return 'active';
    }
    return entry ? getDemoRoomStatus(entry.room) : 'registration';
  });
  const participationKey = `kotanta-demo-participation-${entry?.room.id}`;
  const [participates, setParticipates] = useState(() => {
    if (params.has('observer')) {
      return false;
    }
    const saved = sessionStorage.getItem(participationKey);
    if (saved === null && params.has('nonparticipant')) {
      return false;
    }
    return saved === null ? (entry?.room.my_membership.participates ?? false) : saved === 'true';
  });
  function saveParticipation(value: boolean) {
    sessionStorage.setItem(participationKey, String(value));
    setParticipates(value);
  }
  const [recipient, setRecipient] = useState<Recipient | undefined>(() => {
    if (!entry) {
      return undefined;
    }
    if (!params.has('recipient')) {
      return getDemoAssignment(entry.room.id);
    }
    const sample = members.find((member) => demoUsernames[member.user_id]);
    return sample ? demoAssignmentFor(sample) : undefined;
  });
  const telegramUsernames = params.has('profiles') ? demoUsernames : undefined;
  const [settings, setSettings] = useState(() => (entry ? getDemoSettings(entry.room.id) : {}));
  const [invitation, setInvitation] = useState(() =>
    entry ? getDemoInvitation(entry.room.id) : null,
  );
  const photoUrls = useRef(new Set<string>());

  useEffect(() => {
    const urls = photoUrls.current;
    return () => {
      for (const url of urls) {
        URL.revokeObjectURL(url);
      }
      urls.clear();
    };
  }, []);

  if (!entry || leftRooms.has(entry.room.id)) {
    return (
      <p>
        Комната недоступна. <a href="/rooms">Мои комнаты</a>
      </p>
    );
  }

  const editable = !params.has('locked');
  const registering = status === 'registration';
  const active = status === 'active';
  const admin =
    editable &&
    entry.room.my_membership.role === 'admin' &&
    !params.has('sealed') &&
    !params.has('drawn');
  const canManage = admin && registering;
  const hostView =
    params.has('organizer') ||
    params.has('settings') ||
    params.has('invite') ||
    (params.has('id') && admin);
  const roomMembers = members.map((member) =>
    member.id === entry.room.my_membership.id
      ? { ...member, participates, wishlist_filled: Boolean(comment.trim() || items.length) }
      : member,
  );
  const participants = roomMembers.filter((member) => member.participates);
  const self = entry.room.my_membership;
  const hasAssignment = participates && (active || status === 'completed');
  const giftReady = recipient?.gift_ready ?? false;
  const needsTransfer =
    canManage &&
    roomMembers.length > 1 &&
    !roomMembers.some(
      (member) => member.id !== entry.room.my_membership.id && member.role === 'admin',
    );
  const room: components['schemas']['RoomDetail'] = {
    ...entry.room,
    ...settings,
    status,
    my_membership: { ...self, participates },
    stats: {
      participants: participants.length,
      wishlists_filled: participants.filter((member) => member.wishlist_filled).length,
      gifts_ready:
        (giftReady ? 1 : 0) + (params.has('observer') ? Math.min(6, participants.length) : 0),
    },
    assignment: hasAssignment ? { revealed: Boolean(recipient), gift_ready: giftReady } : null,
    capabilities: {
      start_draw: canManage && participants.length >= 2,
      edit_settings: canManage,
      manage_members: canManage,
      manage_admins: canManage,
      edit_wishlist: editable && participates && (registering || active),
      reveal_recipient: editable && active && hasAssignment && !recipient,
      mark_gift_ready: editable && active && Boolean(recipient),
      leave_room: editable && registering && !needsTransfer,
      rotate_invitation: canManage,
      complete_room: admin && active,
      send_reminder: admin && active && participants.length > 0,
      cancel_room: canManage,
      set_participation: editable && registering,
      revoke_invitation: canManage,
    },
  };

  function leave() {
    if (!room.capabilities.leave_room) {
      return;
    }
    leftRooms.set(room.id, '');
    sessionStorage.setItem(demoLeftRoomsKey, leftRooms.toString());
    location.assign('/rooms');
  }

  function show(next: RoomView) {
    setMessage('');
    setView(next);
    window.scrollTo(0, 0);
  }

  function changeStatus(next: RoomStatus) {
    setStatus(next);
    setDemoRoomStatus(room.id, next);
    setAction(undefined);
  }

  function reveal() {
    if (!room.capabilities.reveal_recipient && !recipient) {
      return;
    }
    if (!recipient) {
      const target = participants.find((member) => member.id !== self.id);
      if (!target) {
        return;
      }
      const revealed = demoAssignmentFor(target);
      setRecipient(revealed);
      setDemoAssignment(room.id, revealed);
    }
    show('recipient');
  }

  function openWishes() {
    setDraft(comment);
    show('wishes');
  }

  function releasePhotos(photos: Gift['media'], retainedIds: string[] = []) {
    for (const photo of photos) {
      if (!retainedIds.includes(photo.id) && photoUrls.current.delete(photo.url)) {
        URL.revokeObjectURL(photo.url);
      }
    }
  }

  function saveGift(
    { title, comment, url, media_ids: ids = [] }: GiftRequest,
    files: ReadonlyMap<string, File>,
  ) {
    const previous = editor?.item;
    const media = ids.flatMap((id) => {
      const file = files.get(id);
      if (!file) {
        return previous?.media.filter((photo) => photo.id === id) ?? [];
      }
      const url = URL.createObjectURL(file);
      photoUrls.current.add(url);
      return [{ id, url, mime_type: file.type, size_bytes: file.size }];
    });
    const gift: Gift = {
      id: previous?.id ?? crypto.randomUUID(),
      title,
      comment: comment ?? null,
      url: url ?? null,
      position: previous?.position ?? (items.at(-1)?.position ?? -1) + 1,
      media,
    };
    if (previous) {
      releasePhotos(previous.media, ids);
    }
    setItems(
      previous ? items.map((item) => (item.id === previous.id ? gift : item)) : [...items, gift],
    );
  }

  return (
    <>
      {view === 'wishes' ? (
        <WishlistScreen
          roomName={room.name}
          items={items}
          comment={draft}
          onCommentChange={setDraft}
          onBack={() => show('waiting')}
          onSave={({ comment: value }) => {
            setComment(value ?? '');
            sessionStorage.setItem(demoCommentKey(room.id), value ?? '');
            show('waiting');
            setMessage('Пожелания сохранены в демо.');
          }}
          onAdd={() => setEditor({})}
          onEdit={(item) => setEditor({ item })}
        />
      ) : view === 'members' ? (
        <MembersScreen
          room={room}
          members={roomMembers}
          telegramUsernames={telegramUsernames}
          onBack={() => show('waiting')}
          onRemove={(id) => setMembers((current) => current.filter((member) => member.id !== id))}
          onRoleChange={(id, role) =>
            setMembers((current) =>
              current.map((member) => (member.id === id ? { ...member, role } : member)),
            )
          }
        />
      ) : view === 'settings' && room.capabilities.edit_settings ? (
        <RoomSettingsScreen
          room={room}
          onBack={() => show('waiting')}
          onCancel={room.capabilities.cancel_room ? () => setAction('cancel') : undefined}
          onSave={(patch) => {
            const updated = { ...settings, ...patch };
            setSettings(updated);
            setDemoSettings(room.id, updated);
            show('waiting');
          }}
        />
      ) : view === 'invitation' &&
        (room.capabilities.rotate_invitation || room.capabilities.revoke_invitation) ? (
        <RoomInvitationScreen
          invitation={invitation}
          onBack={() => show('waiting')}
          onCopy={copyUrl}
          onShare={shareUrl}
          onRotate={room.capabilities.rotate_invitation ? () => setAction('rotate') : undefined}
          onRevoke={room.capabilities.revoke_invitation ? () => setAction('revoke') : undefined}
        />
      ) : view === 'draw' && room.capabilities.reveal_recipient ? (
        <DrawCelebration roomName={room.name} onOpen={reveal} onLater={() => show('waiting')} />
      ) : view === 'recipient' && recipient ? (
        <RecipientScreen
          room={room}
          data={recipient}
          telegramUsername={telegramUsernames?.[recipient.recipient.id]}
          onBack={() => show('waiting')}
        />
      ) : !registering || hostView ? (
        <PlayRoomScreen
          room={room}
          onBack={() => location.assign('/rooms')}
          onInvite={
            room.capabilities.rotate_invitation || room.capabilities.revoke_invitation
              ? () => show('invitation')
              : undefined
          }
          onSettings={room.capabilities.edit_settings ? () => show('settings') : undefined}
          onParticipationChange={saveParticipation}
          onStart={() => setAction(participates ? 'start' : 'participation')}
          onWishes={openWishes}
          onMembers={() => show('members')}
          onLeave={editable && registering ? () => setLeaving(true) : undefined}
          onReveal={reveal}
          onReady={(ready) => {
            if (!recipient || !room.capabilities.mark_gift_ready) {
              return;
            }
            const updated = { ...recipient, gift_ready: ready };
            setRecipient(updated);
            setDemoAssignment(room.id, updated);
          }}
          onReminder={() => setMessage('Напоминание принято в демо.')}
          onComplete={() => setAction('complete')}
        />
      ) : (
        <WaitingRoomScreen
          room={room}
          onBack={() => location.assign('/rooms')}
          initiallyShowingRules={params.has('rules')}
          onWishes={openWishes}
          onMembers={() => show('members')}
          onLeave={editable ? () => setLeaving(true) : undefined}
        />
      )}
      {action === 'participation' && (
        <RoomConfirmation
          title="Не хочешь участвовать?"
          lead="Ты пока только организатор. Хочешь тоже стать Тайным Сантой и получить подарок?"
          note="После жеребьёвки изменить состав участников уже нельзя."
          action="Да, я участвую"
          onClose={() => setAction(undefined)}
          onConfirm={() => {
            saveParticipation(true);
            setAction('start');
          }}
        >
          <ActionButton variant="text" onClick={() => setAction('start')}>
            Продолжить без участия
          </ActionButton>
        </RoomConfirmation>
      )}
      {action === 'start' && (
        <RoomConfirmation
          title="Начать жеребьёвку?"
          lead={`Участников: ${room.stats.participants}. Заполнили пожелания: ${room.stats.wishlists_filled}. Это не мешает начать игру.`}
          note="После запуска добавлять и удалять участников нельзя."
          action="Начать жеребьёвку"
          onClose={() => setAction(undefined)}
          onConfirm={() => {
            if (!room.capabilities.start_draw) {
              return;
            }
            sessionStorage.setItem(participationKey, String(participates));
            changeStatus('active');
            show(participates ? 'draw' : 'waiting');
          }}
        />
      )}
      {(action === 'complete' || action === 'cancel') && (
        <RoomConfirmation
          title={action === 'complete' ? 'Завершить игру?' : 'Отменить игру?'}
          lead={
            action === 'complete'
              ? 'Комната перейдёт в историю.'
              : 'Жеребьёвка в этой комнате не состоится.'
          }
          action={action === 'complete' ? 'Завершить игру' : 'Отменить игру'}
          onClose={() => setAction(undefined)}
          onConfirm={() => {
            changeStatus(action === 'complete' ? 'completed' : 'cancelled');
            show('waiting');
          }}
        />
      )}
      {(action === 'rotate' || action === 'revoke') && (
        <RoomConfirmation
          title={
            action === 'revoke'
              ? 'Отозвать приглашение?'
              : invitation
                ? 'Обновить приглашение?'
                : 'Создать приглашение?'
          }
          lead={
            invitation
              ? 'Прежняя ссылка и код перестанут действовать.'
              : 'Можно будет снова приглашать участников.'
          }
          note="Участники, которые уже вступили, останутся в комнате."
          action={
            action === 'revoke'
              ? 'Отозвать приглашение'
              : invitation
                ? 'Обновить код'
                : 'Создать приглашение'
          }
          onClose={() => setAction(undefined)}
          onConfirm={() => {
            if (action === 'revoke') {
              revokeDemoInvitation(room.id);
              setInvitation(null);
            } else {
              setInvitation(rotateDemoInvitation(room.id));
            }
            setAction(undefined);
          }}
        />
      )}
      {leaving && (
        <RoomConfirmation
          title={needsTransfer ? 'Передай управление' : 'Покинуть комнату?'}
          lead={
            needsTransfer
              ? 'Ты единственный администратор этой комнаты.'
              : 'Ты больше не будешь участвовать в этой игре.'
          }
          note={
            needsTransfer
              ? 'Чтобы выйти, сначала назначь другого администратора.'
              : 'До жеребьёвки можно вернуться по действующему приглашению.'
          }
          action={needsTransfer ? 'К участникам' : 'Покинуть комнату'}
          onClose={() => setLeaving(false)}
          onConfirm={() => {
            if (!needsTransfer) {
              leave();
              return;
            }
            setLeaving(false);
            show('members');
          }}
        />
      )}
      {room.capabilities.edit_wishlist && editor && view === 'wishes' && (
        <GiftEditor
          item={editor.item}
          onSave={saveGift}
          onClose={() => setEditor(null)}
          onDelete={() => {
            const item = editor.item;
            if (!item) {
              return;
            }
            releasePhotos(item.media);
            setItems(items.filter(({ id }) => id !== item.id));
          }}
        />
      )}
      {message && <output className="selected-room-demo">{message}</output>}
    </>
  );
}

const root = document.getElementById('room-preview');
if (root) {
  createRoot(root).render(<RoomDemo />);
}
