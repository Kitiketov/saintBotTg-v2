import envelope from '../../shared/assets/create-room/envelope.png';
import envelopeBerries from '../../shared/assets/create-room/envelope-berries.svg';
import envelopeGold from '../../shared/assets/create-room/envelope-gold.svg';
import envelopeLeaves from '../../shared/assets/create-room/envelope-leaves.svg';
import envelopeStar from '../../shared/assets/create-room/envelope-star.svg';
import bird from '../../shared/assets/create-room/invite-bird.png';
import inviteGold from '../../shared/assets/create-room/invite-gold.svg';
import inviteStar from '../../shared/assets/create-room/invite-star.svg';
import gift from '../../shared/assets/create-room/rules-gift.png';
import giftBerries from '../../shared/assets/create-room/rules-berries.svg';
import giftGold from '../../shared/assets/create-room/rules-gold.svg';
import giftLeaves from '../../shared/assets/create-room/rules-leaves.svg';
import giftStar from '../../shared/assets/create-room/rules-star.svg';
import { MotionStar, Snow } from '../../shared/ui';
import styles from './create-room.module.css';

type Layer = readonly [src: string, left: number, top: number, width: number, height?: number];
type Scene = { width: number; height: number; layers: readonly Layer[] };

const scenes: Record<1 | 2 | 3, Scene> = {
  1: {
    width: 384.916,
    height: 339,
    layers: [
      [envelopeLeaves, 25.992, 258.516, 72.766],
      [envelopeBerries, 29.765, 289.826, 42.499],
      [envelope, 41.03, 37, 302.853, 262.593],
      [envelopeStar, 11.72, 57.63, 33.216],
      [envelopeGold, 347.79, 230.52, 23.916],
    ],
  },
  2: {
    width: 341.006,
    height: 148,
    layers: [
      [giftLeaves, 64.423, 86.553, 62.107],
      [giftBerries, 67.643, 113.277, 36.273],
      [gift, 89.28, 4.52, 161.109, 140.469],
      [giftStar, 41.54, 25.16, 23.368],
      [giftGold, 286.96, 100.64, 16.825],
    ],
  },
  3: {
    width: 369.321,
    height: 220.28,
    layers: [
      [bird, -7.57, -29.38, 372.06, 276.476],
      [inviteStar, 18.75, 13.12, 24.371],
      [inviteGold, 335.13, 149.79, 22.947],
    ],
  },
};

const lightStars = new Set([envelopeStar, giftStar, inviteStar]);
const goldStars = new Set([envelopeGold, giftGold, inviteGold]);

export function CreateRoomArtwork({ step }: { step: keyof typeof scenes }) {
  const { width, height, layers } = scenes[step];
  return (
    <div className={styles.artwork} style={{ maxWidth: width, aspectRatio: width / height }}
      aria-hidden="true">
      {layers.map(([src, left, top, size, heightInFigma]) => {
        const style = {
          left: `${left / width * 100}%`,
          top: `${top / height * 100}%`,
          width: `${size / width * 100}%`,
          height: heightInFigma === undefined ? undefined : `${heightInFigma / height * 100}%`,
        };
        const tone = goldStars.has(src) ? 'gold' : lightStars.has(src) ? 'light' : undefined;
        return tone
          ? <MotionStar key={src} src={src} style={style} tone={tone} />
          : <img key={src} alt="" src={src} style={style} />;
      })}
      {step === 1 && <Snow className={styles.artworkSnow} />}
    </div>
  );
}
