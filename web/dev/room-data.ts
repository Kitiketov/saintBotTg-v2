import type { RoomListEntry } from '../src/entities/room';
import type { components } from '../src/shared/api';

function fixture(
  id: string,
  name: string,
  status: RoomListEntry['room']['status'],
  role: 'admin' | 'member',
  participantCount: number,
): RoomListEntry {
  return {
    room: {
      id,
      name,
      status,
      my_membership: {
        id,
        user_id: '98f1c617-9a5d-49ff-b223-27b0e03e0000',
        display_name: 'Александр',
        role,
        participates: true,
        status: 'active',
        wishlist_filled: false,
      },
      settings: {
        budget_min: 500,
        budget_max: 1500,
        currency: 'RUB',
        exchange_date: '2027-12-31',
        exchange_type: 'together',
      },
    },
    participantCount,
  };
}

export const waitingRoom = { id: '98f1c617-9a5d-49ff-b223-27b0e03e0001' };
export const demoInvitationCodeLength = 8;
export const demoJoinCode = 'A5EA7C2D';
const codeAlphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
export const demoLeftRoomsKey = 'kotanta-demo-left-rooms';
const demoRoomStatusKey = 'kotanta-demo-room-status';
type Assignment = components['schemas']['RevealedAssignment'];
type SettingsPatch = components['schemas']['UpdateRoomRequest'];
type Invitation = components['schemas']['Invitation'];
type CreateRoom = components['schemas']['CreateRoomRequest'];
const customRoomsKey = 'kotanta-demo-custom-rooms';
const joinedId = '98f1c617-9a5d-49ff-b223-27b0e03e0006';
export const demoRooms = [
  {
    ...fixture(waitingRoom.id, 'Друзья 2027', 'registration', 'admin', 8),
    invitationCode: '7F2C6B42',
  },
  {
    ...fixture('98f1c617-9a5d-49ff-b223-27b0e03e0002', 'Коллеги', 'active', 'member', 12),
    invitationCode: 'E5B2A624',
  },
  {
    ...fixture(
      '98f1c617-9a5d-49ff-b223-27b0e03e0003',
      'Семейный Новый год',
      'completed',
      'member',
      6,
    ),
    invitationCode: 'C7D4F635',
  },
];

export function getDemoMembers(
  room: RoomListEntry,
  extra = 0,
): components['schemas']['Membership'][] {
  const names = [
    'Мария',
    'Дмитрий',
    'Анна',
    'Иван',
    'Ольга',
    'Максим',
    'Елена',
    'Алина',
    'Павел',
    'Ирина',
    'Сергей',
  ];
  return [
    room.room.my_membership,
    ...names
      .slice(0, Math.max(0, (room.participantCount ?? 1) - 1 + extra))
      .map((displayName, index) => ({
        id: `98f1c617-9a5d-49ff-b223-27b0e03e01${String(index).padStart(2, '0')}`,
        user_id: `98f1c617-9a5d-49ff-b223-27b0e03e02${String(index).padStart(2, '0')}`,
        display_name: displayName,
        role: 'member' as const,
        participates: true,
        status: 'active' as const,
        wishlist_filled: index < 5,
      })),
  ];
}

export function getDemoRoomStatus(room: RoomListEntry['room']) {
  const status = new URLSearchParams(sessionStorage.getItem(demoRoomStatusKey) ?? '').get(room.id);
  return status === 'active' || status === 'completed' || status === 'cancelled'
    ? status
    : room.status;
}

export function setDemoRoomStatus(id: string, status: RoomListEntry['room']['status']) {
  const statuses = new URLSearchParams(sessionStorage.getItem(demoRoomStatusKey) ?? '');
  statuses.set(id, status);
  sessionStorage.setItem(demoRoomStatusKey, statuses.toString());
}

export function getDemoAssignment(id: string): Assignment | undefined {
  const saved = sessionStorage.getItem(`kotanta-demo-assignment-${id}`);
  return saved ? (JSON.parse(saved) as Assignment) : undefined;
}

export function setDemoAssignment(id: string, assignment: Assignment) {
  sessionStorage.setItem(`kotanta-demo-assignment-${id}`, JSON.stringify(assignment));
}

export function getDemoSettings(id: string): SettingsPatch {
  const saved = sessionStorage.getItem(`kotanta-demo-settings-${id}`);
  return saved ? (JSON.parse(saved) as SettingsPatch) : {};
}

export function setDemoSettings(id: string, patch: SettingsPatch) {
  sessionStorage.setItem(`kotanta-demo-settings-${id}`, JSON.stringify(patch));
}

function invitationFor(id: string, code: string): Invitation {
  const url = new URL('/dev/join.html', location.origin);
  url.searchParams.set('room', id);
  url.searchParams.set('code', code);
  return { code, share_url: url.href, expires_at: null };
}

export function getDemoInvitation(id: string): Invitation | null {
  const saved = sessionStorage.getItem(`kotanta-demo-invitation-${id}`);
  if (saved === '') {
    return null;
  }
  if (saved && /^[A-Z0-9]{8}$/.test(saved)) {
    return invitationFor(id, saved);
  }
  const defaultCode =
    id === joinedId ? demoJoinCode : demoRooms.find(({ room }) => room.id === id)?.invitationCode;
  return defaultCode ? invitationFor(id, defaultCode) : null;
}

function makeInvitationCode() {
  const bytes = crypto.getRandomValues(new Uint8Array(demoInvitationCodeLength));
  return Array.from(bytes, (byte) => codeAlphabet.charAt(byte % codeAlphabet.length)).join('');
}

export function rotateDemoInvitation(id: string): Invitation {
  const code = makeInvitationCode();
  sessionStorage.setItem(`kotanta-demo-invitation-${id}`, code);
  return invitationFor(id, code);
}

export function revokeDemoInvitation(id: string) {
  sessionStorage.setItem(`kotanta-demo-invitation-${id}`, '');
}

function customRooms(): RoomListEntry[] {
  const saved = sessionStorage.getItem(customRoomsKey);
  return saved ? (JSON.parse(saved) as RoomListEntry[]) : [];
}

export function listDemoRooms() {
  return [...customRooms(), ...demoRooms];
}

export function createDemoRoom(request: CreateRoom) {
  const id = crypto.randomUUID();
  const code = makeInvitationCode();
  const entry = fixture(id, request.name, 'registration', 'admin', Number(request.participates));
  entry.room.settings = request.settings;
  entry.room.my_membership.participates = request.participates;
  sessionStorage.setItem(customRoomsKey, JSON.stringify([...customRooms(), entry]));
  sessionStorage.setItem(`kotanta-demo-invitation-${id}`, code);
  return { id, invitation: invitationFor(id, code) };
}

export function joinDemoRoom(name: string, linkedId?: string) {
  const id = linkedId ?? joinedId;
  if (!linkedId && !customRooms().some(({ room }) => room.id === id)) {
    sessionStorage.setItem(
      customRoomsKey,
      JSON.stringify([...customRooms(), fixture(id, name, 'registration', 'member', 8)]),
    );
  }
  const left = new URLSearchParams(sessionStorage.getItem(demoLeftRoomsKey) ?? '');
  left.delete(id);
  sessionStorage.setItem(demoLeftRoomsKey, left.toString());
  return id;
}

export function demoCommentKey(id: string) {
  return `kotanta-demo-comment-${id}`;
}
