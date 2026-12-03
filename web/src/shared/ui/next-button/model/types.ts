import type { ButtonHTMLAttributes } from 'react';

export type NextButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children' | 'type'> & {
  pendingLabel?: string;
};
