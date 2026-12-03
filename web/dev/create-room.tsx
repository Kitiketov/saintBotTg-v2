import { createRoot } from 'react-dom/client';
import '../src/app/layouts/base.css';
import type { CreateRoomDraft } from '../src/features/room-setup';
import { CreateRoomFlow } from '../src/features/room-setup';
import { copyUrl, shareUrl } from '../src/shared/platform';
import '../src/shared/styles/fonts.css';
import '../src/shared/styles/tokens.css';
import { createDemoRoom, getDemoInvitation, waitingRoom } from './room-data';

const draft: CreateRoomDraft = {
  name: 'Друзья_2027',
  participates: false,
  rules: { min: '500', max: '1 500', date: '2027-12-31', exchangeType: 'together' },
};

const params = new URLSearchParams(location.search);
let createdId = params.has('invite') ? waitingRoom.id : undefined;
const root = document.getElementById('create-preview');
if (root) {
  createRoot(root).render(
    <CreateRoomFlow
      initialDraft={draft}
      initialStep={params.has('rules') ? 2 : 1}
      initialInvitation={createdId ? (getDemoInvitation(createdId) ?? undefined) : undefined}
      createRoom={async (request) => {
        const { id, invitation } = createDemoRoom(request);
        createdId = id;
        return invitation;
      }}
      onExit={() => location.assign(createdId ? '/rooms/' + encodeURIComponent(createdId) : '/')}
      onCopy={copyUrl}
      onShare={shareUrl}
    />,
  );
}
