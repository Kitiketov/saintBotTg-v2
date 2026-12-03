import { useLayoutEffect, useRef, useState } from 'react';

import { ActionButton, BottomSheet } from '../../../../shared/ui';
import styles from './member-actions.module.css';
import type { MemberActionsProps } from './model/types';

export function MemberActions({
  member,
  canRemove,
  canChangeRole,
  onClose,
  onRemove,
  onRoleChange,
}: MemberActionsProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const [confirming, setConfirming] = useState(false);
  const removing = confirming && canRemove;
  const admin = member.role === 'admin';

  useLayoutEffect(() => {
    const sheet = dialog.current;
    if (sheet && !sheet.open) {
      sheet.showModal();
    }
    heading.current?.focus();
    if (sheet) {
      sheet.scrollTop = 0;
    }
  }, [removing]);

  return (
    <BottomSheet
      title={removing ? 'Удалить участника?' : member.display_name}
      titleRef={heading}
      dialogRef={dialog}
      onClose={onClose}
      titleClassName={styles.actionTitle}
    >
      {removing ? (
        <>
          <p className={styles.actionLead}>
            {member.display_name} больше не будет участвовать в этой комнате.
          </p>
          <p className={styles.actionNote}>
            Доступ к комнате закроется. Повторно вступить по приглашению будет нельзя.
          </p>
          <ActionButton
            onClick={() => {
              dialog.current?.close();
              onRemove();
            }}
          >
            Удалить участника
          </ActionButton>
        </>
      ) : (
        <>
          <p className={styles.actionLead}>
            {admin ? 'Администратор' : 'Участник'} · пожелания{' '}
            {member.wishlist_filled ? 'заполнены' : 'не заполнены'}
          </p>
          {canChangeRole && (
            <>
              <p className={styles.actionNote}>
                {admin
                  ? 'После снятия прав участие, пожелания и назначение сохранятся.'
                  : 'Администратор сможет управлять комнатой и участниками. Тайные назначения остальных ему не видны.'}
              </p>
              <ActionButton
                className={styles.roleAction}
                onClick={() => {
                  dialog.current?.close();
                  onRoleChange(admin ? 'member' : 'admin');
                }}
              >
                {admin ? 'Снять права администратора' : 'Назначить администратором'}
              </ActionButton>
            </>
          )}
          {canRemove && (
            <ActionButton variant="dangerOutline" onClick={() => setConfirming(true)}>
              Удалить участника
            </ActionButton>
          )}
        </>
      )}
      <ActionButton
        variant="text"
        className={styles.cancel}
        data-tall={!removing}
        onClick={() => dialog.current?.close()}
      >
        Отмена
      </ActionButton>
    </BottomSheet>
  );
}
