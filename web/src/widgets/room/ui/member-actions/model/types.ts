import type { Membership } from '../../../../../entities/room';

export type MemberActionsProps = {
  member: Membership;
  canRemove: boolean;
  canChangeRole: boolean;
  onClose: () => void;
  onRemove: () => void;
  onRoleChange: (role: Membership['role']) => void;
};
