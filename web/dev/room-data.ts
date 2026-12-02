import type { RoomListEntry } from '../src/pages/rooms';

function fixture(id: string, name: string, status: RoomListEntry['room']['status'], role: 'admin' | 'member', participantCount: number): RoomListEntry {
  return {
    room: {
      id, name, status,
      my_membership: {
        id,
        user_id: '98f1c617-9a5d-49ff-b223-27b0e03e0000',
        display_name: 'Александр',
        role,
        participates: true,
        status: 'active',
        wishlist_filled: false,
      },
      settings: { budget_min: 500, budget_max: 1500, currency: 'RUB', exchange_date: '2027-12-31', exchange_type: 'together' },
    },
    participantCount,
  };
}

export const waitingRoom = { id: '98f1c617-9a5d-49ff-b223-27b0e03e0001' };

export const demoRooms = [
  fixture(waitingRoom.id, 'Друзья 2027', 'registration', 'admin', 8),
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0002', 'Коллеги', 'active', 'member', 12),
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0003', 'Семейный Новый год', 'completed', 'member', 6),
];
