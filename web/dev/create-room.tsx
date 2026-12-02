import { createRoot } from 'react-dom/client';

import { CreateRoomFlow } from '../src/pages/create-room';
import type { CreateRoomDraft } from '../src/pages/create-room';
import { createDemoRoom, getDemoInvitation, waitingRoom } from './room-data';
import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';

const draft: CreateRoomDraft = {
  name: 'Друзья_2027',
  participates: false,
  rules: { min: '500', max: '1 500', date: '2027-12-31', exchangeType: 'together' },
};

const params = new URLSearchParams(location.search);
let createdId = params.has('invite') ? waitingRoom.id : undefined;
const root = document.getElementById('create-preview');
if (root) createRoot(root).render(
  <CreateRoomFlow
    initialDraft={draft}
    initialStep={params.has('rules') ? 2 : 1}
    initialInvitation={createdId ? getDemoInvitation(createdId) ?? undefined : undefined}
    createRoom={async (request) => {
      const { id, invitation } = createDemoRoom(request);
      createdId = id;
      return invitation;
    }}
    onExit={() => location.assign(createdId ? '/rooms/' + encodeURIComponent(createdId) : '/')}
    onCopy={(code) => navigator.clipboard.writeText(code)}
    onShare={(invitation) => navigator.share
      ? navigator.share({ title: 'Тайный Санта', url: invitation.share_url })
      : navigator.clipboard.writeText(invitation.share_url)}
  />,
);
