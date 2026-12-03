import type { ReactNode } from 'react';
import type { RulesDraft } from '../../../model/types';
import type { RoomSettings } from '../../../../../entities/room';

export type RulesFormProps = {
  draft: RulesDraft;
  onChange: (draft: RulesDraft) => void;
  onNext: (settings: RoomSettings) => void;
  error: string;
  onError: (message: string) => void;
  canFixError?: boolean;
  pending: boolean;
  heading?: ReactNode;
  submitLabel?: string;
  currency?: RoomSettings['currency'];
};
