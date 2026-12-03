import type { PointerEvent } from 'react';
import { useId, useRef, useState } from 'react';

import styles from './bottom-sheet.module.css';
import type { BottomSheetProps } from './model/types';

const swipeThreshold = 56;

const tapSlop = 8;

export function BottomSheet({
  title,
  titleRef,
  titleClassName,
  dialogRef,
  onClose,
  className,
  locked,
  children,
}: BottomSheetProps) {
  const titleId = useId();
  const drag = useRef<{ id: number; x: number; y: number; moved: boolean } | null>(null);
  const suppressClick = useRef(false);
  const [offset, setOffset] = useState(0);

  function startDrag(event: PointerEvent<HTMLButtonElement>) {
    if (!event.isPrimary || event.button !== 0) {
      return;
    }
    suppressClick.current = false;
    drag.current = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: false };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function moveDrag(event: PointerEvent<HTMLButtonElement>) {
    const start = drag.current;
    if (start?.id !== event.pointerId) {
      return;
    }
    const dx = Math.abs(event.clientX - start.x);
    const dy = event.clientY - start.y;
    if (Math.max(dx, Math.abs(dy)) > tapSlop) {
      start.moved = true;
    }
    setOffset(dy > dx && dy > tapSlop ? dy : 0);
  }

  function finishDrag(event: PointerEvent<HTMLButtonElement>) {
    const start = drag.current;
    if (start?.id !== event.pointerId) {
      return;
    }
    const dx = Math.abs(event.clientX - start.x);
    const dy = event.clientY - start.y;
    drag.current = null;
    suppressClick.current = start.moved || Math.max(dx, Math.abs(dy)) > tapSlop;
    setOffset(0);
    if (!locked && event.type === 'pointerup' && dy >= swipeThreshold && dy > dx) {
      dialogRef.current?.close();
    }
  }

  return (
    <dialog
      className={className ? `${styles.sheet} ${className}` : styles.sheet}
      ref={dialogRef}
      aria-labelledby={titleId}
      onClose={onClose}
      onCancel={(event) => {
        if (locked) {
          event.preventDefault();
        }
      }}
      style={offset > 0 ? { translate: `0 ${offset}px` } : undefined}
      onClick={(event) => {
        if (
          !locked &&
          event.target === event.currentTarget &&
          event.clientY < event.currentTarget.getBoundingClientRect().top
        ) {
          event.currentTarget.close();
        }
      }}
    >
      <div className={styles.content}>
        <button
          type="button"
          className={styles.handle}
          aria-label="Свернуть панель"
          disabled={locked}
          onPointerDown={startDrag}
          onPointerMove={moveDrag}
          onPointerUp={finishDrag}
          onPointerCancel={finishDrag}
          onLostPointerCapture={finishDrag}
          onClick={(event) => {
            if (event.detail === 0 || !suppressClick.current) {
              dialogRef.current?.close();
            }
          }}
        >
          <span aria-hidden="true" />
        </button>
        <h2
          className={titleClassName ? `${styles.title} ${titleClassName}` : styles.title}
          id={titleId}
          tabIndex={-1}
          ref={titleRef}
        >
          {title}
        </h2>
        {children}
      </div>
    </dialog>
  );
}
