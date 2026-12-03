import { useNavigate } from 'react-router';

import { CreateRoomFlow, useCreateRoom } from '../../../../features/room-setup';
import { copyUrl, shareUrl } from '../../../../shared/platform';

export function CreateRoute() {
  const navigate = useNavigate();
  const { createRoom, getRoomId } = useCreateRoom();
  const back = () => {
    const id = getRoomId();
    void navigate(id ? '/rooms/' + id : '/');
  };

  return (
    <CreateRoomFlow
      initialDraft={{
        name: '',
        participates: true,
        rules: { min: '', max: '', date: '', exchangeType: 'together' },
      }}
      createRoom={async (body) => {
        const invitation = await createRoom(body);
        if (!invitation) {
          back();
        }
        return invitation;
      }}
      onExit={back}
      onCopy={copyUrl}
      onShare={shareUrl}
    />
  );
}
