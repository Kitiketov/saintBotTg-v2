import type { ReactNode } from 'react';

import type { RoomListEntry, RoomScope, RoomSummary } from '../../../../../entities/room';

export type RoomsScreenProps = {
  entries: readonly RoomListEntry[];
  initialTab?: RoomScope;
  initiallyAdding?: boolean;
  documentNavigation?: boolean;
  onOpenRoom: (room: RoomSummary) => void;
  onTabChange?: (tab: RoomScope) => void;
  onRoomVisible?: (id: string) => void;
  onLoadMore?: () => void;
  listStatus?: ReactNode;
};
