import type { PropsWithChildren } from 'react';

export type ConfirmationSheetProps = PropsWithChildren<{
  title: string;
  lead: string;
  note?: string;
  action: string;
  pending?: boolean;
  error?: string;
  onConfirm: () => void;
  onClose: () => void;
}>;
