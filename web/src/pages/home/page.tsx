import { ActionLink } from '../../shared/ui';

import garland from '../../shared/assets/home/garland.svg';
import logo from '../../shared/assets/home/logo.png';
import spruce from '../../shared/assets/home/spruce.svg';
import thread from '../../shared/assets/home/thread.svg';
import winterGifts from '../../shared/assets/home/winter-gifts.png';
import winterStar from '../../shared/assets/home/winter-star.svg';
import goldStar from '../../shared/assets/home/winter-star-gold.svg';
import { NewYearCountdown } from './countdown';
import styles from './home.module.css';

export function HomePage() {
  return (
    <main className={styles.screen}>
      <div className={styles.flow}>
        <h1 className={styles.hero}>
          <img className={styles.logo} src={logo} alt="Тайный Санта. Обменивайтесь подарками легко и весело" />
          <img className={styles.garland} src={garland} alt="" />
        </h1>
        <NewYearCountdown />
        <div className={styles.winter} aria-hidden="true">
          <img className={styles.gifts} src={winterGifts} alt="" />
          <img className={styles.winterStar} src={winterStar} alt="" />
          <img className={styles.goldStar} src={goldStar} alt="" />
        </div>
        <nav className={styles.actions} aria-label="Комнаты">
          <ActionLink to="/rooms/new" variant="homePrimary">СОЗДАТЬ КОМНАТУ</ActionLink>
          <ActionLink to="/rooms/join" variant="homeSecondary">ПРИСОЕДИНИТЬСЯ</ActionLink>
          <ActionLink to="/rooms" variant="homeSecondary">МОИ КОМНАТЫ</ActionLink>
        </nav>
      </div>
      <div className={styles.footer} aria-hidden="true">
        <img className={styles.thread} src={thread} alt="" />
        <img className={styles.spruce} src={spruce} alt="" />
      </div>
    </main>
  );
}
