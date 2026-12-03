import { useState } from 'react';
import type { components } from '../../shared/api';
import people from '../../shared/assets/create-room/people-icon.svg';
import ticket from '../../shared/assets/create-room/invite-ticket.svg';
import ticketStar from '../../shared/assets/create-room/invite-ticket-star.svg';
import { ActionButton } from '../../shared/ui';
import { RuleHeading } from './rules';
import styles from './setup.module.css';

type Invitation = components['schemas']['Invitation'];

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
          <img className={styles.ticketStarLeft} src={ticketStar} alt="" />
          <code aria-labelledby="room-code-title">{invitation.code}</code>
          <img className={styles.ticketStarRight} src={ticketStar} alt="" />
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
