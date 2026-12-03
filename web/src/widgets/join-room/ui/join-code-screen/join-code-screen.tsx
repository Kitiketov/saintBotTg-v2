import type { FormEvent } from 'react';

import ticket from '../../../../shared/assets/join/ticket.png';
import { CodeInput, DisplayTitle, NextButton } from '../../../../shared/ui';
import cardStyles from '../join-card.module.css';
import { StepScreen } from '../join-step/join-step';
import styles from './join-code-screen.module.css';
import type { JoinCodeProps } from './model/types';

export function JoinCodeScreen({
  code,
  codeLength,
  onCodeChange,
  onSubmit,
  onBack,
  pending,
  error,
}: JoinCodeProps) {
  const canSubmit = code.length === codeLength;

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (canSubmit && !pending) {
      onSubmit(code);
    }
  }

  return (
    <StepScreen step={1} onBack={onBack}>
      <DisplayTitle lines={['ВСТУПИТЬ В', 'КОМНАТУ']} caption="Введи код приглашения" />
      <div className={styles.ticket} aria-hidden="true">
        <img src={ticket} alt="" />
      </div>
      <form className={cardStyles.card} onSubmit={submit} aria-busy={pending}>
        <div className={cardStyles.fieldGroup}>
          <label className={styles.codeLabel} htmlFor="invitation-code">
            Код комнаты
          </label>
          <CodeInput
            id="invitation-code"
            length={codeLength}
            value={code}
            onValueChange={onCodeChange}
            aria-describedby="code-hint"
            aria-invalid={Boolean(error)}
            disabled={pending}
            required
          />
          <p className={cardStyles.hint} id="code-hint">
            В коде {codeLength} символов. Его можно получить у организатора.
          </p>
        </div>
        {error && (
          <p className={cardStyles.error} role="alert">
            {error}
          </p>
        )}
        <NextButton disabled={!canSubmit} pendingLabel={pending ? 'Проверяем…' : undefined} />
      </form>
    </StepScreen>
  );
}
