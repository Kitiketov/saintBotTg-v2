import type { InvitationPreview } from '../../../../../entities/room';
import type { User } from '../../../../../entities/user';
import type { StepProps } from '../../../model/types';

export type JoinConfirmationProps = StepProps & {
  invitation: InvitationPreview;
  displayName: User['display_name'];
  onSubmit: () => void;
};
