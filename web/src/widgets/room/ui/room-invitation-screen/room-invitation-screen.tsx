import { RoomLayout } from '../../../../entities/room';
import { InvitationCard } from '../../../../features/room-setup';
import { ActionButton, DisplayTitle, dialogTrigger } from '../../../../shared/ui';
import { RoomArt } from '../room-art/room-art';
import { threads } from '../room-settings-screen/room-settings-screen';
import roomStyles from '../room-surface.module.css';
import type { RoomInvitationScreenProps } from './model/types';
import styles from './room-invitation-screen.module.css';

export function RoomInvitationScreen({
  invitation,
  onBack,
  onCopy,
  onShare,
  onRotate,
  onRevoke,
}: RoomInvitationScreenProps) {
  return (
    <RoomLayout backLabel="Назад" onBack={onBack} upperThreadArt={threads.invite}>
      <DisplayTitle
        lines={['ПРИГЛАСИ', 'УЧАСТНИКОВ']}
        caption="Поделись кодом комнаты с друзьями"
        captionSize="regularCompact"
      />
      <RoomArt scene="invite" />
      {invitation ? (
        <InvitationCard
          key={invitation.code}
          invitation={invitation}
          onCopy={onCopy}
          onShare={onShare}
          onDone={onBack}
          doneLabel="В комнату"
        />
      ) : (
        <section className={`${roomStyles.paper} ${styles.revoked}`}>
          <h2>Приглашение отозвано</h2>
          <ActionButton onClick={onBack}>В комнату</ActionButton>
        </section>
      )}
      {onRotate && (
        <ActionButton
          variant="text"
          className={roomStyles.leave}
          onClick={dialogTrigger(onRotate)}
          aria-haspopup="dialog"
        >
          {invitation ? 'Обновить код приглашения' : 'Создать приглашение'}
        </ActionButton>
      )}
      {invitation && onRevoke && (
        <ActionButton
          variant="text"
          className={roomStyles.leave}
          onClick={dialogTrigger(onRevoke)}
          aria-haspopup="dialog"
        >
          Отозвать приглашение
        </ActionButton>
      )}
    </RoomLayout>
  );
}
