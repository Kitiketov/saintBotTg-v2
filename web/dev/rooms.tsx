import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';

import { RoomsScreen } from '../src/pages/rooms';
import { demoLeftRoomsKey, demoRooms } from './room-data';

import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';
import './rooms.css';

const params = new URLSearchParams(location.search);
const leftRooms = new URLSearchParams(sessionStorage.getItem(demoLeftRoomsKey) ?? '');
const entries = params.has('empty') ? [] : demoRooms.filter(({ room }) => !leftRooms.has(room.id));

function RoomsDemo() {
  const [selected, setSelected] = useState('');
  return (
    <>
      <RoomsScreen
        entries={entries}
        initialTab={params.has('history') ? 'history' : 'active'}
        initiallyAdding={params.has('add')}
        onOpenRoom={(room) => {
          if (room.status === 'registration') location.assign('/rooms/' + encodeURIComponent(room.id));
          else setSelected(room.name);
        }}
      />
      {selected && <output className="selected-room-demo">Выбрана комната «{selected}»</output>}
    </>
  );
}

const root = document.getElementById('rooms-preview');
if (root) createRoot(root).render(<BrowserRouter><RoomsDemo /></BrowserRouter>);
