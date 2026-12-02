import { useId } from 'react';
import type { PropsWithChildren, Ref } from 'react';

import styles from './bottom-sheet.module.css';

export function BottomSheet({ title, titleRef, dialogRef, onClose, children }: PropsWithChildren<{
  title: string;
  titleRef: Ref<HTMLHeadingElement>;
  dialogRef: Ref<HTMLDialogElement>;
  onClose?: () => void;
}>) {
  const titleId = useId();
  return (
    <dialog
      className={styles.sheet}
      ref={dialogRef}
      aria-labelledby={titleId}
      onClose={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget && event.clientY < event.currentTarget.getBoundingClientRect().top) {
          event.currentTarget.close();
        }
      }}
    >
      <div className={styles.content}>
        <div className={styles.handle} aria-hidden="true"><span /></div>
        <h2 className={styles.title} id={titleId} tabIndex={-1} ref={titleRef}>{title}</h2>
        {children}
      </div>
    </dialog>
  );
}
