import { useState } from 'react';

import ticketStar from '../../../../shared/assets/create-room/invite-ticket-star.svg';
import ticket from '../../../../shared/assets/create-room/invite-ticket.svg';
import people from '../../../../shared/assets/create-room/people-icon.svg';
import { shareUrl } from '../../../../shared/platform';
import { ActionButton } from '../../../../shared/ui';
import { RuleHeading } from '../rule-heading/rule-heading';
import cardStyles from '../setup-card.module.css';
import styles from './invitation-card.module.css';
import type { InvitationCardProps } from './model/types';

export function InvitationCard({
  invitation,
  onShare = shareUrl,
  onCopy,
  onDone,
  doneLabel = 'Готово',
}: InvitationCardProps) {
  const [message, setMessage] = useState('');
  async function share() {
    try {
      await onShare(invitation.share_url);
    } catch (error) {
      if (!(error instanceof DOMException && error.name === 'AbortError')) {
        setMessage('Не удалось поделиться приглашением.');
      }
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
    <section className={`${cardStyles.card} ${styles.inviteCard}`}>
      <RuleHeading
        id="room-code-title"
        icon={people}
        title="Код комнаты"
        caption="По нему участники смогут присоединиться к игре"
      />
      <div className={styles.ticketSlot}>
        <div className={styles.ticket}>
          <img className={styles.ticketArt} src={ticket} alt="" />
          <img className={styles.ticketStarLeft} src={ticketStar} alt="" />
          <code aria-labelledby="room-code-title">{invitation.code}</code>
          <img className={styles.ticketStarRight} src={ticketStar} alt="" />
        </div>
      </div>
      <ActionButton variant="shareCompact" onClick={share}>
        Поделиться приглашением
      </ActionButton>
      <ActionButton variant="copy" onClick={copy}>
        Скопировать код
      </ActionButton>
      <ActionButton onClick={onDone}>{doneLabel}</ActionButton>
      {message && (
        <p className={cardStyles.hint} role="status">
          {message}
        </p>
      )}
    </section>
  );
}
