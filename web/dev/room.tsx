import { useState } from 'react';
import { createRoot } from 'react-dom/client';

import type { components } from '../src/shared/api';
import { WaitingRoomScreen, WishlistScreen } from '../src/pages/room';
import { demoRooms, waitingRoom } from './room-data';

import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';
import './rooms.css';

const params = new URLSearchParams(location.search);
const entry = demoRooms.find(({ room }) => room.id === (params.get('id') ?? waitingRoom.id));
const defaultComment = 'Люблю читать фантастику и играть с друзьями. Лучше без сладостей.';
const items: components['schemas']['Wishlist']['items'] = [
  { id: '98f1c617-9a5d-49ff-b223-27b0e03e0004', title: 'Книга', comment: 'Фантастика или подарочное издание', url: null, position: 0, media: [] },
  { id: '98f1c617-9a5d-49ff-b223-27b0e03e0005', title: 'Настольная игра', comment: 'Для компании друзей', url: null, position: 1, media: [] },
];

function RoomDemo() {
  const [view, setView] = useState(params.has('wishes') && !params.has('locked') ? 'wishes' : 'waiting');
  const [comment, setComment] = useState(defaultComment);
  const [draft, setDraft] = useState(defaultComment);
  const [message, setMessage] = useState('');

  if (!entry || entry.room.status !== 'registration') {
    return <p>Это состояние комнаты появится в следующем демо. <a href="/rooms">Мои комнаты</a></p>;
  }

  const editable = !params.has('locked');
  const room: components['schemas']['RoomDetail'] = {
    ...entry.room,
    stats: { participants: entry.participantCount ?? 0, wishlists_filled: 4, gifts_ready: 0 },
    assignment: null,
    capabilities: {
      start_draw: false, edit_settings: false, manage_members: false,
      manage_admins: false, edit_wishlist: editable, reveal_recipient: false,
      mark_gift_ready: false, leave_room: editable, rotate_invitation: false,
      complete_room: false, send_reminder: false, cancel_room: false,
      set_participation: false, revoke_invitation: false,
    },
  };

  function show(next: 'waiting' | 'wishes') {
    setMessage('');
    setView(next);
    window.scrollTo(0, 0);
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
          onAdd={() => setMessage('Редактор подарков будет следующим шагом.')}
          onEdit={() => setMessage('Редактор подарков будет следующим шагом.')}
        />
      ) : (
        <WaitingRoomScreen
          room={room}
          onBack={() => location.assign('/rooms')}
          onRules={() => setMessage('Правила игры будут доступны отдельной панелью.')}
          onWishes={() => {
            setDraft(comment);
            show('wishes');
          }}
          onMembers={() => setMessage('Экран участников появится отдельно.')}
          onLeave={() => setMessage('Подтверждение выхода появится отдельно.')}
        />
      )}
      {message && <output className="selected-room-demo">{message}</output>}
    </>
  );
}

const root = document.getElementById('room-preview');
if (root) createRoot(root).render(<RoomDemo />);
