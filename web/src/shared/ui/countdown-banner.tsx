import banner from '../assets/home/countdown-banner.svg';
import leftStar from '../assets/home/countdown-star-left.svg';
import rightStar from '../assets/home/countdown-star-right.svg';
import styles from './countdown-banner.module.css';
import { MotionStar } from './motion-art';
import motion from './motion.module.css';

const dayWords = { one: 'день', few: 'дня', many: 'дней' } as const;
const plural = new Intl.PluralRules('ru');

export function CountdownDigit({ digit }: { digit: number }) {
  return <span className={styles.digit}>{digit}</span>;
}

export function CountdownBanner({ days, animate = false }: { days: number; animate?: boolean }) {
  const number = String(days);
  const form = plural.select(days);
  const dayWord = form === 'one' || form === 'few' ? dayWords[form] : dayWords.many;

  return (
    <div className={animate ? `${styles.countdown} ${motion.card}` : styles.countdown}
      role="img" aria-label={`До Нового года ${number} ${dayWord}`}>
      {animate ? <MotionStar className={styles.countdownStarLeft} src={leftStar} /> : <img className={styles.countdownStarLeft} src={leftStar} alt="" />}
      {animate ? <MotionStar className={styles.countdownStarRight} src={rightStar} tone="gold" /> : <img className={styles.countdownStarRight} src={rightStar} alt="" />}
      <div className={styles.banner} aria-hidden="true">
        <img className={styles.bannerArt} src={banner} alt="" />
        <span className={styles.until}>ДО НОВОГО ГОДА</span>
        <span className={styles.digits}>
          {Array.from(number, (digit, index) => (
            <CountdownDigit key={index} digit={Number(digit)} />
          ))}
        </span>
        <span className={styles.days}>{dayWord.toUpperCase()}</span>
      </div>
    </div>
  );
}
