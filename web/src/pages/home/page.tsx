import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router';

import { bindAppActivity } from '../../shared/platform';
import { ActionLink, ArtScreen, motionStyles as motion, Snow } from '../../shared/ui';

import garland from '../../shared/assets/home/garland.svg';
import logo from '../../shared/assets/home/logo.png';
import winterGifts from '../../shared/assets/home/winter-gifts.png';
import winterStar from '../../shared/assets/home/winter-star.svg';
import goldStar from '../../shared/assets/home/winter-star-gold.svg';
import { NewYearCountdown } from './countdown';
import styles from './home.module.css';

const decorationPreference = 'kotanta:decorative-motion';

function readDecorations() {
  try {
    return localStorage.getItem(decorationPreference) !== 'off';
  } catch {
    return true;
  }
}

export function HomePage() {
  const [params] = useSearchParams();
  const staticMotion = params.get('motion') === 'off';
  const [decorations, setDecorations] = useState(readDecorations);
  const [active, setActive] = useState(() => !document.hidden);

  useEffect(() => {
    if (staticMotion || !decorations) return;
    return bindAppActivity(setActive);
  }, [staticMotion, decorations]);

  function toggleDecorations() {
    const enabled = !decorations;
    setDecorations(enabled);
    try {
      localStorage.setItem(decorationPreference, enabled ? 'on' : 'off');
    } catch {
      // The preference remains usable in this view even if storage is blocked.
    }
  }

  return (
    <ArtScreen animateThread staticMotion={staticMotion}>
      <div className={styles.flow} data-decorations={!decorations ? 'off' : active ? undefined : 'paused'}>
        <h1 className={styles.hero}>
          <img className={`${styles.logo} ${motion.title}`} src={logo} alt="Тайный Санта. Обменивайтесь подарками легко и весело" />
          <img className={styles.garland} src={garland} alt="" />
          {decorations && !staticMotion && <Snow className={styles.upperSnow} sparse />}
        </h1>
        <NewYearCountdown />
        <div className={styles.winter} aria-hidden="true">
          <img className={styles.gifts} src={winterGifts} alt="" />
          <img className={`${styles.winterStar} ${motion.star}`} src={winterStar} alt="" />
          <img className={`${styles.goldStar} ${motion.star}`} src={goldStar} alt="" />
          {decorations && !staticMotion && <Snow />}
        </div>
        <nav className={styles.actions} aria-label="Комнаты">
          <ActionLink to="/rooms/new" variant="homePrimary">СОЗДАТЬ КОМНАТУ</ActionLink>
          <ActionLink to="/rooms/join" variant="homeSecondary">ПРИСОЕДИНИТЬСЯ</ActionLink>
          <ActionLink to="/rooms" variant="homeSecondary">МОИ КОМНАТЫ</ActionLink>
        </nav>
        {!staticMotion && (
          <button type="button" className={styles.decorations} aria-pressed={decorations} onClick={toggleDecorations}>
            Анимация фона
          </button>
        )}
      </div>
    </ArtScreen>
  );
}
