import type { QueryClient } from '@tanstack/react-query';

import { roomKeys } from './queries';
import type { RoomDetail } from './types';

export function updateRoomCache(client: QueryClient, room: RoomDetail) {
  client.setQueryData(roomKeys.detail(room.id), room);
  void client.invalidateQueries({ queryKey: roomKeys.lists });
}

export async function refreshRoomCache(client: QueryClient, id: string, members = false) {
  await Promise.all([
    client.invalidateQueries({ queryKey: roomKeys.detail(id) }),
    ...(members ? [client.invalidateQueries({ queryKey: roomKeys.members(id) })] : []),
  ]);
}
