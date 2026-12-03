import banner from '../../assets/home/countdown-banner.svg';
import type { CountdownBannerProps } from './model/types';

import leftStar from '../../assets/home/countdown-star-left.svg';

import rightStar from '../../assets/home/countdown-star-right.svg';

import styles from './countdown-banner.module.css';

import { CountdownDigit } from '../countdown-digit';



const dayWords = { one: 'день', few: 'дня', many: 'дней' } as const;

const plural = new Intl.PluralRules('ru');

export function CountdownBanner({ days }: CountdownBannerProps) {
  const number = String(days);
  const form = plural.select(days);
  const dayWord = form === 'one' || form === 'few' ? dayWords[form] : dayWords.many;

  return (
    <div className={styles.countdown} role="img" aria-label={`До Нового года ${number} ${dayWord}`}>
      <img className={styles.countdownStarLeft} src={leftStar} alt="" />
      <img className={styles.countdownStarRight} src={rightStar} alt="" />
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
