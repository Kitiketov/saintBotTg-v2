import bird from '../../shared/assets/create-room/invite-bird.png';
import winter from '../../shared/assets/home/winter-gifts.png';
import drawBerries from '../../shared/assets/room/draw-berries.svg';
import drawGold from '../../shared/assets/room/draw-gold.svg';
import drawLeaves from '../../shared/assets/room/draw-leaves.svg';
import drawLight from '../../shared/assets/room/draw-light.svg';
import hostGold from '../../shared/assets/room/host-gold.svg';
import hostLight from '../../shared/assets/room/host-light.svg';
import inviteGold from '../../shared/assets/room/invite-gold.svg';
import inviteLight from '../../shared/assets/room/invite-light.svg';
import gold from '../../shared/assets/room/members-gold.svg';
import recipientBerries from '../../shared/assets/room/recipient-berries.svg';
import gift from '../../shared/assets/room/recipient-gift.png';
import recipientLeaves from '../../shared/assets/room/recipient-leaves.svg';
import light from '../../shared/assets/room/recipient-light.svg';
import sealedBerries from '../../shared/assets/room/sealed-berries.svg';
import envelope from '../../shared/assets/room/sealed-envelope.png';
import sealedGold from '../../shared/assets/room/sealed-gold.svg';
import sealedLeaves from '../../shared/assets/room/sealed-leaves.svg';
import sealedLight from '../../shared/assets/room/sealed-light.svg';
import settingsGold from '../../shared/assets/room/settings-gold.svg';
import settingsLight from '../../shared/assets/room/settings-light.svg';
import { MotionStar } from '../../shared/ui';
import styles from './play-room.module.css';

type Slot = [src: string, x: number, y: number, width: number, height?: number];
type Scene = { width: number; height: number; art: Slot[] };

function sprig(leaves: string, berries: string, x: number, y: number, width: number, height: number): Slot[] {
  return [
    [leaves, x + width * .0562, y + height * .084, width * .9084, height * .8315],
    [berries, x + width * .1033, y + height * .5634, width * .5306, height * .4366],
  ];
}

const scenes = {
  draw: { width: 386.787, height: 429, art: [
    ...sprig(drawLeaves, drawBerries, 21.6, 342.61, 80.499, 65.63),
    [envelope, 21.6, 64.18, 343.593, 297.917],
    [drawLight, 11.78, 72.93, 33.378], [drawGold, 350.98, 291.72, 24.032],
  ] },
  sealed: { width: 327.446, height: 123, art: [
    ...sprig(sealedLeaves, sealedBerries, 58.18, 71.02, 51.527, 42.009),
    [envelope, 97.24, 3.32, 132.973, 115.296],
    [sealedLight, 39.89, 20.91, 17.453], [sealedGold, 279.14, 83.64, 12.566],
  ] },
  recipient: { width: 394, height: 190, art: [
    ...sprig(recipientLeaves, recipientBerries, 70, 113.59, 79, 64.408),
    [gift, 91.94, 5.13, 208.39, 181.693],
    [light, 48, 32.3, 27], [gold, 331.56, 129.2, 19.44],
  ] },
  host: { width: 359.089, height: 144, art: [
    [bird, 44.3, -26.16, 261.764, 194.515],
    [hostLight, 18.23, 12.76, 23.696], [hostGold, 302.18, 97.92, 17.717],
  ] },
  observer: { width: 321.7, height: 178, art: [
    [winter, 12, -17.42, 370, 250.753],
    [light, 35, 20.79, 27], [gold, 339.56, 38.79, 19.44],
  ] },
  invite: { width: 361.78, height: 165.28, art: [
    [bird, 24.1, -31.16, 303.465, 225.503],
    [inviteLight, 18.36, 12.86, 23.874], [inviteGold, 316.06, 112.39, 17.85],
  ] },
  settings: { width: 250.727, height: 70, art: [
    [winter, 34.1, -27.36, 182.528, 123.701],
    [settingsLight, 22.27, 3.18, 13.364], [settingsGold, 218.83, 7.64, 9.622],
  ] },
} satisfies Record<string, Scene>;

const lightStars = new Set([drawLight, sealedLight, light, hostLight, inviteLight, settingsLight]);
const goldStars = new Set([drawGold, sealedGold, gold, hostGold, inviteGold, settingsGold]);

export function RoomArt({ scene }: { scene: keyof typeof scenes }) {
  const { width, height, art }: Scene = scenes[scene];
  return (
    <div className={styles.art} style={{ maxWidth: width, aspectRatio: width / height }} aria-hidden="true">
      {art.map(([src, x, y, w, h]) => {
        const style = {
          left: `${x / width * 100}%`,
          top: `${y / height * 100}%`,
          width: `${w / width * 100}%`,
          height: h === undefined ? undefined : `${h / height * 100}%`,
        };
        const tone = goldStars.has(src) ? 'gold' : lightStars.has(src) ? 'light' : undefined;
        return tone
          ? <MotionStar key={src} src={src} tone={tone} style={style} />
          : <img key={src} src={src} alt="" style={style} />;
      })}
    </div>
  );
}
