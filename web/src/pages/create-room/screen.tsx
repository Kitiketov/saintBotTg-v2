import { useRef, useState } from 'react';
import type { FormEvent } from 'react';

import { ApiError, apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import inviteThread from '../../shared/assets/season/invitation-thread.svg';
import rulesThread from '../../shared/assets/season/rules-thread.svg';
import { MAX_ROOM_NAME_LENGTH } from '../../shared/lib/room-format';
import { useTelegramBack } from '../../shared/platform';
import { ArtScreen, DisplayTitle, Field, NextButton, StepNavigation, Switch } from '../../shared/ui';
import { CreateRoomArtwork } from './artwork';
import { InvitationCard, RulesForm, roomSetupStyles } from '../../features/room-setup';
import type { RulesDraft } from '../../features/room-setup';
import styles from './create-room.module.css';

type Request = components['schemas']['CreateRoomRequest'];
type Invitation = components['schemas']['Invitation'];

export type CreateRoomDraft = Pick<Request, 'name' | 'participates'> & { rules: RulesDraft };

const headings = {
  1: { lines: ['СОЗДАТЬ', 'КОМНАТУ'], caption: 'Пусть начнётся праздник!' },
  2: { lines: ['ПРАВИЛА', 'ИГРЫ'], caption: 'Задай основные параметры обмена' },
  3: { lines: ['ПРИГЛАСИ', 'УЧАСТНИКОВ'], caption: 'Поделись кодом комнаты с друзьями' },
};

const upperThreads = {
  2: { src: rulesThread, width: 461.521, leftPercent: -3.06 },
  3: { src: inviteThread, width: 459.601, leftPercent: -2.61 },
};

export function CreateRoomFlow({
  initialDraft, initialStep = 1, initialInvitation, createRoom, onExit, onShare, onCopy,
}: {
  initialDraft: CreateRoomDraft;
  initialStep?: 1 | 2;
  initialInvitation?: Invitation;
  createRoom: (request: Request) => Promise<Invitation | null>;
  onExit: () => void;
  onShare?: (url: string) => Promise<void>;
  onCopy: (url: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState(initialDraft);
  const [step, setStep] = useState<1 | 2 | 3>(initialInvitation ? 3 : initialStep);
  const [invitation, setInvitation] = useState(initialInvitation);
  const [error, setError] = useState('');
  const [canFixError, setCanFixError] = useState(false);
  const [pending, setPending] = useState(false);
  const busy = useRef(false);

  function back() {
    if (busy.current) return;
    if (step === 2) {
      setError('');
      setStep(1);
    } else {
      onExit();
    }
  }
  useTelegramBack(back);

  function goToRules(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (draft.name.trim()) setStep(2);
  }

  async function submitRoom(settings: Request['settings']) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setError('');
    try {
      const result = await createRoom({ name: draft.name.trim(), participates: draft.participates, settings });
      if (!result) return;
      setInvitation(result);
      setStep(3);
    } catch (error) {
      const invalid = error instanceof ApiError && error.status === 422;
      setCanFixError(invalid);
      setError(invalid ? 'Проверь название, бюджет и дату обмена.'
        : apiMessage(error, 'Не удалось завершить создание комнаты. Попробуй ещё раз.'));
    } finally {
      busy.current = false;
      setPending(false);
    }
  }

  return (
    <ArtScreen hasUpperThread upperThreadArt={step === 1 ? undefined : upperThreads[step]}>
      <div className={styles.flow}>
        <StepNavigation step={step} onBack={back} backDisabled={pending} />
        <DisplayTitle {...headings[step]} captionSize={step === 1 ? 'regular' : 'regularCompact'} />
        <CreateRoomArtwork step={step} />
        {step === 1 && (
          <form className={roomSetupStyles.card} onSubmit={goToRules}>
            <div className={styles.nameGroup}>
              <label htmlFor="create-room-name">Название комнаты</label>
              <Field
                id="create-room-name"
                value={draft.name}
                onChange={(event) => setDraft({ ...draft, name: event.target.value })}
                maxLength={MAX_ROOM_NAME_LENGTH}
                required
                aria-describedby="create-name-hint"
              />
              <p className={roomSetupStyles.hint} id="create-name-hint">До {MAX_ROOM_NAME_LENGTH} символов</p>
            </div>
            <Switch
              label="Я тоже участвую"
              description="Можно быть только организатором."
              checked={draft.participates}
              onChange={(participates) => setDraft({ ...draft, participates })}
            />
            <NextButton disabled={!draft.name.trim()} />
          </form>
        )}
        {step === 2 && <RulesForm draft={draft.rules} onChange={(rules) => setDraft({ ...draft, rules })} onNext={submitRoom} pending={pending} error={error} onError={setError} canFixError={canFixError} />}
        {step === 3 && invitation && <InvitationCard invitation={invitation} onShare={onShare} onCopy={onCopy} onDone={onExit} />}
      </div>
    </ArtScreen>
  );
}
