import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';

import { RoomsScreen } from '../src/pages/rooms';
import { demoLeftRoomsKey, getDemoInvitation, getDemoRoomStatus, getDemoSettings, listDemoRooms } from './room-data';

import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';
import './rooms.css';

const params = new URLSearchParams(location.search);
const leftRooms = new URLSearchParams(sessionStorage.getItem(demoLeftRoomsKey) ?? '');
const entries = params.has('empty') ? [] : listDemoRooms().filter(({ room }) => !leftRooms.has(room.id))
  .map(({ room, ...entry }) => ({
    ...entry,
    room: { ...room, ...getDemoSettings(room.id), status: getDemoRoomStatus(room) },
    invitationCode: getDemoInvitation(room.id)?.code,
  }));

function RoomsDemo() {
  return (
    <RoomsScreen entries={entries} initialTab={params.has('history') ? 'history' : 'active'}
      initiallyAdding={params.has('add')} documentNavigation
      onOpenRoom={(room) => location.assign('/rooms/' + encodeURIComponent(room.id))}
    />
  );
}

const root = document.getElementById('rooms-preview');
if (root) createRoot(root).render(<BrowserRouter><RoomsDemo /></BrowserRouter>);
