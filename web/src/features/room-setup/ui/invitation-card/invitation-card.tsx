import { useState } from 'react';
import type { InvitationCardProps } from './model/types';


import people from '../../../../shared/assets/create-room/people-icon.svg';

import ticket from '../../../../shared/assets/create-room/invite-ticket.svg';

import ticketStar from '../../../../shared/assets/create-room/invite-ticket-star.svg';

import { ActionButton } from '../../../../shared/ui';

import { shareUrl } from '../../../../shared/platform';

import { RuleHeading } from '../rule-heading/rule-heading';

import styles from '../setup-card.module.css';
import stylesPart1 from './invitation-card.module.css';




export function InvitationCard({ invitation, onShare = shareUrl, onCopy, onDone, doneLabel = 'Готово' }: InvitationCardProps) {
  const [message, setMessage] = useState('');
  async function share() {
    try {
      await onShare(invitation.share_url);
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
    <section className={`${styles.card} ${stylesPart1.inviteCard}`}>
      <RuleHeading id="room-code-title" icon={people} title="Код комнаты" caption="По нему участники смогут присоединиться к игре" />
      <div className={stylesPart1.ticketSlot}>
        <div className={stylesPart1.ticket}>
          <img className={stylesPart1.ticketArt} src={ticket} alt="" />
          <img className={stylesPart1.ticketStarLeft} src={ticketStar} alt="" />
          <code aria-labelledby="room-code-title">{invitation.code}</code>
          <img className={stylesPart1.ticketStarRight} src={ticketStar} alt="" />
        </div>
      </div>
      <ActionButton variant="shareCompact" onClick={share}>Поделиться приглашением</ActionButton>
      <ActionButton variant="copy" onClick={copy}>Скопировать код</ActionButton>
      <ActionButton onClick={onDone}>{doneLabel}</ActionButton>
      {message && <p className={styles.hint} role="status">{message}</p>}
    </section>
  );
}
