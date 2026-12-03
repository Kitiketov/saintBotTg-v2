import inviteThread from '../../../../shared/assets/season/invitation-thread.svg';
import rulesThread from '../../../../shared/assets/season/rules-thread.svg';
import { ArtScreen, DisplayTitle, StepNavigation } from '../../../../shared/ui';
import { useCreateRoomFlow } from '../../model/use-create-room-flow';
import { CreateRoomArtwork } from '../create-room-artwork/create-room-artwork';
import { InvitationCard } from '../invitation-card/invitation-card';
import { RoomNameForm } from '../room-name-form/room-name-form';
import { RulesForm } from '../rules-form/rules-form';
import styles from './create-room-flow.module.css';
import type { CreateRoomFlowProps } from './model/types';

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
  initialDraft,
  initialStep = 1,
  initialInvitation,
  createRoom,
  onExit,
  onShare,
  onCopy,
}: CreateRoomFlowProps) {
  const {
    draft,
    setDraft,
    step,
    invitation,
    error,
    setError,
    canFixError,
    pending,
    back,
    goToRules,
    submitRoom,
  } = useCreateRoomFlow({ initialDraft, initialStep, initialInvitation, createRoom, onExit });

  return (
    <ArtScreen hasUpperThread upperThreadArt={step === 1 ? undefined : upperThreads[step]}>
      <div className={styles.flow}>
        <StepNavigation step={step} onBack={back} backDisabled={pending} />
        <DisplayTitle {...headings[step]} captionSize={step === 1 ? 'regular' : 'regularCompact'} />
        <CreateRoomArtwork step={step} />
        {step === 1 && (
          <RoomNameForm
            name={draft.name}
            participates={draft.participates}
            onNameChange={(name) => setDraft({ ...draft, name })}
            onParticipationChange={(participates) => setDraft({ ...draft, participates })}
            onSubmit={goToRules}
          />
        )}
        {step === 2 && (
          <RulesForm
            draft={draft.rules}
            onChange={(rules) => setDraft({ ...draft, rules })}
            onNext={submitRoom}
            pending={pending}
            error={error}
            onError={setError}
            canFixError={canFixError}
          />
        )}
        {step === 3 && invitation && (
          <InvitationCard
            invitation={invitation}
            onShare={onShare}
            onCopy={onCopy}
            onDone={onExit}
          />
        )}
      </div>
    </ArtScreen>
  );
}
