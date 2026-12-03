import { useMutation, useQueryClient } from '@tanstack/react-query';

import { updateRoomCache } from '../../../entities/room';
import { joinRoom } from '../api/join-room';

export function useJoinRoom() {
  const client = useQueryClient();
  return useMutation({ mutationFn: joinRoom, onSuccess: (room) => updateRoomCache(client, room) });
}
