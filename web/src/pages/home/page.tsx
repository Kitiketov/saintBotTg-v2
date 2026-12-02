import { useSearchParams } from 'react-router';

import { ActionLink, ArtScreen, MotionStar, motionStyles as motion, Snow } from '../../shared/ui';

import garland from '../../shared/assets/home/garland.svg';
import logo from '../../shared/assets/home/logo.png';
import winterGifts from '../../shared/assets/home/winter-gifts.png';
import winterStar from '../../shared/assets/home/winter-star.svg';
import goldStar from '../../shared/assets/home/winter-star-gold.svg';
import { NewYearCountdown } from './countdown';
import styles from './home.module.css';

export function HomePage() {
  const [params] = useSearchParams();
  const staticMotion = params.get('motion') === 'off';

  return (
    <ArtScreen animateThread staticMotion={staticMotion}>
      <div className={styles.flow}>
        <h1 className={styles.hero}>
          <img className={`${styles.logo} ${motion.title}`} src={logo} alt="Тайный Санта. Обменивайтесь подарками легко и весело" />
          <img className={styles.garland} src={garland} alt="" />
          {!staticMotion && <Snow className={styles.upperSnow} sparse />}
        </h1>
        <NewYearCountdown />
        <div className={styles.winter} aria-hidden="true">
          <img className={styles.gifts} src={winterGifts} alt="" />
          <MotionStar className={styles.winterStar} src={winterStar} />
          <MotionStar className={styles.goldStar} src={goldStar} tone="gold" />
          {!staticMotion && <Snow />}
        </div>
        <nav className={styles.actions} aria-label="Комнаты">
          <ActionLink to="/rooms/new" variant="homePrimary">СОЗДАТЬ КОМНАТУ</ActionLink>
          <ActionLink to="/rooms/join" variant="homeSecondary">ПРИСОЕДИНИТЬСЯ</ActionLink>
          <ActionLink to="/rooms" variant="homeSecondary">МОИ КОМНАТЫ</ActionLink>
        </nav>
      </div>
    </ArtScreen>
  );
}
