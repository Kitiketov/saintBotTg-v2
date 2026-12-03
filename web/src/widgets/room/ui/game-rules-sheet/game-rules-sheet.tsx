import { useLayoutEffect, useRef } from 'react';

import { ActionButton, BottomSheet } from '../../../../shared/ui';
import styles from './game-rules-sheet.module.css';
import type { GameRulesSheetProps } from './model/types';

const steps = [
  {
    title: 'Заполни пожелания',
    description: 'Оставь комментарий или добавь конкретные подарки. Это необязательно.',
  },
  {
    title: 'Дождись жеребьёвки',
    description: 'Когда организатор запустит игру, открой конверт и узнай своего получателя.',
  },
  {
    title: 'Подготовь подарок',
    description: 'Учитывай бюджет, пожелания получателя и дату обмена. Не раскрывай, кому даришь.',
  },
  {
    title: 'Обменяйтесь подарками',
    description: 'Следуй выбранному в комнате способу вручения.',
  },
];

export function GameRulesSheet({ onClose }: GameRulesSheetProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const title = useRef<HTMLHeadingElement>(null);

  useLayoutEffect(() => {
    const sheet = dialog.current;
    if (sheet && !sheet.open) {
      sheet.showModal();
    }
    title.current?.focus();
  }, []);

  return (
    <BottomSheet
      className={styles.rules}
      title="Как играть"
      titleClassName={styles.heading}
      titleRef={title}
      dialogRef={dialog}
      onClose={onClose}
    >
      <ol className={styles.steps} role="list">
        {steps.map(({ title, description }, index) => (
          <li key={title}>
            <h3>
              <span aria-hidden="true">{index + 1}. </span>
              {title}
            </h3>
            <p>{description}</p>
          </li>
        ))}
      </ol>
      <ActionButton variant="text" className={styles.close} onClick={() => dialog.current?.close()}>
        Закрыть
      </ActionButton>
    </BottomSheet>
  );
}
