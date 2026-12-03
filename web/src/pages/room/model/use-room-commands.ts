import { useState } from 'react';

import { useRoomManagement } from '../../../features/room-management';
import { useRoomActions } from '../../../features/room-play';
import type { RoomCommandOptions, RoomAction } from './types';

export function useRoomCommands({ id, revealed, show, navigate, task }: RoomCommandOptions) {
  const [action, setAction] = useState<RoomAction>();
  const game = useRoomActions(id);
  const management = useRoomManagement(id);
  const { run, setError, busy } = task;
  function reveal() {
    if (revealed) {
      show('recipient');
      return;
    }
    run(async () => {
      await game.reveal();
      show('recipient');
    }, 'Не удалось открыть конверт.');
  }

  const ask = (next: RoomAction) => {
    if (busy.current) {
      return;
    }
    setError('');
    setAction(next);
  };

  const operations: Record<RoomAction, () => Promise<void>> = {
    start: async () => {
      const next = await game.start();
      show(next.capabilities.reveal_recipient ? 'draw' : 'main');
    },
    complete: async () => {
      await game.complete();
      show('main');
    },
    cancel: async () => {
      await management.cancel();
      show('main');
    },
    rotate: management.rotate,
    revoke: management.revoke,
    leave: async () => {
      await management.leave();
      void navigate('/rooms', { replace: true });
    },
    transfer: async () => show('members'),
    participation: () => game.setParticipation(true),
  };

  function confirm() {
    if (!action) {
      return;
    }
    run(async () => {
      await operations[action]();
      setAction(action === 'participation' ? 'start' : undefined);
    });
  }
  function close() {
    setError('');
    setAction(undefined);
  }
  return {
    action,
    ask,
    reveal,
    confirm,
    close,
    dismiss: () => setAction(undefined),
    game,
    management,
  };
}
