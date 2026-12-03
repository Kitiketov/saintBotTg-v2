import { useRef,useState } from 'react';
import type { CreateRoomRequest } from '../../../../entities/room';
import type { CreateRoomFlowProps } from './model/types';

import type { FormEvent } from 'react';

import { ApiError,apiMessage } from '../../../../shared/api';


import inviteThread from '../../../../shared/assets/season/invitation-thread.svg';

import rulesThread from '../../../../shared/assets/season/rules-thread.svg';


import { useTelegramBack } from '../../../../shared/platform';

import { ArtScreen,DisplayTitle,StepNavigation } from '../../../../shared/ui';

import { CreateRoomArtwork } from '../create-room-artwork/create-room-artwork';

import { InvitationCard } from '../invitation-card/invitation-card';
import { RulesForm } from '../rules-form/rules-form';


import { RoomNameForm } from '../room-name-form/room-name-form';
import styles from './create-room-flow.module.css';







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
}: CreateRoomFlowProps) {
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

  async function submitRoom(settings: CreateRoomRequest['settings']) {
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
          <RoomNameForm name={draft.name} participates={draft.participates}
            onNameChange={(name) => setDraft({ ...draft, name })}
            onParticipationChange={(participates) => setDraft({ ...draft, participates })}
            onSubmit={goToRules} />
        )}
        {step === 2 && <RulesForm draft={draft.rules} onChange={(rules) => setDraft({ ...draft, rules })} onNext={submitRoom} pending={pending} error={error} onError={setError} canFixError={canFixError} />}
        {step === 3 && invitation && <InvitationCard invitation={invitation} onShare={onShare} onCopy={onCopy} onDone={onExit} />}
      </div>
    </ArtScreen>
  );
}
