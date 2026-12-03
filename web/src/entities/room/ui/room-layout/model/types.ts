import type { ComponentProps, PropsWithChildren } from 'react';

import { ArtScreen } from '../../../../../shared/ui';

export type RoomLayoutProps = PropsWithChildren<{
  backLabel: string;
  onBack: () => void;
  onHelp?: () => void;
  onInvite?: () => void;
  onSettings?: () => void;
  compact?: boolean;
  className?: string;
  upperThreadArt?: ComponentProps<typeof ArtScreen>['upperThreadArt'];
}>;
