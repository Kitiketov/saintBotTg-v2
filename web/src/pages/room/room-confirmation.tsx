import { useLayoutEffect, useRef } from 'react';
import type { PropsWithChildren } from 'react';

import { ActionButton, BottomSheet } from '../../shared/ui';
import styles from './room-confirmation.module.css';

export function RoomConfirmation({ title, lead, note, action, onConfirm, onClose, children }: PropsWithChildren<{
  title: string;
  lead: string;
  note?: string;
  action: string;
  onConfirm: () => void;
  onClose: () => void;
}>) {
  const dialog = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useLayoutEffect(() => {
    const sheet = dialog.current;
    if (sheet && !sheet.open) sheet.showModal();
    heading.current?.focus();
    if (sheet) sheet.scrollTop = 0;
  }, [title]);

  return (
    <BottomSheet title={title} titleRef={heading} titleClassName={styles.title} dialogRef={dialog} onClose={onClose}>
      <p className={styles.lead}>{lead}</p>
      {note && <p className={styles.note}>{note}</p>}
      <ActionButton onClick={onConfirm}>{action}</ActionButton>
      {children}
      <ActionButton variant="text" className={styles.cancel} onClick={() => dialog.current?.close()}>Отмена</ActionButton>
    </BottomSheet>
  );
}
