import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';

import { ApiError, apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import inviteThread from '../../shared/assets/create-room/invite-thread.svg';
import rulesThread from '../../shared/assets/create-room/rules-thread.svg';
import people from '../../shared/assets/create-room/people-icon.svg';
import ticket from '../../shared/assets/create-room/invite-ticket.svg';
import ticketStar from '../../shared/assets/create-room/invite-ticket-star.svg';
import { MAX_ROOM_NAME_LENGTH } from '../../shared/lib/room-format';
import { bindTelegramBack } from '../../shared/platform';
import { ActionButton, ArtScreen, DisplayTitle, Field, MotionStar, NextButton, StepNavigation, Switch } from '../../shared/ui';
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

export function InvitationCard({ invitation, onShare, onCopy, onDone, doneLabel = 'Готово', hasSeparator = true }: {
  invitation: Invitation;
  onShare?: (url: string) => Promise<void>;
  onCopy: (url: string) => Promise<void>;
  onDone: () => void;
  doneLabel?: string;
  hasSeparator?: boolean;
}) {
  const [message, setMessage] = useState('');
  async function share() {
    try {
      if (onShare) await onShare(invitation.share_url);
      else await copy();
    } catch (error) {
      if (!(error instanceof DOMException && error.name === 'AbortError')) setMessage('Не удалось поделиться приглашением.');
    }
  }
  async function copy() {
    try {
      await onCopy(invitation.share_url);
      setMessage('Ссылка скопирована.');
    } catch {
      setMessage('Не удалось скопировать ссылку.');
    }
  }
  return (
    <section className={`${styles.card} ${styles.inviteCard}`}>
      <RuleHeading id="room-code-title" icon={people} title="Код комнаты" caption="По нему участники смогут присоединиться к игре" />
      <div className={styles.ticketSlot}>
        <div className={styles.ticket}>
          <img className={styles.ticketArt} src={ticket} alt="" />
          <MotionStar className={styles.ticketStarLeft} src={ticketStar} />
          <code aria-labelledby="room-code-title">{invitation.code}</code>
          <MotionStar className={styles.ticketStarRight} src={ticketStar} tone="gold" />
        </div>
      </div>
      <ActionButton variant="shareCompact" onClick={share}>Поделиться приглашением</ActionButton>
      {hasSeparator && <div className={styles.separator}>или</div>}
      <ActionButton variant="copy" onClick={copy}>Скопировать ссылку</ActionButton>
      <ActionButton onClick={onDone}>{doneLabel}</ActionButton>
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

  const back = useCallback(() => {
    if (pending) return;
    if (step === 2) {
      setError('');
      setStep(1);
    } else {
      onExit();
    }
  }, [onExit, pending, step]);
  useEffect(() => bindTelegramBack(back), [back]);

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
      if (!result) return;
      setInvitation(result);
      setStep(3);
    } catch (error) {
      const invalid = error instanceof ApiError && error.status === 422;
      setCanFixError(invalid);
      setError(invalid ? 'Проверь название, бюджет и дату обмена.'
        : apiMessage(error, 'Не удалось завершить создание комнаты. Попробуй ещё раз.'));
    } finally {
      setPending(false);
    }
  }

  return (
    <ArtScreen hasUpperThread upperThreadArt={step === 1 ? undefined : upperThreads[step]}>
      <div className={styles.flow}>
        <StepNavigation step={step} onBack={back} backDisabled={pending} />
        <DisplayTitle key={step} {...headings[step]} captionSize={step === 1 ? 'regular' : 'regularCompact'} />
        <CreateRoomArtwork step={step} />
        {step === 1 && (
          <form className={styles.card} onSubmit={goToRules}>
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
              <p className={styles.hint} id="create-name-hint">До {MAX_ROOM_NAME_LENGTH} символов</p>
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
