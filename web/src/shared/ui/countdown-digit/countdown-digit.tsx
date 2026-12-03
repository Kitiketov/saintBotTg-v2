import styles from './countdown-digit.module.css';
import type { CountdownDigitProps } from './model/types';



export function CountdownDigit({ digit }: CountdownDigitProps) {
  return <span className={styles.digit}>{digit}</span>;
}
