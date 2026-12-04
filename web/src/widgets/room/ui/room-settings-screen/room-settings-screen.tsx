import { useState } from 'react';

import { isRoomNameValid, MAX_ROOM_NAME_LENGTH, RoomLayout } from '../../../../entities/room';
import type { RulesDraft } from '../../../../features/room-setup';
import { RulesForm } from '../../../../features/room-setup';
import inviteThread from '../../../../shared/assets/season/invitation-thread.svg';
import settingsThread from '../../../../shared/assets/season/rules-thread.svg';
import { ActionButton, DisplayTitle, Field, dialogTrigger } from '../../../../shared/ui';
import { RoomArt } from '../room-art/room-art';
import roomStyles from '../room-surface.module.css';
import type { RoomSettingsScreenProps } from './model/types';
import styles from './room-settings-screen.module.css';

export const threads = {
  invite: { src: inviteThread, width: 459.601, leftPercent: -2.61 },
  settings: { src: settingsThread, width: 461.521, leftPercent: -3.06 },
};

const budgetFormat = new Intl.NumberFormat('ru-RU', {
  useGrouping: true,
  maximumFractionDigits: 20,
});

function budgetInput(value: number | null) {
  return value == null ? '' : budgetFormat.format(value);
}

export function RoomSettingsScreen({
  room,
  onBack,
  onSave,
  onCancel,
  pending = false,
}: RoomSettingsScreenProps) {
  const [name, setName] = useState(room.name);
  const nameChanged = name.trim() !== room.name;
  const invalidName = nameChanged && !isRoomNameValid(name);
  const [error, setError] = useState('');
  const [draft, setDraft] = useState<RulesDraft>(() => ({
    min: budgetInput(room.settings.budget_min),
    max: budgetInput(room.settings.budget_max),
    date: room.settings.exchange_date ?? '',
    exchangeType: room.settings.exchange_type,
  }));

  return (
    <RoomLayout
      className={styles.settingsFlow}
      backLabel={room.name}
      onBack={onBack}
      upperThreadArt={threads.settings}
    >
      <DisplayTitle
        lines={['НАСТРОЙКИ', 'КОМНАТЫ']}
        caption="Измени параметры до жеребьёвки"
        captionSize="small"
      />
      <RoomArt scene="settings" />
      <RulesForm
        draft={draft}
        onChange={setDraft}
        error={error}
        onError={setError}
        currency={room.settings.currency}
        pending={pending}
        submitLabel={pending ? 'Подожди…' : 'Сохранить'}
        onNext={(settings) => {
          if (invalidName) {
            setError(`Название должно содержать от 1 до ${MAX_ROOM_NAME_LENGTH} символов.`);
            return;
          }
          onSave(nameChanged ? { name: name.trim(), settings } : { settings });
        }}
        heading={
          <label className={styles.name}>
            Название комнаты
            <Field
              disabled={pending}
              value={name}
              onChange={(event) => {
                setName(event.target.value);
                setError('');
              }}
              aria-invalid={invalidName}
            />
          </label>
        }
      />
      {onCancel && (
        <ActionButton
          variant="text"
          className={roomStyles.leave}
          onClick={dialogTrigger(onCancel)}
          aria-haspopup="dialog"
          disabled={pending}
        >
          Отменить игру
        </ActionButton>
      )}
    </RoomLayout>
  );
}
