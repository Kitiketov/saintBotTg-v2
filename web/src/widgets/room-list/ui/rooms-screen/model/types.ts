import type { ReactNode } from 'react';
import type { RoomListEntry,RoomSummary } from '../../../../../entities/room';

export type RoomsTab = 'active' | 'history';

export type RoomsScreenProps = {
  entries: readonly RoomListEntry[];
  initialTab?: RoomsTab;
  initiallyAdding?: boolean;
  documentNavigation?: boolean;
  onOpenRoom: (room: RoomSummary) => void;
  onTabChange?: (tab: RoomsTab) => void;
  onRoomVisible?: (id: string) => void;
  onLoadMore?: () => void;
  listStatus?: ReactNode;
};
