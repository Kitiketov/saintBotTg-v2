import type { RoomListEntry } from '../src/pages/rooms';
import type { components } from '../src/shared/api';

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
export const demoLeftRoomsKey = 'kotanta-demo-left-rooms';
const demoRoomStatusKey = 'kotanta-demo-room-status';
type Assignment = components['schemas']['RevealedAssignment'];
const registrationRoom = fixture(waitingRoom.id, 'Друзья 2027', 'registration', 'admin', 8);

export const demoRooms = [
  registrationRoom,
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0002', 'Коллеги', 'active', 'member', 12),
  fixture('98f1c617-9a5d-49ff-b223-27b0e03e0003', 'Семейный Новый год', 'completed', 'member', 6),
];

export function getDemoMembers(room: RoomListEntry): components['schemas']['Membership'][] {
  const names = ['Мария', 'Дмитрий', 'Анна', 'Иван', 'Ольга', 'Максим', 'Елена', 'Алина', 'Павел', 'Ирина', 'Сергей'];
  return [room.room.my_membership, ...names.slice(0, (room.participantCount ?? 1) - 1).map((displayName, index) => ({
    id: `98f1c617-9a5d-49ff-b223-27b0e03e01${String(index).padStart(2, '0')}`,
    user_id: `98f1c617-9a5d-49ff-b223-27b0e03e02${String(index).padStart(2, '0')}`,
    display_name: displayName,
    role: 'member' as const,
    participates: true,
    status: 'active' as const,
    wishlist_filled: index < 5,
  }))];
}

export function getDemoRoomStatus(room: RoomListEntry['room']) {
  const status = new URLSearchParams(sessionStorage.getItem(demoRoomStatusKey) ?? '').get(room.id);
  return status === 'active' || status === 'completed' || status === 'cancelled' ? status : room.status;
}

export function setDemoRoomStatus(id: string, status: RoomListEntry['room']['status']) {
  const statuses = new URLSearchParams(sessionStorage.getItem(demoRoomStatusKey) ?? '');
  statuses.set(id, status);
  sessionStorage.setItem(demoRoomStatusKey, statuses.toString());
}

export function getDemoAssignment(id: string): Assignment | undefined {
  const saved = sessionStorage.getItem(`kotanta-demo-assignment-${id}`);
  return saved ? JSON.parse(saved) as Assignment : undefined;
}

export function setDemoAssignment(id: string, assignment: Assignment) {
  sessionStorage.setItem(`kotanta-demo-assignment-${id}`, JSON.stringify(assignment));
}
