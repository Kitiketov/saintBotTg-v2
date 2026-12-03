import { isRoomNameValid, MAX_ROOM_NAME_LENGTH } from '../../../../entities/room';
import { Field, NextButton, Switch } from '../../../../shared/ui';
import setupStyles from '../setup-card.module.css';
import type { RoomNameFormProps } from './model/types';
import styles from './room-name-form.module.css';

export function RoomNameForm({
  name,
  participates,
  onNameChange,
  onParticipationChange,
  onSubmit,
}: RoomNameFormProps) {
  return (
    <form className={setupStyles.card} onSubmit={onSubmit}>
      <div className={styles.nameGroup}>
        <label htmlFor="create-room-name">Название комнаты</label>
        <Field
          id="create-room-name"
          value={name}
          onChange={(event) => onNameChange(event.target.value)}
          required
          aria-invalid={Boolean(name) && !isRoomNameValid(name)}
          aria-describedby="create-name-hint"
        />
        <p className={setupStyles.hint} id="create-name-hint">
          До {MAX_ROOM_NAME_LENGTH} символов
        </p>
      </div>
      <Switch
        label="Я тоже участвую"
        description="Можно быть только организатором."
        checked={participates}
        onChange={onParticipationChange}
      />
      <NextButton disabled={!isRoomNameValid(name)} />
    </form>
  );
}
