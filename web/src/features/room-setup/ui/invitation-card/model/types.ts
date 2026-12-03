import type { Invitation } from '../../../../../entities/room';

export type InvitationCardProps = {
  invitation: Invitation;
  onShare?: (url: string) => Promise<void>;
  onCopy: (url: string) => Promise<void>;
  onDone: () => void;
  doneLabel?: string;
};
