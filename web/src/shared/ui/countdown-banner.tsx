import banner from '../assets/home/countdown-banner.svg';
import leftStar from '../assets/home/countdown-star-left.svg';
import rightStar from '../assets/home/countdown-star-right.svg';
import digit0 from '../assets/home/digit-0.svg';
import digit1 from '../assets/home/digit-1.svg';
import digit2 from '../assets/glyphs/digits/2.svg';
import digit3 from '../assets/glyphs/digits/3.svg';
import digit4 from '../assets/glyphs/digits/4.svg';
import digit5 from '../assets/glyphs/digits/5.svg';
import digit6 from '../assets/glyphs/digits/6.svg';
import digit7 from '../assets/glyphs/digits/7.svg';
import digit8 from '../assets/glyphs/digits/8.svg';
import digit9 from '../assets/glyphs/digits/9.svg';
import styles from './countdown-banner.module.css';

const digits = [digit0, digit1, digit2, digit3, digit4, digit5, digit6, digit7, digit8, digit9];
const dayWords = { one: 'день', few: 'дня', many: 'дней' } as const;
const plural = new Intl.PluralRules('ru');

export function CountdownDigit({ digit }: { digit: number }) {
  const src = digits[digit];
  return src ? <img src={src} alt="" /> : null;
}

export function CountdownBanner({ days }: { days: number }) {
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
