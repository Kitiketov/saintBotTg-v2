import type { RoomListEntry } from '../../../model/room-list-entry';
import type { RoomSummary } from '../../../model/types';

export type RoomRowProps = {
  entry: RoomListEntry;
  onOpenRoom: (room: RoomSummary) => void;
  onRoomVisible?: (id: string) => void;
};
