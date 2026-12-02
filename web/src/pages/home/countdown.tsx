import { useEffect, useState } from 'react';

import banner from '../../shared/assets/home/countdown-banner.svg';
import leftStar from '../../shared/assets/home/countdown-star-left.svg';
import rightStar from '../../shared/assets/home/countdown-star-right.svg';
import digit0 from '../../shared/assets/home/digit-0.svg';
import digit1 from '../../shared/assets/home/digit-1.svg';
import digit2 from '../../shared/assets/glyphs/digits/2.svg';
import digit3 from '../../shared/assets/glyphs/digits/3.svg';
import digit4 from '../../shared/assets/glyphs/digits/4.svg';
import digit5 from '../../shared/assets/glyphs/digits/5.svg';
import digit6 from '../../shared/assets/glyphs/digits/6.svg';
import digit7 from '../../shared/assets/glyphs/digits/7.svg';
import digit8 from '../../shared/assets/glyphs/digits/8.svg';
import digit9 from '../../shared/assets/glyphs/digits/9.svg';
import styles from './home.module.css';

const digits = [digit0, digit1, digit2, digit3, digit4, digit5, digit6, digit7, digit8, digit9];
const dayWords = { one: 'день', few: 'дня', many: 'дней' } as const;
const plural = new Intl.PluralRules('ru');
const dayMs = 86_400_000;

function daysUntilNewYear() {
  const now = new Date();
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  const newYear = Date.UTC(now.getFullYear() + 1, 0, 1);
  return (newYear - today) / dayMs;
}

export function NewYearCountdown() {
  const [days, setDays] = useState(daysUntilNewYear);
  const number = String(days);
  const form = plural.select(days);
  const dayWord = form === 'one' || form === 'few' ? dayWords[form] : dayWords.many;

  useEffect(() => {
    const refresh = () => setDays(daysUntilNewYear());
    const timer = window.setInterval(refresh, 60_000);
    document.addEventListener('visibilitychange', refresh);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, []);

  return (
    <div className={styles.countdown} role="img" aria-label={`До Нового года ${number} ${dayWord}`}>
      <img className={styles.countdownStarLeft} src={leftStar} alt="" />
      <img className={styles.countdownStarRight} src={rightStar} alt="" />
      <div className={styles.banner} aria-hidden="true">
        <img className={styles.bannerArt} src={banner} alt="" />
        <span className={styles.until}>ДО НОВОГО ГОДА</span>
        <span className={styles.digits}>
          {Array.from(number, (digit, index) => (
            <img key={index} src={digits[Number(digit)]} alt="" />
          ))}
        </span>
        <span className={styles.days}>{dayWord.toUpperCase()}</span>
      </div>
    </div>
  );
}
