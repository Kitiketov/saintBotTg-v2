import { createRoot } from 'react-dom/client';

import { CreateRoomFlow } from '../src/pages/create-room';
import type { CreateRoomDraft } from '../src/pages/create-room';
import type { components } from '../src/shared/api';
import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';

const draft: CreateRoomDraft = {
  name: 'Друзья_2027',
  participates: false,
  rules: { min: '500', max: '1 500', date: '2027-12-31', exchangeType: 'together' },
};

function invitationFor(code: string): components['schemas']['Invitation'] {
  const url = new URL('/dev/join.html', location.origin);
  url.searchParams.set('code', code);
  return { code, share_url: url.href, expires_at: null };
}

const params = new URLSearchParams(location.search);
const root = document.getElementById('create-preview');
if (root) createRoot(root).render(
  <CreateRoomFlow
    initialDraft={draft}
    initialStep={params.has('rules') ? 2 : 1}
    initialInvitation={params.has('invite') ? invitationFor('ДРУЗЬЯ_2027') : undefined}
    createRoom={async (request) => invitationFor(request.name.toLocaleUpperCase('ru-RU'))}
    onExit={() => location.assign('/')}
    onCopy={(code) => navigator.clipboard.writeText(code)}
    onShare={(invitation) => navigator.share
      ? navigator.share({ title: 'Тайный Санта', url: invitation.share_url })
      : navigator.clipboard.writeText(invitation.share_url)}
  />,
);
