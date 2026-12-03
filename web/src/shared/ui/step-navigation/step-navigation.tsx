import back from '../../assets/controls/back.svg';
import type { StepNavigationProps } from './model/types';
import styles from './step-navigation.module.css';

export function StepNavigation({ step, onBack, backDisabled }: StepNavigationProps) {
  return (
    <header className={styles.navigation}>
      <button
        className={styles.back}
        type="button"
        onClick={onBack}
        disabled={backDisabled}
        aria-label="Назад"
      >
        <img src={back} alt="" />
      </button>
      <div className={styles.progress}>
        <span>Шаг {step} из 3</span>
        <div className={styles.segments} aria-hidden="true">
          {[1, 2, 3].map((index) => (
            <span key={index} data-reached={index <= step} />
          ))}
        </div>
      </div>
    </header>
  );
}
