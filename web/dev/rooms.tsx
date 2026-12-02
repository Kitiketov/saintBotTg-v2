import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';

import { RoomsScreen } from '../src/pages/rooms';
import type { RoomListEntry } from '../src/pages/rooms';

import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';
import './rooms.css';

function fixture(id: string, name: string, status: RoomListEntry['room']['status'], role: 'admin' | 'member', participantCount: number): RoomListEntry {
  return {
    room: {
      id, name, status,
      my_membership: {
        id,
        user_id: '98f1c617-9a5d-49ff-b223-27b0e03e0000',
        display_name: 'Александр',
        role,
        participates: true,
        status: 'active',
        wishlist_filled: false,
      },
      settings: { budget_min: null, budget_max: null, currency: 'RUB', exchange_date: null, exchange_type: 'together' },
    },
    participantCount,
  };
}

const params = new URLSearchParams(location.search);
const entries = params.has('empty') ? [] : [
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0001', 'Друзья 2027', 'registration', 'admin', 8),
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0002', 'Коллеги', 'active', 'member', 12),
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0003', 'Семейный Новый год', 'completed', 'member', 6),
];

function RoomsDemo() {
  const [selected, setSelected] = useState('');
  return (
    <>
      <RoomsScreen
        entries={entries}
        initialTab={params.has('history') ? 'history' : 'active'}
        initiallyAdding={params.has('add')}
        onOpenRoom={(room) => setSelected(room.name)}
      />
      {selected && <output className="selected-room-demo">Выбрана комната «{selected}»</output>}
    </>
  );
}

const root = document.getElementById('rooms-preview');
if (root) createRoot(root).render(<BrowserRouter><RoomsDemo /></BrowserRouter>);
