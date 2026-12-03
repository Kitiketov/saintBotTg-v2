import { useLayoutEffect, useRef } from 'react';

import { ActionButton } from '../action-button';
import { BottomSheet } from '../bottom-sheet';
import type { ConfirmationSheetProps } from './model/types';
import styles from './confirmation-sheet.module.css';

export function ConfirmationSheet({
  title,
  lead,
  note,
  action,
  pending,
  error,
  onConfirm,
  onClose,
  children,
}: ConfirmationSheetProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useLayoutEffect(() => {
    const sheet = dialog.current;
    if (sheet && !sheet.open) {
      sheet.showModal();
    }
    heading.current?.focus();
    if (sheet) {
      sheet.scrollTop = 0;
    }
  }, [title]);

  return (
    <BottomSheet
      title={title}
      titleRef={heading}
      titleClassName={styles.title}
      dialogRef={dialog}
      onClose={onClose}
      locked={pending}
    >
      <p className={styles.lead}>{lead}</p>
      {note && <p className={styles.note}>{note}</p>}
      {error && <p role="alert">{error}</p>}
      <ActionButton onClick={onConfirm} disabled={pending}>
        {pending ? 'Подожди…' : action}
      </ActionButton>
      {children}
      <ActionButton
        variant="text"
        className={styles.cancel}
        disabled={pending}
        onClick={() => dialog.current?.close()}
      >
        Отмена
      </ActionButton>
    </BottomSheet>
  );
}
