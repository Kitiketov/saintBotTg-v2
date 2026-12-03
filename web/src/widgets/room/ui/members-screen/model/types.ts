import type { Membership, RoomDetail } from '../../../../../entities/room';

export type MembersScreenProps = {
  room: Pick<RoomDetail, 'name' | 'my_membership' | 'stats' | 'capabilities'>;
  members: Membership[];
  telegramUsernames?: Readonly<Record<string, string>>;
  onBack: () => void;
  onRemove: (memberId: Membership['id']) => void;
  onRoleChange: (memberId: Membership['id'], role: Membership['role']) => void;
};
