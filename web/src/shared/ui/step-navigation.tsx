import back from '../assets/controls/back.svg';
import styles from './step-navigation.module.css';

type StepNavigationProps = {
  step: 1 | 2 | 3;
  onBack: () => void;
  backDisabled?: boolean;
};

export function StepNavigation({ step, onBack, backDisabled }: StepNavigationProps) {
  return (
    <header className={styles.navigation}>
      <button className={styles.back} type="button" onClick={onBack} disabled={backDisabled} aria-label="Назад">
        <img src={back} alt="" />
      </button>
      <div className={styles.progress}>
        <span>Шаг {step} из 3</span>
        <div className={styles.segments} aria-hidden="true">
          {[1, 2, 3].map((index) => <span key={index} data-reached={index <= step} />)}
        </div>
      </div>
    </header>
  );
}
