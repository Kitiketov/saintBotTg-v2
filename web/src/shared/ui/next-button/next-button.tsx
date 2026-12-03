import { ActionButton } from '../action-button';
import type { NextButtonProps } from './model/types';

export function NextButton({ pendingLabel, disabled, ...props }: NextButtonProps) {
  return (
    <ActionButton type="submit" disabled={disabled || pendingLabel !== undefined} {...props}>
      {pendingLabel ?? 'Далее\u00a0 →'}
    </ActionButton>
  );
}
