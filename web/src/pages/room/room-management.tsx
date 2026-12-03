import { useState } from 'react';

import { InvitationCard, RulesForm } from '../../features/room-setup';
import type { RulesDraft } from '../../features/room-setup';
import type { components } from '../../shared/api';
import inviteThread from '../../shared/assets/season/invitation-thread.svg';
import settingsThread from '../../shared/assets/season/rules-thread.svg';
import { MAX_ROOM_NAME_LENGTH } from '../../shared/lib/room-format';
import { ActionButton, DisplayTitle, Field, dialogTrigger } from '../../shared/ui';
import { RoomArt } from './room-art';
import { RoomLayout } from './screen-layout';
import styles from './room-management.module.css';
import roomStyles from './room.module.css';

type Room = components['schemas']['RoomDetail'];
type Invitation = components['schemas']['Invitation'];

const threads = {
  invite: { src: inviteThread, width: 459.601, leftPercent: -2.61 },
  settings: { src: settingsThread, width: 461.521, leftPercent: -3.06 },
};
const budgetFormat = new Intl.NumberFormat('ru-RU', { useGrouping: true, maximumFractionDigits: 20 });

function budgetInput(value: number | null) {
  return value == null ? '' : budgetFormat.format(value);
}

export function RoomSettingsScreen({ room, onBack, onSave, onCancel, pending = false }: {
  room: Room;
  onBack: () => void;
  onSave: (request: components['schemas']['UpdateRoomRequest']) => void;
  onCancel?: () => void;
  pending?: boolean;
}) {
  const [name, setName] = useState(room.name);
  const [error, setError] = useState('');
  const [draft, setDraft] = useState<RulesDraft>(() => ({
    min: budgetInput(room.settings.budget_min),
    max: budgetInput(room.settings.budget_max),
    date: room.settings.exchange_date ?? '',
    exchangeType: room.settings.exchange_type,
  }));

  return (
    <RoomLayout className={styles.settingsFlow} backLabel={room.name} onBack={onBack} upperThreadArt={threads.settings}>
      <DisplayTitle lines={['НАСТРОЙКИ', 'КОМНАТЫ']} caption="Измени параметры до жеребьёвки" captionSize="small" />
      <RoomArt scene="settings" />
      <RulesForm draft={draft} onChange={setDraft} error={error} onError={setError}
        currency={room.settings.currency} pending={pending} submitLabel={pending ? 'Подожди…' : 'Сохранить'}
        onNext={(settings) => {
          const nextName = name.trim();
          if (nextName === room.name) onSave({ settings });
          else onSave({ name: nextName, settings });
        }}
        heading={(
          <label className={styles.name}>
            Название комнаты
            <Field disabled={pending} value={name} onChange={(event) => setName(event.target.value)} required maxLength={MAX_ROOM_NAME_LENGTH} pattern={'.*\\S.*'} />
          </label>
        )}
      />
      {onCancel && <ActionButton variant="text" className={roomStyles.leave} onClick={dialogTrigger(onCancel)} aria-haspopup="dialog" disabled={pending}>Отменить игру</ActionButton>}
    </RoomLayout>
  );
}

export function RoomInvitationScreen({ invitation, onBack, onCopy, onShare, onRotate, onRevoke }: {
  invitation: Invitation | null;
  onBack: () => void;
  onCopy: (url: string) => Promise<void>;
  onShare?: (url: string) => Promise<void>;
  onRotate?: () => void;
  onRevoke?: () => void;
}) {
  return (
    <RoomLayout backLabel="Назад" onBack={onBack} upperThreadArt={threads.invite}>
        <DisplayTitle lines={['ПРИГЛАСИ', 'УЧАСТНИКОВ']} caption="Поделись кодом комнаты с друзьями" captionSize="regularCompact" />
        <RoomArt scene="invite" />
        {invitation ? (
          <InvitationCard key={invitation.code} invitation={invitation} onCopy={onCopy} onShare={onShare} onDone={onBack}
            doneLabel="В комнату" hasSeparator={false} />
        ) : (
          <section className={`${roomStyles.paper} ${styles.revoked}`}>
            <h2>Приглашение отозвано</h2>
            <ActionButton onClick={onBack}>В комнату</ActionButton>
          </section>
        )}
        {onRotate && <ActionButton variant="text" className={roomStyles.leave} onClick={dialogTrigger(onRotate)} aria-haspopup="dialog">
          {invitation ? 'Обновить код приглашения' : 'Создать приглашение'}
        </ActionButton>}
        {invitation && onRevoke && <ActionButton variant="text" className={roomStyles.leave} onClick={dialogTrigger(onRevoke)} aria-haspopup="dialog">Отозвать приглашение</ActionButton>}
    </RoomLayout>
  );
}
