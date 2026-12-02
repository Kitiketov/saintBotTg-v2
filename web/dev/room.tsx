import { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';

import type { components } from '../src/shared/api';
import { GiftEditor, MembersScreen, RoomConfirmation, WaitingRoomScreen, WishlistScreen } from '../src/pages/room';
import { demoLeftRoomsKey, demoMembers, demoRooms, waitingRoom } from './room-data';

import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';
import './rooms.css';

const params = new URLSearchParams(location.search);
const entry = demoRooms.find(({ room }) => room.id === (params.get('id') ?? waitingRoom.id));
const leftRooms = new URLSearchParams(sessionStorage.getItem(demoLeftRoomsKey) ?? '');
const defaultComment = 'Люблю читать фантастику и играть с друзьями. Лучше без сладостей.';
type Gift = components['schemas']['WishlistItem'];
type GiftRequest = components['schemas']['WishlistItemRequest'];
type RoomView = 'waiting' | 'wishes' | 'members';
const initialItems: Gift[] = [
  { id: '98f1c617-9a5d-49ff-b223-27b0e03e0004', title: 'Книга', comment: 'Фантастика или подарочное издание', url: null, position: 0, media: [] },
  { id: '98f1c617-9a5d-49ff-b223-27b0e03e0005', title: 'Настольная игра', comment: 'Для компании друзей', url: null, position: 1, media: [] },
];

function RoomDemo() {
  const initiallyAdding = params.has('gift') && !params.has('locked');
  const [view, setView] = useState<RoomView>(() => {
    if (initiallyAdding || (params.has('wishes') && !params.has('locked'))) return 'wishes';
    return params.has('members') ? 'members' : 'waiting';
  });
  const [comment, setComment] = useState(defaultComment);
  const [draft, setDraft] = useState(defaultComment);
  const [message, setMessage] = useState('');
  const [items, setItems] = useState(initialItems);
  const [editor, setEditor] = useState<{ item?: Gift } | null>(initiallyAdding ? {} : null);
  const [members, setMembers] = useState(demoMembers);
  const [leaving, setLeaving] = useState(false);
  const photoUrls = useRef(new Set<string>());

  useEffect(() => {
    const urls = photoUrls.current;
    return () => {
      for (const url of urls) URL.revokeObjectURL(url);
      urls.clear();
    };
  }, []);

  if (!entry || leftRooms.has(entry.room.id) || entry.room.status !== 'registration') {
    return <p>Это состояние комнаты появится в следующем демо. <a href="/rooms">Мои комнаты</a></p>;
  }

  const editable = !params.has('locked');
  const canManage = editable && entry.room.my_membership.role === 'admin';
  const roomMembers = members.map((member) => member.id === entry.room.my_membership.id
    ? { ...member, wishlist_filled: Boolean(comment.trim() || items.length) }
    : member);
  const participants = roomMembers.filter((member) => member.participates);
  const needsTransfer = canManage && roomMembers.length > 1
    && !roomMembers.some((member) => member.id !== entry.room.my_membership.id && member.role === 'admin');
  const room: components['schemas']['RoomDetail'] = {
    ...entry.room,
    stats: { participants: participants.length, wishlists_filled: participants.filter((member) => member.wishlist_filled).length, gifts_ready: 0 },
    assignment: null,
    capabilities: {
      start_draw: false, edit_settings: false, manage_members: canManage,
      manage_admins: canManage, edit_wishlist: editable, reveal_recipient: false,
      mark_gift_ready: false, leave_room: editable && !needsTransfer, rotate_invitation: false,
      complete_room: false, send_reminder: false, cancel_room: false,
      set_participation: false, revoke_invitation: false,
    },
  };

  function leave() {
    if (!room.capabilities.leave_room) return;
    leftRooms.set(room.id, '');
    sessionStorage.setItem(demoLeftRoomsKey, leftRooms.toString());
    location.assign('/rooms');
  }

  function show(next: RoomView) {
    setMessage('');
    setView(next);
    window.scrollTo(0, 0);
  }

  function releasePhotos(photos: Gift['media'], retainedIds: string[] = []) {
    for (const photo of photos) {
      if (!retainedIds.includes(photo.id) && photoUrls.current.delete(photo.url)) URL.revokeObjectURL(photo.url);
    }
  }

  function saveGift({ title, comment, url, media_ids: ids = [] }: GiftRequest, files: ReadonlyMap<string, File>) {
    const previous = editor?.item;
    const media = ids.flatMap((id) => {
      const file = files.get(id);
      if (!file) return previous?.media.filter((photo) => photo.id === id) ?? [];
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
    if (previous) releasePhotos(previous.media, ids);
    setItems(previous ? items.map((item) => item.id === previous.id ? gift : item) : [...items, gift]);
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
          onBack={() => show('waiting')}
          onRemove={(id) => setMembers((current) => current.filter((member) => member.id !== id))}
          onRoleChange={(id, role) => setMembers((current) => current.map((member) => member.id === id ? { ...member, role } : member))}
        />
      ) : (
        <WaitingRoomScreen
          room={room}
          onBack={() => location.assign('/rooms')}
          initiallyShowingRules={params.has('rules')}
          onWishes={() => {
            setDraft(comment);
            show('wishes');
          }}
          onMembers={() => show('members')}
          onLeave={editable ? () => setLeaving(true) : undefined}
        />
      )}
      {leaving && (
        <RoomConfirmation
          title={needsTransfer ? 'Передай управление' : 'Покинуть комнату?'}
          lead={needsTransfer ? 'Ты единственный администратор этой комнаты.' : 'Ты больше не будешь участвовать в этой игре.'}
          note={needsTransfer
            ? 'Чтобы выйти, сначала назначь другого администратора.'
            : 'До жеребьёвки можно вернуться по действующему приглашению.'}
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
            if (!item) return;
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
if (root) createRoot(root).render(<RoomDemo />);
