import { useState } from 'react';
import type { FormEvent } from 'react';

import type { components } from '../../shared/api';
import inviteThread from '../../shared/assets/create-room/invite-thread.svg';
import rulesThread from '../../shared/assets/create-room/rules-thread.svg';
import people from '../../shared/assets/create-room/people-icon.svg';
import ticket from '../../shared/assets/create-room/invite-ticket.svg';
import ticketStar from '../../shared/assets/create-room/invite-ticket-star.svg';
import switchOff from '../../shared/assets/create-room/switch-off.svg';
import { ActionButton, ArtScreen, DisplayTitle, Field, StepNavigation } from '../../shared/ui';
import { CreateRoomArtwork } from './artwork';
import { RuleHeading, RulesForm } from './rules';
import type { RulesDraft } from './rules';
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

function InvitationCard({ invitation, onShare, onCopy, onDone }: {
  invitation: Invitation;
  onShare: (invitation: Invitation) => Promise<void>;
  onCopy: (code: string) => Promise<void>;
  onDone: () => void;
}) {
  const [message, setMessage] = useState('');
  async function share() {
    try {
      await onShare(invitation);
    } catch (error) {
      if (!(error instanceof DOMException && error.name === 'AbortError')) setMessage('Не удалось поделиться приглашением.');
    }
  }
  async function copy() {
    try {
      await onCopy(invitation.code);
      setMessage('Код скопирован.');
    } catch {
      setMessage('Не удалось скопировать код.');
    }
  }
  return (
    <section className={`${styles.card} ${styles.inviteCard}`}>
      <RuleHeading id="room-code-title" icon={people} title="Код комнаты" caption="По нему участники смогут присоединиться к игре" />
      <div className={styles.ticketSlot}>
        <div className={styles.ticket}>
          <img className={styles.ticketArt} src={ticket} alt="" />
          <img className={styles.ticketStarLeft} src={ticketStar} alt="" />
          <code aria-labelledby="room-code-title">{invitation.code}</code>
          <img className={styles.ticketStarRight} src={ticketStar} alt="" />
        </div>
      </div>
      <ActionButton variant="shareCompact" onClick={share}>Поделиться приглашением</ActionButton>
      <div className={styles.separator}>или</div>
      <ActionButton variant="copy" onClick={copy}>Скопировать код</ActionButton>
      <ActionButton onClick={onDone}>Готово</ActionButton>
      {message && <p className={styles.hint} role="status">{message}</p>}
    </section>
  );
}

export function CreateRoomFlow({
  initialDraft, initialStep = 1, initialInvitation, createRoom, onExit, onShare, onCopy,
}: {
  initialDraft: CreateRoomDraft;
  initialStep?: 1 | 2;
  initialInvitation?: Invitation;
  createRoom: (request: Request) => Promise<Invitation>;
  onExit: () => void;
  onShare: (invitation: Invitation) => Promise<void>;
  onCopy: (code: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState(initialDraft);
  const [step, setStep] = useState<1 | 2 | 3>(initialInvitation ? 3 : initialStep);
  const [invitation, setInvitation] = useState(initialInvitation);
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  function back() {
    if (pending) return;
    if (step === 2) {
      setError('');
      setStep(1);
    } else {
      onExit();
    }
  }

  function goToRules(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (draft.name.trim()) setStep(2);
  }

  async function submitRoom(settings: Request['settings']) {
    if (pending) return;
    setPending(true);
    setError('');
    try {
      const result = await createRoom({ name: draft.name.trim(), participates: draft.participates, settings });
      setInvitation(result);
      setStep(3);
    } catch {
      setError('Не удалось создать комнату. Попробуй ещё раз.');
    } finally {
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
          <form className={styles.card} onSubmit={goToRules}>
            <div className={styles.nameGroup}>
              <label htmlFor="create-room-name">Название комнаты</label>
              <Field
                id="create-room-name"
                value={draft.name}
                onChange={(event) => setDraft({ ...draft, name: event.target.value })}
                maxLength={30}
                required
                aria-describedby="create-name-hint"
              />
              <p className={styles.hint} id="create-name-hint">До 30 символов</p>
            </div>
            <label className={styles.participation}>
              <span>
                <strong id="participation-label">Я тоже участвую</strong>
                <small className={styles.hint} id="participation-hint">Можно быть только организатором.</small>
              </span>
              <span className={styles.switch} data-checked={draft.participates}>
                <input type="checkbox" role="switch" aria-labelledby="participation-label" aria-describedby="participation-hint" checked={draft.participates} onChange={(event) => setDraft({ ...draft, participates: event.target.checked })} />
                <img src={switchOff} alt="" />
              </span>
            </label>
            <ActionButton type="submit" disabled={!draft.name.trim()}>Далее&nbsp; →</ActionButton>
          </form>
        )}
        {step === 2 && <RulesForm draft={draft.rules} onChange={(rules) => setDraft({ ...draft, rules })} onNext={submitRoom} pending={pending} error={error} onError={setError} />}
        {step === 3 && invitation && <InvitationCard invitation={invitation} onShare={onShare} onCopy={onCopy} onDone={onExit} />}
      </div>
    </ArtScreen>
  );
}
