import type { RoomSummary } from './types';

export type RoomListEntry = {
  room: RoomSummary;
  participantCount?: number;
  invitationCode?: string;
};
