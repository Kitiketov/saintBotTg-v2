import { useState } from 'react';

import logo from '../src/shared/assets/home/logo.png';
import star from '../src/shared/assets/home/winter-star.svg';
import goldStar from '../src/shared/assets/home/winter-star-gold.svg';
import { CountdownBanner, MotionThread, motionStyles as motion, Snow } from '../src/shared/ui';
import styles from './motion-demo.module.css';

const effects = [
  { id: 'M01', label: 'Мерцание звёзд', preview: () => <>
    <img className={motion.star} src={star} width="21" alt="" />
    <img className={`${motion.star} ${styles.gold}`} src={goldStar} width="16" alt="" />
  </> },
  { id: 'M02', label: 'Появление заголовка', preview: () =>
    <img className={motion.title} src={logo} width="249" alt="Тайный Санта" /> },
  { id: 'M03', label: 'Лёгкий снег', preview: () => <Snow /> },
  { id: 'M04', label: 'Появление карточки', preview: () =>
    <div className={`${styles.banner} ${motion.card}`}><CountdownBanner days={100} /></div> },
  { id: 'M05', label: 'Проявление нити', preview: () => <MotionThread className={styles.thread} /> },
] as const;

export function MotionDemo() {
  const [selected, setSelected] = useState<string>(effects[0].id);
  const [animated, setAnimated] = useState(true);
  const [replay, setReplay] = useState(0);
  const effect = effects.find(({ id }) => id === selected) ?? effects[0];

  return (
    <section id="motion" aria-labelledby="motion-title">
      <h2 id="motion-title">Анимации</h2>
      <div className={styles.controls}>
        <label>Эффект <select value={selected} onChange={(event) => setSelected(event.target.value)}>
          {effects.map(({ id, label }) => <option key={id} value={id}>{id} · {label}</option>)}
        </select></label>
        <label><input type="checkbox" checked={animated} onChange={(event) => setAnimated(event.target.checked)} /> Анимация</label>
        <button type="button" disabled={!animated} onClick={() => setReplay((last) => last + 1)}>Повторить эффект</button>
      </div>
      <div key={effect.id + replay} className={styles.preview} data-motion={!animated ? 'off' : undefined}>
        {effect.preview()}
      </div>
    </section>
  );
}
