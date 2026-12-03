import type { QueryClient } from '@tanstack/react-query';

import { roomKeys } from './queries';
import type { RoomCacheScope, RoomDetail } from './types';

export async function updateRoomCache(client: QueryClient, room: RoomDetail) {
  const queryKey = roomKeys.detail(room.id);
  await client.cancelQueries({ queryKey, exact: true });
  client.setQueryData(queryKey, room);
  void client.invalidateQueries({ queryKey: roomKeys.lists });
}

export async function refreshRoomCache(
  client: QueryClient,
  id: string,
  { members = false, lists = false }: RoomCacheScope = {},
) {
  await Promise.all([
    client.invalidateQueries({ queryKey: roomKeys.detail(id) }),
    ...(lists ? [client.invalidateQueries({ queryKey: roomKeys.lists })] : []),
    ...(members ? [client.invalidateQueries({ queryKey: roomKeys.members(id) })] : []),
  ]);
}
